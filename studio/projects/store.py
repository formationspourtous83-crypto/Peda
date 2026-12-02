"""Gestion des projets : création, sauvegarde, versions, restauration.

Arborescence : data/projects/<id>/
    project.json        état courant
    versions/vNNN.json  instantanés (créés avant chaque modification importante)
    logs/ai.jsonl       journal des appels IA
    export/             livrables générés
"""
from __future__ import annotations

import json
import re
import shutil
import threading
import unicodedata
import uuid
from pathlib import Path
from typing import Optional

from studio import config
from studio.models import Project, TrainingInput, VersionInfo, now_iso

_lock = threading.RLock()


def projects_dir() -> Path:
    p = config.DATA_DIR / "projects"
    p.mkdir(parents=True, exist_ok=True)
    return p


def slugify(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    s = re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_")
    return s[:50] or "formation"


def project_dir(pid: str) -> Path:
    if not re.fullmatch(r"[A-Za-z0-9_-]+", pid):
        raise ValueError("Identifiant de projet invalide.")
    return projects_dir() / pid


def create_project(name: str, inputs: Optional[TrainingInput] = None, template: str = "mind_impact") -> Project:
    pid = f"{slugify(name)}_{uuid.uuid4().hex[:6]}"
    p = Project(id=pid, name=name or "Nouvelle formation", template=template)
    if inputs:
        p.course.inputs = inputs
    save(p)
    return p


def save(p: Project) -> None:
    with _lock:
        d = project_dir(p.id)
        d.mkdir(parents=True, exist_ok=True)
        p.updated_at = now_iso()
        tmp = d / "project.json.tmp"
        tmp.write_text(p.model_dump_json(indent=1), encoding="utf-8")
        tmp.replace(d / "project.json")  # écriture atomique


def load(pid: str) -> Project:
    f = project_dir(pid) / "project.json"
    if not f.exists():
        raise FileNotFoundError(f"Projet introuvable : {pid}")
    return Project.model_validate_json(f.read_text(encoding="utf-8"))


def list_projects() -> list[dict]:
    out = []
    for d in sorted(projects_dir().iterdir(), key=lambda x: x.stat().st_mtime, reverse=True):
        f = d / "project.json"
        if not f.exists():
            continue
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        q = (data.get("course") or {}).get("quality") or {}
        out.append({"id": data["id"], "name": data["name"], "status": data.get("status"),
                    "updated_at": data.get("updated_at"), "score": q.get("score"),
                    "slides": len((data.get("course") or {}).get("slides", [])),
                    "versions": len(data.get("versions", []))})
    return out


def snapshot(p: Project, label: str) -> VersionInfo:
    """Enregistre l'état courant comme nouvelle version (avant modification)."""
    with _lock:
        vdir = project_dir(p.id) / "versions"
        vdir.mkdir(parents=True, exist_ok=True)
        number = (max((v.number for v in p.versions), default=0)) + 1
        info = VersionInfo(number=number, label=label)
        p.versions.append(info)
        (vdir / f"v{number:03d}.json").write_text(p.model_dump_json(indent=1), encoding="utf-8")
        save(p)
        return info


def restore(p: Project, number: int) -> Project:
    f = project_dir(p.id) / "versions" / f"v{number:03d}.json"
    if not f.exists():
        raise FileNotFoundError(f"Version {number} introuvable.")
    snapshot(p, f"Avant restauration de la version {number}")
    old = Project.model_validate_json(f.read_text(encoding="utf-8"))
    old.versions = p.versions  # l'historique complet est conservé
    save(old)
    return old


def duplicate(p: Project) -> Project:
    q = create_project(p.name + " (copie)", template=p.template)
    q.course = p.course.model_copy(deep=True)
    q.status = p.status
    src = source_path(p.id, p.course.inputs.source_file)
    if src:
        save_source(q.id, src.name, src.read_bytes())
    save(q)
    return q


def delete(pid: str) -> None:
    shutil.rmtree(project_dir(pid), ignore_errors=True)


def log_path(pid: str) -> Path:
    return project_dir(pid) / "logs" / "ai.jsonl"


def source_dir(pid: str) -> Path:
    return project_dir(pid) / "source"


def source_path(pid: str, name: str) -> Optional[Path]:
    """Fichier fourni par l'utilisateur (programme PDF ou PowerPoint), conservé dans le projet."""
    if not name:
        return None
    f = source_dir(pid) / Path(name).name
    return f if f.exists() else None


def save_source(pid: str, name: str, data: bytes) -> str:
    safe = re.sub(r"[^A-Za-z0-9._-]+", "_", Path(name).name)[-80:] or "source"
    d = source_dir(pid)
    d.mkdir(parents=True, exist_ok=True)
    (d / safe).write_bytes(data)
    return safe


def export_dir(pid: str) -> Path:
    return project_dir(pid) / "export"
