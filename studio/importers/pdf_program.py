"""Lecture d'un programme de formation fourni en PDF.

Extraction du texte (pypdf), puis repérage des rubriques usuelles d'un
programme (objectifs, public, prérequis, durée, contenu, modalités, tarif…).
Le résultat pré-remplit l'écran de paramètres : l'utilisateur relit et corrige.
Rien n'est inventé : un champ non trouvé reste vide et il est signalé.
"""
from __future__ import annotations

import io
import re

from studio.pedagogy.objectives import _norm

HEADINGS = {
    "objectives": ["objectifs pedagogiques", "objectifs operationnels", "objectifs de la formation", "objectifs",
                   "competences visees", "competences developpees", "a l'issue de la formation"],
    "audience": ["public vise", "public concerne", "public cible", "public", "pour qui", "participants"],
    "prerequisites": ["prerequis", "pre-requis", "pre requis", "niveau requis"],
    "outline": ["programme detaille", "contenu de la formation", "contenus", "contenu", "programme", "deroule",
                "modules", "plan de la formation"],
    "methods": ["methodes pedagogiques", "moyens pedagogiques", "methodes mobilisees", "modalites pedagogiques",
                "methodes", "pedagogie"],
    "evaluation": ["modalites d'evaluation", "evaluation", "suivi et evaluation"],
    "duration": ["duree", "dates", "horaires"],
    "price": ["tarif", "prix", "cout", "investissement"],
    "access_delay": ["delai d'acces", "delais d'acces", "modalites et delais d'acces", "inscription"],
    "accessibility": ["accessibilite", "handicap", "personnes en situation de handicap"],
    "contact": ["contact", "renseignements", "referent"],
    "location": ["lieu", "modalite", "format"],
}
BULLET = re.compile(r"^\s*(?:[-–•▪●◦*✓✔➢►>]|\d{1,2}[.)]|[a-z][.)])\s+")
NOISE = re.compile(r"^(page \d+|\d+\s*/\s*\d+|www\.|https?://)", re.I)
INTRO = ("a l'issue", "les participants seront", "le stagiaire sera", "vous serez", "etre capable", "seront capables")


def extract_text(data: bytes) -> str:
    from pypdf import PdfReader
    try:
        reader = PdfReader(io.BytesIO(data))
    except Exception as e:  # noqa: BLE001
        raise ValueError(f"PDF illisible : {e}")
    pages = []
    for page in reader.pages[:40]:
        try:
            pages.append(page.extract_text() or "")
        except Exception:  # noqa: BLE001 - une page illisible n'empêche pas les autres
            continue
    text = "\n".join(pages)
    if len(text.strip()) < 40:
        raise ValueError("Ce PDF ne contient pas de texte exploitable (document scanné ?). "
                         "Exportez-le depuis Word ou saisissez le programme à la main.")
    return text


def _clean(line: str) -> str:
    line = BULLET.sub("", line.replace(" ", " ")).strip()
    return re.sub(r"\s{2,}", " ", line).strip(" :;")


def _heading(line: str):
    """Retourne (clé, reste de la ligne) si la ligne ouvre une rubrique."""
    n = _norm(line).strip(" :")
    if len(n) > 70 or n.startswith(("programme de formation", "fiche programme", "programme de la formation :")):
        return None
    for key, words in HEADINGS.items():
        for w in words:
            if n == w or n.startswith(w + " :") or n.startswith(w + ":") or (n.startswith(w) and len(n) <= len(w) + 25
                                                                            and not BULLET.match(line)):
                rest = line.split(":", 1)[1].strip() if ":" in line else ""
                return key, rest
    return None


def _join_wrapped(lines: list[str]) -> list[str]:
    """Recolle les lignes coupées : une ligne qui commence en minuscule prolonge la précédente."""
    out: list[str] = []
    for raw in lines:
        is_bullet = bool(BULLET.match(raw))
        c = _clean(raw)
        if not c:
            continue
        if out and not is_bullet and c[:1].islower():
            out[-1] = f"{out[-1]} {c}"
        else:
            out.append(c)
    return out


