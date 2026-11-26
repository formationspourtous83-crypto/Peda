"""Abstraction des fournisseurs d'IA, suivi des coûts et journalisation."""
from __future__ import annotations

import json
import threading
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional, Protocol


class AIError(Exception):
    """Erreur côté IA. `retryable` indique si une nouvelle tentative a du sens."""

    def __init__(self, message: str, retryable: bool = False):
        super().__init__(message)
        self.retryable = retryable


class BudgetExceeded(AIError):
    pass


@dataclass
class GenerationParams:
    max_tokens: int = 32000
    effort: str = "high"
    temperature: Optional[float] = None   # ignoré par les modèles qui ne l'acceptent pas


@dataclass
class LLMResponse:
    text: str
    input_tokens: int = 0
    output_tokens: int = 0
    model: str = ""
    stop_reason: str = ""


class LLMProvider(Protocol):
    name: str
    model: str

    def complete(self, system: str, prompt: str, params: GenerationParams) -> LLMResponse: ...


@dataclass
class UsageTracker:
    """Cumule jetons et coût ; bloque au-delà du budget ; journalise chaque appel."""
    prices: dict[str, list[float]]
    budget_usd: float = 0.0
    log_path: Optional[Path] = None
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0
    calls: int = 0
    _lock: threading.Lock = field(default_factory=threading.Lock)

    def estimate(self, model: str, inp: int, out: int) -> float:
        p = self.prices.get(model)
        if not p:
            return 0.0
        return inp / 1e6 * p[0] + out / 1e6 * p[1]

    def check_budget(self) -> None:
        if self.budget_usd and self.cost_usd >= self.budget_usd:
            raise BudgetExceeded(
                f"Budget IA atteint ({self.cost_usd:.2f} $ / {self.budget_usd:.2f} $). "
                "Augmentez le plafond dans les réglages puis relancez : les étapes terminées sont conservées.")

    def record(self, stage: str, resp: Optional[LLMResponse], ok: bool, error: str = "", attempt: int = 1) -> None:
        with self._lock:
            self.calls += 1
            cost = 0.0
            if resp:
                self.input_tokens += resp.input_tokens
                self.output_tokens += resp.output_tokens
                cost = self.estimate(resp.model, resp.input_tokens, resp.output_tokens)
                self.cost_usd += cost
            self.log({"stage": stage, "ok": ok, "attempt": attempt, "error": error[:500],
                      "model": resp.model if resp else "", "in": resp.input_tokens if resp else 0,
                      "out": resp.output_tokens if resp else 0, "cost_usd": round(cost, 4)})

    def log(self, entry: dict) -> None:
        if not self.log_path:
            return
        entry = {"at": datetime.now().isoformat(timespec="seconds"), **entry}
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        with self.log_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
