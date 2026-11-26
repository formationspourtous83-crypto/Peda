"""Construction des documents (en blocs) à partir du modèle de formation."""
from __future__ import annotations

from studio.models import (CaseStudy, Course, EvalKind, Evaluation, Layout, QuestionType)
from studio.pedagogy.architect import schedule
from studio.render.blocks import Document

LETTERS = "ABCDEFGH"


def _fmt_min(m: float) -> str:
    m = int(round(m))
    return f"{m // 60} h {m % 60:02d}" if m >= 60 else f"{m} min"


def _bloom(course: Course, oids: list[str]) -> str:
    return ", ".join(oids)


# ------------------------------------------------------------------ programme
def programme(course: Course) -> Document:
    p, inp = course.program, course.inputs
    d = Document(title=p.title or inp.title, subtitle="Programme de formation", audience="participant")
    d.kv([("Public", p.audience), ("Prérequis", " ; ".join(p.prerequisites)), ("Durée", p.duration_text),
          ("Modalités", p.modalities), ("Niveau", f"{inp.level} · difficulté {inp.difficulty}")])
    d.h("Contexte")
    d.p(p.context)
    d.h("Objectifs")
    d.h("Objectif général", 2)
    d.ul(p.general_objectives)
    d.h("Objectifs opérationnels", 2)
    d.p("À l'issue de la formation, les participants seront capables de :")
    d.ul([o.text for o in course.objectives], numbered=True)
    d.h("Compétences développées", 2)
    d.ul(p.competencies)
    d.h("Programme détaillé")
    rows = [["Horaire", "Séquence", "Contenus", "Méthodes"]]
    det = {x.sequence_id: x for x in p.detailed}
    for r in schedule(course):
        if r["title"] == "Pause":
            rows.append([f"{r['start']}-{r['end']}", "Pause", "", ""])
            continue
        it = det.get(r["sequence_id"])
        rows.append([f"{r['session']}\n{r['start']}-{r['end']}", r["title"],
                     "\n".join(f"• {c}" for c in (it.contents if it else [])),
                     ", ".join(it.methods if it else [])])
    d.table(rows, widths=[0.17, 0.28, 0.38, 0.17])
    d.h("Méthodes pédagogiques")
    d.ul([f"{m.name.capitalize()}{' (imposée)' if m.imposed else ''} : {m.rationale}" for m in p.methods])
    d.p(f"Part de pratique visée : environ {int(course.analysis.practice_ratio_target * 100)} % du temps.", "muted")
    d.h("Modalités d'évaluation")
    d.ul(p.evaluation_modalities)
    d.h("Moyens pédagogiques")
    d.ul(p.resources)
    d.h("Résultats attendus")
    d.ul(p.expected_results)
    d.h("Accessibilité")
    d.p(p.accessibility, "small")
    return d


# ------------------------------------------------------------------ notes formateur
def trainer_guide(course: Course) -> Document:
    inp = course.inputs
    d = Document(title=inp.title, subtitle="Guide d'animation et notes formateur")
    d.h("Vue d'ensemble")
    d.p(course.analysis.summary)
    if course.analysis.vigilance:
        d.callout("Points de vigilance", course.analysis.vigilance, kind="warning")
    if course.analysis.assumptions:
        d.callout("Hypothèses retenues à la conception", course.analysis.assumptions)
    d.h("Déroulé minuté", 2)
    d.table([["Horaire", "Séquence", "Durée", "Objectifs"]] +
            [[f"{r['start']}-{r['end']}", r["title"], _fmt_min(r["duration"]),
              ", ".join(course.sequence(r["sequence_id"]).objective_ids) if r["sequence_id"] else ""]
             for r in schedule(course)], widths=[0.15, 0.55, 0.12, 0.18])
    for seq in course.sequences:
        d.br()
        d.h(f"{seq.id} · {seq.title}")
        d.kv([("Durée", _fmt_min(seq.duration_min)), ("Objectifs", ", ".join(seq.objective_ids) or "-"),
              ("Méthodes", ", ".join(seq.methods)), ("Messages clés", " ; ".join(seq.key_messages))])
        for s in [x for x in course.slides if x.sequence_id == seq.id]:
            n = s.notes
            d.h(f"Diapositive {s.number} · {s.title}  ({_fmt_min(s.duration_min)})", 2)
            if s.needs_review:
                d.p("À vérifier ou compléter avant animation.", "bold")
            d.p(n.script)
            if n.introduction:
                d.p(f"Introduction : {n.introduction}", "italic")
            if n.key_points:
                d.p("Points importants", "bold"); d.ul(n.key_points)
            if n.examples:
                d.p("Exemples à donner", "bold"); d.ul(n.examples)
            if n.questions:
                d.p("Questions à poser", "bold"); d.ul(n.questions)
            if n.expected_answers:
                d.p("Réponses attendues", "bold"); d.ul(n.expected_answers)
            if n.pitfalls:
                d.p("Erreurs à éviter", "bold"); d.ul(n.pitfalls)
            if n.transition:
                d.p(f"Transition : {n.transition}", "muted")
    return d


