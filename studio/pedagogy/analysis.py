"""Analyse du besoin : informations manquantes, incohérences, profil du sujet."""
from __future__ import annotations

from studio.models import MissingInfoQuestion, Modality, NeedsAnalysis, TrainingInput
from studio.pedagogy.objectives import _norm

SOFT_KEYWORDS = ["manag", "communic", "leadership", "feedback", "negoci", "conflit", "prise de parole",
                 "relation client", "assertiv", "emotion", "stress", "collabor", "equipe", "coach",
                 "entretien", "motivation", "changement", "intelligence relationnelle", "ecoute",
                 "soft skill", "posture", "delegat", "vente", "accompagn"]
TECH_KEYWORDS = ["excel", "python", "logiciel", "outil", "ia ", "ia,", "intelligence artificielle",
                 "chatgpt", "claude", "copilot", "prompt", "automatis", "donnee", "data", "crm",
                 "erp", "cyber", "power bi", "no-code", "numerique", "digital"]


def subject_kind(inp: TrainingInput) -> str:
    text = _norm(" ".join([inp.title, " ".join(inp.objectives), inp.context,
                            " ".join(inp.tools_concepts)])) + " "
    soft = sum(k in text for k in SOFT_KEYWORDS)
    tech = sum(k in text for k in TECH_KEYWORDS)
    if soft and tech:
        return "mixte"
    if soft:
        return "savoir-être"
    if tech:
        return "technique"
    return "savoir-faire"


def missing_questions(inp: TrainingInput) -> list[MissingInfoQuestion]:
    """Questions à poser avant de générer. `blocking=True` empêche la génération."""
    q: list[MissingInfoQuestion] = []
    if len(inp.title.strip()) < 4:
        q.append(MissingInfoQuestion(field="title", question="Quel est le thème ou le titre de la formation ?"))
    objs = [o for o in inp.objectives if o.strip()]
    if not objs and inp.auto_objectives:
        q.append(MissingInfoQuestion(
            field="objectives", blocking=False,
            question="Aucun objectif fourni : le studio va proposer des objectifs opérationnels, "
                     "que vous validerez ou corrigerez à l'étape « Programme ».",
            suggestion="Pour un résultat plus précis, indiquez ce que les participants devront savoir FAIRE."))
    elif not objs:
        q.append(MissingInfoQuestion(
            field="objectives",
            question="Que doivent savoir FAIRE les participants à la fin de la formation ? (1 à 5 objectifs)",
            suggestion="Ex. : Rédiger un prompt structuré pour produire un compte rendu de réunion."))
    elif len(objs) > 6:
        q.append(MissingInfoQuestion(
            field="objectives", blocking=False,
            question=f"{len(objs)} objectifs pour {inp.duration_hours:g} h : pouvez-vous en regrouper ou prioriser ?",
            suggestion="Au-delà de 5 objectifs, la profondeur de traitement baisse nettement."))
    if len(inp.audience.strip()) < 3:
        q.append(MissingInfoQuestion(
            field="audience", question="Qui sont les participants (fonction, contexte de travail) ?",
            suggestion="Ex. : managers de proximité d'une PME industrielle."))
    if inp.duration_hours <= 0:
        q.append(MissingInfoQuestion(field="duration_hours", question="Quelle est la durée totale de la formation (en heures) ?"))
    if inp.participants <= 0:
        q.append(MissingInfoQuestion(field="participants", question="Combien de participants sont attendus ?"))
    # Incohérences non bloquantes
    if inp.duration_hours > 0 and inp.days > 0:
        per_day = inp.duration_hours / inp.days
        if per_day > 7.5:
            q.append(MissingInfoQuestion(
                field="days", blocking=False,
                question=f"{per_day:.1f} h par jour dépasse une journée standard de 7 h : faut-il ajouter une journée ?"))
    if inp.duration_hours > 0 and inp.slides_target > 0:
        min_per_slide = inp.duration_hours * 60 / inp.slides_target
        if min_per_slide < 3:
            q.append(MissingInfoQuestion(
                field="slides_target", blocking=False,
                question=f"{inp.slides_target} diapositives pour {inp.duration_hours:g} h, soit moins de 3 min par diapositive : "
                         f"le support risque d'être surchargé. Confirmez-vous ce nombre ?",
                suggestion=f"Recommandation : {max(8, round(inp.duration_hours * 60 / 9))} diapositives environ."))
        elif min_per_slide > 25:
            q.append(MissingInfoQuestion(
                field="slides_target", blocking=False,
                question=f"Seulement {inp.slides_target} diapositives pour {inp.duration_hours:g} h : "
                         f"le support suffira-t-il à guider les activités ?",
                suggestion=f"Recommandation : {round(inp.duration_hours * 60 / 12)} diapositives environ."))
    if inp.modality == Modality.distanciel and inp.duration_hours > 4 and inp.days <= 0.5:
        q.append(MissingInfoQuestion(
            field="days", blocking=False,
            question="Plus de 4 h d'affilée à distance fatigue fortement l'attention : peut-on découper en plusieurs sessions ?"))
    if inp.qcm_target and not 30 <= inp.qcm_target <= 50:
        q.append(MissingInfoQuestion(
            field="qcm_target", blocking=False,
            question=f"{inp.qcm_target} questions de QCM : le studio les ramènera entre 30 et 50.",
            suggestion="40 questions est un bon équilibre pour valider les compétences en 30 minutes."))
    if inp.cases_target and inp.cases_target > 15:
        q.append(MissingInfoQuestion(
            field="cases_target", blocking=False,
            question=f"{inp.cases_target} cas pratiques : au-delà de 15, la plupart ne pourront pas être joués en session "
                     "et serviront de banque d'entraînement."))
    if inp.source_mode.value == "pptx" and not inp.duration_hours:
        q.append(MissingInfoQuestion(field="duration_hours", question="Quelle est la durée de la formation associée à ce PowerPoint ?"))
    if inp.participants > 16:
        q.append(MissingInfoQuestion(
            field="participants", blocking=False,
            question=f"{inp.participants} participants : un co-animateur est-il prévu pour les mises en situation ?"))
    return q


