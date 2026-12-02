"""Générateur de contenu par IA.

Un appel par étape et par séquence : sorties bornées, régénération partielle
naturelle, reprise après erreur. Chaque réponse est validée par un schéma
Pydantic et par des contrôles métier (identifiants, gabarits) avant fusion.
Le générateur à règles sert de socle : l'IA n'écrase que ce qu'elle renvoie
de valide, la structure (durées, liens, identifiants) n'est jamais modifiée.
"""
from __future__ import annotations

import json
from typing import Optional

from pydantic import BaseModel, Field

from studio.ai import prompts
from studio.ai.base import GenerationParams, LLMProvider, UsageTracker
from studio.ai.jsonio import call_validated
from studio.content.rules import (RulesGenerator, build_formative, build_qcm_evaluation, qcm_distribution)
from studio.models import (CaseLevel, ContentNature, Course, EvalKind, Evaluation, FacilitatorGuide, Layout,
                           MemoCard, MemoSection, Quadrant, Question, QuestionType, RoadmapStep, Sequence,
                           TrainerNotes)
from studio.content import standard


# ------------------------------------------------------------------ schémas de sortie
class _AnalysisOut(BaseModel):
    summary: str = ""
    stakes: list[str] = Field(default_factory=list)
    audience_profile: str = ""
    prerequisites: list[str] = Field(default_factory=list)
    vigilance: list[str] = Field(default_factory=list)


class _ObjOut(BaseModel):
    id: str
    text: str = ""
    operational: list[str] = Field(default_factory=list)
    criterion: str = ""
    competency: str = ""


class _ProgOut(BaseModel):
    context: str = ""
    general_objectives: list[str] = Field(default_factory=list)
    competencies: list[str] = Field(default_factory=list)
    expected_results: list[str] = Field(default_factory=list)
    resources: list[str] = Field(default_factory=list)


class _SeqOut(BaseModel):
    id: str
    title: str
    key_messages: list[str] = Field(default_factory=list)


class PlanOut(BaseModel):
    analysis: _AnalysisOut
    objectives: list[_ObjOut]
    program: _ProgOut
    sequences: list[_SeqOut]


class _ActOut(BaseModel):
    id: str
    title: str = ""
    goal: str = ""
    organisation: str = ""
    instruction: str
    materials: list[str] = Field(default_factory=list)
    steps: list[str] = Field(default_factory=list)
    expected_output: str = ""
    restitution: str = ""
    debrief: str = ""
    key_takeaways: list[str] = Field(default_factory=list)
    success_criteria: list[str] = Field(default_factory=list)


class _CaseOut(BaseModel):
    id: str
    title: str = ""
    context: str = ""
    company: str = ""
    characters: list[str] = Field(default_factory=list)
    problem: str = ""
    data: list[str] = Field(default_factory=list)
    constraints: list[str] = Field(default_factory=list)
    goal: str = ""
    participant_instruction: str = ""
    deliverable: str = ""
    steps: list[str] = Field(default_factory=list)
    solution: list[str] = Field(default_factory=list)
    debrief: str = ""
    evaluation_criteria: list[str] = Field(default_factory=list)
    levels: list[CaseLevel] = Field(default_factory=list)
    roles: list[str] = Field(default_factory=list)
    facilitator: FacilitatorGuide = Field(default_factory=FacilitatorGuide)


class ActivitiesOut(BaseModel):
    activities: list[_ActOut] = Field(default_factory=list)
    cases: list[_CaseOut] = Field(default_factory=list)


class _NotesOut(BaseModel):
    script: str = ""
    introduction: str = ""
    key_points: list[str] = Field(default_factory=list)
    examples: list[str] = Field(default_factory=list)
    questions: list[str] = Field(default_factory=list)
    expected_answers: list[str] = Field(default_factory=list)
    pitfalls: list[str] = Field(default_factory=list)
    transition: str = ""


