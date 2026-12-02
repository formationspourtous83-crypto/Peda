"""Moteur PowerPoint : 18 gabarits dessinés en formes natives (éditables).

Chaque diapositive reçoit ses notes formateur complètes dans la zone de notes.
"""
from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.util import Emu, Inches, Pt

from studio.models import ContentNature, Course, Layout, Slide
from studio.render.template import Template

W, H = Inches(13.333), Inches(7.5)
MARGIN = Inches(0.6)
LETTERS = "ABCDEFGH"


class _Ctx:
    def __init__(self, tpl: Template):
        self.t = tpl

    def c(self, key: str) -> RGBColor:
        return RGBColor.from_string(getattr(self.t.colors, key))


def _fit(size: float, text_len: int, capacity: int, minimum: float = 11) -> float:
    if text_len <= capacity:
        return size
    return max(minimum, size * (capacity / text_len) ** 0.5)


def _text(slide, ctx: _Ctx, x, y, w, h, text, size=18, color="text", bold=False, align=PP_ALIGN.LEFT,
          anchor=MSO_ANCHOR.TOP, font=None, italic=False):
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.05)
    lines = text if isinstance(text, list) else [text]
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        r = p.add_run()
        r.text = str(line)
        f = r.font
        f.size, f.bold, f.italic = Pt(size), bold, italic
        f.name = font or ctx.t.fonts.body
        f.color.rgb = ctx.c(color)
    return tb


def _box(slide, ctx, shape, x, y, w, h, fill="light", line=None, text="", size=16, color="text", bold=False,
         align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE):
    s = slide.shapes.add_shape(shape, x, y, w, h)
    s.fill.solid()
    s.fill.fore_color.rgb = ctx.c(fill)
    if line:
        s.line.color.rgb = ctx.c(line)
        s.line.width = Pt(1.25)
    else:
        s.line.fill.background()
    s.shadow.inherit = False
    if text:
        tf = s.text_frame
        tf.word_wrap = True
        tf.auto_size = MSO_AUTO_SIZE.NONE
        tf.vertical_anchor = anchor
        for m in ("margin_left", "margin_right"):
            setattr(tf, m, Inches(0.12))
        lines = text if isinstance(text, list) else [text]
        for i, line_txt in enumerate(lines):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment = align
            r = p.add_run()
            r.text = str(line_txt)
            r.font.size, r.font.bold, r.font.name = Pt(size), bold if i == 0 else False, ctx.t.fonts.body
            r.font.color.rgb = ctx.c(color)
    return s


def _bullets(slide, ctx, x, y, w, h, items, size=20, marker="•", marker_color="secondary"):
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    total = sum(len(i) for i in items)
    size = _fit(size, total, 380)
    for i, it in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(10)
        r1 = p.add_run()
        r1.text = f"{marker}  " if marker else ""
        r1.font.size, r1.font.bold = Pt(size), True
        r1.font.color.rgb = ctx.c(marker_color)
        r2 = p.add_run()
        r2.text = it
        r2.font.size, r2.font.name = Pt(size), ctx.t.fonts.body
        r2.font.color.rgb = ctx.c("text")
    return tb


