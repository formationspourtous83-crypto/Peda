"""Générateur hors ligne (moteur à règles).

Il produit sans IA tout ce qui ne dépend pas d'une expertise métier : structure,
consignes, déroulés, notes d'animation, grilles, évaluations normées. Les
contenus qui exigent une connaissance du sujet sont marqués « [À compléter] »
et signalés pour validation humaine : le générateur n'invente aucun fait.
"""
from __future__ import annotations

from typing import Optional

from studio.content import standard
from studio.content.base import TODO
from studio.models import (Activity, ActivityModality, CaseLevel, ContentNature, Course, EvalKind,
                           Evaluation, FacilitatorGuide, Layout, MemoCard, MemoSection, ProgramItem, Quadrant,
                           Question, QuestionType, Sequence, Slide, TrainerNotes)
from studio.pedagogy.architect import schedule
from studio.pedagogy.objectives import propose_objectives

FICTIVE_COMPANIES = ["Novalis Services", "Atelier Morel", "Lemoine Distribution", "Groupe Arvel", "Cabinet Ferrand"]
FICTIVE_PEOPLE = ["Claire Martin, directrice des opérations", "Karim Benali, responsable d'équipe",
                  "Sophie Lambert, chargée de clientèle", "Thomas Girard, DRH", "Inès Moreau, cheffe de projet"]

PROCESS_BY_LEVEL = {
    1: ["Repérer", "Nommer", "Vérifier"],
    2: ["Observer", "Expliquer", "Illustrer", "Reformuler"],
    3: ["Préparer", "Réaliser", "Vérifier", "Ajuster"],
    4: ["Observer les faits", "Décomposer", "Prioriser", "Conclure"],
    5: ["Fixer les critères", "Comparer les options", "Décider", "Justifier"],
    6: ["Cadrer", "Concevoir", "Tester", "Déployer"],
}


def lc(t: str) -> str:
    return t[:1].lower() + t[1:] if t else t


def qcm_size(course: Course) -> int:
    return max(30, min(50, course.inputs.qcm_target or 40))


def qcm_distribution(course: Course) -> dict[str, int]:
    """Nombre de questions par objectif : réparti au prorata du niveau de Bloom (plus de questions
    sur les objectifs complexes), au moins 3 par objectif."""
    n = qcm_size(course)
    objs = course.objectives
    if not objs:
        return {}
    w = {o.id: 1 + 0.15 * o.bloom_level for o in objs}
    tot = sum(w.values())
    alloc = {k: max(3, int(n * v / tot)) for k, v in w.items()}
    ids = sorted(w, key=lambda k: -w[k])
    i = 0
    while sum(alloc.values()) < n:
        alloc[ids[i % len(ids)]] += 1
        i += 1
    while sum(alloc.values()) > n:
        k = max(alloc, key=alloc.get)
        alloc[k] -= 1
    return alloc


