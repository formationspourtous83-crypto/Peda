"""Templates visuels : chargement, liste, duplication."""
from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

from pydantic import BaseModel, Field

from studio import config


class Colors(BaseModel):
    primary: str = "1B2A49"
    secondary: str = "00A6A6"
    accent: str = "F2A541"
    text: str = "1F2933"
    muted: str = "6B7280"
    light: str = "F3F6F9"
    white: str = "FFFFFF"


class Fonts(BaseModel):
    heading: str = "Calibri"
    body: str = "Calibri"


class Template(BaseModel):
    name: str = "mind_impact"
    label: str = "Mind Impact"
    organisation: str = "Mind Impact"
    slogan: str = ""
    logo: str = ""
    colors: Colors = Field(default_factory=Colors)
    fonts: Fonts = Field(default_factory=Fonts)
    pptx: dict = Field(default_factory=lambda: {"title_size": 30, "body_size": 18,
                                                "show_slide_number": True, "show_footer": True})
    docx: dict = Field(default_factory=lambda: {"title_size": 22, "h1_size": 16, "h2_size": 13, "body_size": 10.5})
    cover: dict = Field(default_factory=dict)
    footer: str = ""
    numbering: dict = Field(default_factory=lambda: {"slides": True, "pages": True})
    brand_lexicon: dict = Field(default_factory=dict)
    note: str = ""
    path: str = ""

    @property
    def banned(self) -> list[str]:
        return list(self.brand_lexicon.get("banned", []))

    def logo_path(self) -> Path | None:
        if not self.logo:
            return None
        p = Path(self.path) / self.logo
        return p if p.exists() else None

    def rgb(self, key: str) -> tuple[int, int, int]:
        h = getattr(self.colors, key).lstrip("#")
        return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def load_template(name: str = "mind_impact") -> Template:
    d = config.TEMPLATES_DIR / name
    f = d / "template.json"
    if not f.exists():
        d = config.TEMPLATES_DIR / "mind_impact"
        f = d / "template.json"
    t = Template.model_validate(json.loads(f.read_text(encoding="utf-8"))) if f.exists() else Template()
    t.path = str(d)
    return t


def list_templates() -> list[dict]:
    out = []
    if config.TEMPLATES_DIR.exists():
        for d in sorted(config.TEMPLATES_DIR.iterdir()):
            if (d / "template.json").exists():
                t = load_template(d.name)
                out.append({"name": d.name, "label": t.label})
    return out


def save_template(t: Template) -> None:
    if not re.fullmatch(r"[a-z0-9_-]+", t.name):
        raise ValueError("Nom de template : lettres minuscules, chiffres, tirets.")
    d = config.TEMPLATES_DIR / t.name
    d.mkdir(parents=True, exist_ok=True)
    (d / "template.json").write_text(t.model_dump_json(indent=2, exclude={"path"}), encoding="utf-8")


def duplicate_template(src: str, new_name: str, label: str = "") -> Template:
    if not re.fullmatch(r"[a-z0-9_-]+", new_name):
        raise ValueError("Nom de template : lettres minuscules, chiffres, tirets.")
    s, d = config.TEMPLATES_DIR / src, config.TEMPLATES_DIR / new_name
    if d.exists():
        raise ValueError("Ce template existe déjà.")
    shutil.copytree(s, d)
    t = load_template(new_name)
    t.name, t.label = new_name, label or new_name
    save_template(t)
    return load_template(new_name)
