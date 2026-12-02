"""Objectifs pédagogiques : taxonomie de Bloom et reformulation opérationnelle."""
from __future__ import annotations

import re
import unicodedata

from studio.models import Objective

BLOOM_LABELS = {1: "mémoriser", 2: "comprendre", 3: "appliquer",
                4: "analyser", 5: "évaluer", 6: "créer"}

# Verbes observables par niveau (infinitif, sans accent pour la détection).
BLOOM_VERBS: dict[int, list[str]] = {
    1: ["citer", "nommer", "lister", "enumerer", "identifier", "reconnaitre", "definir", "reperer"],
    2: ["expliquer", "decrire", "reformuler", "illustrer", "distinguer", "resumer", "situer", "classer"],
    3: ["appliquer", "utiliser", "mettre en oeuvre", "realiser", "rediger", "conduire", "animer",
        "formuler", "produire", "pratiquer", "mener", "calculer", "preparer", "configurer",
        "deployer", "integrer", "gerer", "adapter"],
    4: ["analyser", "diagnostiquer", "comparer", "prioriser", "decomposer", "cartographier",
        "examiner", "detecter", "structurer"],
    5: ["evaluer", "choisir", "arbitrer", "justifier", "critiquer", "decider", "selectionner",
        "argumenter", "mesurer", "controler", "valider", "verifier"],
    6: ["concevoir", "elaborer", "construire", "creer", "planifier", "piloter", "developper",
        "batir", "imaginer", "definir une strategie"],
}

# Verbes non observables → reformulation proposée.
VAGUE_VERBS = {
    "comprendre": ("expliquer", 2),
    "connaitre": ("identifier", 1),
    "savoir": ("appliquer", 3),
    "maitriser": ("mettre en oeuvre", 3),
    "decouvrir": ("identifier", 1),
    "sensibiliser": ("expliquer", 2),
    "apprendre": ("appliquer", 3),
    "etre capable de": ("", 0),
    "etre a l'aise avec": ("utiliser", 3),
    "s'approprier": ("utiliser", 3),
    "apprehender": ("expliquer", 2),
}

ACCENTED = {"mettre en oeuvre": "mettre en œuvre", "realiser": "réaliser", "rediger": "rédiger",
            "deployer": "déployer", "integrer": "intégrer", "gerer": "gérer",
            "enumerer": "énumérer", "reconnaitre": "reconnaître", "definir": "définir",
            "reperer": "repérer", "decrire": "décrire", "resumer": "résumer",
            "preparer": "préparer", "detecter": "détecter", "evaluer": "évaluer",
            "decider": "décider", "verifier": "vérifier", "selectionner": "sélectionner", "controler": "contrôler",
            "elaborer": "élaborer", "creer": "créer", "developper": "développer",
            "bâtir": "bâtir", "batir": "bâtir"}


