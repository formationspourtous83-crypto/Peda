"""Trois points de départ (thème, programme PDF, PowerPoint) et nouveaux livrables."""
import io
import zipfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook
from pptx import Presentation

from studio.importers import pdf_program, pptx_deck
from studio.models import EvalKind, TrainingInput
from studio.pipeline import Pipeline, new_project_from_inputs
from studio.projects import store
from studio.render.exporter import FOLDERS, export_all
from studio.render.site_renderer import render_site_html
from studio.render.template import load_template


def _pdf_bytes() -> bytes:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate
    st = getSampleStyleSheet()
    buf = io.BytesIO()
    lines = [("Programme de formation", "Title"), ("Conduire des entretiens annuels efficaces", "Heading1"),
             ("Public visé : managers de proximité de PME", "BodyText"), ("Durée : 14 heures (2 jours), 8 participants", "BodyText"),
             ("Objectifs pédagogiques", "Heading2"), ("À l'issue de la formation, les participants seront capables de :", "BodyText"),
             ("- Préparer un entretien annuel à partir de faits observables", "BodyText"),
             ("- Conduire l'entretien en favorisant l'expression du collaborateur", "BodyText"),
             ("- Formuler des objectifs SMART partagés", "BodyText"),
             ("Programme détaillé", "Heading2"), ("1. Les enjeux de l'entretien annuel", "BodyText"),
             ("2. La préparation : bilan factuel, grille, convocation", "BodyText"), ("3. Les étapes de l'entretien", "BodyText"),
             ("Tarif : 1 400 € HT par participant", "BodyText"), ("Délai d'accès : 3 semaines", "BodyText")]
    SimpleDocTemplate(buf, pagesize=A4).build([Paragraph(t, st[s]) for t, s in lines])
    return buf.getvalue()


def _pptx_bytes(n=12) -> bytes:
    prs = Presentation()
    s = prs.slides.add_slide(prs.slide_layouts[0])
    s.shapes.title.text = "Prévenir les risques psychosociaux"
    s.placeholders[1].text = "Managers et RH de PME"
    s = prs.slides.add_slide(prs.slide_layouts[1])
    s.shapes.title.text = "Objectifs de la formation"
    s.placeholders[1].text_frame.text = "Identifier les facteurs de risques psychosociaux"
    s.placeholders[1].text_frame.add_paragraph().text = "Conduire un entretien de soutien avec un collaborateur"
    for i in range(n - 2):
        s = prs.slides.add_slide(prs.slide_layouts[1])
        s.shapes.title.text = f"Chapitre {i + 1}"
        s.placeholders[1].text_frame.text = f"Contenu du chapitre {i + 1}"
        if i == 0:
            s.notes_slide.notes_text_frame.text = "Note d'origine du formateur"
    buf = io.BytesIO()
    prs.save(buf)
    return buf.getvalue()


def test_pdf_program_parser():
    text = pdf_program.extract_text(_pdf_bytes())
    found = pdf_program.parse_program_text(text)
    assert found["title"] == "Conduire des entretiens annuels efficaces"
    assert len(found["objectives"]) == 3 and found["objectives"][0].startswith("Préparer")
    assert found["duration_hours"] == 14 and found["days"] == 2 and found["participants"] == 8
    assert "managers" in found["audience"]
    assert any("préparation" in o for o in found["outline"]) and found["title"] not in found["outline"]
    assert "1 400" in found["price"] and "3 semaines" in found["access_delay"]


def test_pdf_without_text_is_refused():
    from reportlab.pdfgen import canvas
    buf = io.BytesIO()
    canvas.Canvas(buf).save()
    with pytest.raises(ValueError, match="texte exploitable"):
        pdf_program.extract_text(buf.getvalue())


def test_pptx_reader_keeps_structure():
    deck = pptx_deck.read_deck(_pptx_bytes())
    inp, missing = pptx_deck.deck_to_inputs(deck, "rps.pptx")
    assert len(deck) == 12 and inp["slides_target"] == 12
    assert inp["title"] == "Prévenir les risques psychosociaux"
    assert len(inp["objectives"]) == 2 and inp["audience"] == "Managers et RH de PME"
    assert deck[2].notes == "Note d'origine du formateur"


