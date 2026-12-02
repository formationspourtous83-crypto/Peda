"""Classeurs Excel : déroulé minuté, évaluations avec barème calculé, satisfaction, qualité."""
from __future__ import annotations

from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

from studio.models import Course, EvalKind, QuestionType
from studio.pedagogy.architect import schedule
from studio.render.template import Template

LETTERS = "ABCDEFGH"
THIN = Side(style="thin", color="C8CED6")


def _sheet(wb, title, headers, rows, tpl: Template, widths=None):
    ws = wb.create_sheet(title[:31])
    ws.append(headers)
    for r in rows:
        ws.append(r)
    head_fill = PatternFill("solid", fgColor=tpl.colors.primary)
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = head_fill
        c.alignment = Alignment(wrap_text=True, vertical="center")
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
            c.border = Border(top=THIN, bottom=THIN, left=THIN, right=THIN)
    for i, w in enumerate(widths or [], start=1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "A2"
    return ws


def scenario_workbook(course: Course, tpl: Template, path: Path) -> Path:
    wb = Workbook()
    wb.remove(wb.active)
    rows = []
    for r in schedule(course):
        seq = course.sequence(r["sequence_id"]) if r["sequence_id"] else None
        acts = [a for a in course.activities if seq and a.sequence_id == seq.id]
        slides = [s.number for s in course.slides if seq and s.sequence_id == seq.id]
        rows.append([r["session"], r["start"], r["end"], r["duration"], r["title"],
                     ", ".join(seq.objective_ids) if seq else "", ", ".join(seq.methods) if seq else "",
                     "\n".join(f"{a.id} {a.title} ({a.duration_min} min)" for a in acts),
                     f"{slides[0]}-{slides[-1]}" if slides else "", seq.practice_min if seq else ""])
    ws = _sheet(wb, "Déroulé", ["Session", "Début", "Fin", "Durée (min)", "Séquence", "Objectifs", "Méthodes",
                                "Activités", "Diapositives", "Pratique (min)"], rows, tpl,
                [16, 8, 8, 10, 45, 12, 30, 45, 12, 12])
    n = len(rows) + 1
    ws.append(["Total", "", "", f"=SUM(D2:D{n})", "", "", "", "", "", f"=SUM(J2:J{n})"])
    ws.cell(n + 1, 1).font = Font(bold=True)
    _sheet(wb, "Diapositives", ["N°", "Séquence", "Gabarit", "Titre", "Minutes", "Activité", "Nature", "À vérifier"],
           [[s.number, s.sequence_id, s.layout.value, s.title, s.duration_min, s.activity_id, s.nature.value,
             "oui" if s.needs_review else ""] for s in course.slides], tpl, [6, 10, 14, 55, 9, 9, 12, 10])
    coherence(course, wb, tpl)
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
    return path


def coherence(course: Course, wb, tpl: Template):
    rows = []
    for o in course.objectives:
        seqs = [s.id for s in course.sequences if o.id in s.objective_ids and s.kind == "core"]
        slides = [str(s.number) for s in course.slides if o.id in s.objective_ids and course.sequence(s.sequence_id).kind == "core"]
        acts = [a.id for a in course.activities if o.id in a.objective_ids]
        final = course.evaluation(EvalKind.final)
        qs = [q.id for q in (final.questions if final else []) if q.objective_id == o.id]
        rows.append([o.id, o.text, o.bloom_label, ", ".join(seqs), ", ".join(slides), ", ".join(acts), ", ".join(qs),
                     "OK" if seqs and slides and acts and qs else "À compléter"])
    _sheet(wb, "Cohérence", ["Objectif", "Libellé", "Niveau (Bloom)", "Séquences", "Diapositives", "Activités",
                             "Questions finales", "Statut"], rows, tpl, [9, 50, 14, 14, 18, 14, 18, 12])


def evaluations_workbook(course: Course, tpl: Template, path: Path) -> Path:
    wb = Workbook()
    wb.remove(wb.active)
    final = course.evaluation(EvalKind.final)
    if final:
        rows = []
        for q in final.questions:
            opts = (q.options + [""] * 4)[:max(4, len(q.options))]
            rows.append([q.id, q.objective_id, q.type.value, q.text] + opts[:4] +
                        [", ".join(LETTERS[i] for i in q.correct) if q.correct else q.expected_answer,
                         q.points, q.explanation])
        _sheet(wb, "Évaluation finale", ["ID", "Objectif", "Type", "Question", "A", "B", "C", "D",
                                         "Bonne réponse / attendu", "Points", "Explication"], rows, tpl,
               [6, 9, 12, 50, 22, 22, 22, 22, 26, 8, 45])
        # grille de notation avec formules
        n = max(1, course.inputs.participants)
        qids = [q.id for q in final.questions]
        ws = wb.create_sheet("Notation")
        ws.append(["Participant"] + qids + ["Total", "%", "Résultat"])
        ws.append(["Barème"] + [q.points for q in final.questions] +
                  [f"=SUM(B2:{get_column_letter(len(qids) + 1)}2)", "", ""])
        last = get_column_letter(len(qids) + 1)
        tot, pct = get_column_letter(len(qids) + 2), get_column_letter(len(qids) + 3)
        for i in range(n):
            r = i + 3
            ws.append([f"Participant {i + 1}"] + [""] * len(qids) +
                      [f"=SUM(B{r}:{last}{r})", f"=IF($" + tot + "$2=0,0," + f"{tot}{r}/${tot}$2)",
                       f'=IF(COUNT(B{r}:{last}{r})=0,"",IF({pct}{r}>={final.pass_threshold / 100},"Acquis","Non acquis"))'])
            ws[f"{pct}{r}"].number_format = "0%"
        for c in ws[1]:
            c.font = Font(bold=True, color="FFFFFF")
            c.fill = PatternFill("solid", fgColor=tpl.colors.primary)
        for c in ws[2]:
            c.font = Font(bold=True)
            c.fill = PatternFill("solid", fgColor=tpl.colors.light)
        ws.column_dimensions["A"].width = 16
        ws.cell(n + 4, 1, f"Seuil de réussite : {final.pass_threshold:g} %").font = Font(italic=True)
    diag = course.evaluation(EvalKind.diagnostic)
    if diag:
        _sheet(wb, "Diagnostic", ["ID", "Catégorie", "Objectif", "Question", "Options", "Bonne réponse"],
               [[q.id, q.category, q.objective_id, q.text, " | ".join(q.options),
                 ", ".join(LETTERS[i] for i in q.correct)] for q in diag.questions], tpl, [6, 18, 9, 60, 50, 12])
    form = course.evaluation(EvalKind.formative)
    if form:
        _sheet(wb, "Formatives", ["ID", "Objectif", "Question / mise en situation", "Options", "Réponse / critères"],
               [[q.id, q.objective_id, q.text, " | ".join(q.options),
                 ", ".join(LETTERS[i] for i in q.correct) if q.correct else q.expected_answer] for q in form.questions],
               tpl, [12, 9, 60, 45, 50])
    satisfaction_sheet(course, wb, tpl)
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
    return path


def satisfaction_sheet(course: Course, wb, tpl: Template):
    sat = course.evaluation(EvalKind.satisfaction)
    if not sat:
        return
    ws = wb.create_sheet("À chaud - saisie")
    qs = sat.questions
    ws.append(["Répondant"] + [f"{q.id} {q.text}" for q in qs])
    n = max(1, course.inputs.participants)
    for i in range(n):
        ws.append([f"R{i + 1}"] + [""] * len(qs))
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor=tpl.colors.primary)
        c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.row_dimensions[1].height = 90
    for k, q in enumerate(qs, start=2):
        col = get_column_letter(k)
        ws.column_dimensions[col].width = 18
        rng = f"{col}2:{col}{n + 1}"
        if q.category == "Recommandation":
            dv = DataValidation(type="whole", operator="between", formula1="0", formula2="10", allow_blank=True)
        elif q.type == QuestionType.scale:
            dv = DataValidation(type="whole", operator="between", formula1="1", formula2="5", allow_blank=True)
        elif q.type == QuestionType.choice:
            dv = DataValidation(type="list", formula1='"' + ",".join(q.options) + '"', allow_blank=True)
        else:
            continue
        ws.add_data_validation(dv)
        dv.add(rng)
    # synthèse avec formules
    sy = wb.create_sheet("À chaud - synthèse")
    sy.append(["Rubrique", "Question", "Indicateur", "Valeur"])
    for k, q in enumerate(qs, start=2):
        col = get_column_letter(k)
        rng = f"'À chaud - saisie'!{col}2:{col}{n + 1}"
        if q.type == QuestionType.scale:
            sy.append([q.category, q.text, "Moyenne / 5", f'=IFERROR(AVERAGE({rng}),"")'])
            sy.append([q.category, q.text, "% de 4 et 5", f'=IFERROR((COUNTIF({rng},4)+COUNTIF({rng},5))/COUNT({rng}),"")'])
            sy.cell(sy.max_row, 4).number_format = "0%"
        elif q.category == "Recommandation":
            sy.append([q.category, q.text, "Moyenne / 10", f'=IFERROR(AVERAGE({rng}),"")'])
            sy.append([q.category, q.text, "NPS (promoteurs - détracteurs)",
                       f'=IFERROR((COUNTIF({rng},">=9")-COUNTIF({rng},"<=6"))/COUNT({rng})*100,"")'])
        elif q.type == QuestionType.choice:
            for opt in q.options:
                sy.append([q.category, q.text, f"Nb « {opt} »", f'=COUNTIF({rng},"{opt}")'])
    for c in sy[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor=tpl.colors.primary)
    for col, w in zip("ABCD", [24, 60, 30, 12]):
        sy.column_dimensions[col].width = w