# ------------------------------------------------------------------ activités
def activities_doc(course: Course, participant: bool = False) -> Document:
    d = Document(title=course.inputs.title, subtitle="Fiches exercices" if participant else "Fiches activités (formateur)",
                 audience="participant" if participant else "formateur")
    for i, a in enumerate(course.activities):
        if i:
            d.br()
        d.h(f"{a.id} · {a.title}")
        d.kv([("Objectif", a.goal), ("Durée", _fmt_min(a.duration_min)), ("Modalité", a.modality.value),
              ("Organisation", a.organisation), ("Objectifs visés", ", ".join(a.objective_ids))])
        d.callout("Consigne", text=a.instruction, kind="success")
        d.p("Déroulé", "bold"); d.ul(a.steps, numbered=True)
        if a.materials:
            d.p("Matériel", "bold"); d.ul(a.materials)
        d.p("Production attendue", "bold"); d.p(a.expected_output)
        d.p("Critères de réussite", "bold"); d.ul(a.success_criteria)
        if not participant:
            d.p("Restitution", "bold"); d.p(a.restitution)
            d.p("Débrief", "bold"); d.p(a.debrief)
            d.p("Points clés à retenir", "bold"); d.ul(a.key_takeaways)
        else:
            d.checklist(["Mes notes"], lines=6)
    return d


# ------------------------------------------------------------------ cas pratiques
def _case_body(d: Document, c: CaseStudy, with_solution: bool):
    d.h(f"{c.id} · {c.title}")
    if c.fictitious:
        d.p("Situation, entreprise et personnages fictifs, créés pour la formation.", "muted")
    d.kv([("Type", c.kind), ("Temps imparti", _fmt_min(c.duration_min)), ("Entreprise", c.company),
          ("Personnages", " ; ".join(c.characters))])
    d.h("Contexte", 2); d.p(c.context)
    d.h("Problème", 2); d.p(c.problem)
    if c.data:
        d.h("Données disponibles", 2); d.ul(c.data)
    if c.constraints:
        d.h("Contraintes", 2); d.ul(c.constraints)
    if c.roles:
        d.h("Rôles", 2); d.ul(c.roles)
    d.callout("Votre mission", text=f"{c.participant_instruction}\nObjectif : {c.goal}\nLivrable attendu : {c.deliverable}",
              kind="success")
    if c.levels:
        d.h("Niveaux de difficulté", 2)
        d.ul([f"{lv.level.capitalize()} : {lv.variation}" + (f" ({'; '.join(lv.extra_constraints)})" if lv.extra_constraints else "")
              for lv in c.levels])
    if with_solution:
        d.h("Déroulé", 2); d.ul(c.steps, numbered=True)
        d.h("Correction détaillée", 2); d.ul(c.solution)
        d.h("Débrief formateur", 2); d.p(c.debrief)
        d.h("Critères d'évaluation", 2); d.ul(c.evaluation_criteria)