def test_theme_mode_proposes_objectives_and_full_pack():
    inp = TrainingInput(title="Conduire une réunion efficace", audience="managers", duration_hours=7, days=1,
                        slides_target=30, source_mode="theme", auto_objectives=True, qcm_target=45)
    p = new_project_from_inputs("Thème", inp, generator="rules")
    Pipeline(p).plan()
    c = p.course
    assert len(c.objectives) == 4 and c.inputs.auto_objectives
    Pipeline(p).produce()
    assert len(c.cases) == 10
    assert all(k.facilitator.launch and k.facilitator.timeline and k.facilitator.debrief_questions for k in c.cases)
    assert sum(k.in_session for k in c.cases) >= 1
    assert {a.case_id for a in c.activities if a.case_id} <= {k.id for k in c.cases}
    qcm = c.evaluation(EvalKind.qcm)
    assert len(qcm.questions) == 45
    assert {q.objective_id for q in qcm.questions} == {o.id for o in c.objectives}
    assert len({q.correct[0] for q in qcm.questions if q.type.value == "qcm"}) > 1   # positions variées
    assert c.documents.cards and c.quality.qualiopi
    codes = {x.code for x in c.quality.checks}
    assert {"cases", "qcm", "cards"} <= codes


def test_qcm_size_is_clamped():
    inp = TrainingInput(title="Négocier", objectives=["Conduire une négociation"], audience="commerciaux",
                        duration_hours=3.5, days=0.5, slides_target=15, qcm_target=80)
    p = new_project_from_inputs("x", inp, generator="rules")
    Pipeline(p).run_all()
    assert len(p.course.evaluation(EvalKind.qcm).questions) == 50


def test_demo_new_deliverables(demo_project, tmp_path):
    c = demo_project.course
    assert len(c.cases) == 10 and all(k.solution and k.facilitator.launch for k in c.cases)
    assert c.case("C1").facilitator.debrief_questions[0].startswith("Quel argument")
    qcm = c.evaluation(EvalKind.qcm)
    assert len(qcm.questions) == 30 and all(len(q.options) >= 2 for q in qcm.questions)
    assert [k.title for k in c.documents.cards][0] == "Le prompt en cinq éléments"
    assert c.quality.score >= 90
    q1 = next(x for x in c.quality.qualiopi if x.indicator == 1)
    assert q1.status == "couvert"
    html = render_site_html(c, load_template())
    assert "Le prompt en cinq éléments" in html and "<\\/" not in html.split('id="data"')[0]
    res = export_all(c, load_template(), tmp_path / "out", "Demo", pptx_pdf=False)
    root = Path(res["root"])
    assert all((root / f).is_dir() and any((root / f).iterdir()) for f in FOLDERS)
    qp = Presentation(str(root / "06_EVALUATIONS" / "QCM_validation_competences.pptx"))
    assert len(qp.slides) == 32
    assert "Bonne(s) réponse(s)" in qp.slides[1].notes_slide.notes_text_frame.text
    wb = load_workbook(root / "06_EVALUATIONS" / "QCM_correction_automatique.xlsx")
    assert {"QCM", "Saisie des réponses", "Résultats"} <= set(wb.sheetnames)
    assert str(wb["Résultats"]["B3"].value).startswith("=IF(")
    assert (root / "11_SITE_FICHES_MEMO" / "index.html").stat().st_size > 5000
    assert (root / "03_NOTES_FORMATEUR" / "Deroule_pedagogique.pdf").exists()
    assert (root / "12_DOSSIER_QUALIOPI" / "Dossier_preuves_Qualiopi.docx").exists()


def _wait(client, pid, timeout=120):
    import time
    t = time.time()
    while time.time() - t < timeout:
        pr = client.get(f"/api/projects/{pid}/progress").json()
        if not pr["running"]:
            return pr
        time.sleep(0.2)
    raise TimeoutError


@pytest.fixture
def client():
    from studio.web.app import app
    return TestClient(app)


def test_api_pdf_import_flow(client):
    r = client.post("/api/import/pdf", files={"file": ("programme.pdf", _pdf_bytes(), "application/pdf")})
    assert r.status_code == 200, r.text
    p = r.json()
    assert p["course"]["inputs"]["source_mode"] == "pdf" and p["import_report"]["objectives"] == 3
    pid = p["id"]
    inputs = p["course"]["inputs"]
    inputs["duration_hours"], inputs["days"] = 7, 1
    inputs["source_text"] = ""  # le formulaire ne renvoie pas le texte source : il doit être conservé
    client.put(f"/api/projects/{pid}/inputs", json={"inputs": inputs, "generator": "rules"})
    saved = client.get(f"/api/projects/{pid}").json()["course"]["inputs"]
    assert saved["duration_hours"] == 7 and saved["source_text"]
    client.post(f"/api/projects/{pid}/run/all")
    pr = _wait(client, pid, 240)
    assert pr["error"] == "", pr["error"]
    files = pr["result"]["files"]
    assert any(f.startswith("01_PROGRAMME/Programme_fourni_") for f in files)
    assert client.get(f"/api/projects/{pid}/site").status_code == 200