def quality_workbook(course: Course, tpl: Template, path: Path) -> Path:
    wb = Workbook()
    wb.remove(wb.active)
    q = course.quality
    if q:
        _sheet(wb, "Contrôles", ["Code", "Contrôle", "Statut", "Score", "Poids", "Détails"],
               [[c.code, c.label, c.status, c.score, c.weight, "\n".join(c.details)] for c in q.checks], tpl,
               [18, 45, 10, 8, 8, 80])
        ws = wb["Contrôles"]
        n = len(q.checks) + 1
        ws.append(["", "Score global pondéré (/100)", "", f"=ROUND(SUMPRODUCT(D2:D{n},E2:E{n})/SUM(E2:E{n})*100,1)"])
        _sheet(wb, "Validation humaine", ["Point à valider", "Validé par", "Date"],
               [[h, "", ""] for h in q.human_validation], tpl, [90, 20, 12])
    coherence(course, wb, tpl)
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
    return path


def qcm_workbook(course: Course, tpl: Template, path: Path) -> Path:
    """QCM de validation : banque de questions, saisie des réponses et correction automatique
    (score global, résultat, taux de réussite par objectif)."""
    e = course.evaluation(EvalKind.qcm)
    wb = Workbook()
    wb.remove(wb.active)
    qs = e.questions if e else []
    rows = []
    for i, q in enumerate(qs, start=1):
        opts = (q.options + [""] * 5)[:5]
        rows.append([i, q.objective_id, q.difficulty or "moyen", q.text] + opts +
                    [",".join(LETTERS[k] for k in q.correct), q.explanation])
    _sheet(wb, "QCM", ["N°", "Objectif", "Difficulté", "Question", "A", "B", "C", "D", "E", "Bonne réponse", "Explication"],
           rows, tpl, [5, 9, 10, 55, 24, 24, 24, 24, 18, 12, 50])
    n_q = len(qs)
    n_p = max(1, course.inputs.participants)
    last = get_column_letter(n_q + 1) if n_q else "B"
    ws = wb.create_sheet("Saisie des réponses")
    ws.append(["Participant"] + [f"Q{i}" for i in range(1, n_q + 1)])
    ws.append(["Corrigé"] + [",".join(LETTERS[k] for k in q.correct) for q in qs])
    ws.append(["Objectif"] + [q.objective_id for q in qs])
    for i in range(n_p):
        ws.append([f"Participant {i + 1}"] + [""] * n_q)
    ws.cell(n_p + 5, 1, "Saisir la ou les lettres cochées, séparées par une virgule (ex. : B ou A,C).").font = Font(italic=True)
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor=tpl.colors.primary)
    for r in (2, 3):
        for c in ws[r]:
            c.font = Font(bold=True)
            c.fill = PatternFill("solid", fgColor=tpl.colors.light)
    ws.column_dimensions["A"].width = 18
    ws.freeze_panes = "B4"
    res = wb.create_sheet("Résultats")
    objs = [o.id for o in course.objectives]
    tot_col = get_column_letter(n_q + 2)
    pct_col = get_column_letter(n_q + 3)
    res.append(["Participant"] + [f"Q{i}" for i in range(1, n_q + 1)] + ["Total", "%", "Résultat"] + [f"{o} %" for o in objs])
    res.append(["Objectif"] + [q.objective_id for q in qs] + ["", "", ""] + ["" for _ in objs])
    seuil = (e.pass_threshold if e else 70) / 100
    for i in range(n_p):
        r_in, r = i + 4, i + 3
        cells = [f'=IF(\'Saisie des réponses\'!{get_column_letter(k + 2)}{r_in}="","",'
                 f'IF(UPPER(SUBSTITUTE(\'Saisie des réponses\'!{get_column_letter(k + 2)}{r_in}," ",""))='
                 f'\'Saisie des réponses\'!{get_column_letter(k + 2)}$2,1,0))' for k in range(n_q)]
        per_obj = [f'=IF(COUNT(B{r}:{last}{r})=0,"",SUMIF($B$2:${last}$2,"{o}",B{r}:{last}{r})/COUNTIF($B$2:${last}$2,"{o}"))'
                   for o in objs]
        res.append([f"='Saisie des réponses'!A{r_in}"] + cells +
                   [f"=SUM(B{r}:{last}{r})", f'=IF(COUNT(B{r}:{last}{r})=0,"",{tot_col}{r}/{max(1, n_q)})',
                    f'=IF({pct_col}{r}="","",IF({pct_col}{r}>={seuil},"Compétences validées","À consolider"))'] + per_obj)
        res[f"{pct_col}{r}"].number_format = "0%"
        for k in range(len(objs)):
            res.cell(r, n_q + 5 + k).number_format = "0%"
    for c in res[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor=tpl.colors.primary)
    for c in res[2]:
        c.font = Font(italic=True)
        c.fill = PatternFill("solid", fgColor=tpl.colors.light)
    res.column_dimensions["A"].width = 18
    res.column_dimensions[get_column_letter(n_q + 4)].width = 22
    res.cell(n_p + 4, 1, f"Seuil de validation : {seuil:.0%}. Un objectif sous 60 % appelle un accompagnement complémentaire.").font = Font(italic=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
    return path
