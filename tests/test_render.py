import zipfile
from pathlib import Path

from docx import Document
from openpyxl import load_workbook
from pptx import Presentation

from studio.models import EvalKind
from studio.render import builders
from studio.render.docx_renderer import render_docx
from studio.render.exporter import FOLDERS, export_all
from studio.render.pdf_renderer import render_pdf
from studio.render.pptx_renderer import render_pptx
from studio.render.template import load_template
from studio.render.xlsx_renderer import evaluations_workbook


def test_pptx_slides_and_notes(demo_project, tmp_path):
    c = demo_project.course
    path = render_pptx(c, load_template(), tmp_path / "f.pptx")
    prs = Presentation(str(path))
    assert len(prs.slides) == len(c.slides)
    for slide, s in zip(prs.slides, c.slides):
        notes = slide.notes_slide.notes_text_frame.text
        assert "CE QUE JE DIS" in notes and f"Timing" in notes
    quiz_idx = next(i for i, s in enumerate(c.slides) if s.id == "S3-6")
    assert "Bonne(s) réponse(s)" in prs.slides[quiz_idx].notes_slide.notes_text_frame.text
    table_idx = next(i for i, s in enumerate(c.slides) if s.table)
    assert any(sh.has_table for sh in prs.slides[table_idx].shapes)


def test_docx_and_pdf(demo_project, tmp_path):
    doc = builders.programme(demo_project.course)
    d = render_docx(doc, load_template(), tmp_path / "p.docx")
    text = "\n".join(p.text for p in Document(str(d)).paragraphs)
    assert "Objectifs opérationnels" in text and demo_project.course.objectives[0].text in text
    pdf = render_pdf(doc, load_template(), tmp_path / "p.pdf")
    assert pdf.read_bytes()[:4] == b"%PDF" and pdf.stat().st_size > 2000


def test_xlsx_evaluations_with_formulas(demo_project, tmp_path):
    path = evaluations_workbook(demo_project.course, load_template(), tmp_path / "e.xlsx")
    wb = load_workbook(path)
    assert {"Évaluation finale", "Notation", "Diagnostic", "À chaud - saisie", "À chaud - synthèse"} <= set(wb.sheetnames)
    ws = wb["Notation"]
    assert str(ws.cell(3, len(demo_project.course.evaluation(EvalKind.final).questions) + 2).value).startswith("=SUM")
    assert any(str(c.value).startswith("=IFERROR(AVERAGE") for row in wb["À chaud - synthèse"].iter_rows() for c in row)


def test_full_export_tree_and_zip(demo_project, tmp_path):
    res = export_all(demo_project.course, load_template(), tmp_path / "out", "Demo", pptx_pdf=False)
    root = Path(res["root"])
    assert all((root / f).is_dir() for f in FOLDERS)
    for f in FOLDERS:
        if f != "09_EXPORT_FINAL":
            assert any((root / f).iterdir()), f
    exts = {Path(f).suffix for f in res["files"]}
    assert {".pptx", ".docx", ".pdf", ".xlsx"} <= exts
    with zipfile.ZipFile(res["zip"]) as z:
        names = z.namelist()
    assert any("02_POWERPOINT" in n and n.endswith(".pptx") for n in names)
    assert any("08_CORRIGES" in n for n in names)


def test_participant_documents_hide_solutions(demo_project):
    c = demo_project.course
    part = builders.cases_doc(c, with_solution=False)
    texts = " ".join(getattr(b, "text", "") + " ".join(getattr(b, "items", []) or []) for b in part.blocks)
    assert c.case("C2").solution[0] not in texts
    corr = builders.cases_doc(c, with_solution=True)
    texts = " ".join(" ".join(getattr(b, "items", []) or []) for b in corr.blocks)
    assert c.case("C2").solution[0] in texts


def test_pptx_to_pdf_with_libreoffice(demo_project, tmp_path):
    import pytest
    from studio.render.pdf_renderer import convert_with_libreoffice, libreoffice_binary
    if not libreoffice_binary():
        pytest.skip("LibreOffice absent")
    pptx = render_pptx(demo_project.course, load_template(), tmp_path / "d.pptx")
    pdf = convert_with_libreoffice(pptx, tmp_path)
    assert pdf and pdf.read_bytes()[:4] == b"%PDF"