def _frame(slide, ctx, s: Slide, total: int, title_color="primary"):
    """Titre, barre d'accent, pied de page, numéro, étiquette de nature."""
    t = ctx.t
    _box(slide, ctx, MSO_SHAPE.RECTANGLE, 0, 0, Inches(0.18), H, fill="secondary")
    size = _fit(t.pptx.get("title_size", 30), len(s.title), 55, 20)
    _text(slide, ctx, MARGIN, Inches(0.35), W - 2 * MARGIN - Inches(1.8), Inches(0.95), s.title, size=size,
          color=title_color, bold=True, font=t.fonts.heading, anchor=MSO_ANCHOR.MIDDLE)
    if s.subtitle:
        _text(slide, ctx, MARGIN, Inches(1.2), W - 2 * MARGIN, Inches(0.45), s.subtitle, size=14, color="muted")
    if t.pptx.get("show_footer", True):
        _text(slide, ctx, MARGIN, H - Inches(0.45), Inches(8), Inches(0.3), t.footer or t.organisation, size=10, color="muted")
    if t.pptx.get("show_slide_number", True) and t.numbering.get("slides", True):
        _text(slide, ctx, W - Inches(1.4), H - Inches(0.45), Inches(0.9), Inches(0.3), f"{s.number} / {total}",
              size=10, color="muted", align=PP_ALIGN.RIGHT)
    tag = {ContentNature.fiction: "Situation fictive", ContentNature.exemple: "Exemple",
           ContentNature.fait: "Donnée à vérifier", ContentNature.hypothese: "Hypothèse"}.get(s.nature)
    if tag:
        _box(slide, ctx, MSO_SHAPE.ROUNDED_RECTANGLE, W - MARGIN - Inches(1.75), Inches(0.5), Inches(1.75),
             Inches(0.38), fill="accent", text=tag, size=11, color="white", bold=True)
    logo = t.logo_path()
    if logo:
        slide.shapes.add_picture(str(logo), W - Inches(1.3), H - Inches(0.85), height=Inches(0.5))


TOP = Inches(1.75)
BODY_H = H - TOP - Inches(0.7)


def _cover(slide, ctx, s, course):
    _box(slide, ctx, MSO_SHAPE.RECTANGLE, 0, 0, W, H, fill="primary")
    _box(slide, ctx, MSO_SHAPE.RECTANGLE, 0, H - Inches(0.25), W, Inches(0.25), fill="secondary")
    _text(slide, ctx, Inches(0.9), Inches(0.7), Inches(8), Inches(0.5), ctx.t.organisation.upper(), size=14,
          color="secondary", bold=True)
    _text(slide, ctx, Inches(0.9), Inches(2.0), Inches(11.2), Inches(2.2), s.title, size=_fit(44, len(s.title), 60, 28),
          color="white", bold=True, font=ctx.t.fonts.heading, anchor=MSO_ANCHOR.BOTTOM)
    _box(slide, ctx, MSO_SHAPE.RECTANGLE, Inches(0.9), Inches(4.4), Inches(1.4), Inches(0.08), fill="accent")
    _text(slide, ctx, Inches(0.9), Inches(4.7), Inches(11), Inches(0.6), s.subtitle, size=18, color="light")
    if ctx.t.slogan:
        _text(slide, ctx, Inches(0.9), Inches(6.3), Inches(11), Inches(0.5), ctx.t.slogan, size=16, color="accent", italic=True)
    logo = ctx.t.logo_path()
    if logo:
        slide.shapes.add_picture(str(logo), W - Inches(2.4), Inches(0.5), height=Inches(0.9))


def _closing(slide, ctx, s, course):
    _box(slide, ctx, MSO_SHAPE.RECTANGLE, 0, 0, W, H, fill="primary")
    _text(slide, ctx, 0, Inches(2.3), W, Inches(1.4), s.title, size=54, color="white", bold=True,
          align=PP_ALIGN.CENTER, font=ctx.t.fonts.heading)
    _text(slide, ctx, 0, Inches(3.8), W, Inches(0.6), s.subtitle, size=20, color="light", align=PP_ALIGN.CENTER)
    if s.items:
        _text(slide, ctx, Inches(2), Inches(4.6), W - Inches(4), Inches(1.2), s.items, size=16, color="light", align=PP_ALIGN.CENTER)
    if ctx.t.slogan:
        _text(slide, ctx, 0, Inches(6.2), W, Inches(0.5), ctx.t.slogan, size=16, color="accent", align=PP_ALIGN.CENTER, italic=True)