def test_api_pptx_import_keeps_original_deck(client):
    r = client.post("/api/import/pptx", files={"file": ("rps.pptx", _pptx_bytes(), "application/octet-stream")})
    assert r.status_code == 200, r.text
    p = r.json()
    pid = p["id"]
    assert len(p["course"]["imported_deck"]) == 12
    client.put(f"/api/projects/{pid}/inputs", json={"inputs": {**p["course"]["inputs"], "duration_hours": 7, "days": 1},
                                                    "generator": "rules"})
    client.post(f"/api/projects/{pid}/run/all")
    pr = _wait(client, pid, 240)
    assert pr["error"] == "", pr["error"]
    c = client.get(f"/api/projects/{pid}").json()["course"]
    assert len(c["slides"]) == 12 and all(s["imported"] for s in c["slides"])
    assert all(s["notes"]["script"] for s in c["slides"])
    assert {s["sequence_id"] for s in c["slides"]} == {s["id"] for s in c["sequences"]}
    root = store.export_dir(pid) / store.slugify(store.load(pid).name)
    enriched = next((root / "02_POWERPOINT").glob("*_avec_notes_formateur.pptx"))
    prs = Presentation(str(enriched))
    assert len(prs.slides) == 12
    assert prs.slides[1].shapes.title.text_frame.text == "Objectifs de la formation"   # contenu inchangé
    notes = prs.slides[2].notes_slide.notes_text_frame.text
    assert "Note d'origine du formateur" in notes and "CE QUE JE DIS" in notes   # notes d'origine conservées
    assert any(f.name.startswith("Original_") for f in (root / "02_POWERPOINT").iterdir())


def test_api_rejects_wrong_extension(client):
    r = client.post("/api/import/pdf", files={"file": ("x.docx", b"abc", "application/octet-stream")})
    assert r.status_code == 400


class _EchoProvider:
    """Faux fournisseur : répond aux prompts « objectifs » et « notes du support fourni »."""
    name, model = "fake", "m"

    def complete(self, system, prompt, params):
        import json
        import re
        from studio.ai.base import LLMResponse
        head = prompt.splitlines()[0]
        if "proposition d'objectifs" in head:
            data = {"objectives": ["Repérer les signaux faibles de souffrance", "Conduire un entretien de soutien",
                                   "Construire un plan de prévention d'équipe"]}
        elif "notes formateur du support fourni" in head:
            ids = re.findall(r'"id": "(S\d+-\d+)"', prompt.split("Diapositives (identifiants")[1].split("```")[1])
            data = {"slides": [{"id": i, "notes": {"script": f"Script {i}", "transition": "Suite"}} for i in ids]}
        else:
            raise AssertionError(head)
        return LLMResponse(text=json.dumps(data, ensure_ascii=False), input_tokens=1, output_tokens=1, model="m")


def test_llm_objectives_and_imported_notes():
    from studio.ai.base import GenerationParams, UsageTracker
    from studio.content.llm import LLMGenerator
    deck = pptx_deck.read_deck(_pptx_bytes(8))
    fields, _ = pptx_deck.deck_to_inputs(deck, "rps.pptx")
    fields.update(objectives=[], auto_objectives=True, duration_hours=3.5, days=0.5)
    p = new_project_from_inputs("llm", TrainingInput(**fields), generator="llm")
    p.course.imported_deck = deck
    from studio.content.rules import RulesGenerator
    gen = LLMGenerator(_EchoProvider(), UsageTracker(prices={}), GenerationParams())
    p.course.inputs.objectives = gen.propose_objectives(p.course)
    Pipeline(p, generator=RulesGenerator()).plan()
    assert p.course.objectives[0].text.startswith("Repérer") and len(p.course.objectives) == 3
    for seq in p.course.sequences:
        gen.fill_slides(p.course, seq)
    assert all(s.notes.script.startswith("Script ") for s in p.course.slides)
    assert p.course.slides[0].title == "Prévenir les risques psychosociaux"   # contenu visible inchangé
