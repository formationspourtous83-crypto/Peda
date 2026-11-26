"""Rendu DOCX (python-docx) des documents en blocs."""
from __future__ import annotations

from pathlib import Path

from docx import Document as DocxDocument
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from studio.render.blocks import (Bullets, Callout, Checklist, Document, Heading, PageBreak, Para, Table)
from studio.render.template import Template


def _shade(cell, hex_color: str):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tcPr.append(shd)


def _page_number(paragraph):
    run = paragraph.add_run()
    for tag, text in (("begin", None), (None, "PAGE"), ("end", None)):
        if tag:
            el = OxmlElement("w:fldChar")
            el.set(qn("w:fldCharType"), tag)
        else:
            el = OxmlElement("w:instrText")
            el.set(qn("xml:space"), "preserve")
            el.text = text
        run._r.append(el)


def render_docx(doc: Document, tpl: Template, path: Path, landscape: bool = False) -> Path:
    c = tpl.colors
    dx = DocxDocument()
    sec = dx.sections[0]
    if landscape:
        sec.orientation = WD_ORIENT.LANDSCAPE
        sec.page_width, sec.page_height = sec.page_height, sec.page_width
    for side in ("left_margin", "right_margin"):
        setattr(sec, side, Cm(2))
    sec.top_margin, sec.bottom_margin = Cm(2), Cm(2)

    styles = dx.styles
    body = tpl.docx.get("body_size", 10.5)
    st = styles["Normal"]
    st.font.name, st.font.size = tpl.fonts.body, Pt(body)
    st.font.color.rgb = RGBColor.from_string(c.text)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), tpl.fonts.body)
    for name, size, color in (("Heading 1", tpl.docx.get("h1_size", 16), c.primary),
                              ("Heading 2", tpl.docx.get("h2_size", 13), c.secondary),
                              ("Title", tpl.docx.get("title_size", 22), c.primary)):
        s = styles[name]
        s.font.name, s.font.size, s.font.bold = tpl.fonts.heading, Pt(size), True
        s.font.color.rgb = RGBColor.from_string(color)
        rpr = s.element.get_or_add_rPr()
        rpr.get_or_add_rFonts().set(qn("w:ascii"), tpl.fonts.heading)
        rpr.get_or_add_rFonts().set(qn("w:hAnsi"), tpl.fonts.heading)

    # en-tête et pied de page
    hp = sec.header.paragraphs[0]
    hp.text = f"{tpl.organisation} · {doc.title}"
    hp.runs[0].font.size, hp.runs[0].font.color.rgb = Pt(8), RGBColor.from_string(c.muted)
    fp = sec.footer.paragraphs[0]
    fp.text = (tpl.footer or tpl.organisation) + ("  ·  Document formateur" if doc.audience == "formateur" else "") + "  ·  page "
    for r in fp.runs:
        r.font.size, r.font.color.rgb = Pt(8), RGBColor.from_string(c.muted)
    if tpl.numbering.get("pages", True):
        _page_number(fp)
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # couverture compacte
    logo = tpl.logo_path()
    if logo:
        dx.add_picture(str(logo), width=Cm(4))
    t = dx.add_paragraph(doc.title, style="Title")
    sub = dx.add_paragraph(doc.subtitle)
    sub.runs[0].font.size, sub.runs[0].font.color.rgb = Pt(14), RGBColor.from_string(c.secondary)
    sub.runs[0].bold = True
    if tpl.slogan:
        sl = dx.add_paragraph(tpl.slogan)
        sl.runs[0].italic, sl.runs[0].font.color.rgb = True, RGBColor.from_string(c.muted)

    width_cm = (sec.page_width - sec.left_margin - sec.right_margin) / 360000

    for b in doc.blocks:
        if isinstance(b, Heading):
            dx.add_heading(b.text, level=min(2, b.level))
        elif isinstance(b, Para):
            for k, line in enumerate(b.text.split("\n")):
                para = dx.add_paragraph()
                run = para.add_run(line)
                if b.style == "bold":
                    run.bold = True
                    run.font.color.rgb = RGBColor.from_string(c.primary)
                elif b.style == "muted":
                    run.font.color.rgb = RGBColor.from_string(c.muted)
                elif b.style == "italic":
                    run.italic = True
                elif b.style == "small":
                    run.font.size = Pt(body - 1.5)
                para.paragraph_format.space_after = Pt(4)
        elif isinstance(b, Bullets):
            for it in b.items:
                para = dx.add_paragraph(it, style="List Number" if b.numbered else "List Bullet")
                para.paragraph_format.space_after = Pt(2)
        elif isinstance(b, Table):
            ncol = max(len(r) for r in b.rows)
            tb = dx.add_table(rows=0, cols=ncol)
            tb.style = "Table Grid"
            tb.alignment = WD_TABLE_ALIGNMENT.CENTER
            for ri, row in enumerate(b.rows):
                cells = tb.add_row().cells
                for ci in range(ncol):
                    val = row[ci] if ci < len(row) else ""
                    cells[ci].text = ""
                    para = cells[ci].paragraphs[0]
                    run = para.add_run(str(val))
                    run.font.size = Pt(body - 1)
                    if ri == 0 and b.header:
                        run.bold = True
                        run.font.color.rgb = RGBColor.from_string(c.white)
                        _shade(cells[ci], c.primary)
                    elif not b.header and ci == 0:
                        run.bold = True
                        _shade(cells[ci], c.light)
            if b.widths:
                for ci, w in enumerate(b.widths[:ncol]):
                    for row in tb.rows:
                        row.cells[ci].width = Cm(width_cm * w)
            dx.add_paragraph()
        elif isinstance(b, Callout):
            fill = {"info": c.light, "warning": "FFF4E0", "success": "E6F7F7"}.get(b.kind, c.light)
            tb = dx.add_table(rows=1, cols=1)
            cell = tb.rows[0].cells[0]
            _shade(cell, fill)
            p0 = cell.paragraphs[0]
            r = p0.add_run(b.title)
            r.bold = True
            r.font.color.rgb = RGBColor.from_string(c.primary)
            for line in (b.text.split("\n") if b.text else []):
                cell.add_paragraph(line)
            for it in b.items:
                cell.add_paragraph("• " + it)
            dx.add_paragraph()
        elif isinstance(b, Checklist):
            for it in b.items:
                para = dx.add_paragraph()
                para.add_run(("☐ " if b.lines == 0 else "") + it).bold = b.lines > 0
                for _ in range(b.lines):
                    ln = dx.add_paragraph("_" * 95)
                    ln.runs[0].font.color.rgb = RGBColor.from_string("C8CED6")
        elif isinstance(b, PageBreak):
            dx.add_page_break()
    path.parent.mkdir(parents=True, exist_ok=True)
    dx.save(str(path))
    return path