def _section(slide, ctx, s, course, seq_index):
    _box(slide, ctx, MSO_SHAPE.RECTANGLE, 0, 0, Inches(4.6), H, fill="primary")
    _text(slide, ctx, Inches(0.6), Inches(2.2), Inches(3.6), Inches(1.6), f"{seq_index:02d}", size=96,
          color="secondary", bold=True, font=ctx.t.fonts.heading)
    _text(slide, ctx, Inches(0.6), Inches(3.9), Inches(3.6), Inches(0.5), "SÉQUENCE", size=16, color="light", bold=True)
    _text(slide, ctx, Inches(5.2), Inches(1.6), Inches(7.5), Inches(1.8), s.title, size=_fit(34, len(s.title), 60, 22),
          color="primary", bold=True, font=ctx.t.fonts.heading, anchor=MSO_ANCHOR.BOTTOM)
    if s.subtitle:
        _text(slide, ctx, Inches(5.2), Inches(3.5), Inches(7.5), Inches(0.5), s.subtitle, size=14, color="muted")
    if s.items:
        _bullets(slide, ctx, Inches(5.2), Inches(4.2), Inches(7.4), Inches(2.6), s.items, size=18, marker="›")


def _numbered(slide, ctx, s, items, check=False):
    n = max(1, len(items))
    gap = Inches(0.15)
    row_h = min(Inches(1.0), int((BODY_H - gap * (n - 1)) / n))
    for i, it in enumerate(items):
        y = TOP + i * (row_h + gap)
        _box(slide, ctx, MSO_SHAPE.OVAL if not check else MSO_SHAPE.ROUNDED_RECTANGLE, MARGIN, y + (row_h - Inches(0.6)) // 2,
             Inches(0.6), Inches(0.6), fill="secondary" if not check else "accent",
             text="✓" if check else str(i + 1), size=18, color="white", bold=True)
        _box(slide, ctx, MSO_SHAPE.ROUNDED_RECTANGLE, MARGIN + Inches(0.8), y, W - 2 * MARGIN - Inches(0.8), row_h,
             fill="light", text=it, size=_fit(20, len(it), 90, 12), align=PP_ALIGN.LEFT)


def _two_columns(slide, ctx, s):
    titles = (s.column_titles + ["", ""])[:2]
    cols = (s.columns + [[], []])[:2]
    cw = (W - 2 * MARGIN - Inches(0.4)) // 2
    for k in range(2):
        x = MARGIN + k * (cw + Inches(0.4))
        _box(slide, ctx, MSO_SHAPE.RECTANGLE, x, TOP, cw, Inches(0.6), fill="primary" if k == 0 else "secondary",
             text=titles[k], size=18, color="white", bold=True)
        _box(slide, ctx, MSO_SHAPE.RECTANGLE, x, TOP + Inches(0.6), cw, BODY_H - Inches(0.6), fill="light")
        _bullets(slide, ctx, x + Inches(0.2), TOP + Inches(0.8), cw - Inches(0.4), BODY_H - Inches(0.9), cols[k], size=18)


def _table(slide, ctx, s):
    rows = [r for r in s.table if r]
    if not rows:
        return
    ncol = max(len(r) for r in rows)
    h = min(BODY_H, Inches(0.6) * len(rows))
    gt = slide.shapes.add_table(len(rows), ncol, MARGIN, TOP, W - 2 * MARGIN, h).table
    total = sum(len(c) for r in rows for c in r)
    size = _fit(16, total, 500, 10)
    for ri, r in enumerate(rows):
        for ci in range(ncol):
            cell = gt.cell(ri, ci)
            cell.text = r[ci] if ci < len(r) else ""
            p = cell.text_frame.paragraphs[0]
            for run in p.runs:
                run.font.size = Pt(size)
                run.font.bold = ri == 0
                run.font.name = ctx.t.fonts.body
                run.font.color.rgb = ctx.c("white" if ri == 0 else "text")
            cell.fill.solid()
            cell.fill.fore_color.rgb = ctx.c("primary" if ri == 0 else ("light" if ri % 2 else "white"))


