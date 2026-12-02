"""Mini-site participant : fiches mémo, glossaire, auto-évaluation et feuille de route.

Un seul fichier HTML autonome (aucune dépendance externe) : il s'ouvre hors ligne
d'un double-clic, s'envoie par courriel ou se dépose tel quel sur n'importe quel
hébergement web (intranet, LMS, hébergeur de pages statiques).
"""
from __future__ import annotations

import json
from html import escape
from pathlib import Path

from studio.models import Course, EvalKind
from studio.render.template import Template


def site_data(course: Course, tpl: Template) -> dict:
    inp = course.inputs
    qcm = course.evaluation(EvalKind.qcm)
    quiz = []
    if qcm:
        for q in qcm.questions:
            if "[À compléter]" in q.text or not q.options:
                continue
            quiz.append({"t": q.text, "o": q.options, "c": q.correct, "e": q.explanation, "obj": q.objective_id})
    return {
        "title": inp.title, "org": tpl.organisation, "slogan": tpl.slogan, "audience": inp.audience,
        "duration": course.program.duration_text,
        "objectives": [{"id": o.id, "text": o.text} for o in course.objectives],
        "cards": [c.model_dump() for c in course.documents.cards],
        "glossary": [g[:2] for g in course.documents.glossary if len(g) >= 2],
        "roadmap": [r.model_dump() for r in course.documents.roadmap],
        "quiz": quiz,
        "contact": inp.contact,
    }