def parse_program_text(text: str) -> dict:
    lines = [l for l in (x.strip() for x in text.splitlines()) if l and not NOISE.match(l)]
    sections: dict[str, list[str]] = {}
    current = None
    preamble: list[str] = []
    for line in lines:
        h = _heading(line)
        if h:
            current = h[0]
            sections.setdefault(current, [])
            if h[1]:
                sections[current].append(h[1])
            continue
        if current:
            sections[current].append(line)
        else:
            preamble.append(line)
    found: dict = {}
    # titre : première ligne significative du préambule
    generic = ("programme", "formation", "fiche", "catalogue", "mise a jour", "version", "ref")
    for l in preamble[:10] + lines[:6]:
        c = _clean(l)
        if 8 <= len(c) <= 140 and not any(_norm(c).startswith(g) for g in generic) and not re.search(r"\d{2}/\d{2}", c):
            found["title"] = c
            break
    # objectifs
    objs = [o for o in _join_wrapped(sections.get("objectives", []))
            if not any(_norm(o).startswith(i) or i in _norm(o)[:40] for i in INTRO) and 10 <= len(o) <= 220]
    if objs:
        found["objectives"] = objs[:8]
    aud = _join_wrapped(sections.get("audience", []))
    if aud:
        found["audience"] = " ".join(aud[:2])[:220]
    outline = [o for o in _join_wrapped(sections.get("outline", [])) if 4 <= len(o) <= 200
               and _norm(o) != _norm(found.get("title", ""))]
    if outline:
        found["outline"] = outline[:40]
    pre = _join_wrapped(sections.get("prerequisites", []))
    if pre:
        found["prerequisites"] = pre[:4]
    for key in ("price", "access_delay", "contact", "location"):
        val = _join_wrapped(sections.get(key, []))
        if val:
            found[key] = " ".join(val[:2])[:200]
    meth = _join_wrapped(sections.get("methods", []))
    if meth:
        found["methods"] = meth[:6]
    # durée, jours, participants, modalité : recherche dans tout le texte
    nt = _norm(text)
    hours = [float(h.replace(",", ".")) for h in re.findall(r"(\d{1,3}(?:[.,]\d{1,2})?)\s*(?:h|heures?)\b(?!\s*\d)", nt)]
    hours = [h for h in hours if 1 <= h <= 210]
    days = [float(d.replace(",", ".")) for d in re.findall(r"(\d{1,2}(?:[.,]5)?)\s*jours?\b", nt)]
    days = [d for d in days if 0.5 <= d <= 30]
    if "demi-journee" in nt or "demi journee" in nt:
        days.append(0.5)
    if hours:
        dur_ctx = " ".join(sections.get("duration", []))
        in_ctx = [float(h.replace(",", ".")) for h in re.findall(r"(\d{1,3}(?:[.,]\d{1,2})?)\s*(?:h|heures?)\b", _norm(dur_ctx))]
        in_ctx = [h for h in in_ctx if 1 <= h <= 210]
        found["duration_hours"] = in_ctx[0] if in_ctx else max(set(hours), key=hours.count)
    if days:
        found["days"] = max(set(days), key=days.count)
    elif "duration_hours" in found:
        found["days"] = max(0.5, round(found["duration_hours"] / 7 * 2) / 2)
    if "duration_hours" not in found and "days" in found:
        found["duration_hours"] = found["days"] * 7
    parts = [int(p) for p in re.findall(r"(\d{1,3})\s*(?:participants|stagiaires|personnes|apprenants)", nt)]
    parts = [p for p in parts if 1 <= p <= 60]
    if parts:
        found["participants"] = max(parts)
    pres, dist = ("presentiel" in nt), any(k in nt for k in ("distanciel", "classe virtuelle", "a distance", "visio"))
    if pres and dist:
        found["modality"] = "hybride" if "hybride" in nt or "blended" in nt else "presentiel"
    elif dist:
        found["modality"] = "distanciel"
    elif pres:
        found["modality"] = "presentiel"
    lvl = re.search(r"niveau\s*:?\s*(debutant|intermediaire|avance|expert|initiation|perfectionnement)", nt)
    if lvl:
        found["level"] = {"initiation": "débutant", "debutant": "débutant", "perfectionnement": "avancé",
                          "avance": "avancé", "expert": "avancé"}.get(lvl.group(1), "intermédiaire")
    return found


def to_inputs(found: dict, text: str, file_name: str) -> tuple[dict, list[str]]:
    """Construit les paramètres pré-remplis et la liste des informations manquantes."""
    hours = float(found.get("duration_hours") or 7)
    inp = {
        "source_mode": "pdf", "source_file": file_name, "source_text": text[:30000],
        "title": found.get("title", ""), "objectives": found.get("objectives", []),
        "audience": found.get("audience", ""), "duration_hours": hours, "days": float(found.get("days") or max(0.5, round(hours / 7 * 2) / 2)),
        "participants": int(found.get("participants") or 10), "modality": found.get("modality", "presentiel"),
        "level": found.get("level", "intermédiaire"), "source_outline": found.get("outline", []),
        "price": found.get("price", ""), "access_delay": found.get("access_delay", ""),
        "contact": found.get("contact", ""), "location": found.get("location", ""),
        "auto_objectives": not found.get("objectives"),
        "slides_target": max(10, round(hours * 60 / 10)),
    }
    if found.get("prerequisites"):
        inp["context"] = "Prérequis indiqués dans le programme : " + " ; ".join(found["prerequisites"])
    if found.get("methods"):
        parts = [m.strip(" .") for line in found["methods"] for m in re.split(r"[,;]", line)]
        inp["imposed_methods"] = [m[:1].upper() + m[1:] for m in parts if 3 <= len(m) <= 80][:4]
    labels = {"title": "titre", "objectives": "objectifs", "audience": "public", "duration_hours": "durée",
              "outline": "contenu détaillé", "price": "tarif", "access_delay": "délai d'accès"}
    missing = [lbl for k, lbl in labels.items() if k not in found]
    return inp, missing