def _matrix(slide, ctx, s):
    q = (s.quadrants + [None] * 4)[:4]
    gx, gy = MARGIN + Inches(0.9), TOP
    gw, gh = W - 2 * MARGIN - Inches(1.2), BODY_H - (Inches(1.1) if s.instruction else Inches(0.5))
    cw, ch = gw // 2, gh // 2
    fills = ["secondary", "primary", "light", "light"]
    colors = ["white", "white", "text", "text"]
    for i in range(4):
        r, c = divmod(i, 2)
        qq = q[i]
        _box(slide, ctx, MSO_SHAPE.RECTANGLE, gx + c * cw + Inches(0.05), gy + r * ch + Inches(0.05),
             cw - Inches(0.1), ch - Inches(0.1), fill=fills[i], text=[qq.title, qq.text] if qq else "",
             size=18, color=colors[i], bold=True)
    labels = (s.axis_labels + ["", ""])[:2]
    _text(slide, ctx, gx, gy + gh + Inches(0.05), gw, Inches(0.4), f"{labels[0]} →", size=14, color="muted",
          bold=True, align=PP_ALIGN.CENTER)
    tb = _text(slide, ctx, MARGIN - Inches(0.3), gy + gh // 2 - Inches(0.2), Inches(1.6), Inches(0.4),
               f"{labels[1]} →", size=14, color="muted", bold=True, align=PP_ALIGN.CENTER)
    tb.rotation = -90


def _process(slide, ctx, s):
    items = s.items[:6] or [""]
    n = len(items)
    gap = Inches(0.05)
    cw = (W - 2 * MARGIN - gap * (n - 1)) // n
    for i, it in enumerate(items):
        head, _, detail = it.partition(":")
        x = MARGIN + i * (cw + gap)
        _box(slide, ctx, MSO_SHAPE.CHEVRON if i else MSO_SHAPE.PENTAGON, x, TOP + Inches(0.3), cw, Inches(1.3),
             fill="primary" if i % 2 == 0 else "secondary", text=head.strip(),
             size=_fit(18 if n <= 4 else 14, len(head), 12 if n <= 4 else 9, 10),
             color="white", bold=True)
        _text(slide, ctx, x + Inches(0.15), TOP + Inches(0.3), Inches(0.5), Inches(0.4), str(i + 1), size=12, color="accent", bold=True)
        if detail.strip():
            _box(slide, ctx, MSO_SHAPE.ROUNDED_RECTANGLE, x + Inches(0.1), TOP + Inches(1.9), cw - Inches(0.2),
                 min(Inches(2.0), BODY_H - Inches(2.1)), fill="light", text=detail.strip(), size=_fit(16, len(detail), 70, 11),
                 anchor=MSO_ANCHOR.TOP)


def _timeline(slide, ctx, s):
    items = s.items[:6] or [""]
    n = len(items)
    y = TOP + BODY_H // 2
    _box(slide, ctx, MSO_SHAPE.RECTANGLE, MARGIN, y - Inches(0.04), W - 2 * MARGIN, Inches(0.08), fill="muted")
    step = (W - 2 * MARGIN) // n
    for i, it in enumerate(items):
        head, _, detail = it.partition(":")
        cx = MARGIN + step * i + step // 2
        _box(slide, ctx, MSO_SHAPE.OVAL, cx - Inches(0.25), y - Inches(0.25), Inches(0.5), Inches(0.5),
             fill="secondary" if i % 2 else "primary")
        above = i % 2 == 0
        by = y - Inches(2.1) if above else y + Inches(0.45)
        _box(slide, ctx, MSO_SHAPE.ROUNDED_RECTANGLE, cx - step // 2 + Inches(0.08), by, step - Inches(0.16), Inches(1.65),
             fill="light", text=[head.strip(), detail.strip()] if detail.strip() else head.strip(),
             size=_fit(15, len(it), 70, 10), anchor=MSO_ANCHOR.MIDDLE)


def _example(slide, ctx, s):
    has_items = bool(s.items)
    w = (W - 2 * MARGIN) * (0.58 if has_items else 1)
    _box(slide, ctx, MSO_SHAPE.ROUNDED_RECTANGLE, MARGIN, TOP, int(w), BODY_H, fill="light", line="secondary",
         text=s.example or " ", size=_fit(18, len(s.example), 420, 12), align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP)
    if has_items:
        x = MARGIN + int(w) + Inches(0.3)
        _text(slide, ctx, x, TOP, W - MARGIN - x, Inches(0.5), "Ce qu'on en retient", size=18, color="secondary", bold=True)
        _bullets(slide, ctx, x, TOP + Inches(0.6), W - MARGIN - x, BODY_H - Inches(0.6), s.items, size=17, marker="→")


