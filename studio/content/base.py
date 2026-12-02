"""Interface commune des générateurs de contenu.

Deux implémentations :
- RulesGenerator (content/rules.py) : hors ligne, déterministe ;
- LLMGenerator (content/llm.py) : contenu rédigé par un modèle d'IA.

Chaque méthode remplit en place les squelettes produits par le moteur pédagogique.
"""
from __future__ import annotations

from typing import Optional, Protocol

from studio.models import Course, Sequence


class ContentGenerator(Protocol):
    name: str

    def enrich_plan(self, course: Course) -> None:
        """Analyse, objectifs opérationnels, programme, titres et messages clés des séquences."""

    def fill_activities(self, course: Course, seq: Sequence) -> None:
        """Activités et cas pratiques d'une séquence."""

    def fill_slides(self, course: Course, seq: Sequence, only_ids: Optional[list[str]] = None) -> None:
        """Contenu et notes formateur des diapositives d'une séquence."""

    def fill_evaluations(self, course: Course) -> None:
        """Évaluations diagnostique, formative et finale (le questionnaire à chaud est normé)."""

    def fill_documents(self, course: Course) -> None:
        """Fiche mémo, feuille de route, glossaire."""

    def fill_qcm(self, course: Course) -> None:
        """QCM de validation des compétences (30 à 50 questions)."""

    def fill_cards(self, course: Course) -> None:
        """Fiches mémo du mini-site participant."""

    def propose_objectives(self, course: Course) -> list[str]:
        """Objectifs opérationnels proposés quand l'utilisateur n'en fournit pas."""


TODO = "[À compléter]"
