"""Export des livrables : arborescence normée, formats PPTX/DOCX/PDF/XLSX, ZIP final."""
from __future__ import annotations

import shutil
import zipfile
from pathlib import Path
from typing import Callable, Optional

from studio.models import Course, EvalKind
from studio.render import builders
from studio.render.docx_renderer import render_docx
from studio.render.pdf_renderer import convert_with_libreoffice, render_pdf
from studio.render.pptx_renderer import enrich_original_pptx, render_pptx, render_qcm_pptx
from studio.render.site_renderer import render_site
from studio.render.template import Template
from studio.render.xlsx_renderer import evaluations_workbook, qcm_workbook, quality_workbook, scenario_workbook

FOLDERS = ["01_PROGRAMME", "02_POWERPOINT", "03_NOTES_FORMATEUR", "04_ACTIVITES", "05_CAS_PRATIQUES",
           "06_EVALUATIONS", "07_LIVRET_PARTICIPANT", "08_CORRIGES", "09_EXPORT_FINAL", "10_CONTROLE_QUALITE",
           "11_SITE_FICHES_MEMO", "12_DOSSIER_QUALIOPI"]


def _both(doc, tpl, folder: Path, stem: str, landscape=False) -> list[Path]:
    return [render_docx(doc, tpl, folder / f"{stem}.docx", landscape),
            render_pdf(doc, tpl, folder / f"{stem}.pdf", landscape)]


