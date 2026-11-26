"""Contenus normés, indépendants du sujet : questionnaire à chaud, diagnostic,
plan d'action, feuille de route. Utilisés par les deux générateurs."""
from __future__ import annotations

from studio.models import (Course, EvalKind, Evaluation, Question, QuestionType, RoadmapStep)

SCALE = ["1 - Pas du tout", "2 - Peu", "3 - Moyennement", "4 - Plutôt", "5 - Tout à fait"]


def satisfaction(course: Course) -> Evaluation:
    q: list[Question] = []
    n = 0

    def add(cat, text, qtype=QuestionType.scale, options=None):
        nonlocal n
        n += 1
        q.append(Question(id=f"SAT{n}", category=cat, text=text, type=qtype,
                          options=options if options is not None else (SCALE if qtype == QuestionType.scale else []),
                          points=0))

    add("Satisfaction générale", "Globalement, je suis satisfait(e) de cette formation.")
    for o in course.objectives:
        add("Atteinte des objectifs", f"Je me sens capable de : {o.text[0].lower() + o.text[1:]}.", )
        q[-1].objective_id = o.id
    add("Contenu", "Le contenu correspond à mes besoins professionnels.")
    add("Contenu", "Les exemples et les cas étaient proches de ma réalité de travail.")
    add("Animation", "Le formateur a expliqué clairement et répondu à mes questions.")
    add("Animation", "Le formateur a favorisé la participation de chacun.")
    add("Rythme", "Le rythme de la formation était adapté.", QuestionType.choice,
        ["Trop lent", "Adapté", "Trop rapide"])
    add("Équilibre théorie / pratique", "L'équilibre entre apports et mise en pratique était :",
        QuestionType.choice, ["Trop théorique", "Équilibré", "Trop pratique"])
    add("Utilité professionnelle", "Je vais utiliser ce que j'ai appris dans les 30 prochains jours.")
    add("Supports", "Les supports remis sont clairs et réutilisables.")
    if course.inputs.modality.value != "presentiel":
        add("Organisation", "Les conditions techniques du distanciel étaient satisfaisantes.")
    else:
        add("Organisation", "L'organisation matérielle (salle, horaires, logistique) était satisfaisante.")
    add("Recommandation", "Sur une échelle de 0 à 10, recommanderiez-vous cette formation à un collègue ?",
        QuestionType.choice, [str(i) for i in range(11)])
    add("Commentaires", "Ce que j'ai le plus apprécié :", QuestionType.open, [])
    add("Commentaires", "Ce qui pourrait être amélioré :", QuestionType.open, [])
    add("Suggestions", "Quel sujet aimeriez-vous approfondir lors d'une prochaine session ?", QuestionType.open, [])
    return Evaluation(id="E-satisfaction", kind=EvalKind.satisfaction, title="Questionnaire d'évaluation à chaud",
                      instructions="Merci de répondre avant de quitter la session (5 minutes). Vos réponses sont "
                                   "anonymes et servent à améliorer la formation.", duration_min=5, questions=q)


def diagnostic_base(course: Course) -> list[Question]:
    """Questions de diagnostic indépendantes du sujet (attentes et auto-positionnement)."""
    q = [Question(id="DG1", type=QuestionType.open, category="Attentes", points=0,
                  text="Qu'attendez-vous concrètement de cette formation pour votre travail ?"),
         Question(id="DG2", type=QuestionType.open, category="Contexte", points=0,
                  text="Décrivez une situation récente de votre travail en lien avec le thème "
                       f"« {course.inputs.title} »."),
         ]
    for i, o in enumerate(course.objectives, start=3):
        q.append(Question(id=f"DG{i}", type=QuestionType.scale, options=SCALE, objective_id=o.id,
                          category="Auto-positionnement", points=0,
                          text=f"Aujourd'hui, je sais : {o.text[0].lower() + o.text[1:]}."))
    return q


ACTION_PLAN_PROMPTS = [
    "La situation de travail précise où j'appliquerai ce que j'ai appris :",
    "La première action que je réalise dans les 7 jours (quoi, quand, avec qui) :",
    "Le résultat observable qui me dira que cela fonctionne :",
    "L'obstacle principal que j'anticipe et ma parade :",
    "La personne qui peut m'aider ou à qui je rends compte :",
    "Ma date de point d'étape à J+30 :",
]


def default_roadmap(course: Course) -> list[RoadmapStep]:
    first = course.objectives[0].text if course.objectives else course.inputs.title
    return [
        RoadmapStep(horizon="J+1 à J+7", action=f"Réaliser la première action du plan individuel en lien avec : {first[0].lower() + first[1:]}.",
                    indicator="Action réalisée et datée dans le plan d'action."),
        RoadmapStep(horizon="J+7", action="Refaire le quiz de réactivation envoyé par le formateur (répétition espacée).",
                    indicator="Score supérieur ou égal à 80 %."),
        RoadmapStep(horizon="J+30", action="Point d'étape avec le manager ou un pair : ce qui fonctionne, ce qui bloque.",
                    indicator="Au moins une pratique ancrée dans le quotidien."),
        RoadmapStep(horizon="J+90", action="Mesurer l'effet sur l'activité et partager une bonne pratique avec l'équipe.",
                    indicator="Indicateur métier choisi en formation, comparé à la situation de départ."),
    ]
