"""Configuration du studio.

Ordre de priorité : variables d'environnement > data/config.json > valeurs par défaut.
La clé API n'est jamais écrite dans les livrables ni dans les journaux.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("STUDIO_DATA_DIR", ROOT / "data"))
TEMPLATES_DIR = Path(os.environ.get("STUDIO_TEMPLATES_DIR", ROOT / "templates"))
PROMPTS_DIR = Path(__file__).resolve().parent / "ai" / "prompts"


class AISettings(BaseModel):
    provider: str = "none"          # none (hors ligne) / anthropic / openai_compatible
    model: str = "claude-opus-5-5"
    api_key: str = ""               # facultatif : sinon variable d'environnement
    base_url: str = ""              # pour openai_compatible (Mistral, Ollama, etc.)
    effort: str = "high"            # low / medium / high / xhigh / max (Anthropic)
    max_tokens: int = 32000
    max_retries: int = 2
    timeout_s: int = 600
    budget_usd_per_project: float = 15.0
    refusal_fallback: bool = True
    # Prix en dollars par million de jetons (entrée, sortie) : à tenir à jour.
    prices: dict[str, list[float]] = Field(default_factory=lambda: {
        "claude-opus-5-5": [4.0, 20.0],
        "claude-sonnet-5-5": [2.0, 10.0],
        "claude-haiku-5-5": [0.10, 0.50],
    })


class Settings(BaseModel):
    ai: AISettings = Field(default_factory=AISettings)
    default_template: str = "mind_impact"
    organisation: str = "Mind Impact"
    host: str = "127.0.0.1"
    port: int = 8765


def config_path() -> Path:
    return DATA_DIR / "config.json"


def load_settings() -> Settings:
    s = Settings()
    p = config_path()
    if p.exists():
        try:
            s = Settings.model_validate(json.loads(p.read_text(encoding="utf-8")))
        except (ValueError, OSError):
            pass
    env = os.environ
    if env.get("STUDIO_AI_PROVIDER"):
        s.ai.provider = env["STUDIO_AI_PROVIDER"]
    if env.get("STUDIO_AI_MODEL"):
        s.ai.model = env["STUDIO_AI_MODEL"]
    if env.get("STUDIO_AI_BASE_URL"):
        s.ai.base_url = env["STUDIO_AI_BASE_URL"]
    if env.get("STUDIO_HOST"):      # 0.0.0.0 sur un serveur en ligne
        s.host = env["STUDIO_HOST"]
    if env.get("STUDIO_PORT"):
        s.port = int(env["STUDIO_PORT"])
    return s


def save_settings(s: Settings) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    config_path().write_text(s.model_dump_json(indent=2), encoding="utf-8")


def public_settings(s: Settings) -> dict:
    """Réglages affichables dans l'interface (clé masquée)."""
    d = s.model_dump()
    key = d["ai"].get("api_key") or ""
    d["ai"]["api_key"] = ("••••" + key[-4:]) if key else ""
    d["ai"]["api_key_set"] = bool(key) or bool(
        os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("OPENAI_API_KEY"))
    return d