def cases_doc(course: Course, with_solution: bool = False) -> Document:
    d = Document(title=course.inputs.title,
                 subtitle="Cas pratiques et mises en situation" + (" (corrigés)" if with_solution else ""),
                 audience="formateur" if with_solution else "participant")
    for i, c in enumerate(course.cases):
        if i:
            d.br()
        _case_body(d, c, with_solution)
    if not course.cases:
        d.p("Aucun cas pratique pour cette formation.")
    return d


# ------------------------------------------------------------------ évaluations
def _questions(d: Document, e: Evaluation, with_answers: bool):
    cat = None
    for i, q in enumerate(e.questions, start=1):
        if q.category and q.category != cat:
            cat = q.category
            d.h(cat, 2)
        pts = f" ({q.points:g} pt)" if q.points and e.kind == EvalKind.final else ""
        d.p(f"{i}. {q.text}{pts}", "bold")
        if q.options:
            if with_answers:
                d.ul([("✔ " if k in q.correct else "  ") + f"{LETTERS[k] if k < 8 else k}. {o}" for k, o in enumerate(q.options)])
            else:
                d.checklist([f"{LETTERS[k] if k < 8 else k}. {o}" for k, o in enumerate(q.options)] if q.type != QuestionType.scale
                            else ["1", "2", "3", "4", "5"])
        elif not with_answers:
            d.checklist([""], lines=3)
        if with_answers:
            if q.expected_answer:
                d.p(f"Réponse attendue : {q.expected_answer}", "italic")
            if q.explanation:
                d.p(f"Explication : {q.explanation}", "muted")


def evaluation_doc(course: Course, e: Evaluation, with_answers: bool = False) -> Document:
    d = Document(title=course.inputs.title, subtitle=e.title + (" (corrigé)" if with_answers else ""),
                 audience="formateur" if with_answers else "participant")
    if not with_answers:
        d.kv([("Nom et prénom", " "), ("Date", " ")] if e.kind != EvalKind.satisfaction else [("Date", " ")])
    d.p(e.instructions, "muted")
    _questions(d, e, with_answers)
    if with_answers and e.kind == EvalKind.final:
        total = sum(q.points for q in e.questions)
        d.h("Barème et seuil de réussite", 2)
        d.ul(e.grading + [f"Total : {total:g} points. Seuil de réussite : {e.pass_threshold:g} % "
                          f"soit {total * e.pass_threshold / 100:g} points."])
    return d


def corrections_doc(course: Course) -> Document:
    d = Document(title=course.inputs.title, subtitle="Corrigés (dossier formateur)")
    for kind in (EvalKind.diagnostic, EvalKind.final):
        e = course.evaluation(kind)
        if e:
            d.h(e.title)
            _questions(d, e, True)
            if kind == EvalKind.final:
                total = sum(q.points for q in e.questions)
                d.callout("Barème", e.grading + [f"Seuil : {e.pass_threshold:g} % ({total * e.pass_threshold / 100:g}/{total:g})"])
            d.br()
    quizzes = [s for s in course.slides if s.layout == Layout.quiz and s.options]
    if quizzes:
        d.h("Quiz des diapositives")
        for s in quizzes:
            d.p(f"Diapositive {s.number} : {s.items[0] if s.items else s.title}", "bold")
            d.ul([("✔ " if k in s.correct else "  ") + o for k, o in enumerate(s.options)])
        d.br()
    if course.cases:
        d.h("Corrigés des cas pratiques")
        for c in course.cases:
            d.h(f"{c.id} · {c.title}", 2)
            d.ul(c.solution)
            d.p("Critères d'évaluation", "bold"); d.ul(c.evaluation_criteria)
    return d


