"""Extraction et validation des réponses JSON de l'IA, avec relance corrective."""
from __future__ import annotations

import json
import re
import time
from typing import Callable, Optional, Type, TypeVar

from pydantic import BaseModel, ValidationError

from studio.ai.base import AIError, BudgetExceeded, GenerationParams, LLMProvider, UsageTracker

T = TypeVar("T", bound=BaseModel)


def extract_json(text: str):
    """Récupère le premier objet JSON d'une réponse (avec ou sans bloc ```json)."""
    m = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.S)
    candidate = m.group(1) if m else None
    if candidate is None:
        start = text.find("{")
        end = text.rfind("}")
        if start == -1 or end <= start:
            raise ValueError("Aucun objet JSON trouvé dans la réponse.")
        candidate = text[start:end + 1]
    try:
        return json.loads(candidate)
    except json.JSONDecodeError:
        # tolérance : virgules finales
        cleaned = re.sub(r",\s*([}\]])", r"\1", candidate)
        return json.loads(cleaned)


def call_validated(provider: LLMProvider, tracker: UsageTracker, stage: str, system: str, prompt: str,
                   schema: Type[T], params: GenerationParams, max_retries: int = 2,
                   extra_check: Optional[Callable[[T], list[str]]] = None) -> T:
    """Appelle le modèle, valide la réponse ; en cas d'erreur, relance en expliquant le problème."""
    attempt = 0
    current = prompt
    last_err = ""
    while attempt <= max_retries:
        attempt += 1
        tracker.check_budget()
        try:
            resp = provider.complete(system, current, params)
        except BudgetExceeded:
            raise
        except AIError as e:
            tracker.record(stage, None, False, str(e), attempt)
            if e.retryable and attempt <= max_retries:
                time.sleep(min(20, 2 ** attempt))
                continue
            raise
        try:
            data = extract_json(resp.text)
            obj = schema.model_validate(data)
            problems = extra_check(obj) if extra_check else []
            if problems:
                raise ValueError("Contraintes non respectées : " + " ; ".join(problems))
            tracker.record(stage, resp, True, attempt=attempt)
            return obj
        except (ValueError, ValidationError) as e:
            last_err = str(e)[:1500]
            tracker.record(stage, resp, False, last_err, attempt)
            if resp.stop_reason in ("max_tokens", "length"):
                last_err += " (réponse tronquée : sois plus concis)"
            current = (prompt + "\n\n---\nTa réponse précédente n'était pas valide. Erreur :\n" + last_err +
                       "\nRenvoie UNIQUEMENT l'objet JSON complet et corrigé, conforme au schéma.")
    raise AIError(f"Réponse invalide après {max_retries + 1} tentatives à l'étape « {stage} » : {last_err[:300]}")