CSS = """
:root{--p:#__P__;--s:#__S__;--a:#__A__;--bg:#f6f8fb;--card:#fff;--tx:#1f2933;--mu:#5f6b7a;--ln:#e2e7ee;--ok:#1e9e6a;--ko:#c8423b}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]){--bg:#0f1622;--card:#172131;--tx:#e8edf3;--mu:#9aa8b8;--ln:#263347}}
:root[data-theme=dark]{--bg:#0f1622;--card:#172131;--tx:#e8edf3;--mu:#9aa8b8;--ln:#263347}
*{box-sizing:border-box}html{scroll-behavior:smooth}
body{margin:0;font-family:"Segoe UI",system-ui,-apple-system,Roboto,Arial,sans-serif;background:var(--bg);color:var(--tx);line-height:1.55;font-size:16px}
header{background:var(--p);color:#fff;padding:28px 16px 22px}
.wrap{max-width:1080px;margin:0 auto;padding:0 16px}
header .org{color:var(--a);font-weight:700;letter-spacing:.08em;font-size:12px;text-transform:uppercase}
header h1{margin:6px 0 4px;font-size:clamp(22px,4vw,34px);line-height:1.2}
header p{margin:0;color:#d5deea;font-size:14px}
nav{position:sticky;top:0;z-index:5;background:var(--card);border-bottom:1px solid var(--ln)}
nav .wrap{display:flex;gap:4px;overflow-x:auto;padding:0 16px}
nav button{background:none;border:0;border-bottom:3px solid transparent;padding:14px 12px;font:inherit;font-weight:600;color:var(--mu);cursor:pointer;white-space:nowrap}
nav button.on{color:var(--p);border-bottom-color:var(--s)}
main{padding:24px 0 60px}
section{display:none}section.on{display:block}
h2{font-size:22px;margin:0 0 14px}
.tools{display:flex;gap:10px;flex-wrap:wrap;margin-bottom:16px}
input[type=search],select{flex:1;min-width:200px;padding:11px 12px;border:1px solid var(--ln);border-radius:10px;background:var(--card);color:var(--tx);font:inherit}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(290px,1fr));gap:14px}
.tile{background:var(--card);border:1px solid var(--ln);border-radius:14px;padding:18px;cursor:pointer;transition:transform .15s,box-shadow .15s;display:flex;flex-direction:column;gap:8px}
.tile:hover{transform:translateY(-2px);box-shadow:0 8px 24px rgba(15,25,45,.08)}
.tile .n{font-size:12px;font-weight:700;color:var(--s);letter-spacing:.05em}
.tile h3{margin:0;font-size:18px}
.tile p{margin:0;color:var(--mu);font-size:14px}
.tags{display:flex;gap:6px;flex-wrap:wrap;margin-top:auto}
.tag{font-size:12px;padding:2px 8px;border-radius:20px;background:var(--bg);color:var(--mu);border:1px solid var(--ln)}
.fiche{background:var(--card);border:1px solid var(--ln);border-radius:16px;padding:24px;max-width:820px}
.fiche .back{background:none;border:0;color:var(--s);font:inherit;font-weight:600;cursor:pointer;padding:0;margin-bottom:12px}
.ess{border-left:4px solid var(--a);background:var(--bg);padding:12px 16px;border-radius:0 10px 10px 0;font-size:17px;margin:10px 0 18px}
.blk{margin:18px 0}.blk h4{margin:0 0 8px;font-size:15px;text-transform:uppercase;letter-spacing:.05em;color:var(--s)}
.blk ul,.blk ol{margin:0;padding-left:22px}.blk li{margin:4px 0}
.pit li::marker{content:"⚠  "}
.defi{background:var(--p);color:#fff;border-radius:12px;padding:14px 16px}
.defi b{color:var(--a)}
.ex{font-style:italic;color:var(--mu)}
.pager{display:flex;justify-content:space-between;gap:10px;margin-top:22px}
.btn{background:var(--s);color:#fff;border:0;border-radius:10px;padding:11px 16px;font:inherit;font-weight:600;cursor:pointer}
.btn.ghost{background:transparent;color:var(--tx);border:1px solid var(--ln)}
.btn:disabled{opacity:.4;cursor:default}
table{width:100%;border-collapse:collapse;background:var(--card);border-radius:12px;overflow:hidden}
th,td{text-align:left;padding:10px 12px;border-bottom:1px solid var(--ln);vertical-align:top}
th{background:var(--p);color:#fff;font-weight:600}
.q{background:var(--card);border:1px solid var(--ln);border-radius:14px;padding:20px;max-width:780px}
.q .meta{color:var(--mu);font-size:13px}
.opt{display:block;width:100%;text-align:left;margin:8px 0;padding:12px 14px;border:1px solid var(--ln);border-radius:10px;background:var(--bg);color:var(--tx);font:inherit;cursor:pointer}
.opt.sel{border-color:var(--s);box-shadow:inset 0 0 0 1px var(--s)}
.opt.good{border-color:var(--ok);background:rgba(30,158,106,.12)}.opt.bad{border-color:var(--ko);background:rgba(200,66,59,.1)}
.fb{margin-top:10px;padding:12px;border-radius:10px;background:var(--bg)}
.bar{height:8px;background:var(--ln);border-radius:8px;overflow:hidden;margin:10px 0}.bar i{display:block;height:100%;background:var(--s)}
.score{font-size:42px;font-weight:800;color:var(--s)}
.road{display:flex;flex-direction:column;gap:10px;max-width:780px}
.road label{display:flex;gap:12px;align-items:flex-start;background:var(--card);border:1px solid var(--ln);border-radius:12px;padding:14px;cursor:pointer}
.road input{width:20px;height:20px;margin-top:3px;accent-color:var(--s)}
.road .h{font-weight:800;color:var(--s);min-width:52px}
.road .i{color:var(--mu);font-size:14px}
.obj li{margin:6px 0}
footer{color:var(--mu);font-size:13px;text-align:center;padding:24px 16px;border-top:1px solid var(--ln)}
.theme{position:absolute;top:16px;right:16px;background:rgba(255,255,255,.12);color:#fff;border:0;border-radius:8px;padding:6px 10px;cursor:pointer;font:inherit;font-size:13px}
header{position:relative}
@media print{nav,.tools,.pager,.theme,.back{display:none!important}section{display:block!important}body{background:#fff}.tile{break-inside:avoid}}
"""

