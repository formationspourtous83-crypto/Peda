"""Gestion des templates de prompts (fichiers .md Jinja2 dans studio/ai/prompts/).

Les prompts sont modifiables sans toucher au code. Un dossier de surcharge
(data/prompts/) est prioritaire : on peut ajuster un prompt sans modifier l'application.
"""
from __future__ import annotations

from jinja2 import ChoiceLoader, Environment, FileSystemLoader, StrictUndefined

from studio.config import DATA_DIR, PROMPTS_DIR

_env = Environment(
    loader=ChoiceLoader([FileSystemLoader(str(DATA_DIR / "prompts")), FileSystemLoader(str(PROMPTS_DIR))]),
    undefined=StrictUndefined, trim_blocks=True, lstrip_blocks=True, autoescape=False,
)


def render(name: str, **ctx) -> str:
    return _env.get_template(f"{name}.md").render(**ctx)
