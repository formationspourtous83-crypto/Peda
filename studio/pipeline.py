"""Orchestrateur : étapes, progression, reprise après erreur, régénération partielle.

Phase 1 « plan »      : analyse → objectifs → programme → scénario   (puis validation humaine)
Phase 2 « production » : activités et cas → diapositives et notes → évaluations → documents → qualité
Phase 3 « export »     : livrables et ZIP

Chaque unité de travail terminée est enregistrée dans `course.meta.completed_stages`
et le projet est sauvegardé : une erreur (réseau, budget) n'efface rien et la
relance reprend là où elle s'était arrêtée.
"""
from __future__ import annotations

import threading
import traceback
from dataclasses import dataclass, field
from typing import Callable, Optional

from studio import config
from studio.ai.base import AIError, GenerationParams, UsageTracker
from studio.ai.providers import make_provider
from studio.content.llm import LLMGenerator
from studio.content.rules import RulesGenerator, build_formative
from studio.models import Course, EvalKind, Project, TrainingInput
from studio.pedagogy.analysis import analyse, missing_questions
from studio.pedagogy.architect import build_architecture
from studio.pedagogy.methods import select_methods
from studio.pedagogy.objectives import build_objectives
from studio.pedagogy.scenario import build_scenario
from studio.projects import store
from studio.quality.checker import run_quality
from studio.render.exporter import export_all
from studio.render.template import load_template

STAGES = [
    ("analyse", "Analyse du besoin"),
    ("objectifs", "Objectifs pédagogiques"),
    ("programme", "Programme"),
    ("scenario", "Scénario pédagogique"),
    ("activites", "Activités et cas pratiques"),
    ("diapositives", "Diapositives et notes formateur"),
    ("evaluations", "Évaluations"),
    ("documents", "Documents complémentaires et fiches mémo"),
    ("qcm", "QCM de validation des compétences"),
    ("qualite", "Contrôle qualité"),
    ("export", "Export des livrables"),
]
PLAN_STAGES = ["analyse", "objectifs", "programme", "scenario"]
PRODUCE_STAGES = ["activites", "diapositives", "evaluations", "documents", "qcm", "qualite"]


@dataclass
class Progress:
    project_id: str
    stages: dict = field(default_factory=lambda: {k: "pending" for k, _ in STAGES})
    current: str = ""
    detail: str = ""
    running: bool = False
    error: str = ""
    log: list = field(default_factory=list)
    cost_usd: float = 0.0
    result: dict = field(default_factory=dict)

    def as_dict(self) -> dict:
        return {"project_id": self.project_id, "running": self.running, "error": self.error, "current": self.current,
                "detail": self.detail, "cost_usd": round(self.cost_usd, 4), "log": self.log[-40:],
                "result": self.result,
                "stages": [{"key": k, "label": lbl, "status": self.stages[k]} for k, lbl in STAGES]}