JS = r"""
const D = JSON.parse(document.getElementById('data').textContent);
const $ = (s, el = document) => el.querySelector(s);
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const store = { get(k, d) { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch (e) { return d; } },
                set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} } };
const KEY = 'mi-site-' + D.title.slice(0, 40);
function show(id) {
  document.querySelectorAll('section').forEach(s => s.classList.toggle('on', s.id === id));
  document.querySelectorAll('nav button').forEach(b => b.classList.toggle('on', b.dataset.s === id));
  history.replaceState(null, '', '#' + id); window.scrollTo(0, 0);
}
const objText = Object.fromEntries(D.objectives.map(o => [o.id, o.text]));
function home() {
  $('#accueil').innerHTML = `<h2>Ce que vous savez faire désormais</h2><ol class="obj">${D.objectives.map(o => `<li>${esc(o.text)}</li>`).join('')}</ol>
   <p style="color:var(--mu)">${esc(D.duration)}${D.audience ? ' · ' + esc(D.audience) : ''}</p>
   <h2 style="margin-top:26px">Par où commencer ?</h2>
   <div class="grid">
    <div class="tile" onclick="show('fiches')"><span class="n">${D.cards.length} FICHES</span><h3>Revoir l'essentiel</h3><p>Une fiche par thème : à retenir, comment faire, pièges à éviter.</p></div>
    ${D.quiz.length ? `<div class="tile" onclick="show('quiz')"><span class="n">AUTO-ÉVALUATION</span><h3>Tester mes acquis</h3><p>10 questions tirées au sort, avec explications.</p></div>` : ''}
    ${D.roadmap.length ? `<div class="tile" onclick="show('route')"><span class="n">PLAN D'ACTION</span><h3>Ma feuille de route</h3><p>Cochez vos étapes de J+7 à J+90.</p></div>` : ''}
   </div>`;
}
function cards(filter = '', obj = '') {
  const f = filter.toLowerCase();
  const list = D.cards.filter(c => (!obj || c.objective_ids.includes(obj)) &&
    (!f || JSON.stringify(c).toLowerCase().includes(f)));
  $('#list').innerHTML = list.length ? list.map(c => `<div class="tile" onclick="fiche('${c.id}')">
    <span class="n">FICHE ${esc(c.id.replace('F', ''))}</span><h3>${esc(c.title)}</h3><p>${esc(c.essential)}</p>
    <div class="tags">${c.objective_ids.map(o => `<span class="tag" title="${esc(objText[o] || '')}">${o}</span>`).join('')}${(c.keywords || []).slice(0, 3).map(k => `<span class="tag">${esc(k)}</span>`).join('')}</div></div>`).join('')
    : '<p>Aucune fiche ne correspond à votre recherche.</p>';
}
function fiche(id) {
  const i = D.cards.findIndex(c => c.id === id), c = D.cards[i];
  const ul = (a, cls = '') => a && a.length ? `<ul class="${cls}">${a.map(x => `<li>${esc(x)}</li>`).join('')}</ul>` : '';
  $('#fiches').innerHTML = `<div class="fiche"><button class="back" onclick="renderFiches()">← Toutes les fiches</button>
   <span class="n" style="color:var(--s);font-weight:700;font-size:12px">FICHE ${i + 1} / ${D.cards.length}</span>
   <h2>${esc(c.title)}</h2><div class="ess">${esc(c.essential)}</div>
   <div class="blk"><h4>À retenir</h4>${ul(c.key_points)}</div>
   <div class="blk"><h4>Comment faire</h4><ol>${c.how_to.map(x => `<li>${esc(x)}</li>`).join('')}</ol></div>
   <div class="blk"><h4>Pièges à éviter</h4>${ul(c.pitfalls, 'pit')}</div>
   ${c.example ? `<div class="blk"><h4>Situation type</h4><p class="ex">${esc(c.example)}</p></div>` : ''}
   ${c.action ? `<div class="blk defi"><b>Mon défi de la semaine</b><br>${esc(c.action)}</div>` : ''}
   <div class="pager"><button class="btn ghost" ${i ? '' : 'disabled'} onclick="fiche('${D.cards[i - 1]?.id}')">← Précédente</button>
   <button class="btn" ${i < D.cards.length - 1 ? '' : 'disabled'} onclick="fiche('${D.cards[i + 1]?.id}')">Suivante →</button></div></div>`;
  window.scrollTo(0, 0);
}
function renderFiches() {
  $('#fiches').innerHTML = `<h2>Les fiches mémo</h2><div class="tools"><input type="search" id="q" placeholder="Rechercher une notion, un mot-clé…" oninput="cards(this.value, $('#o').value)">
   <select id="o" onchange="cards($('#q').value, this.value)"><option value="">Tous les objectifs</option>${D.objectives.map(o => `<option value="${o.id}">${o.id} · ${esc(o.text.slice(0, 60))}</option>`).join('')}</select>
   <button class="btn ghost" onclick="window.print()">Imprimer</button></div><div class="grid" id="list"></div>`;
  cards();
}
function glossary() {
  $('#glossaire').innerHTML = `<h2>Glossaire</h2>` + (D.glossary.length ? `<table><tr><th>Terme</th><th>Définition</th></tr>${D.glossary.map(g => `<tr><td><b>${esc(g[0])}</b></td><td>${esc(g[1])}</td></tr>`).join('')}</table>` : '<p>Aucun terme.</p>');
}
let Q = { items: [], i: 0, score: 0, answered: false, sel: [] };
function startQuiz() {
  const pool = D.quiz.slice().sort(() => Math.random() - .5);
  Q = { items: pool.slice(0, Math.min(10, pool.length)), i: 0, score: 0, answered: false, sel: [] };
  renderQ();
}
function renderQ() {
  const el = $('#quiz');
  if (!D.quiz.length) { el.innerHTML = '<h2>Auto-évaluation</h2><p>Le questionnaire sera disponible prochainement.</p>'; return; }
  if (Q.i >= Q.items.length) {
    const best = store.get(KEY + '-best', 0), pct = Math.round(100 * Q.score / Q.items.length);
    if (pct > best) store.set(KEY + '-best', pct);
    el.innerHTML = `<div class="q"><h2>Résultat</h2><div class="score">${Q.score} / ${Q.items.length}</div>
      <p>${pct >= 70 ? 'Bravo : vos acquis sont solides. Revenez dans un mois pour les entretenir.' : 'Relisez les fiches liées aux questions manquées, puis refaites le test.'}</p>
      <p style="color:var(--mu)">Meilleur score enregistré sur cet appareil : ${Math.max(best, pct)} %</p>
      <button class="btn" onclick="startQuiz()">Nouveau tirage</button> <button class="btn ghost" onclick="show('fiches')">Revoir les fiches</button></div>`;
    return;
  }
  const q = Q.items[Q.i], multi = q.c.length > 1;
  el.innerHTML = `<div class="q"><div class="meta">Question ${Q.i + 1} / ${Q.items.length} · ${esc(q.obj)}${multi ? ' · plusieurs réponses' : ''}</div>
    <div class="bar"><i style="width:${100 * Q.i / Q.items.length}%"></i></div><h2 style="font-size:19px">${esc(q.t)}</h2>
    ${q.o.map((o, k) => `<button class="opt" data-k="${k}" onclick="pick(${k})">${'ABCDEFGH'[k]}. ${esc(o)}</button>`).join('')}
    <div id="fb"></div><div class="pager"><span></span><button class="btn" id="go" onclick="validate()">Valider</button></div></div>`;
}
function pick(k) {
  if (Q.answered) return;
  const multi = Q.items[Q.i].c.length > 1;
  Q.sel = multi ? (Q.sel.includes(k) ? Q.sel.filter(x => x !== k) : [...Q.sel, k]) : [k];
  document.querySelectorAll('.opt').forEach(b => b.classList.toggle('sel', Q.sel.includes(+b.dataset.k)));
}
function validate() {
  const q = Q.items[Q.i];
  if (!Q.answered) {
    if (!Q.sel.length) return;
    Q.answered = true;
    const ok = Q.sel.length === q.c.length && Q.sel.every(k => q.c.includes(k));
    if (ok) Q.score++;
    document.querySelectorAll('.opt').forEach(b => { const k = +b.dataset.k; if (q.c.includes(k)) b.classList.add('good'); else if (Q.sel.includes(k)) b.classList.add('bad'); });
    $('#fb').innerHTML = `<div class="fb"><b>${ok ? '✔ Bonne réponse' : '✘ Pas tout à fait'}</b><br>${esc(q.e)}</div>`;
    $('#go').textContent = Q.i + 1 < Q.items.length ? 'Question suivante →' : 'Voir mon résultat';
  } else { Q.i++; Q.answered = false; Q.sel = []; renderQ(); }
}
function road() {
  const done = store.get(KEY + '-road', {});
  $('#route').innerHTML = `<h2>Ma feuille de route</h2><p style="color:var(--mu)">Vos coches sont enregistrées sur cet appareil.</p><div class="road">${D.roadmap.map((r, i) => `
    <label><input type="checkbox" ${done[i] ? 'checked' : ''} onchange="tick(${i}, this.checked)"><span class="h">${esc(r.horizon)}</span>
    <span><b>${esc(r.action)}</b><br><span class="i">Indicateur : ${esc(r.indicator)}</span></span></label>`).join('')}</div>`;
}
function tick(i, v) { const d = store.get(KEY + '-road', {}); d[i] = v; store.set(KEY + '-road', d); }
function theme() {
  const r = document.documentElement, cur = r.dataset.theme || (matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');
  r.dataset.theme = cur === 'dark' ? 'light' : 'dark'; store.set('mi-theme', r.dataset.theme);
}
(function init() {
  const t = store.get('mi-theme', null); if (t) document.documentElement.dataset.theme = t;
  home(); renderFiches(); glossary(); renderQ(); if (D.quiz.length) startQuiz(); road();
  const route = () => { const h = location.hash.slice(1); show(['accueil', 'fiches', 'glossaire', 'quiz', 'route'].includes(h) ? h : 'accueil'); };
  addEventListener('hashchange', route); route();
})();
"""


