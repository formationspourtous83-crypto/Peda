"""Rendu PDF (reportlab) des documents en blocs, et conversion PPTX→PDF via LibreOffice si disponible."""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4, landscape as _landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (KeepTogether, ListFlowable, ListItem, PageBreak as RLPageBreak, Paragraph,
                                SimpleDocTemplate, Spacer, Table as RLTable, TableStyle)

from studio.render.blocks import (Bullets, Callout, Checklist, Document, Heading, PageBreak, Para, Table)
from studio.render.template import Template

_FONTS = None


def _fonts() -> tuple[str, str]:
    """Police Unicode (accents, ✔, ☐) : DejaVu si présente, sinon Helvetica."""
    global _FONTS
    if _FONTS:
        return _FONTS
    candidates = ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/Library/Fonts/Arial Unicode.ttf",
                  "C:/Windows/Fonts/arial.ttf", "/usr/share/fonts/dejavu/DejaVuSans.ttf"]
    bold = {"DejaVuSans.ttf": "DejaVuSans-Bold.ttf", "arial.ttf": "arialbd.ttf"}
    for c in candidates:
        p = Path(c)
        if p.exists():
            try:
                pdfmetrics.registerFont(TTFont("StudioSans", str(p)))
                bp = p.with_name(bold.get(p.name, p.name))
                pdfmetrics.registerFont(TTFont("StudioSans-Bold", str(bp if bp.exists() else p)))
                _FONTS = ("StudioSans", "StudioSans-Bold")
                return _FONTS
            except Exception:  # noqa: BLE001 - police illisible : on essaie la suivante
                continue
    _FONTS = ("Helvetica", "Helvetica-Bold")
    return _FONTS


def _hex(h: str):
    return colors.HexColor("#" + h.lstrip("#"))


