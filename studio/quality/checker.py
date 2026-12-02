"""Contrôle qualité automatique.

Chaque contrôle renvoie un score de 0 à 1, un statut et des détails. Les
corrections sans risque sont appliquées automatiquement et tracées ; tout ce qui
relève du jugement (faits, contenus à compléter) part en validation humaine.
"""
from __future__ import annotations

import re
from collections import Counter

from studio.content.base import TODO
from studio.content.rules import build_formative
from studio.models import (CheckResult, ContentNature, Course, EvalKind, Layout, QualityReport, QuestionType)
from studio.pedagogy.objectives import _norm
from studio.pedagogy.scenario import PRACTICE_LAYOUTS, assign_slide_timing
from studio.quality.qualiopi import qualiopi_map

TEXT_ONLY = {Layout.bullets}
GENERIC_PHRASES = ["reflechissez a cette question", "il est important de noter", "dans le monde d'aujourd'hui",
                   "revolutionne", "dans un monde en constante evolution", "n'hesitez pas a"]


def _texts(course: Course):
    """Tous les textes produits, avec leur localisation."""
    for s in course.slides:
        loc = f"diapositive {s.number}"
        for t in [s.title, s.subtitle, s.example, s.instruction, *s.items, *[c for col in s.columns for c in col],
                  *[c for row in s.table for c in row], *[q.title + " " + q.text for q in s.quadrants], *s.options,
                  s.notes.script, *s.notes.key_points, *s.notes.questions]:
            if t:
                yield loc, t
    for a in course.activities:
        for t in [a.title, a.instruction, a.goal, a.debrief, *a.steps, a.expected_output]:
            if t:
                yield f"activité {a.id}", t
    for c in course.cases:
        f = c.facilitator
        for t in [c.context, c.problem, *c.data, *c.solution, c.deliverable, *c.constraints, *c.roles,
                  f.launch, *f.timeline, *f.debrief_questions]:
            if t:
                yield f"cas {c.id}", t
    for card in course.documents.cards:
        for t in [card.title, card.essential, *card.key_points, *card.how_to, *card.pitfalls, card.example, card.action]:
            if t:
                yield f"fiche {card.id}", t
    for e in course.evaluations:
        for q in e.questions:
            for t in [q.text, *q.options, q.explanation]:
                if t:
                    yield f"évaluation {e.kind.value}", t


def _check(code, label, score, details, weight=1.0, warn_at=0.8):
    status = "ok" if score >= 0.999 else ("warning" if score >= warn_at * 0.6 else "error")
    if score >= warn_at and score < 0.999:
        status = "warning"
    return CheckResult(code=code, label=label, score=round(max(0.0, min(1.0, score)), 3),
                       status=status, details=details, weight=weight)


def auto_correct(course: Course) -> list[str]:
    fixes: list[str] = []
    before = [s.number for s in course.slides]
    course.renumber_slides()
    if before != [s.number for s in course.slides]:
        fixes.append("Numérotation des diapositives recalculée.")
    for s in course.slides:
        cleaned = [i.strip() for i in s.items if i and i.strip()]
        dedup = list(dict.fromkeys(cleaned))
        if dedup != s.items:
            s.items = dedup
            fixes.append(f"Diapositive {s.number} : puces vides ou en double supprimées.")
        if s.nature == ContentNature.fait and not s.needs_review:
            s.needs_review = True
            fixes.append(f"Diapositive {s.number} : contenu factuel marqué « à vérifier ».")
        if not s.objective_ids and s.sequence_id and course.sequence(s.sequence_id):
            s.objective_ids = list(course.sequence(s.sequence_id).objective_ids)
    for c in course.cases:
        if c.company and "fictiv" not in c.company.lower():
            c.company += " (entreprise fictive)"
            fixes.append(f"Cas {c.id} : mention « entreprise fictive » ajoutée.")
        c.fictitious = True
    total_before = sum(s.duration_min for s in course.slides)
    assign_slide_timing(course)
    if abs(total_before - sum(s.duration_min for s in course.slides)) > 0.5:
        fixes.append("Minutage des diapositives recalé sur la durée des séquences.")
    form = course.evaluation(EvalKind.formative)
    rebuilt = build_formative(course)
    if form is None or len(form.questions) != len(rebuilt.questions):
        course.evaluations = [e for e in course.evaluations if e.kind != EvalKind.formative]
        course.evaluations.insert(min(1, len(course.evaluations)), rebuilt)
        fixes.append("Évaluation formative resynchronisée avec les quiz et activités.")
    # programme détaillé aligné sur les séquences
    det = {d.sequence_id: d for d in course.program.detailed}
    for s in course.sequences:
        d = det.get(s.id)
        if d and (d.duration_min != s.duration_min or d.title != s.title):
            d.duration_min, d.title = s.duration_min, s.title
            fixes.append(f"Programme : séquence {s.id} réalignée (titre/durée).")
    return fixes


