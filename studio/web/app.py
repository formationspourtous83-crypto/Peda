"""API et serveur de l'interface (FastAPI). Tout tourne en local."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Optional

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ValidationError

from studio import config, pipeline
from studio.models import (Activity, CaseStudy, Evaluation, MemoCard, Objective, Program, Project, Sequence, Slide,
                           TrainingInput)
from studio.pedagogy.analysis import missing_questions
from studio.pedagogy.architect import schedule
from studio.pedagogy.scenario import assign_slide_timing
from studio.projects import store
from studio.quality.checker import run_quality
from studio.render import template as tplmod

STATIC = Path(__file__).parent / "static"
app = FastAPI(title="Studio de production pédagogique")


# ------------------------------------------------------------------ accès protégé (mise en ligne)
@app.middleware("http")
async def password_guard(request, call_next):
    """Si STUDIO_PASSWORD est défini (serveur en ligne), tout l'accès exige identifiant et mot de passe.
    En local, sans cette variable, rien ne change."""
    import asyncio
    import base64
    import hmac
    import os
    password = os.environ.get("STUDIO_PASSWORD", "")
    if not password:
        return await call_next(request)
    user = os.environ.get("STUDIO_USER", "admin")
    header = request.headers.get("authorization", "")
    ok = False
    if header.lower().startswith("basic "):
        try:
            u, _, pw = base64.b64decode(header[6:]).decode("utf-8").partition(":")
            ok = hmac.compare_digest(u.encode(), user.encode()) & hmac.compare_digest(pw.encode(), password.encode())
        except (ValueError, UnicodeDecodeError):
            ok = False
    if ok:
        return await call_next(request)
    if header:
        await asyncio.sleep(1.5)  # ralentit les essais de mots de passe
    return Response("Accès réservé.", status_code=401,
                    headers={"WWW-Authenticate": 'Basic realm="Studio pedagogique", charset="UTF-8"'})
app.mount("/static", StaticFiles(directory=str(STATIC)), name="static")


@app.exception_handler(FileNotFoundError)
async def _nf(_, e):
    return JSONResponse({"detail": str(e)}, status_code=404)


@app.exception_handler(ValueError)
async def _ve(_, e):
    return JSONResponse({"detail": str(e)}, status_code=400)


@app.get("/", response_class=HTMLResponse)
def index():
    return (STATIC / "index.html").read_text(encoding="utf-8")


# ------------------------------------------------------------------ réglages
@app.get("/api/settings")
def get_settings():
    return config.public_settings(config.load_settings())


class SettingsIn(BaseModel):
    provider: str = "none"
    model: str = "claude-opus-5-5"
    api_key: Optional[str] = None
    base_url: str = ""
    effort: str = "high"
    budget_usd_per_project: float = 15.0
    organisation: Optional[str] = None


@app.post("/api/settings")
def set_settings(body: SettingsIn):
    s = config.load_settings()
    s.ai.provider, s.ai.model, s.ai.base_url = body.provider, body.model, body.base_url
    s.ai.effort, s.ai.budget_usd_per_project = body.effort, body.budget_usd_per_project
    if body.api_key and not body.api_key.startswith("••••"):
        s.ai.api_key = body.api_key.strip()
    if body.api_key == "":
        s.ai.api_key = ""
    if body.organisation:
        s.organisation = body.organisation
    config.save_settings(s)
    return config.public_settings(s)


# ------------------------------------------------------------------ templates
@app.get("/api/templates")
def templates():
    return tplmod.list_templates()


@app.get("/api/templates/{name}")
def get_template(name: str):
    return tplmod.load_template(name).model_dump(exclude={"path"})


class DupIn(BaseModel):
    source: str = "mind_impact"
    name: str
    label: str = ""


@app.post("/api/templates")
def dup_template(body: DupIn):
    return tplmod.duplicate_template(body.source, body.name, body.label).model_dump(exclude={"path"})


@app.put("/api/templates/{name}")
def put_template(name: str, body: dict):
    if name == "mind_impact" and body.get("name", name) != name:
        raise ValueError("Nom incohérent.")
    t = tplmod.Template.model_validate({**tplmod.load_template(name).model_dump(exclude={"path"}), **body, "name": name})
    tplmod.save_template(t)
    return t.model_dump(exclude={"path"})


@app.post("/api/templates/{name}/logo")
async def upload_logo(name: str, file: UploadFile = File(...)):
    ext = Path(file.filename or "").suffix.lower()
    if ext not in (".png", ".jpg", ".jpeg"):
        raise ValueError("Logo : PNG ou JPG uniquement.")
    t = tplmod.load_template(name)
    dest = Path(t.path) / f"logo{ext}"
    dest.write_bytes(await file.read())
    t.logo = dest.name
    tplmod.save_template(t)
    return {"logo": t.logo}


# ------------------------------------------------------------------ projets
class NewProject(BaseModel):
    name: str = ""
    inputs: TrainingInput = TrainingInput()
    generator: str = "auto"
    template: str = "mind_impact"


# ------------------------------------------------------------------ imports (programme PDF, PowerPoint)
MAX_UPLOAD = 60 * 1024 * 1024


@app.post("/api/import/{kind}")
async def import_source(kind: str, file: UploadFile = File(...)):
    """Lit un programme PDF ou un PowerPoint et crée un projet pré-rempli à relire."""
    from studio.importers import pdf_program, pptx_deck
    data = await file.read()
    if len(data) > MAX_UPLOAD:
        raise ValueError("Fichier trop volumineux (60 Mo maximum).")
    name = file.filename or f"source.{kind}"
    ext = Path(name).suffix.lower()
    deck = []
    if kind == "pdf":
        if ext != ".pdf":
            raise ValueError("Choisissez un fichier .pdf.")
        text = pdf_program.extract_text(data)
        found = pdf_program.parse_program_text(text)
        fields, missing = pdf_program.to_inputs(found, text, name)
    elif kind == "pptx":
        if ext != ".pptx":
            raise ValueError("Choisissez un fichier .pptx (format PowerPoint 2007 ou plus récent).")
        deck = pptx_deck.read_deck(data)
        fields, missing = pptx_deck.deck_to_inputs(deck, name)
    else:
        raise ValueError("Type d'import inconnu.")
    inputs = TrainingInput.model_validate({**TrainingInput().model_dump(), **fields})
    p = pipeline.new_project_from_inputs(inputs.title or Path(name).stem, inputs, "auto", "mind_impact")
    inputs.source_file = store.save_source(p.id, name, data)
    p.course.inputs = inputs
    p.course.imported_deck = deck
    store.save(p)
    view = _project_view(p)
    view["import_report"] = {"missing": missing, "slides": len(deck), "outline": len(inputs.source_outline),
                             "objectives": len(inputs.objectives)}
    return view


@app.get("/api/projects/{pid}/source")
def get_source(pid: str):
    p = store.load(pid)
    f = store.source_path(pid, p.course.inputs.source_file)
    if not f:
        raise FileNotFoundError("Aucun fichier source pour ce projet.")
    return FileResponse(f, filename=f.name)


@app.get("/api/projects/{pid}/site", response_class=HTMLResponse)
def site_preview(pid: str):
    """Aperçu en direct du mini-site des fiches mémo."""
    from studio.render.site_renderer import render_site_html
    p = store.load(pid)
    return render_site_html(p.course, tplmod.load_template(p.template))


@app.get("/api/projects")
def projects():
    return store.list_projects()


@app.post("/api/projects")
def create(body: NewProject):
    p = pipeline.new_project_from_inputs(body.name or body.inputs.title or "Nouvelle formation", body.inputs,
                                         body.generator, body.template)
    return _project_view(p)


def _project_view(p: Project) -> dict:
    d = json.loads(p.model_dump_json())
    d["schedule"] = schedule(p.course) if p.course.sessions else []
    d["running"] = pipeline.is_running(p.id)
    d["questions"] = [q.model_dump() for q in missing_questions(p.course.inputs)]
    return d


@app.get("/api/projects/{pid}")
def get_project(pid: str):
    return _project_view(store.load(pid))


@app.delete("/api/projects/{pid}")
def delete_project(pid: str):
    store.delete(pid)
    return {"ok": True}


class InputsIn(BaseModel):
    inputs: TrainingInput
    name: Optional[str] = None
    generator: Optional[str] = None
    template: Optional[str] = None


@app.put("/api/projects/{pid}/inputs")
def put_inputs(pid: str, body: InputsIn):
    p = store.load(pid)
    if p.course.sequences:
        store.snapshot(p, "Avant modification des paramètres")
    # le texte et le fichier source ne transitent pas par le formulaire : on les conserve
    keep = p.course.inputs
    body.inputs.source_text = body.inputs.source_text or keep.source_text
    body.inputs.source_file = body.inputs.source_file or keep.source_file
    if not body.inputs.source_outline:
        body.inputs.source_outline = keep.source_outline
    p.course.inputs = body.inputs
    if body.name:
        p.name = body.name
    if body.generator:
        p.generator = body.generator
    if body.template:
        p.template = body.template
    store.save(p)
    return {"questions": [q.model_dump() for q in missing_questions(body.inputs)]}


@app.post("/api/check")
def check_inputs(inputs: TrainingInput):
    return [q.model_dump() for q in missing_questions(inputs)]


def _busy(pid):
    if pipeline.is_running(pid):
        raise HTTPException(409, "Un traitement est déjà en cours sur ce projet.")


@app.post("/api/projects/{pid}/run/{action}")
def run(pid: str, action: str, body: Optional[dict] = None):
    if action not in ("plan", "produce", "export", "all", "quality", "slides", "activities", "evaluations",
                      "program", "documents", "qcm", "cards", "cases"):
        raise ValueError("Action inconnue.")
    _busy(pid)
    store.load(pid)
    prog = pipeline.start_job(pid, action, **(body or {}))
    return prog.as_dict()


@app.get("/api/projects/{pid}/progress")
def progress(pid: str):
    prog = pipeline.get_progress(pid)
    if not prog:
        p = store.load(pid)
        prog = pipeline.Progress(pid)
        for k in p.course.meta.completed_stages:
            if k in prog.stages:
                prog.stages[k] = "done"
    return prog.as_dict()


class PlanEdits(BaseModel):
    objectives: list[dict] = []
    sequences: list[dict] = []


@app.put("/api/projects/{pid}/plan")
def edit_plan(pid: str, body: PlanEdits):
    """Validation du programme : l'utilisateur corrige objectifs, titres et messages clés."""
    _busy(pid)
    p = store.load(pid)
    store.snapshot(p, "Avant modification du programme")
    c = p.course
    for o in body.objectives:
        obj = c.objective(o.get("id", ""))
        if obj and o.get("text"):
            obj.text = o["text"].strip()
        if obj and "criterion" in o:
            obj.criterion = o["criterion"]
    for s in body.sequences:
        seq = c.sequence(s.get("id", ""))
        if not seq:
            continue
        if s.get("title"):
            seq.title = s["title"].strip()
        if "key_messages" in s:
            seq.key_messages = [m.strip() for m in s["key_messages"] if m and m.strip()]
    c.program.operational_objectives = [o.text for o in c.objectives]
    for d in c.program.detailed:
        seq = c.sequence(d.sequence_id)
        if seq:
            d.title, d.contents = seq.title, list(seq.key_messages)
    # le contenu produit à partir de l'ancien plan doit être régénéré
    c.meta.completed_stages = [k for k in c.meta.completed_stages if ":" not in k and k in pipeline.PLAN_STAGES]
    store.save(p)
    return _project_view(p)