class _SlideOut(BaseModel):
    id: str
    title: str
    subtitle: str = ""
    items: list[str] = Field(default_factory=list)
    column_titles: list[str] = Field(default_factory=list)
    columns: list[list[str]] = Field(default_factory=list)
    table: list[list[str]] = Field(default_factory=list)
    quadrants: list[Quadrant] = Field(default_factory=list)
    axis_labels: list[str] = Field(default_factory=list)
    options: list[str] = Field(default_factory=list)
    correct: list[int] = Field(default_factory=list)
    example: str = ""
    visual: str = ""
    instruction: str = ""
    nature: ContentNature = ContentNature.pedagogique
    notes: _NotesOut = Field(default_factory=_NotesOut)


class SlidesOut(BaseModel):
    slides: list[_SlideOut]


class _QOut(BaseModel):
    type: QuestionType = QuestionType.mcq
    text: str
    options: list[str] = Field(default_factory=list)
    correct: list[int] = Field(default_factory=list)
    explanation: str = ""
    expected_answer: str = ""
    objective_id: str = ""
    points: float = 1


class EvalOut(BaseModel):
    diagnostic: list[_QOut] = Field(default_factory=list)
    final: list[_QOut]
    grading: list[str] = Field(default_factory=list)
    pass_threshold: float = 70


class ObjectivesOut(BaseModel):
    objectives: list[str]


class _QcmQ(BaseModel):
    type: QuestionType = QuestionType.mcq
    text: str
    options: list[str]
    correct: list[int]
    explanation: str = ""
    difficulty: str = "moyen"


class QcmOut(BaseModel):
    questions: list[_QcmQ]


class _CardOut(BaseModel):
    id: str
    title: str = ""
    essential: str = ""
    key_points: list[str] = Field(default_factory=list)
    how_to: list[str] = Field(default_factory=list)
    pitfalls: list[str] = Field(default_factory=list)
    example: str = ""
    action: str = ""
    keywords: list[str] = Field(default_factory=list)


class CardsOut(BaseModel):
    cards: list[_CardOut]


class _NoteItem(BaseModel):
    id: str
    notes: "_NotesOut"


class NotesOut(BaseModel):
    slides: list[_NoteItem]


class DocsOut(BaseModel):
    memo: list[MemoSection] = Field(default_factory=list)
    glossary: list[list[str]] = Field(default_factory=list)
    roadmap: list[RoadmapStep] = Field(default_factory=list)


def _dump(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=1)


def _layout_problems(layout: Layout, s: _SlideOut) -> list[str]:
    p = []
    if layout == Layout.matrix and len(s.quadrants) != 4:
        p.append(f"{s.id} : une matrice doit avoir exactement 4 quadrants")
    if layout in (Layout.process, Layout.timeline) and not 3 <= len(s.items) <= 6:
        p.append(f"{s.id} : {layout.value} attend 3 à 6 éléments dans items")
    if layout == Layout.table and (len(s.table) < 2 or len({len(r) for r in s.table}) != 1):
        p.append(f"{s.id} : le tableau doit avoir un en-tête, au moins une ligne et des lignes de même longueur")
    if layout == Layout.quiz and s.options and (not s.correct or max(s.correct) >= len(s.options)):
        p.append(f"{s.id} : quiz sans bonne réponse valide (correct)")
    if layout == Layout.two_columns and len(s.columns) != 2:
        p.append(f"{s.id} : two_columns attend exactement 2 colonnes")
    if not s.notes.script:
        p.append(f"{s.id} : notes.script manquant")
    return p