def _question(slide, ctx, s):
    _box(slide, ctx, MSO_SHAPE.OVAL, MARGIN + Inches(0.2), TOP + Inches(0.4), Inches(2.2), Inches(2.2), fill="accent",
         text="?", size=96, color="white", bold=True)
    main = s.items[0] if s.items else s.title
    _text(slide, ctx, MARGIN + Inches(2.9), TOP + Inches(0.2), W - 2 * MARGIN - Inches(2.9), Inches(2.6), main,
          size=_fit(28, len(main), 120, 16), color="primary", bold=True, anchor=MSO_ANCHOR.MIDDLE)
    if len(s.items) > 1:
        _bullets(slide, ctx, MARGIN + Inches(2.9), TOP + Inches(2.9), W - 2 * MARGIN - Inches(2.9), Inches(1.8), s.items[1:], size=16)
    if s.instruction:
        _box(slide, ctx, MSO_SHAPE.ROUNDED_RECTANGLE, MARGIN, H - Inches(1.6), W - 2 * MARGIN, Inches(0.8), fill="light",
             text=s.instruction, size=16, align=PP_ALIGN.LEFT)


def _activity(slide, ctx, s, course):
    act = course.activity(s.activity_id) if s.activity_id else None
    label = {Layout.exercise: "EXERCICE", Layout.roleplay: "JEU DE RÔLE", Layout.case: "ÉTUDE DE CAS"}[s.layout]
    meta = f"{label}  ·  {act.duration_min} min  ·  {act.modality.value}" if act else label
    _box(slide, ctx, MSO_SHAPE.ROUNDED_RECTANGLE, MARGIN, TOP - Inches(0.1), Inches(6.2), Inches(0.45), fill="accent",
         text=meta, size=13, color="white", bold=True)
    left_w = (W - 2 * MARGIN) * 0.55
    instr = s.instruction or (act.instruction if act else "")
    _box(slide, ctx, MSO_SHAPE.ROUNDED_RECTANGLE, MARGIN, TOP + Inches(0.5), int(left_w), BODY_H - Inches(0.6),
         fill="light", line="secondary", text=["Consigne", instr], size=_fit(18, len(instr), 330, 12),
         align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP)
    steps = s.items or (act.steps if act else [])
    x = MARGIN + int(left_w) + Inches(0.3)
    _text(slide, ctx, x, TOP + Inches(0.5), W - MARGIN - x, Inches(0.45), "Déroulé", size=18, color="secondary", bold=True)
    _bullets(slide, ctx, x, TOP + Inches(1.0), W - MARGIN - x, BODY_H - Inches(1.1), steps[:6], size=15, marker="▸")


