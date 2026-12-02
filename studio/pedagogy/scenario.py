"""Scénario pédagogique : squelettes d'activités, de cas et de diapositives.

Le squelette fixe les identifiants, les liens (séquence, objectifs, activité),
les modalités et les durées. Les générateurs de contenu (règles ou IA) ne font
que remplir ces squelettes : la structure reste maîtrisée.
"""
from __future__ import annotations

import math

from studio.models import (Activity, ActivityModality, CaseStudy, Course, Layout, Sequence, Slide, TrainerNotes)

PRACTICE_LAYOUTS = {Layout.exercise, Layout.roleplay, Layout.case}


def _max_level(course: Course, seq: Sequence) -> int:
    return max((course.objective(o).bloom_level for o in seq.objective_ids if course.objective(o)), default=3)


def _exercise_modality(level: int, participants: int, idx: int) -> ActivityModality:
    if participants < 4:
        return [ActivityModality.individuel, ActivityModality.pratique][idx % 2]
    return {
        1: ActivityModality.quiz,
        2: [ActivityModality.brainstorming, ActivityModality.binome][idx % 2],
        3: [ActivityModality.pratique, ActivityModality.binome, ActivityModality.simulation][idx % 3],
        4: [ActivityModality.analyse, ActivityModality.sous_groupes][idx % 2],
        5: [ActivityModality.debat, ActivityModality.resolution][idx % 2],
        6: ActivityModality.sous_groupes,
    }.get(level, ActivityModality.pratique)


def build_scenario(course: Course) -> None:
    """Crée les squelettes d'activités, de cas et de diapositives (efface les précédents)."""
    course.activities, course.cases, course.slides = [], [], []
    a_n = c_n = 0
    participants = course.inputs.participants
    core_idx = 0
    for seq in course.sequences:
        level = _max_level(course, seq)
        practice_layouts = [l for l in seq.layout_plan if l in PRACTICE_LAYOUTS]
        # répartition du temps de pratique
        weights = {Layout.case: 3, Layout.roleplay: 2, Layout.exercise: 2}
        wsum = sum(weights[l] for l in practice_layouts) or 1
        practice_total = seq.practice_min if seq.kind == "core" else int(seq.duration_min * 0.5)
        act_by_layout_index: dict[int, str] = {}
        case_by_layout_index: dict[int, str] = {}
        for i, layout in enumerate(seq.layout_plan):
            if layout not in PRACTICE_LAYOUTS:
                continue
            dur = max(10, int(5 * round(practice_total * weights[layout] / wsum / 5)))
            a_n += 1
            aid = f"A{a_n}"
            if seq.kind == "closing":
                title, modality = "Plan d'action individuel", ActivityModality.individuel
            elif layout == Layout.roleplay:
                title, modality = f"Jeu de rôle : {seq.title}", ActivityModality.jeu_role
            elif layout == Layout.case:
                title, modality = f"Étude de cas : {seq.title}", ActivityModality.etude_cas
            else:
                modality = _exercise_modality(level, participants, core_idx + i)
                title = f"{modality.value.capitalize()} : {seq.title}"
            oids = list(seq.objective_ids) or [o.id for o in course.objectives]
            act = Activity(id=aid, sequence_id=seq.id, objective_ids=oids,
                           title=title, modality=modality, duration_min=dur)
            if layout in (Layout.case, Layout.roleplay) and seq.kind == "core":
                c_n += 1
                cid = f"C{c_n}"
                kind = "jeu de rôle" if layout == Layout.roleplay else "étude de cas"
                course.cases.append(CaseStudy(id=cid, sequence_id=seq.id, objective_ids=list(seq.objective_ids),
                                              title=title, kind=kind, duration_min=dur))
                act.case_id = cid
                case_by_layout_index[i] = cid
            course.activities.append(act)
            act_by_layout_index[i] = aid
        # diapositives
        for i, layout in enumerate(seq.layout_plan):
            course.slides.append(Slide(
                id=f"{seq.id}-{i + 1}", sequence_id=seq.id, layout=layout, title="",
                objective_ids=list(seq.objective_ids),
                activity_id=act_by_layout_index.get(i, ""), case_id=case_by_layout_index.get(i, ""),
            ))
        if seq.kind == "core":
            core_idx += 1
    course.renumber_slides()
    pad_cases(course)
    if course.imported_deck:
        apply_imported_deck(course)
    assign_slide_timing(course)