def strip_accents(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def _norm(s: str) -> str:
    return strip_accents(s.lower()).replace("œ", "oe").strip()


def _clean_prefix(text: str) -> str:
    t = text.strip().rstrip(".;")
    t = re.sub(r"^\s*[-•*\d.)]+\s*", "", t)
    t = re.sub(r"(?i)^(à l'issue de la formation,?\s*)?(les participants|le participant|l'apprenant|"
               r"les apprenants|chaque participant)\s+(seront|sera)\s+capables?\s+de\s+", "", t)
    t = re.sub(r"(?i)^(être|etre)\s+capables?\s+de\s+", "", t)
    t = re.sub(r"(?i)^(savoir|pouvoir)\s+(?=\w+er\b|\w+ir\b|\w+re\b)", "", t)
    return t.strip()


def classify(text: str) -> tuple[str, int]:
    """Retourne (verbe détecté, niveau de Bloom). Niveau 0 si aucun verbe reconnu."""
    n = _norm(_clean_prefix(text))
    for vague, (_, lvl) in VAGUE_VERBS.items():
        if n.startswith(vague):
            return vague, -1
    best = ("", 0)
    for lvl, verbs in BLOOM_VERBS.items():
        for v in verbs:
            if n.startswith(v) and len(v) > len(best[0]):
                best = (v, lvl)
    return best


def _criterion(level: int, text: str) -> str:
    base = text[0].lower() + text[1:] if text else text
    return {
        1: "Restitue sans erreur les éléments attendus lors du quiz.",
        2: "Explique avec ses mots, exemple à l'appui, sans contresens.",
        3: f"Réalise la tâche en situation simulée : {base[:90]}.",
        4: "Produit une analyse argumentée qui identifie les causes et priorités principales.",
        5: "Justifie un choix à l'aide de critères explicites et en évalue les limites.",
        6: "Livre une production complète, opérationnelle et validée par le formateur.",
    }.get(level, "Démontre la compétence lors d'une mise en situation observée.")


def build_objectives(raw: list[str]) -> tuple[list[Objective], list[str]]:
    """Construit les objectifs structurés. Retourne aussi les corrections appliquées."""
    objectives: list[Objective] = []
    corrections: list[str] = []
    for i, original in enumerate([r for r in raw if r and r.strip()], start=1):
        text = _clean_prefix(original)
        verb, lvl = classify(text)
        if lvl == -1:  # verbe vague → reformulation
            new_verb, new_lvl = VAGUE_VERBS[verb]
            rest = re.sub(r"^" + re.escape(verb) + r"\s*", "", _norm(text))
            # on conserve la casse d'origine pour la suite de la phrase
            tail = text[len(text) - len(rest):] if rest else ""
            if new_verb:
                text = f"{ACCENTED.get(new_verb, new_verb).capitalize()} {tail}".strip()
                corrections.append(
                    f"Objectif {i} : « {verb} » n'est pas observable, reformulé en « {ACCENTED.get(new_verb, new_verb)} ».")
                verb, lvl = new_verb, new_lvl
            else:
                text = tail[:1].upper() + tail[1:]
                verb, lvl = classify(text)
        if lvl == 0:
            lvl = 3
            verb = verb or "appliquer"
            corrections.append(f"Objectif {i} : verbe non reconnu, niveau « appliquer » retenu par défaut (à valider).")
        text = text[:1].upper() + text[1:]
        objectives.append(Objective(
            id=f"O{i}", text=text, original=original.strip(), verb=ACCENTED.get(verb, verb),
            bloom_level=lvl, bloom_label=BLOOM_LABELS[lvl], criterion=_criterion(lvl, text),
        ))
    return objectives, corrections


def propose_objectives(title: str, hours: float, outline: list[str] | None = None) -> list[str]:
    """Objectifs proposés hors ligne quand l'utilisateur n'en fournit pas.

    Ils suivent une progression de Bloom (comprendre → créer) et reprennent le
    thème mot pour mot : ils sont volontairement sobres et sont présentés à
    l'écran de validation du programme pour être ajustés.
    """
    theme = title.strip().rstrip(".") or "le sujet"
    n = 3 if hours <= 4 else 4 if hours <= 7 else 5
    base = [
        f"Expliquer les enjeux et les notions clés de « {theme} » pour son activité",
        f"Appliquer une méthode structurée de « {theme} » à une situation de travail réelle",
        f"Analyser une situation professionnelle liée à « {theme} » pour choisir la réponse la plus adaptée",
        f"Évaluer ses pratiques actuelles au regard des bonnes pratiques de « {theme} »",
        f"Construire un plan d'action individuel pour mettre en œuvre « {theme} » dans son quotidien",
    ]
    if outline and len(outline) >= n:
        # quand un contenu est fourni, les objectifs d'application suivent les grands chapitres
        step = max(1, len(outline) // max(1, n - 2))
        chapters = [outline[i] for i in range(0, len(outline), step)][: n - 2]
        mid = [f"Appliquer en situation de travail : {c[:1].lower() + c[1:]}" for c in chapters]
        return [base[0]] + mid + [base[4]]
    picks = {3: [0, 1, 4], 4: [0, 1, 2, 4], 5: [0, 1, 2, 3, 4]}[n]
    return [base[i] for i in picks]