def _quiz(slide, ctx, s):
    q = s.items[0] if s.items else ""
    _text(slide, ctx, MARGIN, TOP - Inches(0.1), W - 2 * MARGIN, Inches(1.1), q, size=_fit(24, len(q), 110, 16),
          color="primary", bold=True, anchor=MSO_ANCHOR.MIDDLE)
    opts = s.options[:6]
    if not opts:  # quiz de clôture : liste des objectifs évalués
        if s.items[1:]:
            _bullets(slide, ctx, MARGIN, TOP + Inches(1.1), W - 2 * MARGIN, BODY_H - Inches(1.6), s.items[1:], size=18)
        if s.instruction:
            _box(slide, ctx, MSO_SHAPE.ROUNDED_RECTANGLE, MARGIN, H - Inches(1.5), W - 2 * MARGIN, Inches(0.75),
                 fill="light", text=s.instruction, size=15, align=PP_ALIGN.LEFT)
        return
    n = len(opts)
    cols = 2 if n > 3 else 1
    rows = (n + cols - 1) // cols
    cw = (W - 2 * MARGIN - Inches(0.3) * (cols - 1)) // cols
    rh = min(Inches(1.1), (BODY_H - Inches(1.3)) // rows - Inches(0.12))
    for i, o in enumerate(opts):
        r, c = divmod(i, cols)
        x = MARGIN + c * (cw + Inches(0.3))
        y = TOP + Inches(1.2) + r * (rh + Inches(0.15))
        _box(slide, ctx, MSO_SHAPE.ROUNDED_RECTANGLE, x, y, Inches(0.8), rh, fill="secondary", text=LETTERS[i],
             size=22, color="white", bold=True)
        _box(slide, ctx, MSO_SHAPE.ROUNDED_RECTANGLE, x + Inches(0.9), y, cw - Inches(0.9), rh, fill="light",
             text=o, size=_fit(17, len(o), 90, 11), align=PP_ALIGN.LEFT)


def _notes_text(s: Slide, course: Course) -> str:
    n = s.notes
    parts = [f"Timing : {s.duration_min:g} min" + (f" · Activité {s.activity_id}" if s.activity_id else "")
             + (f" · Objectifs : {', '.join(s.objective_ids)}" if s.objective_ids else "")]
    if s.needs_review:
        parts.append("⚠ À vérifier ou compléter avant animation.")

    def sec(title, val):
        if not val:
            return
        if isinstance(val, list):
            parts.append(f"{title} :\n" + "\n".join(f"- {v}" for v in val))
        else:
            parts.append(f"{title} : {val}")

    sec("CE QUE JE DIS", n.script)
    sec("Introduction", n.introduction)
    sec("Points importants", n.key_points)
    sec("Exemples à donner", n.examples)
    sec("Questions à poser", n.questions)
    sec("Réponses attendues", n.expected_answers)
    if s.layout == Layout.quiz and s.options and s.correct:
        sec("Bonne(s) réponse(s)", [f"{LETTERS[i]}. {s.options[i]}" for i in s.correct if i < len(s.options)])
    sec("Erreurs à éviter", n.pitfalls)
    sec("Transition", n.transition)
    sec("Visuel suggéré", s.visual)
    return "\n\n".join(parts)


def render_pptx(course: Course, tpl: Template, path: Path) -> Path:
    ctx = _Ctx(tpl)
    prs = Presentation()
    prs.slide_width, prs.slide_height = W, H
    blank = prs.slide_layouts[6]
    total = len(course.slides)
    core_index = {}
    k = 0
    for seq in course.sequences:
        if seq.kind == "core":
            k += 1
            core_index[seq.id] = k
    for s in course.slides:
        slide = prs.slides.add_slide(blank)
        bg = slide.background.fill
        bg.solid()
        bg.fore_color.rgb = ctx.c("white")
        L = s.layout
        if L == Layout.cover:
            _cover(slide, ctx, s, course)
        elif L == Layout.closing:
            _closing(slide, ctx, s, course)
        elif L == Layout.section:
            _section(slide, ctx, s, course, core_index.get(s.sequence_id, 0))
        else:
            _frame(slide, ctx, s, total)
            if L in (Layout.objectives, Layout.agenda):
                _numbered(slide, ctx, s, s.items[:8])
            elif L == Layout.synthesis:
                _numbered(slide, ctx, s, s.items[:6], check=True)
            elif L == Layout.two_columns:
                _two_columns(slide, ctx, s)
            elif L == Layout.table:
                _table(slide, ctx, s)
            elif L == Layout.matrix:
                _matrix(slide, ctx, s)
            elif L == Layout.process:
                _process(slide, ctx, s)
            elif L == Layout.timeline:
                _timeline(slide, ctx, s)
            elif L == Layout.example:
                _example(slide, ctx, s)
            elif L == Layout.question:
                _question(slide, ctx, s)
            elif L in (Layout.exercise, Layout.roleplay, Layout.case):
                if s.activity_id:
                    _activity(slide, ctx, s, course)
                else:
                    _bullets(slide, ctx, MARGIN, TOP, W - 2 * MARGIN, BODY_H, s.items, size=20)
            elif L == Layout.quiz:
                _quiz(slide, ctx, s)
            else:
                _bullets(slide, ctx, MARGIN, TOP, W - 2 * MARGIN, BODY_H, s.items[:6], size=22)
            if s.instruction and L in (Layout.matrix, Layout.bullets, Layout.table, Layout.timeline, Layout.two_columns):
                _box(slide, ctx, MSO_SHAPE.ROUNDED_RECTANGLE, W - MARGIN - Inches(5), H - Inches(1.15), Inches(5),
                     Inches(0.55), fill="accent", text=s.instruction, size=12, color="white", bold=True)
        slide.notes_slide.notes_text_frame.text = _notes_text(s, course)
    path.parent.mkdir(parents=True, exist_ok=True)
    prs.core_properties.title = course.inputs.title
    prs.core_properties.author = tpl.organisation
    prs.save(str(path))
    return path


# ------------------------------------------------------------------ QCM projetable
def render_qcm_pptx(course: Course, tpl: Template, path: Path) -> Path:
    """QCM de validation : une diapositive par question, bonne réponse et explication dans les notes."""
    from studio.models import EvalKind
    e = course.evaluation(EvalKind.qcm)
    ctx = _Ctx(tpl)
    prs = Presentation()
    prs.slide_width, prs.slide_height = W, H
    blank = prs.slide_layouts[6]
    questions = e.questions if e else []
    total = len(questions) + 2
    cover = Slide(id="qcm-cover", number=1, layout=Layout.cover, title=e.title if e else "QCM",
                  subtitle=f"{course.inputs.title} · {len(questions)} questions · seuil {e.pass_threshold:g} %" if e else "")
    slide = prs.slides.add_slide(blank)
    _cover(slide, ctx, cover, course)
    slide.notes_slide.notes_text_frame.text = (e.instructions if e else "") + "\n\n" + "\n".join(e.grading if e else [])
    obj_text = {o.id: o.text for o in course.objectives}
    for i, q in enumerate(questions, start=1):
        multi = len(q.correct) > 1
        s = Slide(id=q.id, number=i + 1, layout=Layout.quiz, title=f"Question {i} / {len(questions)}",
                  subtitle=f"{q.objective_id} · {obj_text.get(q.objective_id, '')[:90]}" + ("  ·  plusieurs réponses" if multi else ""),
                  items=[q.text], options=q.options, correct=q.correct)
        slide = prs.slides.add_slide(blank)
        slide.background.fill.solid()
        slide.background.fill.fore_color.rgb = ctx.c("white")
        _frame(slide, ctx, s, total)
        _quiz(slide, ctx, s)
        good = [f"{LETTERS[k]}. {q.options[k]}" for k in q.correct if k < len(q.options)]
        slide.notes_slide.notes_text_frame.text = (
            "Bonne(s) réponse(s) :\n" + "\n".join(f"- {g}" for g in good) +
            f"\n\nExplication : {q.explanation}\n\nObjectif : {q.objective_id} · Difficulté : {q.difficulty or 'moyen'}")
    end = Slide(id="qcm-end", number=total, layout=Layout.closing, title="Fin du QCM",
                subtitle="Correction collective et résultats par objectif")
    slide = prs.slides.add_slide(blank)
    _closing(slide, ctx, end, course)
    path.parent.mkdir(parents=True, exist_ok=True)
    prs.core_properties.title = f"QCM - {course.inputs.title}"
    prs.core_properties.author = tpl.organisation
    prs.save(str(path))
    return path


def enrich_original_pptx(course: Course, source: Path, path: Path) -> Path:
    """Copie du PowerPoint fourni, contenu visible inchangé, notes formateur ajoutées."""
    prs = Presentation(str(source))
    by_number = {s.source_number: s for s in course.slides if s.imported}
    for i, slide in enumerate(prs.slides, start=1):
        s = by_number.get(i)
        if not s:
            continue
        original = slide.notes_slide.notes_text_frame.text.strip() if slide.has_notes_slide else ""
        text = _notes_text(s, course)
        if original and original not in text:
            text = f"NOTES D'ORIGINE :\n{original}\n\n{text}"
        slide.notes_slide.notes_text_frame.text = text
    path.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(path))
    return path