class Pipeline:
    def __init__(self, project: Project, progress: Optional[Progress] = None, generator=None,
                 settings: Optional[config.Settings] = None):
        self.p = project
        self.s = settings or config.load_settings()
        self.progress = progress or Progress(project.id)
        self.tpl = load_template(project.template or self.s.default_template)
        self.tracker = UsageTracker(prices=self.s.ai.prices, budget_usd=self.s.ai.budget_usd_per_project,
                                    log_path=store.log_path(project.id))
        self._gen = generator

    @property
    def gen(self):
        """Moteur de contenu, créé à la première utilisation : l'export et le contrôle qualité
        d'un projet produit par IA restent possibles sans clé configurée."""
        if self._gen is None:
            self._gen = self._make_generator()
        self.p.course.meta.generator = self._gen.name
        return self._gen

    # ------------------------------------------------------------ outillage
    def _make_generator(self):
        mode = self.p.generator
        if mode == "rules":
            return RulesGenerator()
        provider = None
        try:
            provider = make_provider(self.s.ai)
        except AIError as e:
            if mode == "llm":
                raise
            self._log(f"IA indisponible ({e}) : mode hors ligne.")
        if provider is None:
            if mode == "llm":
                raise AIError("Aucun fournisseur d'IA configuré (Réglages).")
            return RulesGenerator()
        self.p.course.meta.provider, self.p.course.meta.model = provider.name, provider.model
        return LLMGenerator(provider, self.tracker,
                            GenerationParams(max_tokens=self.s.ai.max_tokens, effort=self.s.ai.effort),
                            organisation=self.tpl.organisation, slogan=self.tpl.slogan, banned=self.tpl.banned,
                            max_retries=self.s.ai.max_retries)

    def _log(self, msg: str):
        self.progress.log.append(msg)

    def _stage(self, key: str, status: str, detail: str = ""):
        self.progress.stages[key] = status
        if status == "running":
            self.progress.current = key
        if detail:
            self.progress.detail = detail
            self._log(detail)

    def _done(self, unit: str):
        m = self.p.course.meta
        if unit not in m.completed_stages:
            m.completed_stages.append(unit)
        self.progress.cost_usd = self.tracker.cost_usd
        store.save(self.p)

    def _is_done(self, unit: str) -> bool:
        return unit in self.p.course.meta.completed_stages

    @property
    def course(self) -> Course:
        return self.p.course

    def _flush_usage(self):
        m = self.course.meta
        m.input_tokens += self.tracker.input_tokens
        m.output_tokens += self.tracker.output_tokens
        m.cost_usd = round(m.cost_usd + self.tracker.cost_usd, 4)
        self.tracker.input_tokens = self.tracker.output_tokens = 0
        self.tracker.cost_usd = 0.0
        store.save(self.p)

    def _guard(self, fn: Callable):
        self.progress.running, self.progress.error = True, ""
        try:
            return fn()
        except Exception as e:  # noqa: BLE001 - toute erreur est remontée à l'interface
            self.progress.error = str(e) if isinstance(e, AIError) else f"{type(e).__name__} : {e}"
            self._log("Erreur : " + self.progress.error)
            if not isinstance(e, AIError):
                self._log(traceback.format_exc(limit=3))
            if self.progress.current:
                self.progress.stages[self.progress.current] = "error"
            store.save(self.p)
            raise
        finally:
            self._flush_usage()
            self.progress.running = False

    # ------------------------------------------------------------ phase 1 : plan
    def plan(self, force: bool = True) -> Course:
        return self._guard(lambda: self._plan(force))

    def _plan(self, force: bool) -> Course:
        c = self.course
        blocking = [q for q in missing_questions(c.inputs) if q.blocking]
        if blocking:
            raise AIError("Informations manquantes : " + " ; ".join(q.question for q in blocking))
        if c.inputs.source_mode.value == "pptx" and not c.imported_deck:
            raise AIError("Mode « PowerPoint existant » : aucun support importé dans ce projet.")
        if force:
            c.meta.completed_stages = []
        if not [o for o in c.inputs.objectives if o.strip()]:
            self._stage("analyse", "running", f"Proposition d'objectifs opérationnels ({self.gen.name})")
            c.inputs.objectives = self.gen.propose_objectives(c)
            c.inputs.auto_objectives = True
            self._log(f"{len(c.inputs.objectives)} objectifs proposés : à valider à l'étape Programme.")
        self._stage("analyse", "running", "Analyse du besoin et du public")
        c.analysis = analyse(c.inputs)
        self._stage("analyse", "done")
        self._stage("objectifs", "running", "Structuration des objectifs (taxonomie de Bloom)")
        c.objectives, corrections = build_objectives(c.inputs.objectives)
        for x in corrections:
            self._log(x)
        self._stage("objectifs", "done")
        self._stage("programme", "running", "Choix des méthodes et architecture des séquences")
        methods = select_methods(c.inputs, c.analysis, c.objectives)
        c.program.methods = methods
        build_architecture(c, [m.name for m in methods])
        self._stage("programme", "running", f"Rédaction du programme ({self.gen.name})")
        self.gen.enrich_plan(c)
        c.program.methods = methods
        self._stage("programme", "done")
        self._stage("scenario", "running", "Scénario pédagogique : activités, cas, diapositives")
        build_scenario(c)
        self._stage("scenario", "done", f"{len(c.sequences)} séquences, {len(c.slides)} diapositives"
                                        f"{' (support fourni)' if c.imported_deck else ''}, "
                                        f"{len(c.activities)} activités, {len(c.cases)} cas pratiques")
        self.p.status = "programme"
        for k in PLAN_STAGES:
            self._done(k)
        return c

    # ------------------------------------------------------------ phase 2 : production
    def produce(self) -> Course:
        return self._guard(self._produce)

    def _produce(self) -> Course:
        c = self.course
        if not c.sequences:
            self._plan(True)
        for k in PLAN_STAGES:
            self.progress.stages[k] = "done"
        self._stage("activites", "running", "Rédaction des activités et des cas pratiques")
        for seq in c.sequences:
            unit = f"activites:{seq.id}"
            if self._is_done(unit):
                continue
            self.progress.detail = f"Activités : {seq.title}"
            self.gen.fill_activities(c, seq)
            self._done(unit)
        self._stage("activites", "done")
        self._stage("diapositives", "running", "Rédaction des diapositives et des notes formateur")
        for seq in c.sequences:
            unit = f"diapositives:{seq.id}"
            if self._is_done(unit):
                continue
            self.progress.detail = f"Diapositives : {seq.title}"
            self.gen.fill_slides(c, seq)
            self._done(unit)
        self._stage("diapositives", "done")
        if not self._is_done("evaluations"):
            self._stage("evaluations", "running", "Évaluations diagnostique, formative, finale et à chaud")
            self.gen.fill_evaluations(c)
            self._done("evaluations")
        self._stage("evaluations", "done")
        if not self._is_done("documents"):
            self._stage("documents", "running", "Fiche mémo, glossaire, feuille de route")
            self.gen.fill_documents(c)
            self._done("documents")
        self._stage("documents", "running", "Fiches mémo du site participant")
        if not self._is_done("fiches"):
            self.gen.fill_cards(c)
            self._done("fiches")
        self._stage("documents", "done")
        self._stage("qcm", "running", f"QCM de validation ({len(c.objectives)} objectifs)")
        if not self._is_done("qcm"):
            self.gen.fill_qcm(c)
            self._done("qcm")
        self._stage("qcm", "done", f"QCM : {len(c.evaluation(EvalKind.qcm).questions)} questions")
        self.quality()
        self.p.status = "produit"
        store.save(self.p)
        return c

    def quality(self):
        self._stage("qualite", "running", "Contrôle qualité automatique")
        self.course.quality = run_quality(self.course, banned=self.tpl.banned)
        self._stage("qualite", "done", f"Score qualité : {self.course.quality.score:g}/100")
        self._done("qualite")
        return self.course.quality

    # ------------------------------------------------------------ phase 3 : export
    def export(self) -> dict:
        def run():
            self._stage("export", "running", "Génération des fichiers PPTX, DOCX, PDF, XLSX")
            if not self.course.quality:
                self.quality()
            res = export_all(self.course, self.tpl, store.export_dir(self.p.id), self.p.name,
                             progress=lambda m: setattr(self.progress, "detail", f"Export : {m}"),
                             source_file=store.source_path(self.p.id, self.course.inputs.source_file))
            self.progress.result = res
            for w in res["warnings"]:
                self._log(w)
            self._stage("export", "done", f"{len(res['files'])} fichiers générés")
            self.p.status = "exporté"
            store.save(self.p)
            return res
        return self._guard(run)

    def run_all(self) -> dict:
        self.plan()
        self.produce()
        return self.export()

    # ------------------------------------------------------------ régénération partielle
    def regenerate_slides(self, slide_ids: list[str]) -> list[str]:
        def run():
            c = self.course
            store.snapshot(self.p, f"Avant régénération des diapositives {', '.join(slide_ids)}")
            by_seq: dict[str, list[str]] = {}
            for sid in slide_ids:
                s = c.slide(sid)
                if not s:
                    raise ValueError(f"Diapositive inconnue : {sid}")
                by_seq.setdefault(s.sequence_id, []).append(sid)
            self._stage("diapositives", "running", f"Régénération de {len(slide_ids)} diapositive(s)")
            for seq_id, ids in by_seq.items():
                self.gen.fill_slides(c, c.sequence(seq_id), only_ids=ids)
            self._rebuild_formative()
            self._stage("diapositives", "done")
            self.quality()
            return slide_ids
        return self._guard(run)

    def regenerate_sequence_activities(self, seq_id: str):
        def run():
            c = self.course
            seq = c.sequence(seq_id)
            if not seq:
                raise ValueError(f"Séquence inconnue : {seq_id}")
            store.snapshot(self.p, f"Avant régénération des activités de {seq_id}")
            self._stage("activites", "running", f"Régénération des activités de {seq.title}")
            self.gen.fill_activities(c, seq)
            # les diapositives de lancement reprennent la nouvelle consigne
            ids = [s.id for s in c.slides if s.sequence_id == seq_id and s.activity_id]
            if ids:
                self.gen.fill_slides(c, seq, only_ids=ids)
            self._rebuild_formative()
            self._stage("activites", "done")
            self.quality()
        return self._guard(run)

    def regenerate_evaluations(self):
        def run():
            store.snapshot(self.p, "Avant régénération des évaluations")
            self._stage("evaluations", "running", "Régénération des évaluations")
            self.gen.fill_evaluations(self.course)
            self._stage("evaluations", "done")
            self.quality()
        return self._guard(run)

    def regenerate_program(self):
        def run():
            store.snapshot(self.p, "Avant régénération du programme")
            self._stage("programme", "running", "Régénération du programme")
            methods = self.course.program.methods
            self.gen.enrich_plan(self.course)
            self.course.program.methods = methods
            self._stage("programme", "done")
            self.quality()
        return self._guard(run)

    def regenerate_documents(self):
        def run():
            store.snapshot(self.p, "Avant régénération des documents")
            self._stage("documents", "running", "Régénération des documents complémentaires")
            self.gen.fill_documents(self.course)
            self._stage("documents", "done")
            self.quality()
        return self._guard(run)

    def regenerate_qcm(self):
        def run():
            store.snapshot(self.p, "Avant régénération du QCM")
            self._stage("qcm", "running", "Régénération du QCM de validation")
            self.gen.fill_qcm(self.course)
            self._stage("qcm", "done")
            self.quality()
        return self._guard(run)

    def regenerate_cases(self, sequence_id: str = ""):
        def run():
            c = self.course
            store.snapshot(self.p, "Avant régénération des cas pratiques")
            seqs = [s for s in c.sequences if s.kind == "core" and (not sequence_id or s.id == sequence_id)]
            for seq in seqs:
                self._stage("activites", "running", f"Cas pratiques : {seq.title}")
                self.gen.fill_activities(c, seq)
            self._stage("activites", "done")
            self.quality()
        return self._guard(run)

    def regenerate_cards(self):
        def run():
            store.snapshot(self.p, "Avant régénération des fiches mémo")
            self._stage("documents", "running", "Régénération des fiches mémo")
            self.gen.fill_cards(self.course)
            self._stage("documents", "done")
            self.quality()
        return self._guard(run)

    def _rebuild_formative(self):
        c = self.course
        c.evaluations = [e for e in c.evaluations if e.kind != EvalKind.formative]
        c.evaluations.insert(min(1, len(c.evaluations)), build_formative(c))