class LLMGenerator:
    name = "llm"

    def __init__(self, provider: LLMProvider, tracker: UsageTracker, params: GenerationParams,
                 organisation: str = "Mind Impact", slogan: str = "", banned: Optional[list[str]] = None,
                 max_retries: int = 2):
        self.provider, self.tracker, self.params = provider, tracker, params
        self.rules = RulesGenerator()
        self.org, self.slogan, self.banned = organisation, slogan, banned or []
        self.max_retries = max_retries

    def _system(self, course: Course) -> str:
        i = course.inputs
        return prompts.render("system", organisation=self.org, slogan=self.slogan, tone=i.tone, level=i.level,
                              difficulty=i.difficulty, banned=self.banned)

    def _call(self, course, stage, prompt, schema, check=None):
        return call_validated(self.provider, self.tracker, stage, self._system(course), prompt, schema,
                              self.params, self.max_retries, check)

    # ------------------------------------------------------------ objectifs proposés
    def propose_objectives(self, course: Course) -> list[str]:
        i = course.inputs
        n = 3 if i.duration_hours <= 4 else 4 if i.duration_hours <= 7 else 5
        prompt = prompts.render("objectives", title=i.title, audience=i.audience, hours=i.duration_hours, level=i.level,
                                sector=i.sector, context=i.context, n=n, outline=i.source_outline[:30],
                                source=i.source_text[:8000])

        def check(out: ObjectivesOut):
            return [] if 2 <= len(out.objectives) <= 6 else ["objectives doit contenir 2 à 6 objectifs"]

        out: ObjectivesOut = self._call(course, "objectifs", prompt, ObjectivesOut, check)
        return [o.strip() for o in out.objectives if o.strip()]

    # ------------------------------------------------------------ plan
    def enrich_plan(self, course: Course) -> None:
        self.rules.enrich_plan(course)  # socle déterministe
        arch = [{"id": s.id, "kind": s.kind, "session": s.session_id, "duration_min": s.duration_min,
                 "objective_ids": s.objective_ids, "methods": s.methods, "title_provisoire": s.title}
                for s in course.sequences]
        objs = [o.model_dump(include={"id", "text", "bloom_label", "criterion"}) for o in course.objectives]
        prompt = prompts.render("plan", inputs=_dump(course.inputs.model_dump(mode="json", exclude={"source_text"})),
                                architecture=_dump(arch), objectives=_dump(objs),
                                source=course.inputs.source_text[:12000], source_mode=course.inputs.source_mode.value)
        ids_o = {o.id for o in course.objectives}
        ids_s = {s.id for s in course.sequences}

        def check(out: PlanOut):
            p = []
            if {o.id for o in out.objectives} != ids_o:
                p.append(f"objectives doit contenir exactement {sorted(ids_o)}")
            if {s.id for s in out.sequences} != ids_s:
                p.append(f"sequences doit contenir exactement {sorted(ids_s)}")
            return p

        out: PlanOut = self._call(course, "plan", prompt, PlanOut, check)
        a = course.analysis
        a.summary = out.analysis.summary or a.summary
        a.stakes = out.analysis.stakes or a.stakes
        a.audience_profile = out.analysis.audience_profile or a.audience_profile
        a.prerequisites = out.analysis.prerequisites or a.prerequisites
        a.vigilance = list(dict.fromkeys(a.vigilance + out.analysis.vigilance))
        for oo in out.objectives:
            o = course.objective(oo.id)
            o.text = oo.text or o.text
            o.operational = oo.operational or o.operational
            o.criterion = oo.criterion or o.criterion
            o.competency = oo.competency or o.competency
        for so in out.sequences:
            s = course.sequence(so.id)
            if s.kind == "core":
                s.title = so.title or s.title
            if so.key_messages:
                s.key_messages = so.key_messages
        self.rules._program(course)
        p = course.program
        p.context = out.program.context or p.context
        p.general_objectives = out.program.general_objectives or p.general_objectives
        p.competencies = out.program.competencies or p.competencies
        p.expected_results = out.program.expected_results or p.expected_results
        p.resources = list(dict.fromkeys(p.resources + out.program.resources))

    # ------------------------------------------------------------ activités
    def fill_activities(self, course: Course, seq: Sequence) -> None:
        self.rules.fill_activities(course, seq)
        acts = [a for a in course.activities if a.sequence_id == seq.id]
        cases = [c for c in course.cases if c.sequence_id == seq.id]
        if not acts and not cases:
            return
        skeleton = {"activities": [{"id": a.id, "modalite": a.modality.value, "duree_min": a.duration_min,
                                    "cas_lie": a.case_id} for a in acts],
                    "cases": [{"id": c.id, "type": c.kind, "duree_min": c.duration_min,
                               "usage": "joué en session" if c.in_session else "banque complémentaire (alternative ou entraînement)"}
                              for c in cases]}
        i = course.inputs
        prompt = prompts.render("activities", title=i.title, audience=i.audience, sector=i.sector,
                                participants=i.participants, modality=i.modality.value, context=i.context,
                                seq=seq, objectives=[course.objective(o) for o in seq.objective_ids],
                                skeleton=_dump(skeleton))
        want_a, want_c = {a.id for a in acts}, {c.id for c in cases}

        def check(out: ActivitiesOut):
            p = []
            if {a.id for a in out.activities} != want_a:
                p.append(f"activities doit contenir exactement {sorted(want_a)}")
            if {c.id for c in out.cases} != want_c:
                p.append(f"cases doit contenir exactement {sorted(want_c)}")
            return p

        out: ActivitiesOut = self._call(course, f"activites:{seq.id}", prompt, ActivitiesOut, check)
        for ao in out.activities:
            a = course.activity(ao.id)
            for k, v in ao.model_dump(exclude={"id"}).items():
                if v:
                    setattr(a, k, v)
        for co in out.cases:
            c = course.case(co.id)
            for k, v in co.model_dump(exclude={"id", "facilitator"}).items():
                if v:
                    setattr(c, k, v if k != "levels" else [CaseLevel(**x) for x in v])
            # rôle de l'animateur : l'IA complète le socle méthodologique sans l'effacer
            base = c.facilitator.model_dump()
            for k, v in co.facilitator.model_dump().items():
                if v:
                    base[k] = v
            c.facilitator = FacilitatorGuide(**base)
            c.fictitious = True

    # ------------------------------------------------------------ diapositives
    def fill_slides(self, course: Course, seq: Sequence, only_ids: Optional[list[str]] = None) -> None:
        targets = [s for s in course.slides if s.sequence_id == seq.id and (not only_ids or s.id in only_ids)]
        if not targets:
            return
        if all(s.imported for s in targets):
            return self._fill_imported_notes(course, seq, targets)
        self.rules.fill_slides(course, seq, only_ids)  # socle : cover, agenda, etc.
        skeleton = [{"id": s.id, "layout": s.layout.value, "minutes": s.duration_min,
                     "activite": s.activity_id, "titre_actuel": s.title} for s in targets]
        acts = [course.activity(s.activity_id).model_dump(include={"id", "title", "instruction", "steps", "duration_min"})
                for s in targets if s.activity_id and course.activity(s.activity_id)]
        previous = [s.title for s in course.slides if s.sequence_id != seq.id and s.title][:60]
        i = course.inputs
        prompt = prompts.render("slides", title=i.title, audience=i.audience, sector=i.sector,
                                visual_style=i.visual_style, seq=seq,
                                objectives=[course.objective(o) for o in seq.objective_ids if course.objective(o)],
                                activities=_dump(acts), skeleton=_dump(skeleton), previous_titles=previous)
        by_id = {s.id: s for s in targets}

        def check(out: SlidesOut):
            p = []
            if [s.id for s in out.slides] != [s.id for s in targets]:
                p.append(f"slides doit contenir exactement, dans cet ordre : {[s.id for s in targets]}")
                return p
            for so in out.slides:
                p += _layout_problems(by_id[so.id].layout, so)
            return p

        out: SlidesOut = self._call(course, f"diapositives:{seq.id}", prompt, SlidesOut, check)
        for so in out.slides:
            s = by_id[so.id]
            keep_timing = s.duration_min
            data = so.model_dump(exclude={"id", "notes"})
            for k, v in data.items():
                if v not in (None, "", [], {}):
                    setattr(s, k, v)
            s.quadrants = [Quadrant(**q) if isinstance(q, dict) else q for q in s.quadrants]
            s.notes = TrainerNotes(**so.notes.model_dump(), timing_min=keep_timing)
            s.needs_review = s.nature == ContentNature.fait

    def _fill_imported_notes(self, course: Course, seq: Sequence, targets) -> None:
        originals = {s.id: s.notes.script for s in targets}
        self.rules.fill_slides(course, seq, [s.id for s in targets])
        acts = [a.model_dump(include={"id", "title", "instruction", "duration_min"})
                for a in course.activities if a.sequence_id == seq.id]
        slides = [{"id": s.id, "numero": s.number, "titre": s.title, "contenu": s.items[:10],
                   "notes_existantes": originals.get(s.id, ""), "minutes": s.duration_min} for s in targets]
        i = course.inputs
        prompt = prompts.render("notes", title=i.title, audience=i.audience, seq=seq,
                                objectives=[course.objective(o) for o in seq.objective_ids if course.objective(o)],
                                activities=_dump(acts), slides=_dump(slides))
        want = [s.id for s in targets]

        def check(out: NotesOut):
            return [] if [x.id for x in out.slides] == want else [f"slides doit contenir exactement, dans l'ordre : {want}"]

        out: NotesOut = self._call(course, f"diapositives:{seq.id}", prompt, NotesOut, check)
        by_id = {s.id: s for s in targets}
        for it in out.slides:
            s = by_id[it.id]
            s.notes = TrainerNotes(**it.notes.model_dump(), timing_min=s.duration_min)

    # ------------------------------------------------------------ QCM de validation
    def fill_qcm(self, course: Course) -> None:
        dist = qcm_distribution(course)
        i = course.inputs
        gloss = course.documents.glossary
        all_q: list[Question] = []
        for o in course.objectives:
            n = dist.get(o.id, 0)
            if not n:
                continue
            msgs = [m for sq in course.sequences if o.id in sq.objective_ids for m in sq.key_messages]
            synth = [it for s in course.slides if o.id in s.objective_ids and s.layout in (Layout.synthesis, Layout.process,
                     Layout.bullets, Layout.two_columns) for it in (s.items or [x for col in s.columns for x in col])][:25]
            prompt = prompts.render("qcm", title=i.title, audience=i.audience, level=i.level, o=o, n=n,
                                    key_messages=msgs, slide_points=synth, glossary=gloss,
                                    previous=[q.text for q in all_q][-40:])

            def check(out: QcmOut, n=n):
                p = []
                if len(out.questions) != n:
                    p.append(f"questions doit contenir exactement {n} questions (reçu {len(out.questions)})")
                for q in out.questions:
                    if q.type not in (QuestionType.mcq, QuestionType.multi, QuestionType.true_false):
                        p.append(f"« {q.text[:40]} » : type qcm, qcm_multiple ou vrai_faux uniquement")
                    if not q.options or not q.correct or max(q.correct) >= len(q.options) or min(q.correct) < 0:
                        p.append(f"« {q.text[:40]} » : options/correct invalides")
                    if q.type == QuestionType.mcq and (len(q.options) != 4 or len(q.correct) != 1):
                        p.append(f"« {q.text[:40]} » : un qcm a 4 options et une seule bonne réponse")
                return p

            out: QcmOut = self._call(course, f"qcm:{o.id}", prompt, QcmOut, check)
            all_q += [Question(id="", objective_id=o.id, category=o.competency or o.text, **q.model_dump())
                      for q in out.questions]
        course.evaluations = [e for e in course.evaluations if e.kind != EvalKind.qcm]
        course.evaluations.append(build_qcm_evaluation(course, all_q))

    # ------------------------------------------------------------ fiches mémo (site)
    def fill_cards(self, course: Course) -> None:
        self.rules.fill_cards(course)
        cards = course.documents.cards
        if not cards:
            return
        i = course.inputs
        groups = []
        for c in cards:
            seqs = [course.sequence(x) for x in c.sequence_ids if course.sequence(x)]
            pts = [it for s in course.slides if s.sequence_id in c.sequence_ids for it in s.items][:30]
            groups.append({"id": c.id, "titre": c.title, "objectifs": [course.objective(o).text for o in c.objective_ids
                                                                       if course.objective(o)],
                           "messages_cles": [m for s in seqs for m in s.key_messages], "contenus_diapositives": pts})
        prompt = prompts.render("cards", title=i.title, audience=i.audience, groups=_dump(groups))
        want = [c.id for c in cards]

        def check(out: CardsOut):
            return [] if [c.id for c in out.cards] == want else [f"cards doit contenir exactement, dans l'ordre : {want}"]

        out: CardsOut = self._call(course, "fiches", prompt, CardsOut, check)
        by_id = {c.id: c for c in cards}
        for co in out.cards:
            c = by_id[co.id]
            for k, v in co.model_dump(exclude={"id"}).items():
                if v:
                    setattr(c, k, v)

    # ------------------------------------------------------------ évaluations
    def fill_evaluations(self, course: Course) -> None:
        self.rules.fill_evaluations(course)
        i = course.inputs
        msgs = [m for s in course.sequences if s.kind == "core" for m in s.key_messages]
        prompt = prompts.render("evaluations", title=i.title, audience=i.audience, level=i.level,
                                objectives=course.objectives, key_messages=msgs)
        ids = {o.id for o in course.objectives}

        def check(out: EvalOut):
            p = []
            covered = {q.objective_id for q in out.final}
            if not ids <= covered:
                p.append(f"final doit couvrir tous les objectifs {sorted(ids)} (manquants : {sorted(ids - covered)})")
            for q in out.final + out.diagnostic:
                if q.type in (QuestionType.mcq, QuestionType.multi, QuestionType.true_false):
                    if not q.options or not q.correct or max(q.correct) >= len(q.options):
                        p.append(f"question « {q.text[:40]} » : options/correct invalides")
            return p

        out: EvalOut = self._call(course, "evaluations", prompt, EvalOut, check)
        diag = course.evaluation(EvalKind.diagnostic)
        base = standard.diagnostic_base(course)
        diag.questions = base + [Question(id=f"DG{len(base) + k}", **q.model_dump(), category="Connaissances")
                                 for k, q in enumerate(out.diagnostic, start=1)]
        final = course.evaluation(EvalKind.final)
        final.questions = [Question(id=f"F{k}", **q.model_dump()) for k, q in enumerate(out.final, start=1)]
        final.pass_threshold = out.pass_threshold or 70
        if out.grading:
            final.grading = out.grading
        final.duration_min = max(15, min(45, len(final.questions) * 2))
        final.instructions = f"Répondez individuellement. Durée : {final.duration_min} minutes."
        # formative reconstruite à partir des quiz des diapositives
        course.evaluations = [e for e in course.evaluations if e.kind != EvalKind.formative]
        course.evaluations.insert(1, build_formative(course))

    # ------------------------------------------------------------ documents
    def fill_documents(self, course: Course) -> None:
        self.rules.fill_documents(course)
        i = course.inputs
        prompt = prompts.render("documents", title=i.title, audience=i.audience,
                                sequences=[s for s in course.sequences if s.kind == "core"],
                                concepts=[c for c in i.tools_concepts if c.strip()])
        out: DocsOut = self._call(course, "documents", prompt, DocsOut)
        d = course.documents
        d.memo = out.memo or d.memo
        d.glossary = [g[:2] for g in out.glossary if len(g) >= 2] or d.glossary
        d.roadmap = out.roadmap or d.roadmap


NotesOut.model_rebuild()
