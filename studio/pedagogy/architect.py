"""Architecture pédagogique déterministe.

Calcule : sessions, séquences, durées, part de pratique, méthodes par séquence,
budget de diapositives et plan de mise en page. L'IA ne modifie jamais ces
valeurs : elle remplit le contenu dans ce cadre.
"""
from __future__ import annotations

import math

from studio.models import (Course, Layout, Modality, Objective, Sequence, Session, TrainingInput)
from studio.pedagogy.methods import methods_for_sequence

MAX_SEQ_MIN = 120
MAX_SEQ_MIN_REMOTE = 50
MIN_SEQ_MIN = 30


def _r5(x: float) -> int:
    return int(5 * round(x / 5))


def _add_minutes(hhmm: str, minutes: int) -> str:
    h, m = (int(p) for p in hhmm.split(":"))
    t = h * 60 + m + minutes
    return f"{t // 60:02d}:{t % 60:02d}"


def build_sessions(inp: TrainingInput) -> list[Session]:
    total = int(round(inp.duration_hours * 60))
    n = max(1, round(max(inp.days, 0.5) * 2))
    # pas de demi-journée de moins d'1 h : on réduit le nombre de sessions
    while n > 1 and total / n < 60:
        n -= 1
    base = _r5(total / n)
    durations = [base] * n
    durations[-1] = total - base * (n - 1)
    sessions = []
    for i, d in enumerate(durations):
        day, half = divmod(i, 2)
        start = inp.start_time if half == 0 else "13:30"
        label = f"Jour {day + 1} - {'matin' if half == 0 else 'après-midi'}" if n > 1 else "Session unique"
        if n == 1 and inp.days <= 0.5:
            label = "Demi-journée"
        sessions.append(Session(id=f"J{day + 1}-{'AM' if half == 0 else 'PM'}", label=label, start=start,
                                duration_min=d, break_min=15 if d >= 150 else 0))
    return sessions


def _objective_weights(objs: list[Objective]) -> list[float]:
    return [1 + 0.25 * (o.bloom_level - 3) for o in objs]