KINDS = {"slide": (Slide, "slides"), "activity": (Activity, "activities"), "case": (CaseStudy, "cases"),
         "card": (MemoCard, "documents.cards"),
         "evaluation": (Evaluation, "evaluations"), "objective": (Objective, "objectives"),
         "sequence": (Sequence, "sequences")}


@app.put("/api/projects/{pid}/element/{kind}/{eid}")
def edit_element(pid: str, kind: str, eid: str, body: dict[str, Any]):
    """Modification manuelle d'un élément (diapositive, activité, cas, évaluation, programme…)."""
    _busy(pid)
    p = store.load(pid)
    c = p.course
    store.snapshot(p, f"Avant modification manuelle : {kind} {eid}")
    if kind == "program":
        try:
            c.program = Program.model_validate({**c.program.model_dump(), **body})
        except ValidationError as e:
            raise ValueError(str(e))
    else:
        if kind not in KINDS:
            raise ValueError("Type d'élément inconnu.")
        model, attr = KINDS[kind]
        items = c.documents.cards if attr == "documents.cards" else getattr(c, attr)
        idx = next((i for i, x in enumerate(items) if x.id == eid), None)
        if idx is None:
            raise FileNotFoundError(f"{kind} {eid} introuvable")
        protected = {"id", "sequence_id", "number", "kind", "imported", "source_number"} if kind != "evaluation" else {"id", "kind"}
        merged = {**items[idx].model_dump(), **{k: v for k, v in body.items() if k not in protected}}
        try:
            items[idx] = model.model_validate(merged)
        except ValidationError as e:
            raise ValueError(str(e))
        if kind == "activity":
            assign_slide_timing(c)
    c.quality = run_quality(c, banned=tplmod.load_template(p.template).banned)
    store.save(p)
    return _project_view(p)


