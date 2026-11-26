"""Modèle documentaire intermédiaire, neutre vis-à-vis du format.

Un document est une liste de blocs ; le même document est rendu en DOCX et en PDF.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Union


@dataclass
class Heading:
    text: str
    level: int = 1


@dataclass
class Para:
    text: str
    style: str = "normal"        # normal / muted / bold / small / italic


@dataclass
class Bullets:
    items: list[str]
    numbered: bool = False


@dataclass
class Table:
    rows: list[list[str]]
    header: bool = True
    widths: list[float] = field(default_factory=list)   # proportions


@dataclass
class Callout:
    title: str
    items: list[str] = field(default_factory=list)
    text: str = ""
    kind: str = "info"           # info / warning / success


@dataclass
class Checklist:
    items: list[str]
    lines: int = 0               # lignes d'écriture sous chaque item


@dataclass
class PageBreak:
    pass


Block = Union[Heading, Para, Bullets, Table, Callout, Checklist, PageBreak]


@dataclass
class Document:
    title: str
    subtitle: str = ""
    audience: str = "formateur"   # formateur / participant
    blocks: list[Block] = field(default_factory=list)

    def h(self, text, level=1):
        self.blocks.append(Heading(text, level))

    def p(self, text, style="normal"):
        if text:
            self.blocks.append(Para(text, style))

    def ul(self, items, numbered=False):
        items = [i for i in items if i]
        if items:
            self.blocks.append(Bullets(items, numbered))

    def table(self, rows, header=True, widths=None):
        if rows:
            self.blocks.append(Table(rows, header, widths or []))

    def kv(self, pairs: list[tuple[str, str]]):
        rows = [[k, v] for k, v in pairs if v]
        if rows:
            self.blocks.append(Table(rows, header=False, widths=[0.28, 0.72]))

    def callout(self, title, items=None, text="", kind="info"):
        self.blocks.append(Callout(title, [i for i in (items or []) if i], text, kind))

    def checklist(self, items, lines=0):
        self.blocks.append(Checklist(items, lines))

    def br(self):
        self.blocks.append(PageBreak())