def build_sequences(inp: TrainingInput, objectives: list[Objective], sessions: list[Session],
                    methods: list[str], subject_kind: str, practice_ratio: float) -> list[Sequence]:
    remote = inp.modality == Modality.distanciel
    max_seq = MAX_SEQ_MIN_REMOTE if remote else MAX_SEQ_MIN
    total = sum(s.duration_min - s.break_min for s in sessions)
    opening = 15 if total <= 240 else 25
    closing = 20 if total <= 240 else 35
    recall = 15  # réactivation en début de chaque jour supplémentaire

    # temps disponible par session
    avail = {s.id: s.duration_min - s.break_min for s in sessions}
    avail[sessions[0].id] -= opening
    avail[sessions[-1].id] -= closing
    for s in sessions:
        if s.id.endswith("-AM") and s.id != sessions[0].id:
            avail[s.id] -= recall
    core_total = sum(max(0, v) for v in avail.values())

    # répartition du temps cœur par objectif
    weights = _objective_weights(objectives) or [1.0]
    wsum = sum(weights)
    queue: list[tuple[list[Objective], float]] = []
    for o, w in zip(objectives, weights):
        queue.append(([o], core_total * w / wsum))
    # regroupe les objectifs trop courts
    merged: list[tuple[list[Objective], float]] = []
    for objs, t in queue:
        if merged and (t < 40 or merged[-1][1] < 40):
            merged[-1] = (merged[-1][0] + objs, merged[-1][1] + t)
        else:
            merged.append((objs, t))
    queue = [(objs, float(t)) for objs, t in merged]

    seqs: list[Sequence] = []
    counter = 1

    def new_seq(title, session_id, objs, dur, kind="core"):
        nonlocal counter
        lvl = max((o.bloom_level for o in objs), default=2)
        ratio = 0.3 if kind in ("opening", "closing") else practice_ratio
        if kind == "recall":
            ratio = 0.8
        seq = Sequence(id=f"S{counter}", title=title, session_id=session_id,
                       objective_ids=[o.id for o in objs], duration_min=_r5(dur), kind=kind,
                       practice_min=_r5(dur * ratio),
                       methods=methods_for_sequence(lvl, subject_kind, methods) if kind == "core" else
                       (["répétition espacée"] if kind == "recall" else ["pédagogie active"]))
        counter += 1
        seqs.append(seq)
        return seq

    parts_count: dict[str, int] = {}
    for s in sessions:
        if s.id == sessions[0].id:
            new_seq("Ouverture : enjeux, attentes et diagnostic", s.id, [], opening, "opening")
        elif s.id.endswith("-AM"):
            new_seq("Réactivation des acquis", s.id, objectives, recall, "recall")
        left = avail[s.id]
        while left >= 10 and queue:
            objs, t = queue[0]
            chunk = min(t, left, max_seq)
            # évite les reliquats minuscules
            if t - chunk < MIN_SEQ_MIN and t <= left + 10 and t - chunk > 0:
                chunk = t
            key = objs[0].id
            parts_count[key] = parts_count.get(key, 0) + 1
            title = objs[0].text if len(objs) == 1 else " / ".join(o.text for o in objs)
            new_seq(title, s.id, objs, chunk)
            left -= chunk
            if t - chunk <= 0.5:
                queue.pop(0)
            else:
                queue[0] = (objs, t - chunk)
        if queue and s.id == sessions[-1].id:  # sécurité : reliquat
            for objs, t in queue:
                new_seq(objs[0].text, s.id, objs, t)
            queue = []
        if s.id == sessions[-1].id:
            new_seq("Clôture : évaluation, plan d'action et bilan", s.id, [], closing, "closing")

    # numérotation des parties pour les objectifs découpés
    seen: dict[str, int] = {}
    for sq in seqs:
        if sq.kind != "core":
            continue
        k = sq.objective_ids[0]
        if parts_count.get(k, 1) > 1:
            seen[k] = seen.get(k, 0) + 1
            sq.title = f"{sq.title} (partie {seen[k]})"
    # ajuste l'arrondi session par session pour respecter exactement les horaires
    for sess in sessions:
        in_sess = [q for q in seqs if q.session_id == sess.id]
        diff = (sess.duration_min - sess.break_min) - sum(q.duration_min for q in in_sess)
        if not diff or not in_sess:
            continue
        cores = [q for q in in_sess if q.kind == "core"] or in_sess
        target = max(cores, key=lambda q: q.duration_min) if diff < 0 else min(cores, key=lambda q: q.duration_min)
        target.duration_min += diff
        if target.kind == "core":
            target.practice_min = _r5(target.duration_min * practice_ratio)
    return seqs


VISUAL_CYCLE = [Layout.process, Layout.matrix, Layout.table, Layout.timeline, Layout.two_columns]


def _core_plan(budget: int, level: int, kind: str, idx: int, has_case: bool) -> list[Layout]:
    practice = Layout.roleplay if (kind in ("savoir-être", "mixte") and level >= 3 and idx % 2 == 1) else Layout.exercise
    visual = VISUAL_CYCLE[idx % len(VISUAL_CYCLE)]
    visual2 = VISUAL_CYCLE[(idx + 2) % len(VISUAL_CYCLE)]
    priority = [Layout.section, practice, visual, Layout.bullets]
    if has_case:
        priority.append(Layout.case)
    priority += [Layout.quiz, Layout.example, Layout.synthesis, Layout.question, visual2,
                 Layout.two_columns if visual != Layout.two_columns else Layout.table, Layout.bullets, Layout.example,
                 Layout.process if visual != Layout.process else Layout.timeline]
    while len(priority) < budget:
        priority.append(Layout.bullets if len(priority) % 2 else Layout.example)
    chosen = priority[:max(1, budget)]
    order = [Layout.section, Layout.question, Layout.bullets, Layout.two_columns, Layout.process,
             Layout.matrix, Layout.table, Layout.timeline, Layout.example, Layout.exercise,
             Layout.roleplay, Layout.case, Layout.quiz, Layout.synthesis]
    return sorted(chosen, key=lambda l: order.index(l))


