import json

import pytest

from studio.ai.base import AIError, GenerationParams, UsageTracker
from studio.content.llm import LLMGenerator
from studio.models import EvalKind, Layout
from studio.pipeline import Pipeline, new_project_from_inputs
from studio.projects import store


def test_offline_pipeline_end_to_end(inputs):
    p = new_project_from_inputs("Test", inputs, generator="rules")
    res = Pipeline(p).run_all()
    c = p.course
    assert c.quality and 0 < c.quality.score <= 100
    assert {e.kind for e in c.evaluations} == set(EvalKind)
    assert all(a.instruction and a.steps and a.success_criteria for a in c.activities)
    assert all(s.notes.script for s in c.slides)
    assert any("[À compléter]" in h for h in c.quality.human_validation)  # honnêteté du mode hors ligne
    assert res["zip"].endswith(".zip") and len(res["files"]) > 30
    assert store.load(p.id).status == "exporté"


def test_demo_runs_through_llm_path(demo_project):
    c = demo_project.course
    assert c.meta.generator == "llm"
    assert len(c.slides) == 20
    assert c.quality.score >= 90
    final = c.evaluation(EvalKind.final)
    assert {q.objective_id for q in final.questions} == {o.id for o in c.objectives}
    assert all(k.fictitious and "fictive" in k.company for k in c.cases)
    assert c.case("C2").solution
    quiz = next(s for s in c.slides if s.id == "S3-6")
    assert quiz.correct == [1]
    form = c.evaluation(EvalKind.formative)
    assert any(q.id == "Q-S3-6" for q in form.questions)


def test_partial_slide_regeneration_only_touches_targets(demo_project):
    p = demo_project
    before = {s.id: s.title for s in p.course.slides}
    pl = Pipeline(p, generator=__import__("studio.content.rules", fromlist=["RulesGenerator"]).RulesGenerator())
    pl.regenerate_slides(["S2-2"])
    after = {s.id: s.title for s in p.course.slides}
    assert after["S2-2"] != before["S2-2"]
    assert {k: v for k, v in after.items() if k != "S2-2"} == {k: v for k, v in before.items() if k != "S2-2"}
    assert p.versions and "S2-2" in p.versions[-1].label


def test_activity_and_evaluation_regeneration(demo_project):
    from studio.content.rules import RulesGenerator
    p = demo_project
    pl = Pipeline(p, generator=RulesGenerator())
    pl.regenerate_sequence_activities("S2")
    assert "[À compléter]" in p.course.activity("A1").instruction   # régénéré par le moteur hors ligne
    assert p.course.activity("A3").title.startswith("Étude de cas : la note")  # autre séquence intacte
    pl.regenerate_evaluations()
    assert p.course.evaluation(EvalKind.final).questions
    assert len(p.versions) == 2


class FailingOnce:
    """Fournisseur qui échoue sur les diapositives de S3 une seule fois."""
    name, model = "fake", "m"

    def __init__(self):
        from demo.demo_course import DemoProvider
        self.inner, self.failed, self.calls = DemoProvider(), False, []

    def complete(self, system, prompt, params):
        head = prompt.splitlines()[0]
        self.calls.append(head)
        if "diapositives" in head and "S3" in head and not self.failed:
            self.failed = True
            raise AIError("coupure réseau simulée")
        return self.inner.complete(system, prompt, params)


def test_resume_after_error_keeps_completed_work():
    from demo.demo_course import DEMO_INPUTS
    p = new_project_from_inputs("Reprise", DEMO_INPUTS, generator="llm")
    prov = FailingOnce()
    gen = LLMGenerator(prov, UsageTracker(prices={}), GenerationParams(), max_retries=0)
    pl = Pipeline(p, generator=gen)
    pl.plan()
    with pytest.raises(AIError):
        pl.produce()
    saved = store.load(p.id)
    assert "diapositives:S2" in saved.course.meta.completed_stages
    assert "diapositives:S3" not in saved.course.meta.completed_stages
    n = len(prov.calls)
    Pipeline(saved, generator=LLMGenerator(prov, UsageTracker(prices={}), GenerationParams())).produce()
    redone = prov.calls[n:]
    assert not any("activités" in h for h in redone)            # rien n'est refait
    assert not any("séquence S2" in h for h in redone)
    assert store.load(p.id).course.quality is not None


def test_blocking_missing_info_prevents_generation():
    from studio.models import TrainingInput
    p = new_project_from_inputs("Vide", TrainingInput(), generator="rules")
    with pytest.raises(AIError, match="Informations manquantes"):
        Pipeline(p).plan()


def test_llm_mode_without_provider_fails_clearly(inputs):
    p = new_project_from_inputs("x", inputs, generator="llm")
    with pytest.raises(AIError):
        Pipeline(p).plan()


def test_llm_project_can_be_exported_without_provider(demo_project):
    res = Pipeline(demo_project).export()   # démonstration produite par IA, aucune clé configurée
    assert res["files"]