def run_quality(course: Course, banned: list[str] | None = None, apply_fixes: bool = True) -> QualityReport:
    rep = QualityReport()
    if apply_fixes:
        rep.corrections = auto_correct(course)
    inp = course.inputs
    checks: list[CheckResult] = []
    objs = course.objectives
    oids = [o.id for o in objs]
    cores = [s for s in course.sequences if s.kind == "core"]
    final = course.evaluation(EvalKind.final)

    # 1. couverture des objectifs
    cov = {oid: {"séquences": 0, "diapositives": 0, "activités": 0, "évaluation finale": 0} for oid in oids}
    for s in cores:
        for o in s.objective_ids:
            if o in cov:
                cov[o]["séquences"] += 1
    for s in course.slides:
        if course.sequence(s.sequence_id) and course.sequence(s.sequence_id).kind == "core":
            for o in s.objective_ids:
                if o in cov:
                    cov[o]["diapositives"] += 1
    for a in course.activities:
        for o in a.objective_ids:
            if o in cov:
                cov[o]["activités"] += 1
    for q in (final.questions if final else []):
        if q.objective_id in cov:
            cov[q.objective_id]["évaluation finale"] += 1
    rep.coverage = cov
    gaps = [f"{o} : aucun(e) {k}" for o, d in cov.items() for k, v in d.items() if v == 0]
    cells = max(1, len(cov) * 4)
    checks.append(_check("coverage", "Couverture des objectifs (programme, diapositives, activités, évaluation)",
                         1 - len(gaps) / cells, gaps or ["Chaque objectif est traité, pratiqué et évalué."], 3))

    # 2. programme ↔ séquences
    det_ids = [d.sequence_id for d in course.program.detailed]
    pb = []
    if det_ids != [s.id for s in course.sequences]:
        pb.append("Le programme détaillé ne reprend pas toutes les séquences dans l'ordre.")
    checks.append(_check("program", "Programme cohérent avec les séquences", 0 if pb else 1, pb or ["Aligné."], 2))

    # 3. diapositives ↔ séquences
    pb = [f"Séquence {s.id} sans diapositive" for s in course.sequences
          if not any(sl.sequence_id == s.id for sl in course.slides)]
    pb += [f"Diapositive {s.number} rattachée à une séquence inconnue" for s in course.slides if not course.sequence(s.sequence_id)]
    checks.append(_check("slides_program", "Diapositives cohérentes avec le programme",
                         1 - len(pb) / max(1, len(course.sequences)), pb or ["Aligné."], 2))

    # 4. activités ↔ objectifs
    pb = [f"Activité {a.id} sans objectif" for a in course.activities if not a.objective_ids]
    if not course.imported_deck:
        pb += [f"Activité {a.id} sans diapositive de lancement" for a in course.activities
               if not any(s.activity_id == a.id for s in course.slides)]
    checks.append(_check("activities_objectives", "Activités reliées aux objectifs et au support",
                         1 - len(pb) / max(1, len(course.activities)), pb or ["Aligné."], 2))

    # 5. évaluations ↔ objectifs (niveau de Bloom)
    pb = []
    for o in objs:
        qs = [q for q in (final.questions if final else []) if q.objective_id == o.id]
        if o.bloom_level >= 4 and qs and not any(q.type == QuestionType.open for q in qs):
            pb.append(f"{o.id} ({o.bloom_label}) n'est évalué que par QCM : ajouter une mise en situation.")
    checks.append(_check("eval_alignment", "Évaluations adaptées au niveau visé (Bloom)",
                         1 - len(pb) / max(1, len(objs)), pb or ["Les modes d'évaluation correspondent aux niveaux visés."], 2))

    # 6. progression logique
    pb = []
    if course.sequences and course.sequences[0].kind != "opening":
        pb.append("La formation ne commence pas par une ouverture.")
    if course.sequences and course.sequences[-1].kind != "closing":
        pb.append("La formation ne se termine pas par une clôture.")
    lv = [max((course.objective(o).bloom_level for o in s.objective_ids if course.objective(o)), default=0) for s in cores]
    drops = sum(1 for a, b in zip(lv, lv[1:]) if b < a - 1)
    if drops:
        pb.append(f"{drops} retour(s) marqué(s) à un niveau cognitif plus bas : vérifier l'ordre des objectifs.")
    checks.append(_check("progression", "Progression logique", 1 - 0.3 * len(pb), pb or ["Ouverture, montée en complexité, clôture."], 1.5))

    # 7. durée
    total = int(round(inp.duration_hours * 60))
    planned = sum(s.duration_min for s in course.sequences) + sum(x.break_min for x in course.sessions)
    pb = []
    if abs(planned - total) > 5:
        pb.append(f"Durée planifiée {planned} min pour {total} min demandées.")
    long = [s.id for s in cores if s.duration_min > (60 if inp.modality.value == "distanciel" else 125)]
    if long:
        pb.append(f"Séquences trop longues sans changement d'activité : {', '.join(long)}")
    prac = sum(a.duration_min for a in course.activities)
    ratio = prac / max(1, sum(s.duration_min for s in course.sequences))
    target = course.analysis.practice_ratio_target
    if ratio < target - 0.15:
        pb.append(f"Pratique : {ratio:.0%} du temps (cible {target:.0%}).")
    checks.append(_check("duration", "Durée réaliste et part de pratique", 1 - 0.3 * len(pb),
                         pb or [f"{planned} min planifiées, pratique {ratio:.0%}."], 2))

    # 8. nombre de diapositives
    n = len(course.slides)
    designed = [s for s in course.slides if not s.imported]
    dev = abs(n - inp.slides_target) / max(1, inp.slides_target) if not course.imported_deck else 0
    checks.append(_check("slide_count", "Nombre de diapositives", 1 if dev <= 0.1 else max(0, 1 - dev),
                         ([f"{n} diapositives pour {inp.slides_target} demandées (écart {dev:.0%})."] if not course.imported_deck
                          else [f"Support fourni conservé : {n} diapositives."])
                         + (["Écart dû au minimum pédagogique de 3 diapositives par séquence."] if n > inp.slides_target * 1.1 else []), 1))

    # 9. variété visuelle (le support fourni par le client n'est pas évalué sur ce point)
    layouts = [s.layout for s in designed]
    distinct = len(set(layouts))
    run, maxrun = 0, 0
    for l in layouts:
        run = run + 1 if l in TEXT_ONLY | {Layout.section} else 0
        maxrun = max(maxrun, run)
    pb = []
    need = min(8, max(4, len(designed) // 4))
    if designed and distinct < need:
        pb.append(f"{distinct} gabarits différents (au moins {need} attendus).")
    text_only = sum(1 for l in layouts if l in TEXT_ONLY) / max(1, len(designed))
    if text_only > 0.35:
        pb.append(f"{text_only:.0%} de diapositives purement textuelles.")
    if maxrun > 2:
        pb.append(f"{maxrun} diapositives textuelles consécutives.")
    checks.append(_check("visual_diversity", "Variété des formats de diapositives", 1 - 0.3 * len(pb),
                         pb or ([f"{distinct} gabarits, {text_only:.0%} de diapositives textuelles."] if designed else
                                ["Support fourni par le client : mise en forme conservée telle quelle."]), 1.5))

    # 10. diversité des activités
    mods = Counter(a.modality for a in course.activities if course.sequence(a.sequence_id).kind == "core")
    need = min(3, len([a for a in course.activities]))
    pb = [] if len(mods) >= need else [f"Seulement {len(mods)} modalité(s) d'activité différente(s)."]
    checks.append(_check("activity_diversity", "Diversité des activités", 1 if not pb else len(mods) / max(1, need),
                         pb or [", ".join(f"{m.value} ({c})" for m, c in mods.items())], 1))

    # 11. qualité des consignes
    pb = []
    for a in course.activities:
        miss = [k for k, v in [("consigne", a.instruction), ("déroulé", a.steps), ("production attendue", a.expected_output),
                               ("critères de réussite", a.success_criteria), ("débrief", a.debrief)] if not v]
        if miss:
            pb.append(f"Activité {a.id} : manque {', '.join(miss)}.")
        if a.instruction and len(a.instruction) < 60:
            pb.append(f"Activité {a.id} : consigne trop courte pour être exécutable.")
    checks.append(_check("instructions", "Qualité des consignes", 1 - len(pb) / max(1, len(course.activities)),
                         pb or ["Toutes les consignes sont complètes."], 2))

    # 12. corrigés
    pb = []
    for e in course.evaluations:
        if e.kind in (EvalKind.final, EvalKind.diagnostic):
            for q in e.questions:
                if q.type in (QuestionType.mcq, QuestionType.multi, QuestionType.true_false) and not q.correct:
                    pb.append(f"{e.title} : question sans bonne réponse ({q.text[:40]}…).")
                if e.kind == EvalKind.final and q.type == QuestionType.open and not (q.expected_answer or q.explanation):
                    pb.append(f"{e.title} : question ouverte sans réponse attendue.")
    for c in course.cases:
        if not c.solution:
            pb.append(f"Cas {c.id} sans corrigé.")
    checks.append(_check("corrections", "Présence des corrigés", 1 - 0.2 * len(pb), pb or ["Corrigés présents."], 2))

    # 13. évaluations présentes
    kinds = {e.kind for e in course.evaluations}
    miss = [k.value for k in EvalKind if k not in kinds]
    has_mcq = bool(final and any(q.type in (QuestionType.mcq, QuestionType.multi) for q in final.questions))
    pb = [f"Évaluation absente : {m}" for m in miss]
    if final and not has_mcq:
        pb.append("Pas de QCM dans l'évaluation finale (normal en mode hors ligne : questions ouvertes uniquement).")
    checks.append(_check("evaluations", "Présence des évaluations (diagnostique, formative, finale, à chaud, QCM)", 1 - 0.25 * len(miss) - (0.1 if not has_mcq else 0),
                         pb or ["Diagnostique, formative, finale, à chaud et QCM de validation présents."], 2))

    # 14. doublons
    titles = Counter(_norm(s.title) for s in designed if s.title)
    dups = [t for t, c in titles.items() if c > 1 and t not in ("a retenir", "quiz : verifions")]
    checks.append(_check("duplicates", "Absence de doublons", 1 - min(1, len(dups) / 5),
                         [f"Titre répété : « {t} »" for t in dups] or ["Aucun doublon de titre."], 1))

    # 15. lisibilité
    pb = []
    for s in designed:
        if len(s.items) > (9 if s.layout == Layout.agenda else 6):
            pb.append(f"Diapositive {s.number} : {len(s.items)} puces (6 maximum).")
        longb = [i for i in s.items if len(i) > 140]
        if longb:
            pb.append(f"Diapositive {s.number} : {len(longb)} puce(s) de plus de 140 caractères.")
        if len(s.title) > 90:
            pb.append(f"Diapositive {s.number} : titre trop long.")
    checks.append(_check("readability", "Lisibilité des supports", 1 - len(pb) / max(1, len(designed) or 1),
                         pb or ["Densité de texte maîtrisée." if designed else "Support fourni : contenu non modifié."], 1.5))

    # 16. terminologie
    blob = _norm(" ".join(t for _, t in _texts(course)))
    missing = [c for c in inp.tools_concepts if c.strip() and _norm(c) not in blob]
    checks.append(_check("terminology", "Cohérence terminologique (concepts imposés présents)",
                         1 - len(missing) / max(1, len([c for c in inp.tools_concepts if c.strip()])),
                         [f"Concept imposé absent : {c}" for c in missing] or ["Concepts imposés présents."], 1))

    # 17. formulations génériques et lexique de marque
    pb = []
    for loc, t in _texts(course):
        nt = _norm(t)
        for g in GENERIC_PHRASES:
            if g in nt:
                pb.append(f"{loc} : formulation générique « {g} ».")
        for b in banned or []:
            if re.search(r"\b" + re.escape(_norm(b)) + r"\b", nt):
                pb.append(f"{loc} : mot à éviter « {b} ».")
    checks.append(_check("wording", "Formulations et lexique de marque", 1 - min(1, len(pb) / 10),
                         sorted(set(pb))[:30] or ["Aucune formulation générique ni mot à éviter."], 1))

    # 19. cas pratiques complets (mises en situation avec rôle de l'animateur)
    target_cases = inp.cases_target
    pb = []
    if target_cases and len(course.cases) < target_cases:
        pb.append(f"{len(course.cases)} cas pratiques pour {target_cases} demandés.")
    for c in course.cases:
        f = c.facilitator
        miss = [k for k, v in [("consigne", c.participant_instruction), ("déroulé", c.steps), ("corrigé", c.solution),
                               ("lancement animateur", f.launch), ("déroulé animateur", f.timeline),
                               ("questions de débrief", f.debrief_questions), ("points d'observation", f.observation_points)] if not v]
        if miss:
            pb.append(f"Cas {c.id} : manque {', '.join(miss)}.")
    checks.append(_check("cases", "Cas pratiques complets (déroulé et rôle de l'animateur)",
                         1 - len(pb) / max(1, len(course.cases) or 1),
                         pb or [f"{len(course.cases)} cas complets, dont {sum(c.in_session for c in course.cases)} joués en session."], 2))

    # 20. QCM de validation des compétences
    qcm = course.evaluation(EvalKind.qcm)
    pb = []
    if not qcm:
        pb.append("QCM de validation absent.")
    else:
        nq = len(qcm.questions)
        if not 30 <= nq <= 50:
            pb.append(f"{nq} questions (30 à 50 attendues).")
        per = Counter(q.objective_id for q in qcm.questions)
        pb += [f"{o} : {per.get(o, 0)} question(s), 3 minimum." for o in oids if per.get(o, 0) < 3]
        for q in qcm.questions:
            if not q.correct or not q.options or max(q.correct) >= len(q.options):
                pb.append(f"{q.id} : bonne réponse invalide.")
            elif q.type == QuestionType.mcq and len(q.options) < 3:
                pb.append(f"{q.id} : moins de 3 options.")
        pos = Counter(q.correct[0] for q in qcm.questions if q.type == QuestionType.mcq and q.correct
                      and TODO not in q.text)
        if pos and sum(pos.values()) >= 10 and max(pos.values()) / sum(pos.values()) > 0.6:
            pb.append("La bonne réponse est trop souvent à la même position : mélanger les options.")
    checks.append(_check("qcm", "QCM de validation des compétences (30 à 50 questions, tous objectifs)",
                         1 - min(1, len(pb) / 5), pb or [f"{len(qcm.questions)} questions couvrant les {len(oids)} objectifs."], 2))

    # 21. fiches mémo du site
    cards = course.documents.cards
    pb = [] if cards else ["Aucune fiche mémo : le site participant sera vide."]
    for c in cards:
        miss = [k for k, v in [("essentiel", c.essential), ("à retenir", c.key_points), ("comment faire", c.how_to),
                               ("pièges", c.pitfalls)] if not v]
        if miss:
            pb.append(f"Fiche {c.id} : manque {', '.join(miss)}.")
    checks.append(_check("cards", "Fiches mémo du site participant", 1 - len(pb) / max(1, len(cards) or 1),
                         pb or [f"{len(cards)} fiches complètes."], 1))

    # 18. contenus à compléter
    todo = [(loc, t) for loc, t in _texts(course) if TODO in t]
    locs = sorted({loc for loc, _ in todo}, key=lambda x: (x.split()[0], int(re.sub(r"\D", "", x) or 0)))
    checks.append(_check("completeness", "Contenus complets (aucun « à compléter »)",
                         1 - min(1, len(todo) / max(1, n)), [f"{len(todo)} élément(s) à compléter."] + locs[:25] if todo else ["Aucun contenu à compléter."], 4))

    # ---- synthèse
    rep.checks = checks
    wsum = sum(c.weight for c in checks)
    rep.score = round(100 * sum(c.score * c.weight for c in checks) / wsum, 1)
    if todo:  # un pack incomplet ne peut pas afficher un score rassurant
        rep.score = min(rep.score, 60.0)
        rep.issues.insert(0, "Score plafonné à 60 tant que des contenus restent « à compléter ».")
    rep.strengths = [c.label for c in checks if c.status == "ok"]
    rep.issues += [f"{c.label} : {d}" for c in checks if c.status != "ok" for d in c.details[:3]]
    facts = [s for s in course.slides if s.needs_review and s.nature == ContentNature.fait]
    if facts:
        rep.human_validation.append("Vérifier les contenus factuels des diapositives : "
                                    + ", ".join(str(s.number) for s in facts) + ".")
    if todo:
        rep.human_validation.append(f"Compléter les {len(todo)} contenus marqués « {TODO} » (mode hors ligne ou contenu métier manquant).")
    if course.cases:
        rep.human_validation.append("Relire les cas pratiques : situations et données fictives, à ajuster au contexte du client.")
    if qcm:
        rep.human_validation.append("Faire relire le QCM par un second expert (bonnes réponses et distracteurs) avant la première session.")
    rep.qualiopi = qualiopi_map(course)
    todo_q = [f"Qualiopi indicateur {x.indicator} : {t}" for x in rep.qualiopi if x.status in ("partiel", "a_fournir") for t in x.todo]
    rep.human_validation += todo_q[:6]
    rep.human_validation.append("Relecture finale par un expert du sujet avant diffusion aux participants.")
    return rep