CASE_ROTATION = {
    "savoir-être": ["jeu de rôle", "mise en situation", "étude de cas"],
    "technique": ["mise en situation", "étude de cas", "mise en situation"],
}


def pad_cases(course: Course) -> None:
    """Complète les cas liés au support jusqu'au nombre demandé (10 par défaut).

    Les cas ajoutés sont des mises en situation complètes, rattachées aux séquences
    au prorata de leur durée : elles servent d'alternatives en session ou de
    banque d'entraînement. Les identifiants sont renumérotés dans l'ordre du
    déroulé et les liens (activités, diapositives) sont mis à jour.
    """
    target = max(0, course.inputs.cases_target)
    cores = [s for s in course.sequences if s.kind == "core"]
    if not cores or len(course.cases) >= target:
        return
    rotation = CASE_ROTATION.get(course.analysis.subject_kind, ["mise en situation", "étude de cas", "jeu de rôle"])
    missing = target - len(course.cases)
    total = sum(s.duration_min for s in cores) or 1
    quota = {s.id: missing * s.duration_min / total for s in cores}
    alloc = {k: math.floor(v) for k, v in quota.items()}
    for k in sorted(quota, key=lambda k: quota[k] - alloc[k], reverse=True)[: missing - sum(alloc.values())]:
        alloc[k] += 1
    k = 0
    n = len(course.cases)
    for seq in cores:
        for _ in range(alloc[seq.id]):
            kind = rotation[k % len(rotation)]
            k += 1
            n += 1
            # les cas joués en session gardent leurs numéros ; la banque complémentaire suit
            course.cases.append(CaseStudy(
                id=f"C{n}", sequence_id=seq.id, objective_ids=list(seq.objective_ids) or [o.id for o in course.objectives],
                title=f"{kind.capitalize()} : {seq.title}", kind=kind, in_session=False,
                duration_min=30 if kind == "jeu de rôle" else 40))


def apply_imported_deck(course: Course) -> None:
    """Remplace les diapositives conçues par celles du PowerPoint fourni.

    Les diapositives importées sont réparties, dans leur ordre d'origine, entre
    les séquences au prorata de leur durée (au moins une par séquence quand c'est
    possible). Activités, cas et évaluations conçus par le studio sont conservés :
    le déroulé indique quand les lancer.
    """
    deck = course.imported_deck
    seqs = course.sequences
    n = len(deck)
    total = sum(s.duration_min for s in seqs) or 1
    floor = 1 if n >= len(seqs) else 0
    quota = [n * s.duration_min / total for s in seqs]
    alloc = [max(floor, math.floor(q)) for q in quota]
    while sum(alloc) > n:
        i = max(range(len(alloc)), key=lambda j: alloc[j] - quota[j])
        alloc[i] -= 1
    while sum(alloc) < n:
        i = max(range(len(alloc)), key=lambda j: quota[j] - alloc[j])
        alloc[i] += 1
    slides: list[Slide] = []
    pos = 0
    for seq, count in zip(seqs, alloc):
        for k in range(count):
            imp = deck[pos]
            pos += 1
            layout = Layout.cover if imp.number == 1 else Layout.bullets
            slides.append(Slide(id=f"{seq.id}-{k + 1}", sequence_id=seq.id, layout=layout,
                                title=imp.title or f"Diapositive {imp.number}", items=list(imp.texts),
                                objective_ids=list(seq.objective_ids), imported=True, source_number=imp.number,
                                notes=TrainerNotes(script=imp.notes)))
    course.slides = slides
    course.renumber_slides()
    for seq, count in zip(seqs, alloc):
        seq.slide_budget = count


def assign_slide_timing(course: Course) -> None:
    for seq in course.sequences:
        slides = [s for s in course.slides if s.sequence_id == seq.id]
        if not slides:
            continue
        practice = 0
        for s in slides:
            if s.activity_id and course.activity(s.activity_id):
                s.duration_min = course.activity(s.activity_id).duration_min
                practice += s.duration_min
        if all(s.imported for s in slides):
            # support fourni : les activités se déroulent entre les diapositives
            practice = sum(a.duration_min for a in course.activities if a.sequence_id == seq.id)
        others = [s for s in slides if not s.activity_id]
        rest = max(0, seq.duration_min - practice)
        for s in others:
            s.duration_min = round(rest / len(others), 1) if others else 0
        if not others and slides:
            slides[-1].duration_min += rest
        for s in slides:
            s.notes.timing_min = s.duration_min