# ------------------------------------------------------------------ livret participant
def participant_booklet(course: Course) -> Document:
    inp = course.inputs
    d = Document(title=inp.title, subtitle="Livret participant", audience="participant")
    d.h("Bienvenue")
    d.p(f"Ce livret vous accompagne pendant et après la formation « {inp.title} ». "
        "Il contient les objectifs, les repères essentiels, vos exercices et votre plan d'action.")
    d.h("Ce que vous saurez faire")
    d.ul([o.text for o in course.objectives], numbered=True)
    d.h("Déroulé")
    d.table([["Horaire", "Séquence"]] + [[f"{r['start']}-{r['end']}", r["title"]] for r in schedule(course)],
            widths=[0.2, 0.8])
    d.br()
    d.h("Repères essentiels")
    for sec in course.documents.memo:
        d.h(sec.title, 2); d.ul(sec.points)
        d.checklist(["Mes notes"], lines=3)
    d.br()
    d.h("Exercices")
    for a in course.activities:
        d.h(f"{a.id} · {a.title}", 2)
        d.p(a.instruction)
        d.p(f"Durée : {_fmt_min(a.duration_min)} · Production attendue : {a.expected_output}", "muted")
        d.checklist(["Ma production"], lines=5)
    if course.documents.glossary:
        d.br()
        d.h("Glossaire")
        d.table([["Terme", "Définition"]] + course.documents.glossary, widths=[0.28, 0.72])
    d.br()
    _action_plan(d, course)
    _roadmap(d, course)
    return d


def _action_plan(d: Document, course: Course):
    d.h("Mon plan d'action individuel")
    d.p("À compléter en fin de formation, puis à relire à J+7 et J+30.", "muted")
    d.checklist(course.documents.action_plan_prompts, lines=2)


def _roadmap(d: Document, course: Course):
    d.h("Ma feuille de route après la formation")
    d.table([["Échéance", "Action", "Indicateur de réussite", "Fait"]] +
            [[r.horizon, r.action, r.indicator, "☐"] for r in course.documents.roadmap], widths=[0.14, 0.46, 0.32, 0.08])


def memo_doc(course: Course) -> Document:
    d = Document(title=course.inputs.title, subtitle="Fiche mémo", audience="participant")
    for sec in course.documents.memo:
        d.h(sec.title, 2); d.ul(sec.points)
    return d


def action_plan_doc(course: Course) -> Document:
    d = Document(title=course.inputs.title, subtitle="Plan d'action et feuille de route", audience="participant")
    d.kv([("Nom", " "), ("Date de formation", " ")])
    _action_plan(d, course)
    _roadmap(d, course)
    return d


# ------------------------------------------------------------------ qualité
def quality_doc(course: Course) -> Document:
    q = course.quality
    d = Document(title=course.inputs.title, subtitle="Rapport de contrôle qualité")
    if not q:
        d.p("Contrôle qualité non exécuté.")
        return d
    d.callout(f"Score global : {q.score:g} / 100", text=f"Contrôle du {q.generated_at.replace('T', ' à ')}",
              kind="success" if q.score >= 80 else "warning")
    d.h("Contrôles")
    d.table([["Contrôle", "Statut", "Score", "Détail"]] +
            [[c.label, {"ok": "Conforme", "warning": "À surveiller", "error": "À corriger"}[c.status],
              f"{c.score * 100:.0f} %", "\n".join(c.details[:6])] for c in q.checks], widths=[0.3, 0.13, 0.1, 0.47])
    d.h("Points forts"); d.ul(q.strengths)
    d.h("Problèmes détectés"); d.ul(q.issues or ["Aucun."])
    d.h("Corrections appliquées automatiquement"); d.ul(q.corrections or ["Aucune correction nécessaire."])
    d.h("Points nécessitant une validation humaine"); d.ul(q.human_validation)
    d.h("Matrice de cohérence objectifs × livrables")
    keys = ["séquences", "diapositives", "activités", "évaluation finale"]
    d.table([["Objectif"] + [k.capitalize() for k in keys]] +
            [[f"{o.id} {o.text[:60]}"] + [str(q.coverage.get(o.id, {}).get(k, 0)) for k in keys] for o in course.objectives],
            widths=[0.44, 0.14, 0.14, 0.14, 0.14])
    return d
