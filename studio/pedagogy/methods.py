"""Sélection argumentée des méthodes pédagogiques.

Principe : chaque méthode reçoit un score selon le contexte. On ne retient que
celles qui dépassent un seuil, avec une justification lisible. Les méthodes
imposées par l'utilisateur sont toujours retenues.
"""
from __future__ import annotations

from studio.models import MethodChoice, Modality, NeedsAnalysis, Objective, TrainingInput
from studio.pedagogy.objectives import _norm

METHODS = [
    "pédagogie active", "apprentissage expérientiel", "pédagogie par problèmes", "étude de cas",
    "simulation", "jeu de rôle", "classe inversée", "questionnement socratique",
    "répétition espacée", "apprentissage par la pratique",
]


def select_methods(inp: TrainingInput, analysis: NeedsAnalysis,
                   objectives: list[Objective]) -> list[MethodChoice]:
    max_bloom = max((o.bloom_level for o in objectives), default=3)
    level = _norm(inp.level)
    kind = analysis.subject_kind
    group_ok = inp.participants >= 3
    present = inp.modality != Modality.distanciel
    multi_session = inp.days > 1 or inp.duration_hours > 7
    scores: dict[str, tuple[float, str]] = {}

    scores["pédagogie active"] = (1.0, "Socle de la formation : chaque apport est suivi d'une mise en activité.")
    if max_bloom >= 3:
        scores["apprentissage par la pratique"] = (
            0.9, f"Les objectifs visent le niveau « {objectives[0].bloom_label if objectives else 'appliquer'} » "
                 "ou plus : la compétence se construit en faisant, sur des tâches réelles.")
    if kind in ("savoir-être", "mixte") and max_bloom >= 3:
        scores["apprentissage expérientiel"] = (
            0.8, "Le sujet touche aux comportements : expérience, observation, analyse puis transfert (cycle de Kolb).")
    if kind in ("savoir-être", "mixte") and group_ok and present:
        scores["jeu de rôle"] = (0.85, "Permet de s'entraîner aux situations relationnelles sans risque réel, avec observation et feedback.")
    if kind == "technique" or "simulation" in _norm(" ".join(inp.imposed_methods)):
        scores["simulation"] = (0.7, "Reproduit l'environnement de travail outillé pour s'exercer en conditions réalistes.")
    if max_bloom >= 4:
        scores["étude de cas"] = (0.85, "Les objectifs d'analyse ou de décision nécessitent des situations complexes à traiter.")
        if "debut" not in level:
            scores["pédagogie par problèmes"] = (0.7, "Public à même de mobiliser son expérience pour résoudre un problème ouvert avant l'apport.")
    elif inp.duration_hours >= 3:
        scores["étude de cas"] = (0.6, "Un cas réaliste ancre les apports dans le quotidien des participants.")
    if 2 <= max_bloom <= 5 and group_ok:
        scores["questionnement socratique"] = (0.6, "Fait émerger les représentations du groupe avant l'apport, pour corriger les idées reçues.")
    if multi_session:
        scores["répétition espacée"] = (0.75, "Plusieurs sessions : réactivation des acquis en début de chaque demi-journée et à J+7/J+30.")
        if "debut" not in level:
            scores["classe inversée"] = (0.55, "Un court travail préparatoire libère du temps de pratique en séance.")
    elif inp.duration_hours >= 6:
        scores["répétition espacée"] = (0.6, "Quiz de réactivation en début d'après-midi et rappels post-formation à J+7 et J+30.")

    chosen = [MethodChoice(name=n, rationale=r) for n, (s, r) in
              sorted(scores.items(), key=lambda kv: -kv[1][0]) if s >= 0.55]
    names = {_norm(m.name) for m in chosen}
    for imp in inp.imposed_methods:
        if imp.strip() and _norm(imp) not in names:
            chosen.append(MethodChoice(name=imp.strip(), imposed=True,
                                       rationale="Méthode imposée par le commanditaire, intégrée au scénario."))
        elif imp.strip():
            for m in chosen:
                if _norm(m.name) == _norm(imp):
                    m.imposed = True
    return chosen


def methods_for_sequence(level: int, kind: str, available: list[str]) -> list[str]:
    pref: list[str]
    if level <= 2:
        pref = ["questionnement socratique", "pédagogie active"]
    elif level == 3:
        pref = ["apprentissage par la pratique", "jeu de rôle" if kind in ("savoir-être", "mixte") else "simulation"]
    else:
        pref = ["étude de cas", "pédagogie par problèmes", "apprentissage expérientiel"]
    out = [m for m in pref if m in available]
    return out or available[:2]