def render_pdf(doc: Document, tpl: Template, path: Path, landscape: bool = False) -> Path:
    reg, bold = _fonts()
    c = tpl.colors
    if reg == "Helvetica":  # sans police Unicode, on remplace les symboles
        def safe(t):
            return t.replace("✔", "[x]").replace("☐", "[ ]").replace("•", "-")
    else:
        def safe(t):
            return t
    size = tpl.docx.get("body_size", 10.5)
    S = {
        "body": ParagraphStyle("body", fontName=reg, fontSize=size, leading=size * 1.35, textColor=_hex(c.text),
                               alignment=TA_LEFT, spaceAfter=4),
        "title": ParagraphStyle("title", fontName=bold, fontSize=20, leading=24, textColor=_hex(c.primary), spaceAfter=6),
        "subtitle": ParagraphStyle("subtitle", fontName=bold, fontSize=13, leading=16, textColor=_hex(c.secondary), spaceAfter=14),
        "h1": ParagraphStyle("h1", fontName=bold, fontSize=14, leading=18, textColor=_hex(c.primary), spaceBefore=10, spaceAfter=6),
        "h2": ParagraphStyle("h2", fontName=bold, fontSize=11.5, leading=15, textColor=_hex(c.secondary), spaceBefore=8, spaceAfter=4),
        "cell": ParagraphStyle("cell", fontName=reg, fontSize=size - 1.5, leading=(size - 1.5) * 1.3, textColor=_hex(c.text)),
        "cellh": ParagraphStyle("cellh", fontName=bold, fontSize=size - 1.5, leading=(size - 1.5) * 1.3, textColor=colors.white),
    }
    S["bold"] = ParagraphStyle("bold", parent=S["body"], fontName=bold, textColor=_hex(c.primary))
    S["muted"] = ParagraphStyle("muted", parent=S["body"], textColor=_hex(c.muted))
    S["italic"] = ParagraphStyle("italic", parent=S["body"], textColor=_hex(c.text))
    S["small"] = ParagraphStyle("small", parent=S["body"], fontSize=size - 2)

    def P(text, style="body"):
        return Paragraph(escape(safe(str(text))).replace("\n", "<br/>"), S[style])

    pagesize = _landscape(A4) if landscape else A4
    width = pagesize[0] - 4 * cm
    story = [P(doc.title, "title"), P(doc.subtitle, "subtitle")]
    if tpl.slogan:
        story.append(P(tpl.slogan, "muted"))
    story.append(Spacer(1, 8))
    for b in doc.blocks:
        if isinstance(b, Heading):
            story.append(P(b.text, "h1" if b.level <= 1 else "h2"))
        elif isinstance(b, Para):
            story.append(P(b.text, b.style if b.style in S else "body"))
        elif isinstance(b, Bullets):
            story.append(ListFlowable([ListItem(P(i), leftIndent=12) for i in b.items],
                                      bulletType="1" if b.numbered else "bullet", start="1" if b.numbered else None,
                                      bulletFontName=reg, bulletFontSize=size - 1, leftIndent=14,
                                      bulletColor=_hex(c.secondary)))
        elif isinstance(b, Table):
            ncol = max(len(r) for r in b.rows)
            data = []
            for ri, r in enumerate(b.rows):
                data.append([P(r[k] if k < len(r) else "", "cellh" if (ri == 0 and b.header) else "cell") for k in range(ncol)])
            widths = [width * w for w in b.widths] if b.widths and len(b.widths) == ncol else [width / ncol] * ncol
            t = RLTable(data, colWidths=widths, repeatRows=1 if b.header else 0)
            style = [("GRID", (0, 0), (-1, -1), 0.4, _hex("C8CED6")), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                     ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4)]
            if b.header:
                style.append(("BACKGROUND", (0, 0), (-1, 0), _hex(c.primary)))
            else:
                style.append(("BACKGROUND", (0, 0), (0, -1), _hex(c.light)))
            t.setStyle(TableStyle(style))
            story += [t, Spacer(1, 8)]
        elif isinstance(b, Callout):
            fill = {"info": c.light, "warning": "FFF4E0", "success": "E6F7F7"}.get(b.kind, c.light)
            inner = [P(b.title, "bold")] + ([P(b.text)] if b.text else []) + [P("• " + i) for i in b.items]
            t = RLTable([[inner]], colWidths=[width])
            t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), _hex(fill)),
                                   ("LINEBEFORE", (0, 0), (0, -1), 3, _hex(c.secondary)),
                                   ("LEFTPADDING", (0, 0), (-1, -1), 8), ("TOPPADDING", (0, 0), (-1, -1), 6),
                                   ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
            story += [t, Spacer(1, 8)]
        elif isinstance(b, Checklist):
            for it in b.items:
                chunk = [P(("☐ " if b.lines == 0 else "") + it, "bold" if b.lines else "body")]
                for _ in range(b.lines):
                    line = RLTable([[""]], colWidths=[width], rowHeights=[16])
                    line.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, -1), 0.4, _hex("C8CED6"))]))
                    chunk.append(line)
                story.append(KeepTogether(chunk))
        elif isinstance(b, PageBreak):
            story.append(RLPageBreak())

    footer = (tpl.footer or tpl.organisation) + ("  ·  Document formateur" if doc.audience == "formateur" else "")

    def on_page(canvas, d):
        canvas.saveState()
        canvas.setFont(reg, 7.5)
        canvas.setFillColor(_hex(c.muted))
        canvas.drawString(2 * cm, 1.2 * cm, safe(footer))
        if tpl.numbering.get("pages", True):
            canvas.drawRightString(pagesize[0] - 2 * cm, 1.2 * cm, f"{d.page}")
        canvas.setStrokeColor(_hex(c.secondary))
        canvas.setLineWidth(2)
        canvas.line(2 * cm, pagesize[1] - 1.3 * cm, pagesize[0] - 2 * cm, pagesize[1] - 1.3 * cm)
        canvas.restoreState()

    path.parent.mkdir(parents=True, exist_ok=True)
    SimpleDocTemplate(str(path), pagesize=pagesize, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2 * cm,
                      bottomMargin=2 * cm, title=f"{doc.title} - {doc.subtitle}", author=tpl.organisation
                      ).build(story, onFirstPage=on_page, onLaterPages=on_page)
    return path


def libreoffice_binary() -> str | None:
    for name in ("soffice", "libreoffice"):
        b = shutil.which(name)
        if b:
            return b
    for p in ("/Applications/LibreOffice.app/Contents/MacOS/soffice",
              "C:/Program Files/LibreOffice/program/soffice.exe"):
        if Path(p).exists():
            return p
    return None


def convert_with_libreoffice(src: Path, outdir: Path, timeout: int = 180) -> Path | None:
    """Convertit un fichier Office en PDF. Retourne None si LibreOffice est absent ou échoue."""
    b = libreoffice_binary()
    if not b:
        return None
    try:
        subprocess.run([b, "--headless", "--convert-to", "pdf", "--outdir", str(outdir), str(src)],
                       check=True, capture_output=True, timeout=timeout)
    except (subprocess.SubprocessError, OSError):
        return None
    out = outdir / (src.stem + ".pdf")
    return out if out.exists() else None