@app.post("/api/projects/{pid}/duplicate")
def duplicate(pid: str):
    return _project_view(store.duplicate(store.load(pid)))


@app.post("/api/projects/{pid}/restore/{number}")
def restore(pid: str, number: int):
    _busy(pid)
    return _project_view(store.restore(store.load(pid), number))


@app.get("/api/projects/{pid}/download")
def download(pid: str):
    p = store.load(pid)
    z = store.export_dir(pid) / f"{store.slugify(p.name)}.zip"
    if not z.exists():
        raise FileNotFoundError("Aucun export : lancez d'abord l'export.")
    return FileResponse(z, filename=z.name, media_type="application/zip")


@app.get("/api/projects/{pid}/file")
def get_file(pid: str, path: str):
    p = store.load(pid)
    root = (store.export_dir(pid) / store.slugify(p.name)).resolve()
    f = (root / path).resolve()
    if root not in f.parents or not f.is_file():
        raise FileNotFoundError("Fichier introuvable.")
    return FileResponse(f, filename=f.name)


@app.get("/api/projects/{pid}/json")
def export_json(pid: str):
    p = store.load(pid)
    return Response(p.model_dump_json(indent=1), media_type="application/json",
                    headers={"Content-Disposition": f'attachment; filename="{store.slugify(p.name)}.json"'})


@app.post("/api/projects/import")
async def import_json(file: UploadFile = File(...)):
    try:
        data = Project.model_validate_json(await file.read())
    except ValidationError:
        raise ValueError("Fichier de projet invalide (exportez-le depuis le studio, format .json).")
    p = store.create_project(data.name, template=data.template)
    p.course, p.status, p.generator = data.course, data.status, data.generator
    store.save(p)
    return _project_view(p)


@app.post("/api/demo")
def demo():
    from demo.demo_course import build_demo_project
    return _project_view(build_demo_project())
