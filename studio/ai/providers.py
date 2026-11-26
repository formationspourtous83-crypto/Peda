"""Fournisseurs d'IA interchangeables.

- AnthropicProvider : SDK officiel `anthropic` (modèle par défaut : claude-opus-5-5).
- OpenAICompatibleProvider : toute API au format /chat/completions (Mistral, Ollama local, etc.).

Ajouter un fournisseur = écrire une classe avec `complete()` et l'enregistrer dans `make_provider`.
"""
from __future__ import annotations

import os

from studio.ai.base import AIError, GenerationParams, LLMResponse
from studio.config import AISettings


class AnthropicProvider:
    name = "anthropic"

    def __init__(self, settings: AISettings):
        try:
            import anthropic
        except ImportError as e:  # pragma: no cover
            raise AIError("Le paquet « anthropic » n'est pas installé (pip install anthropic).") from e
        self._anthropic = anthropic
        key = settings.api_key or os.environ.get("ANTHROPIC_API_KEY") or None
        # Sans clé explicite, le SDK résout lui-même les identifiants (variables d'env., profil `ant`).
        self.client = anthropic.Anthropic(api_key=key, timeout=settings.timeout_s, max_retries=2) if key \
            else anthropic.Anthropic(timeout=settings.timeout_s, max_retries=2)
        self.model = settings.model
        self.fallback = settings.refusal_fallback

    def complete(self, system: str, prompt: str, params: GenerationParams) -> LLMResponse:
        a = self._anthropic
        kwargs = dict(model=self.model, max_tokens=params.max_tokens, system=system,
                      messages=[{"role": "user", "content": prompt}],
                      thinking={"type": "adaptive"},
                      output_config={"effort": params.effort})
        try:
            if self.fallback and self.model in ("claude-opus-5-5", "claude-fable-5-2", "claude-sonnet-5-5"):
                with self.client.beta.messages.stream(betas=["server-side-fallback-2026-07-01"],
                                                      fallbacks="default", **kwargs) as stream:
                    msg = stream.get_final_message()
            else:
                with self.client.messages.stream(**kwargs) as stream:
                    msg = stream.get_final_message()
        except a.AuthenticationError as e:
            raise AIError("Clé API Anthropic invalide ou absente.") from e
        except a.PermissionDeniedError as e:
            raise AIError("La clé API n'a pas accès à ce modèle.") from e
        except a.NotFoundError as e:
            raise AIError(f"Modèle introuvable : {self.model}.") from e
        except a.BadRequestError as e:
            raise AIError(f"Requête refusée par l'API : {e.message}") from e
        except a.RateLimitError as e:
            raise AIError("Limite de débit atteinte : nouvelle tentative.", retryable=True) from e
        except a.APIStatusError as e:
            raise AIError(f"Erreur serveur ({e.status_code}).", retryable=e.status_code >= 500) from e
        except a.APIConnectionError as e:
            raise AIError("Connexion à l'API impossible (réseau).", retryable=True) from e
        if msg.stop_reason == "refusal":
            raise AIError("Le modèle a refusé de traiter la demande.")
        text = "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")
        return LLMResponse(text=text, input_tokens=msg.usage.input_tokens, output_tokens=msg.usage.output_tokens,
                           model=getattr(msg, "model", self.model) or self.model, stop_reason=msg.stop_reason or "")


class OpenAICompatibleProvider:
    name = "openai_compatible"

    def __init__(self, settings: AISettings):
        self.base_url = (settings.base_url or "http://localhost:11434/v1").rstrip("/")
        self.key = settings.api_key or os.environ.get("OPENAI_API_KEY", "")
        self.model = settings.model
        self.timeout = settings.timeout_s

    def complete(self, system: str, prompt: str, params: GenerationParams) -> LLMResponse:
        import requests
        headers = {"Content-Type": "application/json"}
        if self.key:
            headers["Authorization"] = f"Bearer {self.key}"
        body = {"model": self.model, "max_tokens": params.max_tokens,
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}]}
        if params.temperature is not None:
            body["temperature"] = params.temperature
        try:
            r = requests.post(f"{self.base_url}/chat/completions", json=body, headers=headers, timeout=self.timeout)
        except requests.RequestException as e:
            raise AIError(f"Connexion impossible à {self.base_url}.", retryable=True) from e
        if r.status_code == 429 or r.status_code >= 500:
            raise AIError(f"Erreur temporaire ({r.status_code}).", retryable=True)
        if r.status_code >= 400:
            raise AIError(f"Requête refusée ({r.status_code}) : {r.text[:200]}")
        data = r.json()
        usage = data.get("usage", {})
        return LLMResponse(text=data["choices"][0]["message"]["content"],
                           input_tokens=usage.get("prompt_tokens", 0), output_tokens=usage.get("completion_tokens", 0),
                           model=data.get("model", self.model), stop_reason=data["choices"][0].get("finish_reason", ""))


PROVIDERS = {"anthropic": AnthropicProvider, "openai_compatible": OpenAICompatibleProvider}


def make_provider(settings: AISettings):
    if settings.provider in ("", "none"):
        return None
    cls = PROVIDERS.get(settings.provider)
    if not cls:
        raise AIError(f"Fournisseur inconnu : {settings.provider}")
    return cls(settings)
