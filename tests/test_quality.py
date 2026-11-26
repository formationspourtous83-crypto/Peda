from studio.models import ContentNature
from studio.quality.checker import run_quality


def test_quality_detects_uncovered_objective(demo_project):
    c = demo_project.course
    c.activities = [a for a in c.activities if "O3" not in a.objective_ids or a.sequence_id == "S5"]
    for a in c.activities:
        if a.sequence_id == "S5":
            a.objective_ids = ["O1"]
    rep = run_quality(c)
    cov = next(x for x in rep.checks if x.code == "coverage")
    assert cov.status != "ok" and any("O3" in d for d in cov.details)


def test_banned_words_and_generic_phrases(demo_project):
    c = demo_project.course
    c.slides[5].items.append("Réfléchissez à cette question sans peur")
    rep = run_quality(c, banned=["peur"])
    w = next(x for x in rep.checks if x.code == "wording")
    assert w.status != "ok" and any("peur" in d for d in w.details)


def test_auto_corrections_are_traced(demo_project):
    c = demo_project.course
    c.cases[0].company = "Atelier Morel"
    c.slides[3].nature = ContentNature.fait
    c.slides[3].needs_review = False
    c.slides[2].items.append(c.slides[2].items[0])
    rep = run_quality(c)
    assert "fictive" in c.cases[0].company
    assert c.slides[3].needs_review
    assert len(rep.corrections) >= 3
    assert any("Vérifier les contenus factuels" in h for h in rep.human_validation)


def test_duration_and_slide_count_checks(demo_project):
    c = demo_project.course
    c.sequences[1].duration_min += 60
    rep = run_quality(c)
    assert next(x for x in rep.checks if x.code == "duration").status != "ok"
