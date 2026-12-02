"""Correspondance entre le pack produit et le Référentiel national qualité (Qualiopi).

Le studio ne certifie rien : il indique, pour les indicateurs qui relèvent de la
conception pédagogique, quelles pièces du pack peuvent servir d'éléments de
preuve, et ce que l'organisme doit encore fournir lui-même. Les indicateurs
propres à l'organisme (veille, réclamations, sous-traitance, apprentissage…)
sont listés comme hors périmètre du pack.
"""
from __future__ import annotations

from studio.content.base import TODO
from studio.models import Course, EvalKind, QualiopiItem

OUT_OF_SCOPE = [
    (2, 1, "Indicateurs de résultats (taux de satisfaction, de réussite…) publiés"),
    (17, 4, "Moyens humains et techniques adaptés"),
    (21, 5, "Compétences des intervenants"),
    (23, 6, "Veille légale et réglementaire"),
    (24, 6, "Veille sur les emplois et les métiers"),
    (25, 6, "Veille sur les innovations pédagogiques et technologiques"),
    (31, 7, "Traitement des difficultés, réclamations et aléas"),
]


def _has(text: str) -> bool:
    return bool(text and text.strip() and TODO not in text)


def qualiopi_map(course: Course) -> list[QualiopiItem]:
    inp, p = course.inputs, course.program
    final = course.evaluation(EvalKind.final)
    qcm = course.evaluation(EvalKind.qcm)
    diag = course.evaluation(EvalKind.diagnostic)
    sat = course.evaluation(EvalKind.satisfaction)
    items: list[QualiopiItem] = []

    # Indicateur 1 : information du public
    todo = [lbl for lbl, v in [("tarif", inp.price), ("délai d'accès", inp.access_delay), ("contact", inp.contact),
                               ("référent handicap", inp.handicap_referent)] if not _has(v)]
    items.append(QualiopiItem(
        indicator=1, criterion=1, label="Information du public sur les prestations (objectifs, durée, modalités, prérequis, accessibilité, tarifs, délais)",
        status="couvert" if not todo else "partiel",
        evidence=["Programme de formation (01_PROGRAMME) : objectifs opérationnels, public, prérequis, durée, modalités, méthodes, évaluation, accessibilité"],
        todo=[f"Renseigner : {', '.join(todo)} (écran Paramètres, rubrique Qualiopi)"] if todo else []))
    # Indicateur 4 : analyse du besoin
    items.append(QualiopiItem(
        indicator=4, criterion=2, label="Analyse du besoin du bénéficiaire",
        status="partiel" if not inp.context else "couvert",
        evidence=["Analyse du besoin, enjeux et hypothèses (guide d'animation, 03_NOTES_FORMATEUR)",
                  "Évaluation diagnostique et recueil des attentes (06_EVALUATIONS)"],
        todo=[] if inp.context else ["Tracer l'échange avec le client (compte rendu, questionnaire préalable) : contexte non renseigné"]))
    # Indicateur 5 : objectifs opérationnels et évaluables
    ok5 = course.objectives and all(o.criterion for o in course.objectives)
    items.append(QualiopiItem(
        indicator=5, criterion=2, label="Objectifs de la prestation opérationnels et évaluables",
        status="couvert" if ok5 else "partiel",
        evidence=[f"{len(course.objectives)} objectifs à verbe d'action, classés (Bloom), avec critère de réussite observable",
                  "Matrice de cohérence objectifs × séquences × activités × évaluations (10_CONTROLE_QUALITE)"],
        todo=[] if ok5 else ["Compléter les critères de réussite des objectifs"]))
    # Indicateur 6 : contenus et modalités adaptés
    items.append(QualiopiItem(
        indicator=6, criterion=2, label="Contenus et modalités de mise en œuvre adaptés aux objectifs et aux publics",
        status="couvert",
        evidence=["Déroulé pédagogique minuté (03_NOTES_FORMATEUR)", "Méthodes pédagogiques justifiées (programme)",
                  f"Support de {len(course.slides)} diapositives avec notes formateur (02_POWERPOINT)",
                  f"{len(course.activities)} activités et {len(course.cases)} cas pratiques (04, 05)"]))
    # Indicateur 8 : positionnement à l'entrée
    items.append(QualiopiItem(
        indicator=8, criterion=2, label="Positionnement et évaluation des acquis à l'entrée",
        status="couvert" if diag and diag.questions else "a_fournir",
        evidence=["Évaluation diagnostique (06_EVALUATIONS) avec auto-positionnement par objectif"] if diag else [],
        todo=[] if diag else ["Ajouter une évaluation diagnostique"]))
    # Indicateur 9 : conditions de déroulement
    items.append(QualiopiItem(
        indicator=9, criterion=3, label="Information des bénéficiaires sur les conditions de déroulement",
        status="couvert" if _has(inp.location) else "partiel",
        evidence=["Livret participant : déroulé, horaires, objectifs, modalités d'évaluation (07_LIVRET_PARTICIPANT)"],
        todo=[] if _has(inp.location) else ["Préciser le lieu ou le lien de connexion et le règlement intérieur dans la convocation"]))
    # Indicateur 10 : adaptation
    adapt = sum(1 for c in course.cases if c.levels) + sum(1 for c in course.cases if c.facilitator.adaptation)
    items.append(QualiopiItem(
        indicator=10, criterion=3, label="Adaptation de la prestation et de l'accompagnement aux bénéficiaires",
        status="couvert" if adapt else "partiel",
        evidence=["Cas pratiques déclinés en niveaux découverte / expert", "Rôle de l'animateur : adaptations prévues (niveau, distanciel, handicap)",
                  "Points de vigilance liés au public (guide d'animation)"]))
    # Indicateur 11 : évaluation de l'atteinte des objectifs
    n_qcm = len(qcm.questions) if qcm else 0
    items.append(QualiopiItem(
        indicator=11, criterion=3, label="Évaluation de l'atteinte des objectifs par les bénéficiaires",
        status="couvert" if final and qcm and n_qcm >= 30 else "partiel",
        evidence=[f"QCM de validation des compétences : {n_qcm} questions, résultat par objectif (06_EVALUATIONS)",
                  "Évaluation finale avec barème et corrigé (06, 08)", "Évaluations formatives à chaque séquence"]))
    # Indicateur 12 : engagement et prévention des ruptures
    items.append(QualiopiItem(
        indicator=12, criterion=3, label="Mesures pour favoriser l'engagement des bénéficiaires",
        status="partiel",
        evidence=[f"Part de pratique visée : {int(course.analysis.practice_ratio_target * 100)} % du temps",
                  "Plan d'action individuel et feuille de route J+7 à J+90 (07_LIVRET_PARTICIPANT)",
                  "Site de fiches mémo consultable après la formation (11_SITE_FICHES_MEMO)"],
        todo=["Prévoir et tracer le suivi des absences et le point d'étape à J+30"]))
    # Indicateur 19 : ressources pédagogiques
    items.append(QualiopiItem(
        indicator=19, criterion=4, label="Ressources pédagogiques mises à disposition des bénéficiaires",
        status="couvert" if course.documents.cards else "partiel",
        evidence=["Livret participant, fiche mémo, glossaire", f"Mini-site de {len(course.documents.cards)} fiches mémo avec auto-évaluation",
                  "Fiches exercices et cas pratiques (version participant)"],
        todo=["Tracer la mise à disposition (envoi du lien du site, date)"]))
    # Indicateur 26 : handicap
    items.append(QualiopiItem(
        indicator=26, criterion=5, label="Accueil et accompagnement des personnes en situation de handicap",
        status="couvert" if _has(inp.handicap_referent) else "partiel",
        evidence=["Mention d'accessibilité dans le programme", "Adaptations prévues dans le rôle de l'animateur des cas pratiques"],
        todo=[] if _has(inp.handicap_referent) else ["Nommer le référent handicap et ses coordonnées (écran Paramètres)"]))
    # Indicateur 30 : appréciations
    items.append(QualiopiItem(
        indicator=30, criterion=7, label="Recueil des appréciations des parties prenantes",
        status="couvert" if sat else "a_fournir",
        evidence=["Questionnaire de satisfaction à chaud avec synthèse calculée (classeur Évaluations)"],
        todo=["Prévoir le recueil à froid (J+30 ou J+90) et l'avis du commanditaire"]))
    # Indicateur 32 : amélioration continue
    items.append(QualiopiItem(
        indicator=32, criterion=7, label="Mesures d'amélioration à partir des appréciations",
        status="partiel",
        evidence=["Rapport de contrôle qualité et historique des versions du projet"],
        todo=["Consigner les améliorations décidées après chaque session (registre d'amélioration continue)"]))
    for ind, crit, label in OUT_OF_SCOPE:
        items.append(QualiopiItem(indicator=ind, criterion=crit, label=label, status="hors_perimetre",
                                  todo=["Relève de l'organisme de formation, pas du pack pédagogique"]))
    return sorted(items, key=lambda x: x.indicator)