class RulesGenerator:
    name = "rules"

    def propose_objectives(self, course: Course) -> list[str]:
        i = course.inputs
        return propose_objectives(i.title, i.duration_hours, i.source_outline)

    # ------------------------------------------------------------ plan
    def enrich_plan(self, course: Course) -> None:
        inp = course.inputs
        concepts = [c for c in inp.tools_concepts if c.strip()]
        outline = [c for c in inp.source_outline if c.strip()]
        cores = [s for s in course.sequences if s.kind == "core"]
        for i, seq in enumerate(cores):
            mine = concepts[i::len(cores)] if concepts and cores else []
            if outline and cores:
                # contenus du programme fourni (PDF) ou titres du PowerPoint : répartis dans l'ordre
                per = max(1, len(outline) // len(cores))
                mine = outline[i * per:(i + 1) * per if i < len(cores) - 1 else None][:4] + mine
            seq.key_messages = mine[:4] or [f"{TODO} message clé {k} de la séquence" for k in (1, 2)]
        for seq in course.sequences:
            if seq.kind == "opening":
                seq.key_messages = ["Clarifier le cadre, les objectifs et les attentes",
                                    "Mesurer le niveau de départ (évaluation diagnostique)"]
            elif seq.kind == "closing":
                seq.key_messages = ["Vérifier l'atteinte des objectifs", "Formaliser un plan d'action individuel"]
            elif seq.kind == "recall":
                seq.key_messages = ["Réactiver les acquis de la veille par un quiz"]
        for o in course.objectives:
            if not o.operational:
                o.operational = [o.criterion]
            o.competency = o.competency or o.text
        self._program(course)

    def _program(self, course: Course) -> None:
        inp, p, a = course.inputs, course.program, course.analysis
        p.title = inp.title
        p.context = inp.context or a.summary
        p.audience = inp.audience + (f" ({inp.participants} participants maximum)" if inp.participants else "")
        p.prerequisites = a.prerequisites
        p.general_objectives = [f"Développer la capacité des participants à mettre en œuvre « {inp.title} » "
                                "dans leurs situations de travail réelles."]
        p.operational_objectives = [o.text for o in course.objectives]
        p.competencies = [o.competency or o.text for o in course.objectives]
        days = f"{inp.days:g} jour" + ("s" if inp.days > 1 else "")
        p.duration_text = f"{inp.duration_hours:g} heures ({days})"
        p.modalities = {"presentiel": "Présentiel", "distanciel": "Distanciel (classe virtuelle)",
                        "hybride": "Hybride (présentiel et distanciel)"}[inp.modality.value] + \
            f", intra ou inter-entreprises, {inp.participants} participants."
        p.detailed = []
        for s in course.sequences:
            p.detailed.append(ProgramItem(sequence_id=s.id, title=s.title, duration_min=s.duration_min,
                                          contents=list(s.key_messages), methods=list(s.methods)))
        p.evaluation_modalities = [
            "Évaluation diagnostique en ouverture (attentes et auto-positionnement).",
            "Évaluations formatives : quiz et mises en situation à chaque séquence.",
            "Évaluation finale des acquis au regard des objectifs (seuil de réussite : 70 %).",
            "Questionnaire de satisfaction à chaud.",
            "Plan d'action individuel et point d'étape à J+30.",
        ]
        p.resources = ["Support projeté et notes formateur", "Livret participant et fiche mémo",
                       "Fiches exercices et cas pratiques", "Paperboard ou tableau blanc collaboratif"]
        if inp.modality.value != "presentiel":
            p.resources.append("Plateforme de classe virtuelle avec salles de sous-groupes")
        p.resources += [f"Outil ou concept travaillé : {c}" for c in inp.tools_concepts if c.strip()]
        p.expected_results = [f"Chaque participant sait {lc(o.text)}." for o in course.objectives] + \
                             ["Chaque participant repart avec un plan d'action daté et un indicateur de réussite."]

    # ------------------------------------------------------------ activités & cas
    def fill_activities(self, course: Course, seq: Sequence) -> None:
        inp = course.inputs
        obj_text = "; ".join(lc(course.objective(o).text) for o in seq.objective_ids if course.objective(o)) \
            or "les objectifs de la séquence"
        for act in [a for a in course.activities if a.sequence_id == seq.id]:
            d = act.duration_min
            t1, t2 = max(2, round(d * 0.1)), max(3, round(d * 0.4))
            t3 = max(3, round(d * 0.3))
            t4 = max(2, d - t1 - t2 - t3)
            if seq.kind == "closing":
                act.goal = "Transformer les acquis en actions concrètes et datées."
                act.organisation = "Individuel, puis partage volontaire en binôme."
                act.instruction = ("Complétez votre plan d'action individuel : une situation réelle, une première "
                                   "action datée dans les 7 jours, un indicateur de réussite et un obstacle anticipé.")
                act.materials = ["Plan d'action individuel (livret participant)"]
                act.steps = [f"{t1} min : présentation de la trame par le formateur",
                             f"{t2 + t3} min : rédaction individuelle", f"{t4} min : partage en binôme et engagement"]
                act.expected_output = "Un plan d'action complété avec au moins une action datée."
                act.restitution = "Tour de table rapide : chacun annonce sa première action."
                act.debrief = "Insister sur la date et l'indicateur : une action non datée reste une intention."
                act.key_takeaways = ["Une action précise, datée et mesurable."]
                act.success_criteria = ["Action datée sous 7 jours", "Indicateur observable", "Obstacle et parade identifiés"]
                continue
            act.goal = f"S'entraîner à {obj_text}."
            if act.modality == ActivityModality.jeu_role:
                act.organisation = "Trinômes : un acteur, un interlocuteur, un observateur. Rotation des rôles."
                act.instruction = (f"En trinôme, jouez la situation décrite dans la fiche {act.case_id}. L'acteur doit "
                                   f"{obj_text}. L'observateur remplit la grille. Chaque jeu dure {max(3, t2 // 3)} minutes.")
                act.steps = [f"{t1} min : lecture de la fiche de situation et répartition des rôles",
                             f"{t2} min : trois jeux successifs avec rotation des rôles",
                             f"{t3} min : feedback de l'observateur après chaque jeu (faits observés, pas de jugement)",
                             f"{t4} min : restitution collective des bonnes pratiques"]
                act.materials = [f"Fiche de situation {act.case_id}", "Grille d'observation", "Chronomètre"]
            elif act.modality == ActivityModality.etude_cas:
                act.organisation = "Sous-groupes de 3 à 4 participants." if inp.participants >= 6 else "Binômes."
                act.instruction = (f"Lisez le cas {act.case_id}. En sous-groupe, analysez la situation et produisez le "
                                   f"livrable demandé en {t2 + t3} minutes. Désignez un rapporteur.")
                act.steps = [f"{t1} min : lecture individuelle du cas", f"{t2} min : analyse en sous-groupe",
                             f"{t3} min : rédaction du livrable", f"{t4} min : restitution et correction collective"]
                act.materials = [f"Fiche cas {act.case_id}", "Paperboard ou document partagé"]
            else:
                org = {ActivityModality.individuel: "Individuel, puis mise en commun.",
                       ActivityModality.binome: "Binômes.",
                       ActivityModality.sous_groupes: "Sous-groupes de 3 à 4 participants.",
                       ActivityModality.brainstorming: "Groupe entier, post-it ou tableau collaboratif.",
                       ActivityModality.debat: "Deux groupes défendant deux positions opposées.",
                       }.get(act.modality, "Individuel puis binômes.")
                act.organisation = org
                act.instruction = (f"À partir d'une situation réelle de votre travail, {obj_text}. "
                                   f"Vous disposez de {t2 + t3} minutes. {TODO} précisez la tâche exacte et les données fournies.")
                act.steps = [f"{t1} min : consigne et exemple par le formateur",
                             f"{t2} min : production ({org.split(',')[0].lower()})",
                             f"{t3} min : échange croisé et amélioration", f"{t4} min : restitution et débrief"]
                act.materials = ["Fiche exercice", "Situations de travail apportées par les participants"]
            act.expected_output = f"{TODO} production concrète attendue (document, décision, script, etc.)."
            act.restitution = "Deux ou trois productions présentées, commentées par le groupe puis par le formateur."
            act.debrief = ("Faire verbaliser : qu'est-ce qui a fonctionné ? Qu'est-ce qui a été difficile ? "
                           "Que ferez-vous différemment lundi ? Relier explicitement à l'objectif visé.")
            act.key_takeaways = [m for m in seq.key_messages if TODO not in m][:3] or [f"{TODO} point clé"]
            act.success_criteria = [course.objective(o).criterion for o in seq.objective_ids if course.objective(o)]
        for case in [c for c in course.cases if c.sequence_id == seq.id]:
            self._fill_case(course, seq, case, obj_text)

    def _fill_case(self, course: Course, seq: Sequence, case, obj_text: str) -> None:
        inp = course.inputs
        idx = int(case.id[1:]) - 1
        company = FICTIVE_COMPANIES[idx % len(FICTIVE_COMPANIES)]
        sector = inp.sector or "services aux entreprises"
        case.fictitious = True
        case.company = f"{company} (entreprise fictive, {sector}, 60 salariés)"
        case.characters = [FICTIVE_PEOPLE[(idx + k) % len(FICTIVE_PEOPLE)] + " (personnage fictif)" for k in range(2)]
        case.context = f"{company} fait face à une situation qui demande de {obj_text}. {TODO} décrire le contexte métier."
        case.problem = f"{TODO} problème précis à résoudre, issu du quotidien de {inp.audience or 'participants'}."
        case.data = [f"{TODO} donnée chiffrée ou document fourni n°{k}" for k in (1, 2, 3)]
        case.constraints = [f"Temps imparti : {case.duration_min} minutes", f"{TODO} contrainte métier (budget, délai, règle interne)"]
        case.goal = f"Être capable de {obj_text}."
        case.deliverable = f"{TODO} livrable attendu (une page maximum)."
        if case.kind == "jeu de rôle":
            case.roles = ["Acteur : mène l'échange en appliquant la méthode vue en séquence.",
                          f"Interlocuteur : {case.characters[1]} ; {TODO} attitude et objections à jouer.",
                          "Observateur : note les comportements observés avec la grille, sans interrompre."]
            case.participant_instruction = "Préparez-vous 3 minutes, jouez la scène, puis recevez le feedback de l'observateur."
        else:
            case.participant_instruction = (f"En sous-groupe, analysez le cas et produisez le livrable demandé en "
                                            f"{case.duration_min - 10} minutes.")
        case.steps = ["Lecture et questions de compréhension", "Analyse ou préparation", "Production ou jeu", "Restitution et correction"]
        case.solution = [f"{TODO} éléments de correction attendus, argumentés"]
        case.debrief = "Comparer les productions aux critères ; faire émerger les écarts et les bonnes pratiques transférables."
        case.evaluation_criteria = [course.objective(o).criterion for o in seq.objective_ids if course.objective(o)] + \
                                   ["Respect du temps et du format du livrable"]
        case.levels = [CaseLevel(level="découverte", variation="Données complètes et méthode rappelée sur la fiche."),
                       CaseLevel(level="expert", variation="Données partielles, contrainte supplémentaire et justification écrite.",
                                 extra_constraints=[f"{TODO} contrainte supplémentaire"])]
        case.facilitator = facilitator_guide(case, obj_text, inp.modality.value, inp.participants)

    # ------------------------------------------------------------ diapositives
    def fill_slides(self, course: Course, seq: Sequence, only_ids: Optional[list[str]] = None) -> None:
        slides = [s for s in course.slides if s.sequence_id == seq.id]
        for i, s in enumerate(slides):
            if only_ids and s.id not in only_ids:
                continue
            nxt = slides[i + 1] if i + 1 < len(slides) else None
            self._slide(course, seq, s, nxt)

    def _imported_notes(self, course: Course, seq: Sequence, s: Slide, nxt: Optional[Slide]) -> None:
        """Support fourni : le contenu visible n'est jamais modifié, seules les notes sont complétées."""
        original = s.notes.script if s.notes.script and not s.notes.script.startswith("Présenter") else ""
        acts = [a for a in course.activities if a.sequence_id == seq.id]
        n = TrainerNotes(timing_min=s.duration_min)
        n.script = original or (f"Présenter « {s.title} » en reliant chaque point à une situation vécue par le groupe."
                                if s.items else f"Annoncer « {s.title} » et vérifier les attentes du groupe.")
        n.key_points = s.items[:5]
        n.questions = ["Dans quelle situation de votre travail cela s'applique-t-il ?"]
        n.pitfalls = ["Lire la diapositive : commenter, illustrer, interroger."]
        last = nxt is None or nxt.sequence_id != s.sequence_id
        if last and acts:
            n.transition = "Lancer ensuite : " + " ; ".join(f"{a.id} {a.title} ({a.duration_min} min)" for a in acts)
        else:
            n.transition = f"Transition vers « {nxt.title} »." if nxt else "Fin de la séquence."
        s.notes = n

    def _slide(self, course: Course, seq: Sequence, s: Slide, nxt: Optional[Slide]) -> None:
        if s.imported:
            return self._imported_notes(course, seq, s, nxt)
        inp = course.inputs
        objs = [course.objective(o) for o in seq.objective_ids if course.objective(o)]
        level = max((o.bloom_level for o in objs), default=3)
        act = course.activity(s.activity_id) if s.activity_id else None
        n = TrainerNotes(timing_min=s.duration_min)
        s.needs_review = False
        L = s.layout
        short = seq.title.split(" (partie")[0]
        short = short if len(short) <= 45 else short[:42].rsplit(" ", 1)[0] + "…"
        if L == Layout.cover:
            s.title = inp.title
            s.subtitle = f"{inp.audience} · {inp.duration_hours:g} h · {inp.modality.value}"
            s.visual = "Visuel de couverture sobre aux couleurs du template."
            n.script = "Accueillir les participants, se présenter en une phrase et annoncer la promesse de la formation."
            n.introduction = f"« Aujourd'hui, nous allons travailler sur {lc(inp.title)}, à partir de vos situations réelles. »"
            n.key_points = ["Présentation du formateur (30 secondes)", "Règles de fonctionnement : horaires, pauses, téléphones"]
            n.pitfalls = ["Démarrer par une longue présentation de soi : aller vite au besoin des participants."]
        elif L == Layout.agenda:
            s.title = "Déroulé de la formation"
            s.items = [f"{r['start']}  {r['title']}" for r in schedule(course) if r["title"] != "Pause"][:9]
            s.visual = "Frise horaire du déroulé."
            n.script = "Présenter le déroulé et souligner les temps de pratique."
            n.key_points = [f"Environ {int(course.analysis.practice_ratio_target * 100)} % du temps est consacré à la pratique."]
        elif L == Layout.objectives:
            s.title = "À l'issue de la formation, vous saurez"
            s.items = [o.text for o in course.objectives]
            n.script = "Lire chaque objectif et demander aux participants lequel est le plus important pour eux."
            n.questions = ["Lequel de ces objectifs répond le plus à votre besoin actuel ?"]
            n.key_points = ["Les objectifs sont formulés en actions observables : ils seront évalués en fin de formation."]
        elif L == Layout.question and seq.kind == "opening":
            s.title = "Où en êtes-vous aujourd'hui ?"
            s.items = ["Votre attente principale pour cette formation", "Une situation de travail concrète liée au thème",
                       "Votre niveau actuel sur chaque objectif (1 à 5)"]
            s.instruction = "Répondez au questionnaire diagnostique (5 min), puis partagez votre attente principale."
            n.script = "Distribuer ou projeter l'évaluation diagnostique, puis faire un tour de table rapide des attentes."
            n.questions = ["Quelle situation concrète aimeriez-vous mieux gérer après cette formation ?"]
            n.expected_answers = ["Des situations précises et récentes : les noter au paperboard pour y revenir."]
            n.pitfalls = ["Promettre de traiter des attentes hors périmètre : les noter dans un « parking »."]
        elif L == Layout.section:
            s.title = seq.title
            s.subtitle = f"{seq.duration_min} min · {', '.join(seq.methods)}"
            s.items = list(seq.key_messages)
            n.script = f"Annoncer la séquence et son objectif : {', '.join(lc(o.text) for o in objs)}."
            n.introduction = "Partir d'une situation vécue par les participants avant tout apport."
            n.questions = ["Qui a déjà rencontré cette situation ? Comment l'avez-vous gérée ?"]
        elif L == Layout.question:
            s.title = "Question d'accroche"
            s.items = [f"{TODO} question ouverte ancrée dans une situation réelle du public"]
            s.needs_review = True
            n.script = "Poser la question, laisser 30 secondes de réflexion silencieuse, puis recueillir 3 réponses."
            n.pitfalls = ["Donner la réponse trop vite : laisser le groupe construire."]
        elif L == Layout.bullets:
            s.title = f"Repères essentiels : {short}"
            s.items = list(seq.key_messages) or [f"{TODO} repère"]
            s.needs_review = any(TODO in x for x in s.items)
            s.nature = ContentNature.fait if not s.needs_review else ContentNature.pedagogique
            n.script = "Présenter chaque repère en le reliant à une situation évoquée par le groupe."
            n.key_points = list(s.items)
            n.pitfalls = ["Lire la diapositive : commenter, illustrer, interroger."]
        elif L == Layout.process:
            steps = PROCESS_BY_LEVEL.get(level, PROCESS_BY_LEVEL[3])
            s.title = f"Méthode en {len(steps)} étapes : {short}"
            s.items = steps
            s.visual = "Flèches enchaînées, une étape par bloc."
            s.needs_review = True
            n.script = "Dérouler la méthode étape par étape sur un exemple fil rouge, puis la faire reformuler."
            n.key_points = [f"{st} : {TODO} action concrète" for st in steps]
            n.questions = ["Quelle étape oubliez-vous le plus souvent en situation réelle ?"]
        elif L == Layout.matrix:
            s.title = "Prioriser : gain attendu et effort"
            s.axis_labels = ["Effort", "Gain"]
            s.quadrants = [Quadrant(title="Gains rapides", text="Gain élevé, effort faible : à lancer tout de suite"),
                           Quadrant(title="Projets structurants", text="Gain élevé, effort élevé : à planifier"),
                           Quadrant(title="Petits plus", text="Gain faible, effort faible : si le temps le permet"),
                           Quadrant(title="À écarter", text="Gain faible, effort élevé : à abandonner")]
            s.instruction = "Placez vos propres situations dans la matrice."
            n.script = "Expliquer les deux axes, placer un exemple, puis faire placer 2 situations par participant."
            n.expected_answers = ["Des situations concrètes, avec un argument pour chaque placement."]
        elif L == Layout.table:
            s.title = "Pratique actuelle et pratique visée"
            rows = seq.key_messages[:3] or [f"{TODO} situation"]
            s.table = [["Situation", "Pratique actuelle", "Pratique visée"]] + \
                      [[r, TODO, TODO] for r in rows]
            s.needs_review = True
            n.script = "Compléter le tableau avec le groupe : faire décrire la pratique actuelle, puis construire la pratique visée."
        elif L == Layout.timeline:
            s.title = "Mettre en œuvre dans la durée"
            s.items = ["Aujourd'hui : première application en formation", "J+7 : premier essai en situation réelle",
                       "J+30 : point d'étape et ajustements", "J+90 : pratique ancrée et mesurée"]
            n.script = "Montrer que la compétence se construit dans la durée ; annoncer les rappels à J+7 et J+30."
        elif L == Layout.two_columns:
            s.title = "À faire, à éviter"
            s.column_titles = ["À faire", "À éviter"]
            s.columns = [[f"{TODO} bonne pratique 1", f"{TODO} bonne pratique 2"],
                         [f"{TODO} erreur fréquente 1", f"{TODO} erreur fréquente 2"]]
            s.needs_review = True
            n.script = "Faire produire la colonne « à éviter » par le groupe à partir de son expérience, puis compléter."
        elif L == Layout.example:
            s.title = f"Exemple commenté : {short}"
            s.example = f"{TODO} exemple concret dans le secteur {inp.sector or 'du public'} (signalé comme exemple, non comme fait)."
            s.nature = ContentNature.exemple
            s.needs_review = True
            n.script = "Présenter l'exemple, puis demander au groupe ce qui le rend efficace ou non."
            n.questions = ["Qu'est-ce qui rend cet exemple transférable à votre contexte ?"]
        elif L in (Layout.exercise, Layout.roleplay, Layout.case) and act:
            s.title = act.title
            s.instruction = act.instruction
            s.items = act.steps
            s.subtitle = f"{act.modality.value} · {act.duration_min} min"
            s.nature = ContentNature.fiction if L != Layout.exercise else ContentNature.pedagogique
            n.script = "Lancer l'activité : lire la consigne, vérifier sa compréhension, annoncer le temps et le livrable."
            n.introduction = f"Objectif de l'activité : {lc(act.goal)}"
            n.key_points = act.success_criteria
            n.questions = ["Qui peut reformuler la consigne ?"]
            n.pitfalls = ["Lancer sans vérifier la compréhension de la consigne.",
                          "Laisser déborder le temps : annoncer les étapes et le temps restant."]
            n.expected_answers = [act.expected_output]
        elif L == Layout.quiz:
            o = objs[0] if objs else (course.objectives[0] if course.objectives else None)
            if seq.kind == "closing":
                s.title = "Évaluation finale des acquis"
                s.instruction = "Répondez individuellement au questionnaire final (barème et corrigé dans le dossier formateur)."
                s.items = [o2.text for o2 in course.objectives]
                n.script = "Distribuer l'évaluation finale, rappeler la durée et le seuil de réussite."
            else:
                target = o.text if o else inp.title
                s.title = "Quiz : vérifions" if seq.kind != "recall" else "Quiz de réactivation"
                s.items = [f"Quel comportement montre que vous savez {lc(target)} ?"]
                s.options = [o.criterion if o else "Je l'applique en situation réelle",
                             "J'ai assisté à toute la séquence", "Je connais la définition par cœur"]
                s.correct = [0]
                n.script = "Faire voter à main levée ou via un outil de sondage, puis expliquer la bonne réponse."
                n.expected_answers = [s.options[0]]
                n.key_points = ["Savoir, c'est faire : la preuve est un comportement observable."]
        elif L == Layout.synthesis:
            if seq.kind == "closing":
                s.title = "Ce que nous retenons"
                s.items = [o.text for o in course.objectives]
                n.script = "Faire formuler par chaque participant l'idée qu'il retient, puis compléter avec la diapositive."
            else:
                s.title = f"À retenir : {short}"
                s.items = list(seq.key_messages)
                n.script = "Demander à un participant de résumer la séquence en 30 secondes, puis compléter."
            s.needs_review = any(TODO in x for x in s.items)
        elif L == Layout.closing:
            s.title = "Merci"
            s.subtitle = "Votre première action commence lundi."
            n.script = "Remercier, rappeler la date du point J+30 et recueillir le questionnaire à chaud."
        else:
            s.title = s.title or seq.title
        n.transition = f"Transition vers « {nxt.title or nxt.layout.value} »." if nxt else "Fin de la séquence."
        s.notes = n

    # ------------------------------------------------------------ évaluations
    def fill_evaluations(self, course: Course) -> None:
        evals = [Evaluation(id="E-diagnostic", kind=EvalKind.diagnostic, title="Évaluation diagnostique",
                            instructions="À compléter en début de formation. Il n'y a pas de bonne ou de mauvaise réponse.",
                            duration_min=5, questions=standard.diagnostic_base(course))]
        evals.append(build_formative(course))
        qs = []
        for i, o in enumerate(course.objectives, start=1):
            qs.append(Question(id=f"F{i}", type=QuestionType.open, objective_id=o.id, points=5,
                               text=f"Mise en situation : décrivez précisément comment vous allez {lc(o.text)} "
                                    f"dans une situation de votre travail.",
                               expected_answer=o.criterion,
                               explanation=f"{TODO} éléments de réponse attendus, propres au sujet."))
        evals.append(Evaluation(id="E-final", kind=EvalKind.final, title="Évaluation finale des acquis",
                                instructions="Répondez individuellement. Durée : 20 minutes.", duration_min=20,
                                questions=qs, pass_threshold=70,
                                grading=["5 points : réponse complète, opérationnelle et conforme au critère",
                                         "3 points : réponse partielle mais correcte",
                                         "1 point : réponse vague ou générique", "0 : absence de réponse ou contresens"]))
        evals.append(standard.satisfaction(course))
        course.evaluations = evals

    # ------------------------------------------------------------ QCM de validation
    def fill_qcm(self, course: Course) -> None:
        """QCM hors ligne : questions construites à partir du contenu disponible (critères,
        glossaire, messages clés) ; le reste est marqué à compléter, jamais inventé."""
        dist = qcm_distribution(course)
        gloss = [g for g in course.documents.glossary if len(g) >= 2 and TODO not in g[1]]
        qs: list[Question] = []
        generic_wrong = ["Avoir assisté à l'ensemble de la séquence", "Connaître la définition par cœur",
                         "Avoir lu le support de formation"]
        for o in course.objectives:
            mine: list[Question] = [Question(
                id="", type=QuestionType.mcq, objective_id=o.id, category=o.competency or o.text, difficulty="facile",
                text=f"Quel comportement observable montre que vous savez {lc(o.text)} ?",
                options=[o.criterion] + generic_wrong, correct=[0],
                explanation="La compétence se prouve par un comportement observable en situation, pas par la présence ou la mémorisation.")]
            msgs = [m for sq in course.sequences if o.id in sq.objective_ids for m in sq.key_messages if TODO not in m]
            for m in msgs[:2]:
                mine.append(Question(id="", type=QuestionType.true_false, objective_id=o.id, category=o.competency or o.text,
                                     difficulty="facile", text=f"Vrai ou faux : « {m} »", options=["Vrai", "Faux"], correct=[0],
                                     explanation=f"{TODO} justification à partir du contenu de la séquence."))
            while len(mine) < dist.get(o.id, 0):
                k = len(mine) + 1
                mine.append(Question(
                    id="", type=QuestionType.mcq, objective_id=o.id, category=o.competency or o.text,
                    difficulty=["facile", "moyen", "difficile"][k % 3],
                    text=f"{TODO} question {k} ({o.bloom_label}) : {o.text}",
                    options=[f"{TODO} bonne réponse", f"{TODO} distracteur (erreur fréquente)",
                             f"{TODO} distracteur (confusion courante)", f"{TODO} distracteur (pratique inadaptée)"],
                    correct=[0], explanation=f"{TODO} explication de la bonne réponse."))
            qs += mine[:dist.get(o.id, len(mine))]
        for t, d in gloss:
            others = [g[1] for g in gloss if g[0] != t][:3]
            if len(others) < 2:
                break
            if len(qs) >= qcm_size(course):
                # remplace une question à compléter par une question réelle
                idx = next((i for i, q in enumerate(qs) if TODO in q.text), None)
                if idx is None:
                    break
                oid = qs[idx].objective_id
                qs.pop(idx)
            else:
                oid = course.objectives[0].id if course.objectives else ""
            qs.append(Question(id="", type=QuestionType.mcq, objective_id=oid, category="Vocabulaire", difficulty="facile",
                               text=f"Que désigne « {t} » ?", options=[d] + others, correct=[0],
                               explanation=f"{t} : {d}"))
        for k, q in enumerate(qs):  # la bonne réponse ne doit pas toujours être en position A
            if q.type == QuestionType.mcq and q.correct == [0] and len(q.options) >= 3:
                shift = k % len(q.options)
                q.options = q.options[-shift:] + q.options[:-shift] if shift else q.options
                q.correct = [shift]
        course.evaluations = [e for e in course.evaluations if e.kind != EvalKind.qcm]
        course.evaluations.append(build_qcm_evaluation(course, qs))

    def fill_cards(self, course: Course) -> None:
        """Fiches mémo du site participant : une fiche par grand thème du déroulé."""
        cards: list[MemoCard] = []
        groups: dict[str, list[Sequence]] = {}
        for seq in [s for s in course.sequences if s.kind == "core"]:
            groups.setdefault(seq.title.split(" (partie")[0], []).append(seq)
        for i, (title, seqs) in enumerate(groups.items(), start=1):
            ids = [s.id for s in seqs]
            slides = [s for s in course.slides if s.sequence_id in ids]
            msgs = list(dict.fromkeys(m for s in seqs for m in s.key_messages))
            how = next((s.items for s in slides if s.layout in (Layout.process, Layout.timeline) and s.items), [])
            avoid = next((s.columns[1] for s in slides if s.layout == Layout.two_columns and len(s.columns) == 2), [])
            pit = avoid or list(dict.fromkeys(p for s in slides for p in s.notes.pitfalls if "diapositive" not in p))[:3]
            ex = next((s.example for s in slides if s.example), "")
            oids = list(dict.fromkeys(o for s in seqs for o in s.objective_ids))
            cards.append(MemoCard(
                id=f"F{i}", title=title, sequence_ids=ids, objective_ids=oids,
                essential=(msgs[0] if msgs else f"{TODO} l'essentiel en deux phrases"),
                key_points=msgs[:5] or [f"{TODO} point à retenir"], how_to=list(how)[:6] or [f"{TODO} étape clé"],
                pitfalls=list(pit)[:4] or [f"{TODO} piège fréquent"], example=ex or f"{TODO} exemple de situation (fictive)",
                action=f"Cette semaine : {lc(course.objective(oids[0]).text) if oids and course.objective(oids[0]) else 'appliquer la méthode'} "
                       "sur une situation réelle, puis noter ce qui a fonctionné.",
                keywords=[c for c in course.inputs.tools_concepts if c.strip()][:5]))
        course.documents.cards = cards

    # ------------------------------------------------------------ documents
    def fill_documents(self, course: Course) -> None:
        d = course.documents
        d.memo = []
        for seq in [s for s in course.sequences if s.kind == "core"]:
            if any(m.title == seq.title.split(" (partie")[0] for m in d.memo):
                continue
            d.memo.append(MemoSection(title=seq.title.split(" (partie")[0], points=list(seq.key_messages)))
        d.roadmap = standard.default_roadmap(course)
        d.action_plan_prompts = list(standard.ACTION_PLAN_PROMPTS)
        d.glossary = [[c, f"{TODO} définition"] for c in course.inputs.tools_concepts if c.strip()]


def facilitator_guide(case, obj_text: str, modality: str, participants: int) -> FacilitatorGuide:
    """Rôle de l'animateur : partie méthodologique, indépendante du sujet (toujours exploitable)."""
    d = case.duration_min
    prep, brief, play, deb = max(3, round(d * 0.15)), max(3, round(d * 0.1)), max(8, round(d * 0.5)), 0
    deb = max(5, d - prep - brief - play)
    roleplay = case.kind == "jeu de rôle"
    g = FacilitatorGuide(
        preparation=[f"Imprimer ou partager la fiche {case.id} (une par participant)" + (" et les fiches rôles séparées" if roleplay else ""),
                     "Préparer la grille d'observation et un chronomètre visible",
                     "Constituer les groupes à l'avance : mélanger les niveaux et les services" if participants >= 6 else
                     "Prévoir de jouer soi-même l'interlocuteur (petit groupe)"],
        launch=(f"« Nous allons nous entraîner sur une situation fictive mais réaliste. Objectif : {obj_text}. "
                f"Vous avez {d} minutes ; le livrable attendu est indiqué sur la fiche. Il n'y a pas de piège : "
                "on apprend autant de ce qui ne marche pas. »"),
        timeline=[f"{brief} min : lancement, lecture de la consigne, reformulation par un participant",
                  f"{prep} min : préparation " + ("des rôles (consignes secrètes remises à l'interlocuteur)" if roleplay else "en sous-groupe"),
                  f"{play} min : " + ("jeu de la scène, rotation des rôles si le temps le permet" if roleplay else "analyse et production du livrable"),
                  f"{deb} min : restitution et débrief guidé par les questions ci-dessous"],
        posture=["Rester en retrait pendant la production : circuler, écouter, ne pas donner la solution",
                 "Recadrer le temps à mi-parcours et 2 minutes avant la fin",
                 "Valoriser les essais : nommer précisément ce qui a été bien fait"],
        observation_points=list(case.evaluation_criteria) or ["Application de la méthode vue en séquence"],
        relaunch_questions=["Qu'avez-vous déjà fait de concret ? Quelle est la prochaine étape ?",
                            "Quelle information de la fiche n'avez-vous pas encore utilisée ?",
                            "Que ferait un collègue expérimenté à votre place ?"],
        debrief_questions=["Qu'est-ce qui a fonctionné ? Sur quel fait observé vous appuyez-vous ?",
                           "Qu'est-ce qui a été le plus difficile, et pourquoi ?",
                           "Qu'est-ce qui, dans cette situation, ressemble à votre quotidien ?",
                           "Que ferez-vous différemment la prochaine fois en situation réelle ?"],
        pitfalls=["Corriger trop tôt : laisser le groupe aller au bout de sa logique",
                  "Transformer le débrief en jugement de personnes : parler des comportements",
                  "Oublier de relier la situation à l'objectif visé"],
        adaptation=["Niveau découverte : remettre la méthode imprimée et réduire les données",
                    "Niveau expert : retirer une information et ajouter la contrainte prévue",
                    "Participant en situation de handicap : adapter le support (taille, format numérique) et le rôle si besoin"]
                   + (["Distanciel : salles de sous-groupes, fiche partagée en ligne, minuteur affiché"] if modality != "presentiel" else []),
    )
    return g


def build_qcm_evaluation(course: Course, questions: list[Question]) -> Evaluation:
    for i, q in enumerate(questions, start=1):
        q.id = f"QCM{i}"
        q.points = 1
    n = len(questions)
    seuil = 70
    return Evaluation(
        id="E-qcm", kind=EvalKind.qcm, title="QCM de validation des compétences",
        instructions=(f"{n} questions, une ou plusieurs bonnes réponses selon l'indication. Répondez individuellement, "
                      f"sans support. Durée : {max(20, round(n * 0.75))} minutes."),
        duration_min=max(20, round(n * 0.75)), questions=questions, pass_threshold=seuil,
        grading=[f"1 point par question entièrement juste (aucun point partiel). Total sur {n}.",
                 f"Compétences validées à partir de {seuil} % de bonnes réponses, soit {-(-n * seuil // 100)} / {n}.",
                 "Résultat par objectif (onglet Notation du classeur) : un objectif sous 60 % fait l'objet d'un "
                 "accompagnement complémentaire."])


def build_formative(course: Course) -> Evaluation:
    """Évaluation formative = quiz des diapositives + critères des activités (cohérence garantie)."""
    qs: list[Question] = []
    for s in course.slides:
        seq = course.sequence(s.sequence_id)
        if s.layout == Layout.quiz and seq and seq.kind != "closing" and s.options:
            qs.append(Question(id=f"Q-{s.id}", type=QuestionType.mcq, text=s.items[0] if s.items else s.title,
                               options=s.options, correct=s.correct, objective_id=(s.objective_ids or [""])[0],
                               explanation=(s.notes.expected_answers or [""])[0]))
    for a in course.activities:
        seq = course.sequence(a.sequence_id)
        if seq and seq.kind == "core":
            qs.append(Question(id=f"Q-{a.id}", type=QuestionType.open, text=f"Mise en situation {a.id} : {a.title}",
                               objective_id=(a.objective_ids or [""])[0],
                               expected_answer="; ".join(a.success_criteria), points=0))
    return Evaluation(id="E-formative", kind=EvalKind.formative, title="Évaluations formatives",
                      instructions="Quiz et mises en situation réalisés pendant la formation, avec leurs critères de réussite.",
                      questions=qs)
