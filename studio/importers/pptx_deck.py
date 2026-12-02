"""Lecture d'un PowerPoint existant.

Le support fourni est conservé tel quel : le studio en extrait la structure
(titres, textes, notes) pour concevoir le déroulé, les cas pratiques, le QCM,
les fiches mémo et le dossier Qualiopi, puis produit une copie du fichier
enrichie de notes formateur.
"""
from __future__ import annotations

import io

from studio.models import ImportedSlide
from studio.pedagogy.objectives import _norm

GENERIC_TITLES = {"merci", "questions", "sommaire", "agenda", "programme", "introduction", "conclusion",
                  "pause", "tour de table", "plan", "bienvenue", "vos questions", "fin"}


def _shape_texts(shape) -> list[str]:
    out: list[str] = []
    if getattr(shape, "has_text_frame", False) and shape.has_text_frame:
        for p in shape.text_frame.paragraphs:
            t = "".join(r.text for r in p.runs).strip()
            if t:
                out.append(t)
    if getattr(shape, "has_table", False) and shape.has_table:
        for row in shape.table.rows:
            cells = [c.text.strip() for c in row.cells if c.text.strip()]
            if cells:
                out.append(" | ".join(cells))
    if shape.shape_type == 6:  # groupe
        for sh in shape.shapes:
            out += _shape_texts(sh)
    return out


def read_deck(data: bytes) -> list[ImportedSlide]:
    from pptx import Presentation
    try:
        prs = Presentation(io.BytesIO(data))
    except Exception as e:  # noqa: BLE001
        raise ValueError(f"PowerPoint illisible ({e}). Enregistrez-le au format .pptx puis réessayez.")
    slides: list[ImportedSlide] = []
    for i, sl in enumerate(prs.slides, start=1):
        title = ""
        if sl.shapes.title is not None and sl.shapes.title.has_text_frame:
            title = sl.shapes.title.text_frame.text.strip()
        texts: list[str] = []
        for sh in sl.shapes:
            if sl.shapes.title is not None and sh.shape_id == sl.shapes.title.shape_id:
                continue
            texts += _shape_texts(sh)
        if not title and texts:
            title, texts = texts[0][:120], texts[1:]
        notes = ""
        if sl.has_notes_slide:
            notes = sl.notes_slide.notes_text_frame.text.strip()
        slides.append(ImportedSlide(number=i, title=" ".join(title.split()), texts=[" ".join(t.split()) for t in texts][:20],
                                    notes=notes[:3000]))
    if not slides:
        raise ValueError("Le PowerPoint ne contient aucune diapositive.")
    return slides


def deck_to_inputs(slides: list[ImportedSlide], file_name: str) -> tuple[dict, list[str]]:
    title = slides[0].title or file_name.rsplit(".", 1)[0]
    subtitle = slides[0].texts[0] if slides[0].texts else ""
    objectives: list[str] = []
    for s in slides[:8]:
        if "objectif" in _norm(s.title):
            objectives = [t for t in s.texts if 10 <= len(t) <= 220][:6]
            break
    outline = []
    seen = set()
    for s in slides[1:]:
        n = _norm(s.title).strip(" .:!?")
        if s.title and n not in GENERIC_TITLES and n not in seen and "objectif" not in n:
            seen.add(n)
            outline.append(s.title)
    n = len(slides)
    hours = 7.0 if n >= 25 else 3.5
    text = "\n\n".join(f"[Diapositive {s.number}] {s.title}\n" + "\n".join(s.texts) +
                       (f"\nNotes : {s.notes}" if s.notes else "") for s in slides)
    inp = {
        "source_mode": "pptx", "source_file": file_name, "source_text": text[:30000],
        "title": title, "objectives": objectives, "auto_objectives": not objectives,
        "slides_target": n, "source_outline": outline[:40], "duration_hours": hours,
        "days": 1.0 if hours > 4 else 0.5, "audience": subtitle if 3 <= len(subtitle) <= 120 and "objectif" not in _norm(subtitle) else "",
    }
    missing = [x for x, ok in [("objectifs", bool(objectives)), ("public", bool(inp["audience"])),
                               ("durée (estimée d'après le nombre de diapositives)", False)] if not ok]
    return inp, missing