def render_site_html(course: Course, tpl: Template) -> str:
    data = site_data(course, tpl)
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    css = CSS.replace("__P__", tpl.colors.primary).replace("__S__", tpl.colors.secondary).replace("__A__", tpl.colors.accent)
    nav = [("accueil", "Accueil"), ("fiches", f"Fiches mémo ({len(data['cards'])})"), ("glossaire", "Glossaire"),
           ("quiz", "Auto-évaluation"), ("route", "Feuille de route")]
    return f"""<!doctype html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Fiches mémo · {escape(course.inputs.title[:60])}</title>
<meta name="description" content="Fiches mémo, glossaire et auto-évaluation de la formation {escape(course.inputs.title)}">
<style>{css}</style></head>
<body>
<header><div class="wrap"><div class="org">{escape(tpl.organisation)}</div><h1>{escape(course.inputs.title)}</h1>
<p>Fiches mémo de la formation{(" · " + escape(tpl.slogan)) if tpl.slogan else ""}</p></div>
<button class="theme" onclick="theme()" aria-label="Changer de thème">◐ Thème</button></header>
<nav><div class="wrap">{"".join(f'<button data-s="{k}" onclick="show(&quot;{k}&quot;)">{escape(v)}</button>' for k, v in nav)}</div></nav>
<main class="wrap">{"".join(f'<section id="{k}"></section>' for k, _ in nav)}</main>
<footer>{escape(tpl.organisation)}{(" · " + escape(tpl.slogan)) if tpl.slogan else ""}{(" · Contact : " + escape(course.inputs.contact)) if course.inputs.contact else ""}<br>
Situations et exemples fictifs, créés pour la formation.</footer>
<script id="data" type="application/json">{payload}</script>
<script>{JS}</script>
</body></html>"""


def render_site(course: Course, tpl: Template, folder: Path) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "index.html"
    path.write_text(render_site_html(course, tpl), encoding="utf-8")
    (folder / "LISEZ-MOI.txt").write_text(
        "Mini-site des fiches mémo\n\n"
        "- Ouvrir : double-cliquez sur index.html (fonctionne sans connexion).\n"
        "- Partager : envoyez index.html par courriel, ou déposez-le sur votre intranet, votre LMS\n"
        "  ou un hébergeur de pages statiques : c'est un fichier unique, sans dépendance.\n"
        "- Les coches de la feuille de route et le meilleur score restent sur l'appareil du participant.\n",
        encoding="utf-8")
    return path