def export_all(course: Course, tpl: Template, out_root: Path, project_name: str,
               progress: Optional[Callable[[str], None]] = None, pptx_pdf: bool = True,
               source_file: Optional[Path] = None) -> dict:
    """Génère tous les livrables. Retourne {"root", "zip", "files", "warnings"}."""
    say = progress or (lambda m: None)
    root = out_root / _safe(project_name)
    if root.exists():
        shutil.rmtree(root)
    for f in FOLDERS:
        (root / f).mkdir(parents=True, exist_ok=True)
    files: list[Path] = []
    warnings: list[str] = []
    stem = _safe(course.inputs.title)[:40]

    say("Programme")
    files += _both(builders.programme(course), tpl, root / "01_PROGRAMME", "Programme_de_formation")
    if source_file and source_file.suffix.lower() == ".pdf":
        shutil.copy2(source_file, root / "01_PROGRAMME" / f"Programme_fourni_{source_file.name}")

    say("PowerPoint")
    if course.imported_deck and source_file and source_file.suffix.lower() == ".pptx":
        shutil.copy2(source_file, root / "02_POWERPOINT" / f"Original_{source_file.name}")
        pptx = enrich_original_pptx(course, source_file, root / "02_POWERPOINT" / f"{stem}_avec_notes_formateur.pptx")
    else:
        if course.imported_deck:
            warnings.append("PowerPoint d'origine introuvable dans le projet : support reconstruit à partir du contenu importé.")
        pptx = render_pptx(course, tpl, root / "02_POWERPOINT" / f"{stem}.pptx")
    files.append(pptx)
    if pptx_pdf:
        pdf = convert_with_libreoffice(pptx, root / "02_POWERPOINT")
        if pdf:
            files.append(pdf)
        else:
            warnings.append("PDF du PowerPoint non généré : LibreOffice absent. Exporter depuis PowerPoint si besoin.")

    say("Déroulé pédagogique")
    files += _both(builders.deroule_doc(course), tpl, root / "03_NOTES_FORMATEUR", "Deroule_pedagogique", landscape=True)
    say("Notes formateur")
    files += _both(builders.trainer_guide(course), tpl, root / "03_NOTES_FORMATEUR", "Guide_animation_notes_formateur")
    files.append(scenario_workbook(course, tpl, root / "03_NOTES_FORMATEUR" / "Deroule_pedagogique.xlsx"))

    say("Activités")
    files += _both(builders.activities_doc(course), tpl, root / "04_ACTIVITES", "Fiches_activites_formateur")
    files += _both(builders.activities_doc(course, participant=True), tpl, root / "04_ACTIVITES", "Fiches_exercices_participant")

    say("Cas pratiques")
    files += _both(builders.cases_doc(course), tpl, root / "05_CAS_PRATIQUES", "Cas_pratiques_participant")
    files += _both(builders.cases_doc(course, with_solution=True), tpl, root / "05_CAS_PRATIQUES",
                   "Cas_pratiques_guide_animateur")

    say("Évaluations")
    names = {EvalKind.diagnostic: "Evaluation_diagnostique", EvalKind.final: "Evaluation_finale",
             EvalKind.satisfaction: "Questionnaire_satisfaction_a_chaud"}
    for kind, name in names.items():
        e = course.evaluation(kind)
        if e:
            files += _both(builders.evaluation_doc(course, e), tpl, root / "06_EVALUATIONS", name)
    files.append(evaluations_workbook(course, tpl, root / "06_EVALUATIONS" / "Evaluations_et_notation.xlsx"))
    if course.evaluation(EvalKind.qcm):
        say("QCM de validation")
        qpptx = render_qcm_pptx(course, tpl, root / "06_EVALUATIONS" / "QCM_validation_competences.pptx")
        files.append(qpptx)
        files += _both(builders.qcm_doc(course), tpl, root / "06_EVALUATIONS", "QCM_validation_competences")
        files.append(qcm_workbook(course, tpl, root / "06_EVALUATIONS" / "QCM_correction_automatique.xlsx"))
        files += _both(builders.qcm_doc(course, with_answers=True), tpl, root / "08_CORRIGES", "QCM_corrige")

    say("Livret participant")
    files += _both(builders.participant_booklet(course), tpl, root / "07_LIVRET_PARTICIPANT", "Livret_participant")
    files += _both(builders.memo_doc(course), tpl, root / "07_LIVRET_PARTICIPANT", "Fiche_memo")
    files += _both(builders.action_plan_doc(course), tpl, root / "07_LIVRET_PARTICIPANT", "Plan_action_feuille_de_route")

    say("Corrigés")
    files += _both(builders.corrections_doc(course), tpl, root / "08_CORRIGES", "Corriges")
    files += _both(builders.cases_doc(course, with_solution=True), tpl, root / "08_CORRIGES", "Cas_pratiques_corriges")

    say("Contrôle qualité")
    files += _both(builders.quality_doc(course), tpl, root / "10_CONTROLE_QUALITE", "Rapport_controle_qualite")
    files.append(quality_workbook(course, tpl, root / "10_CONTROLE_QUALITE" / "Controle_qualite.xlsx"))

    say("Site des fiches mémo")
    files.append(render_site(course, tpl, root / "11_SITE_FICHES_MEMO"))

    say("Dossier Qualiopi")
    files += _both(builders.qualiopi_doc(course), tpl, root / "12_DOSSIER_QUALIOPI", "Dossier_preuves_Qualiopi")

    say("Export final")
    final = root / "09_EXPORT_FINAL"
    for p in [pptx, root / "02_POWERPOINT" / f"{pptx.stem}.pdf", root / "01_PROGRAMME" / "Programme_de_formation.pdf",
              root / "03_NOTES_FORMATEUR" / "Deroule_pedagogique.pdf",
              root / "07_LIVRET_PARTICIPANT" / "Livret_participant.pdf",
              root / "06_EVALUATIONS" / "QCM_validation_competences.pptx",
              root / "05_CAS_PRATIQUES" / "Cas_pratiques_guide_animateur.pdf",
              root / "03_NOTES_FORMATEUR" / "Guide_animation_notes_formateur.pdf"]:
        if p.exists():
            shutil.copy2(p, final / p.name)
    shutil.copy2(root / "11_SITE_FICHES_MEMO" / "index.html", final / "Site_fiches_memo.html")
    (final / "LISEZ-MOI.txt").write_text(_readme(course, tpl, warnings), encoding="utf-8")

    zpath = out_root / f"{_safe(project_name)}.zip"
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(root.rglob("*")):
            if p.is_file():
                z.write(p, Path(_safe(project_name)) / p.relative_to(root))
    return {"root": str(root), "zip": str(zpath),
            "files": [str(p.relative_to(root)) for p in sorted(root.rglob("*")) if p.is_file()],
            "warnings": warnings}


def _safe(s: str) -> str:
    from studio.projects.store import slugify
    return slugify(s)


def _readme(course: Course, tpl: Template, warnings: list[str]) -> str:
    q = course.quality
    lines = [f"{course.inputs.title}", f"Pack pédagogique produit par le studio {tpl.organisation}.", "",
             f"Score qualité : {q.score:g}/100" if q else "Contrôle qualité non exécuté.", "",
             "Contenu des dossiers :"] + [f"  {f}" for f in FOLDERS] + [""]
    if q and q.human_validation:
        lines += ["À valider avant diffusion :"] + [f"  - {h}" for h in q.human_validation] + [""]
    if warnings:
        lines += ["Avertissements :"] + [f"  - {w}" for w in warnings]
    return "\n".join(lines)