def analyse(inp: TrainingInput) -> NeedsAnalysis:
    kind = subject_kind(inp)
    level = _norm(inp.level)
    assumptions = []
    if not inp.sector:
        assumptions.append("Secteur non précisé : exemples choisis dans des contextes de TPE et PME multisecteurs.")
    if not inp.context:
        assumptions.append("Contexte non précisé : pas de contrainte organisationnelle particulière retenue.")
    assumptions.append(f"Niveau déclaré « {inp.level} » : à confirmer par l'évaluation diagnostique.")
    vigilance = []
    if inp.modality != Modality.presentiel:
        vigilance.append("Distanciel : séquences de 45 min maximum, interaction toutes les 10 min, outils collaboratifs testés en amont.")
    if inp.participants < 4:
        vigilance.append("Petit groupe : privilégier le travail individuel accompagné et les binômes avec le formateur.")
    if "debut" in level:
        vigilance.append("Public débutant : vocabulaire défini à la première occurrence, démonstration avant pratique.")
    if "avanc" in level or "expert" in level:
        vigilance.append("Public avancé : limiter les apports descendants, partir des cas réels des participants.")
    ratio = {"savoir-être": 0.70, "technique": 0.65, "mixte": 0.65}.get(kind, 0.60)
    stakes = [f"Transformer durablement les pratiques de travail sur : {inp.title}."]
    if inp.context:
        stakes.append(f"Répondre au contexte exprimé : {inp.context}")
    return NeedsAnalysis(
        summary=(f"Formation « {inp.title} » de {inp.duration_hours:g} h pour {inp.participants} participants "
                 f"({inp.audience}), niveau {inp.level}, en {inp.modality.value}."),
        stakes=stakes,
        audience_profile=f"{inp.audience}" + (f", secteur {inp.sector}" if inp.sector else ""),
        prerequisites=["Aucun prérequis technique."] if "debut" in level else
                      [f"Pratique professionnelle en lien avec le thème « {inp.title} »."],
        assumptions=assumptions, vigilance=vigilance, subject_kind=kind,
        practice_ratio_target=ratio,
    )
