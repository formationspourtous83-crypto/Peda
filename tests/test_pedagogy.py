import pytest

from studio.models import Course, Layout, Modality, TrainingInput
from studio.pedagogy.analysis import analyse, missing_questions
from studio.pedagogy.architect import build_architecture, schedule
from studio.pedagogy.methods import select_methods
from studio.pedagogy.objectives import build_objectives, classify
from studio.pedagogy.scenario import build_scenario


def plan(inp):
    c = Course(inputs=inp)
    c.objectives, _ = build_objectives(inp.objectives)
    c.analysis = analyse(inp)
    build_architecture(c, [m.name for m in select_methods(inp, c.analysis, c.objectives)])
    build_scenario(c)
    return c


def test_bloom_classification():
    assert classify("Rédiger un compte rendu")[1] == 3
    assert classify("Analyser les causes")[1] == 4
    assert classify("Concevoir un plan")[1] == 6
    assert classify("Vérifier la fiabilité")[1] == 5


def test_vague_verbs_are_reformulated():
    objs, corr = build_objectives(["Comprendre les enjeux du RGPD",
                                   "Les participants seront capables de connaître les outils"])
    assert objs[0].text.startswith("Expliquer") and objs[0].bloom_level == 2
    assert objs[1].text.startswith("Identifier")
    assert len(corr) == 2 and all(o.criterion for o in objs)


def test_missing_info_questions():
    qs = missing_questions(TrainingInput())
    assert {q.field for q in qs if q.blocking} >= {"title", "objectives", "audience"}
    ok = missing_questions(TrainingInput(title="Négocier", objectives=["Conduire une négociation"], audience="commerciaux",
                                         duration_hours=7, slides_target=30))
    assert not [q for q in ok if q.blocking]


def test_incoherent_slide_count_is_questioned():
    qs = missing_questions(TrainingInput(title="X formation", objectives=["Rédiger"], audience="a b", duration_hours=1, slides_target=60))
    assert any(q.field == "slides_target" for q in qs)


@pytest.mark.parametrize("hours,days,slides,modality", [(3.5, 0.5, 15, Modality.presentiel), (7, 1, 30, Modality.presentiel),
                                                         (14, 2, 45, Modality.hybride), (21, 3, 60, Modality.presentiel),
                                                         (6, 1, 25, Modality.distanciel)])
def test_architecture_respects_duration_and_budget(inputs, hours, days, slides, modality):
    inputs.duration_hours, inputs.days, inputs.slides_target, inputs.modality = hours, days, slides, modality
    c = plan(inputs)
    total = sum(s.duration_min for s in c.sequences) + sum(x.break_min for x in c.sessions)
    assert total == round(hours * 60)
    for sess in c.sessions:  # chaque session est exactement remplie
        assert sum(s.duration_min for s in c.sequences if s.session_id == sess.id) == sess.duration_min - sess.break_min
    assert abs(len(c.slides) - slides) / slides <= 0.25
    assert c.sequences[0].kind == "opening" and c.sequences[-1].kind == "closing"
    assert all(s.duration_min > 0 for s in c.sequences)


def test_scenario_links_are_consistent(inputs):
    c = plan(inputs)
    for s in c.slides:
        if s.layout in (Layout.exercise, Layout.roleplay, Layout.case):
            assert c.activity(s.activity_id)
    for a in c.activities:
        assert a.objective_ids and c.sequence(a.sequence_id)
        if a.case_id:
            assert c.case(a.case_id)
    assert len({s.layout for s in c.slides}) >= 8
    assert [s.number for s in c.slides] == list(range(1, len(c.slides) + 1))
    assert schedule(c)[0]["start"] == "09:00"


def test_imposed_method_is_kept(inputs):
    inputs.imposed_methods = ["Classe inversée", "Méthode des 6 chapeaux"]
    c = Course(inputs=inputs)
    c.objectives, _ = build_objectives(inputs.objectives)
    c.analysis = analyse(inputs)
    names = {m.name: m for m in select_methods(inputs, c.analysis, c.objectives)}
    assert names["Méthode des 6 chapeaux"].imposed