def plan_slides(course: Course) -> None:
    """Répartit le budget de diapositives et fixe les gabarits par séquence."""
    inp = course.inputs
    target = max(6, inp.slides_target)
    seqs = course.sequences
    fixed = {"opening": [Layout.cover, Layout.agenda, Layout.objectives, Layout.question],
             "closing": [Layout.synthesis, Layout.quiz, Layout.exercise, Layout.closing],
             "recall": [Layout.quiz]}
    if target < 14:
        fixed["opening"] = [Layout.cover, Layout.objectives, Layout.question]
        fixed["closing"] = [Layout.synthesis, Layout.closing]
    fixed_count = sum(len(fixed[s.kind]) for s in seqs if s.kind in fixed)
    cores = [s for s in seqs if s.kind == "core"]
    remaining = max(len(cores) * 3, target - fixed_count)
    core_min = sum(s.duration_min for s in cores) or 1
    # allocation proportionnelle avec plancher de 3
    alloc = {s.id: max(3, math.floor(remaining * s.duration_min / core_min)) for s in cores}
    leftover = remaining - sum(alloc.values())
    for s in sorted(cores, key=lambda s: -s.duration_min):
        if leftover <= 0:
            break
        alloc[s.id] += 1
        leftover -= 1
    # cas pratique : séquences d'analyse/évaluation/création, ou la plus longue si aucune
    lvl = {o.id: o.bloom_level for o in course.objectives}
    case_seqs = {s.id for s in cores if max((lvl.get(o, 3) for o in s.objective_ids), default=3) >= 4
                 and s.duration_min >= 45}
    if not case_seqs and cores and inp.duration_hours >= 3:
        case_seqs = {max(cores, key=lambda s: s.duration_min).id}
    kind = course.analysis.subject_kind
    for i, s in enumerate(cores):
        level = max((lvl.get(o, 3) for o in s.objective_ids), default=3)
        s.slide_budget = alloc[s.id]
        s.layout_plan = _core_plan(alloc[s.id], level, kind, i, s.id in case_seqs and alloc[s.id] >= 5)
        if s.id in case_seqs and Layout.case not in s.layout_plan:
            # remplace l'exercice par le cas si le budget est serré
            s.layout_plan = [Layout.case if l == Layout.exercise else l for l in s.layout_plan]
    for s in seqs:
        if s.kind in fixed:
            s.layout_plan = list(fixed[s.kind])
            s.slide_budget = len(s.layout_plan)


def build_architecture(course: Course, methods: list[str]) -> None:
    course.sessions = build_sessions(course.inputs)
    course.sequences = build_sequences(course.inputs, course.objectives, course.sessions, methods,
                                       course.analysis.subject_kind, course.analysis.practice_ratio_target)
    plan_slides(course)


def schedule(course: Course) -> list[dict]:
    """Horaires indicatifs de chaque séquence (pause placée au milieu de la session)."""
    rows = []
    for sess in course.sessions:
        t = sess.start
        elapsed = 0
        paused = sess.break_min == 0
        for seq in [s for s in course.sequences if s.session_id == sess.id]:
            if not paused and elapsed >= (sess.duration_min - sess.break_min) / 2:
                rows.append({"session": sess.label, "start": t, "end": _add_minutes(t, sess.break_min),
                             "title": "Pause", "sequence_id": "", "duration": sess.break_min})
                t = _add_minutes(t, sess.break_min)
                paused = True
            end = _add_minutes(t, seq.duration_min)
            rows.append({"session": sess.label, "start": t, "end": end, "title": seq.title,
                         "sequence_id": seq.id, "duration": seq.duration_min})
            t = end
            elapsed += seq.duration_min
        if not paused:
            rows.append({"session": sess.label, "start": t, "end": _add_minutes(t, sess.break_min),
                         "title": "Pause", "sequence_id": "", "duration": sess.break_min})
    return rows