# ------------------------------------------------------------------ exécution en arrière-plan
_jobs: dict[str, Progress] = {}
_threads: dict[str, threading.Thread] = {}


def get_progress(pid: str) -> Optional[Progress]:
    return _jobs.get(pid)


def is_running(pid: str) -> bool:
    t = _threads.get(pid)
    return bool(t and t.is_alive())


def start_job(pid: str, action: str, **kwargs) -> Progress:
    """Lance une action du pipeline dans un fil d'exécution. Un seul travail par projet."""
    if is_running(pid):
        raise RuntimeError("Un traitement est déjà en cours sur ce projet.")
    prev = _jobs.get(pid)
    prog = Progress(pid)
    if prev and action not in ("plan", "all"):
        prog.stages = dict(prev.stages)
    _jobs[pid] = prog

    def target():
        try:
            project = store.load(pid)
            pl = Pipeline(project, prog)
            if action != "plan":
                done = set(project.course.meta.completed_stages)
                for k in PLAN_STAGES:
                    if k in done:
                        prog.stages[k] = "done"
            {"plan": pl.plan, "produce": pl.produce, "export": pl.export, "all": pl.run_all,
             "quality": pl.quality,
             "slides": lambda: pl.regenerate_slides(kwargs["slide_ids"]),
             "activities": lambda: pl.regenerate_sequence_activities(kwargs["sequence_id"]),
             "evaluations": pl.regenerate_evaluations, "program": pl.regenerate_program,
             "documents": pl.regenerate_documents, "qcm": pl.regenerate_qcm, "cards": pl.regenerate_cards,
             "cases": lambda: pl.regenerate_cases(kwargs.get("sequence_id", ""))}[action]()
        except Exception:  # noqa: BLE001 - l'erreur est déjà dans prog.error
            if not prog.error:
                prog.error = traceback.format_exc(limit=2)
        finally:
            prog.running = False

    prog.running = True
    th = threading.Thread(target=target, daemon=True)
    _threads[pid] = th
    th.start()
    return prog


def new_project_from_inputs(name: str, inputs: TrainingInput, generator: str = "auto",
                            template: str = "mind_impact") -> Project:
    p = store.create_project(name, inputs, template)
    p.generator = generator
    store.save(p)
    return p
