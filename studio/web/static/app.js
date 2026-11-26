/* Studio pédagogique : interface en 7 écrans, JavaScript sans dépendance. */
const $ = (s, el = document) => el.querySelector(s);
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const state = { screen: "home", project: null, tab: "slides", poll: null };
const SCREENS = [["home", "1. Nouvelle formation"], ["params", "2. Paramètres"], ["plan", "3. Programme"],
  ["gen", "4. Génération"], ["qc", "5. Qualité"], ["preview", "6. Prévisualisation"], ["export", "7. Export"]];

async function api(path, opts = {}) {
  const o = { headers: {}, ...opts };
  if (o.body && !(o.body instanceof FormData)) { o.headers["Content-Type"] = "application/json"; o.body = JSON.stringify(o.body); }
  const r = await fetch(path, o);
  const data = r.headers.get("content-type")?.includes("json") ? await r.json() : await r.text();
  if (!r.ok) throw new Error(data.detail ? (typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail)) : r.statusText);
  return data;
}
function toast(msg, err = false) {
  const t = $("#toast"); t.textContent = msg; t.className = "toast" + (err ? " err" : "");
  clearTimeout(t._h); t._h = setTimeout(() => t.classList.add("hidden"), err ? 7000 : 3000);
}
async function guard(fn) { try { return await fn(); } catch (e) { toast(e.message, true); } }
function stepper() {
  const idx = SCREENS.findIndex(s => s[0] === state.screen);
  $("#stepper").innerHTML = SCREENS.map(([k, l], i) =>
    `<span class="${i === idx ? "on" : i < idx ? "done" : ""}">${i < idx ? "✓ " : ""}${l}</span>`).join("");
}
function go(screen) {
  state.screen = screen; clearInterval(state.poll); stepper();
  ({ home, params, plan, gen, qc, preview, exportScreen })[screen === "export" ? "exportScreen" : screen]();
  window.scrollTo(0, 0);
}
async function reload() { state.project = await api(`/api/projects/${state.project.id}`); return state.project; }
async function openProject(id) {
  state.project = await api(`/api/projects/${id}`);
  const st = state.project.status;
  go(st === "brouillon" ? "params" : st === "programme" ? "plan" : st === "exporté" ? "export" : "qc");
}

/* ---------------------------------------------------------------- 1. Accueil */
async function home() {
  state.project = null;
  const list = await api("/api/projects");
  $("#app").innerHTML = `
  <h1>Nouvelle formation</h1>
  <div class="row">
    <button class="primary" onclick="newProject()">+ Nouvelle formation</button>
    <button class="ghost" onclick="guard(loadDemo)">Ouvrir le projet de démonstration</button>
    <label class="ghost" style="margin:0"><input type="file" accept=".json" class="hidden" onchange="importProject(this)"><span class="pill">Importer un projet (.json)</span></label>
  </div>
  <h2>Mes projets</h2>
  ${list.length ? `<div class="grid">${list.map(p => `
    <div class="card"><strong>${esc(p.name)}</strong>
      <p class="muted">${esc(p.status)} · ${p.slides} diapositives · ${p.versions} version(s)<br>${esc((p.updated_at || "").replace("T", " "))}</p>
      ${p.score != null ? `<span class="pill ${p.score >= 85 ? "ok" : "warning"}">Qualité ${p.score}/100</span>` : ""}
      <div class="row" style="margin-top:10px"><button class="small" onclick="openProject('${p.id}')">Ouvrir</button>
      <button class="small ghost" onclick="dupProject('${p.id}')">Dupliquer</button>
      <button class="small ghost" onclick="delProject('${p.id}', '${esc(p.name).replace(/'/g, "")}')">Supprimer</button></div>
    </div>`).join("")}</div>` : `<div class="card empty">Aucun projet pour l'instant. Cliquez sur « Nouvelle formation » ou ouvrez la démonstration.</div>`}`;
}
function newProject() { state.project = null; go("params"); }
async function loadDemo() { toast("Création du projet de démonstration…"); state.project = await api("/api/demo", { method: "POST" }); go("qc"); }
async function dupProject(id) { await guard(() => api(`/api/projects/${id}/duplicate`, { method: "POST" })); home(); }
async function delProject(id, name) { if (confirm(`Supprimer définitivement « ${name} » ?`)) { await guard(() => api(`/api/projects/${id}`, { method: "DELETE" })); home(); } }
async function importProject(input) {
  const fd = new FormData(); fd.append("file", input.files[0]);
  await guard(async () => { state.project = await api("/api/projects/import", { method: "POST", body: fd }); go("qc"); });
}

/* ---------------------------------------------------------------- 2. Paramètres */
const FIELDS = [
  ["title", "Thème / titre de la formation", "text", "Ex. : Manager avec l'IA générative"],
  ["objectives", "Objectifs de la formation", "lines", "Un objectif par ligne, avec un verbe d'action (rédiger, analyser, conduire…)"],
  ["audience", "Public cible", "text", "Ex. : managers de proximité de PME"],
  ["level", "Niveau des participants", "select", ["débutant", "intermédiaire", "avancé"]],
  ["participants", "Nombre de participants", "number"],
  ["duration_hours", "Durée totale (heures)", "number"],
  ["days", "Nombre de jours (0,5 = une demi-journée)", "number"],
  ["slides_target", "Nombre de diapositives souhaité", "number"],
  ["modality", "Modalité", "select", ["presentiel", "distanciel", "hybride"]],
  ["difficulty", "Niveau de difficulté", "select", ["accessible", "standard", "exigeant"]],
  ["sector", "Secteur d'activité (facultatif)", "text", "Ex. : industrie, santé, services…"],
  ["start_time", "Heure de début", "text", "09:00"],
  ["tone", "Ton pédagogique souhaité", "text", "Ex. : professionnel, concret, bienveillant"],
  ["visual_style", "Style visuel souhaité", "text", "Ex. : sobre et structuré"],
  ["context", "Contraintes ou contexte particulier", "area", "Ex. : déploiement d'un nouvel outil en janvier, équipes en tension…"],
  ["imposed_methods", "Méthodes pédagogiques imposées", "lines", "Une par ligne (facultatif)"],
  ["tools_concepts", "Outils ou concepts à intégrer", "lines", "Un par ligne (facultatif)"],
];
async function params() {
  const p = state.project;
  const inp = p ? p.course.inputs : { level: "intermédiaire", participants: 10, duration_hours: 7, days: 1, slides_target: 30,
    modality: "presentiel", difficulty: "standard", tone: "professionnel et concret", visual_style: "sobre et structuré", start_time: "09:00" };
  const [tpls, settings] = await Promise.all([api("/api/templates"), api("/api/settings")]);
  const field = ([k, label, type, extra]) => {
    const v = inp[k];
    if (type === "select") return `<label>${label}<select name="${k}">${extra.map(o => `<option ${o === v ? "selected" : ""}>${o}</option>`).join("")}</select></label>`;
    if (type === "lines") return `<label>${label}<textarea name="${k}" placeholder="${esc(extra)}">${esc((v || []).join("\n"))}</textarea></label>`;
    if (type === "area") return `<label>${label}<textarea name="${k}" placeholder="${esc(extra)}">${esc(v || "")}</textarea></label>`;
    return `<label>${label}<input name="${k}" type="${type === "number" ? "number" : "text"}" step="any" value="${esc(v ?? "")}" placeholder="${esc(extra || "")}"></label>`;
  };
  const aiOn = settings.ai.provider !== "none";
  $("#app").innerHTML = `
  <h1>Paramètres de la formation</h1>
  <form id="f" class="card">
    <div class="grid2">${FIELDS.map(field).join("")}</div>
    <div class="grid2">
      <label>Template visuel<select name="_template">${tpls.map(t => `<option value="${t.name}" ${p?.template === t.name ? "selected" : ""}>${esc(t.label)}</option>`).join("")}</select></label>
      <label>Moteur de contenu<select name="_generator">
        <option value="auto" ${p?.generator === "auto" ? "selected" : ""}>Automatique (IA si configurée, sinon hors ligne)</option>
        <option value="llm" ${p?.generator === "llm" ? "selected" : ""}>IA uniquement</option>
        <option value="rules" ${p?.generator === "rules" ? "selected" : ""}>Hors ligne (structure, contenus métier à compléter)</option></select></label>
    </div>
    <p class="hint">${aiOn ? `IA configurée : <b>${esc(settings.ai.provider)}</b> · ${esc(settings.ai.model)}.` :
      `Aucune IA configurée : la génération se fera en mode hors ligne (structure complète, contenus métier marqués « à compléter »). Configurez une clé dans <a href="#" onclick="openSettings()">Réglages</a> pour un contenu rédigé.`}</p>
  </form>
  <div id="questions" class="questions"></div>
  <div class="row"><button class="ghost" onclick="go('home')">Retour</button>
    <button class="primary right" onclick="guard(submitParams)">Vérifier et construire le programme →</button></div>`;
}
function readForm() {
  const f = $("#f"); const inp = {};
  for (const [k, , type] of FIELDS) {
    const v = f.elements[k].value;
    inp[k] = type === "lines" ? v.split("\n").map(s => s.trim()).filter(Boolean) : type === "number" ? Number(v.replace(",", ".")) : v.trim();
  }
  inp.participants = Math.round(inp.participants);
  inp.slides_target = Math.round(inp.slides_target);
  return { inputs: inp, template: f.elements._template.value, generator: f.elements._generator.value };
}
async function submitParams(confirmed = false) {
  const { inputs, template, generator } = readForm();
  const qs = await api("/api/check", { method: "POST", body: inputs });
  const blocking = qs.filter(q => q.blocking);
  $("#questions").innerHTML = qs.length ? `<h2>Questions complémentaires</h2>` + qs.map(q =>
    `<div class="q ${q.blocking ? "block" : ""}"><b>${q.blocking ? "Obligatoire" : "À confirmer"} :</b> ${esc(q.question)}${q.suggestion ? `<br><span class="muted">${esc(q.suggestion)}</span>` : ""}</div>`).join("")
    + (blocking.length ? "" : `<div class="row"><button class="warn" onclick="guard(()=>createAndPlan(true))">J'ai pris connaissance, continuer quand même</button></div>`) : "";
  if (blocking.length) { toast("Complétez les informations obligatoires.", true); $("#questions").scrollIntoView(); return; }
  if (qs.length && !confirmed) { $("#questions").scrollIntoView(); return; }
  await createAndPlan(true);
}
async function createAndPlan() {
  const { inputs, template, generator } = readForm();
  if (!state.project) {
    state.project = await api("/api/projects", { method: "POST", body: { name: inputs.title, inputs, template, generator } });
  } else {
    await api(`/api/projects/${state.project.id}/inputs`, { method: "PUT", body: { inputs, template, generator, name: inputs.title } });
  }
  await api(`/api/projects/${state.project.id}/run/plan`, { method: "POST" });
  go("gen"); state.after = "plan";
}

/* ---------------------------------------------------------------- 3. Validation du programme */
async function plan() {
  const p = await reload(); const c = p.course;
  const sched = Object.fromEntries(p.schedule.filter(r => r.sequence_id).map(r => [r.sequence_id, r]));
  $("#app").innerHTML = `
  <h1>Validation du programme</h1>
  <p class="hint">Relisez et corrigez avant la production : c'est le moment où une modification coûte le moins cher. Durées et nombre de diapositives sont calculés pour respecter vos paramètres.</p>
  <div class="card"><h2>Analyse du besoin</h2><p>${esc(c.analysis.summary)}</p>
    ${c.analysis.vigilance.length ? `<h3>Points de vigilance</h3><ul>${c.analysis.vigilance.map(v => `<li>${esc(v)}</li>`).join("")}</ul>` : ""}
    <h3>Hypothèses</h3><ul>${c.analysis.assumptions.map(v => `<li>${esc(v)}</li>`).join("")}</ul></div>
  <div class="card"><h2>Objectifs opérationnels</h2>
    ${c.objectives.map(o => `<label>${o.id} <span class="pill">${esc(o.bloom_label)}</span> ${o.original && o.original !== o.text ? `<small>(saisi : ${esc(o.original)})</small>` : ""}
      <input data-obj="${o.id}" value="${esc(o.text)}"></label><small class="muted">Critère de réussite : ${esc(o.criterion)}</small>`).join("")}</div>
  <div class="card"><h2>Séquences (${c.sequences.length}) · ${c.slides.length} diapositives · ${c.activities.length} activités · ${c.cases.length} cas</h2>
    <table><tr><th>Horaire</th><th>Séquence</th><th>Messages clés (un par ligne)</th><th>Méthodes</th><th>Diap.</th></tr>
    ${c.sequences.map(s => `<tr><td>${sched[s.id] ? sched[s.id].session + "<br>" + sched[s.id].start + "-" + sched[s.id].end : ""}<br><span class="muted">${s.duration_min} min</span></td>
      <td><input data-seq="${s.id}" value="${esc(s.title)}"><small class="muted">${s.objective_ids.join(", ")}</small></td>
      <td><textarea data-msg="${s.id}">${esc(s.key_messages.join("\n"))}</textarea></td>
      <td><small>${esc(s.methods.join(", "))}</small></td><td>${s.slide_budget}</td></tr>`).join("")}</table></div>
  <div class="card"><h2>Méthodes pédagogiques retenues</h2><ul>${c.program.methods.map(m => `<li><b>${esc(m.name)}</b>${m.imposed ? " (imposée)" : ""} : ${esc(m.rationale)}</li>`).join("")}</ul></div>
  <div class="row"><button class="ghost" onclick="go('params')">← Modifier les paramètres</button>
    <button class="ghost" onclick="guard(savePlan)">Enregistrer les corrections</button>
    <button class="primary right" onclick="guard(validatePlan)">Valider et lancer la production →</button></div>`;
}
function planEdits() {
  return {
    objectives: [...document.querySelectorAll("[data-obj]")].map(i => ({ id: i.dataset.obj, text: i.value })),
    sequences: [...document.querySelectorAll("[data-seq]")].map(i => ({ id: i.dataset.seq, title: i.value,
      key_messages: $(`[data-msg="${i.dataset.seq}"]`).value.split("\n") })),
  };
}
async function savePlan() { await api(`/api/projects/${state.project.id}/plan`, { method: "PUT", body: planEdits() }); toast("Programme enregistré (version précédente conservée)."); }
async function validatePlan() {
  await savePlan();
  await api(`/api/projects/${state.project.id}/run/produce`, { method: "POST" });
  state.after = "produce"; go("gen");
}

/* ---------------------------------------------------------------- 4. Génération */
async function gen() {
  $("#app").innerHTML = `<h1>Génération</h1><div class="card"><ul class="stages" id="stages"></ul></div>
    <div class="card"><div class="row"><b id="detail"></b><span class="right muted" id="cost"></span></div>
    <div id="err"></div><h3>Journal</h3><div class="log" id="log"></div></div>`;
  const tick = async () => {
    const pr = await api(`/api/projects/${state.project.id}/progress`);
    const ic = { done: "✓", running: "●", pending: "○", error: "✗" };
    $("#stages").innerHTML = pr.stages.map(s => `<li class="${s.status}"><span class="ic">${ic[s.status]}</span>${esc(s.label)}</li>`).join("");
    $("#detail").textContent = pr.running ? (pr.detail || "En cours…") : (pr.error ? "Interrompu" : "Terminé");
    $("#cost").textContent = pr.cost_usd ? `Coût IA estimé : ${pr.cost_usd.toFixed(3)} $` : "";
    $("#log").textContent = pr.log.join("\n");
    $("#err").innerHTML = pr.error ? `<div class="questions"><div class="q block"><b>Erreur :</b> ${esc(pr.error)}<br>
      <span class="muted">Les étapes terminées sont conservées. Corrigez la cause (réglages, réseau, budget) puis reprenez.</span></div>
      <button class="warn" onclick="guard(resume)">Reprendre</button> <button class="ghost" onclick="go('params')">Paramètres</button></div>` : "";
    if (!pr.running) {
      clearInterval(state.poll);
      if (!pr.error) { await reload(); const next = { plan: "plan", produce: "qc", export: "export", "preview-back": "preview" }[state.after] || "qc"; setTimeout(() => go(next), 600); }
    }
  };
  await tick(); state.poll = setInterval(() => guard(tick), 1000);
}
async function resume() {
  const action = state.after === "plan" ? "plan" : state.after === "export" ? "export" : "produce";
  await api(`/api/projects/${state.project.id}/run/${action}`, { method: "POST" }); gen();
}

/* ---------------------------------------------------------------- 5. Contrôle qualité */
async function qc() {
  const p = await reload(); const q = p.course.quality;
  if (!q) { $("#app").innerHTML = `<h1>Contrôle qualité</h1><div class="card empty">Production non terminée.<br><br><button onclick="go('plan')">Aller au programme</button></div>`; return; }
  const lbl = { ok: "Conforme", warning: "À surveiller", error: "À corriger" };
  $("#app").innerHTML = `
  <h1>Contrôle qualité</h1>
  <div class="grid2"><div class="card"><div class="score">${q.score}<small style="font-size:20px">/100</small></div>
     <p class="muted">Moteur : ${esc(p.course.meta.generator)} ${p.course.meta.model ? "· " + esc(p.course.meta.model) : ""} ${p.course.meta.cost_usd ? "· coût IA cumulé " + p.course.meta.cost_usd.toFixed(2) + " $" : ""}</p></div>
   <div class="card"><h3>Validation humaine nécessaire</h3><ul>${q.human_validation.map(h => `<li>${esc(h)}</li>`).join("")}</ul></div></div>
  <div class="card"><table><tr><th>Contrôle</th><th>Statut</th><th>Détail</th></tr>
    ${q.checks.map(c => `<tr><td>${esc(c.label)}</td><td><span class="pill ${c.status}">${lbl[c.status]} ${Math.round(c.score * 100)} %</span></td>
    <td><small>${c.details.slice(0, 5).map(esc).join("<br>")}${c.details.length > 5 ? "<br>…" : ""}</small></td></tr>`).join("")}</table></div>
  <div class="grid2"><div class="card"><h3>Points forts</h3><ul>${q.strengths.map(s => `<li>${esc(s)}</li>`).join("")}</ul></div>
   <div class="card"><h3>Corrections appliquées automatiquement</h3><ul>${(q.corrections.length ? q.corrections : ["Aucune"]).map(s => `<li>${esc(s)}</li>`).join("")}</ul></div></div>
  <div class="card"><h3>Matrice de cohérence objectifs × livrables</h3><table><tr><th>Objectif</th><th>Séquences</th><th>Diapositives</th><th>Activités</th><th>Éval. finale</th></tr>
    ${p.course.objectives.map(o => { const r = q.coverage[o.id] || {}; return `<tr><td>${o.id} ${esc(o.text)}</td>${["séquences", "diapositives", "activités", "évaluation finale"].map(k => `<td>${r[k] ? r[k] : '<span class="pill error">0</span>'}</td>`).join("")}</tr>`; }).join("")}</table></div>
  <div class="row"><button class="ghost" onclick="guard(rerunQC)">Relancer le contrôle</button>
    <button class="primary right" onclick="go('preview')">Prévisualiser et ajuster →</button></div>`;
}
async function rerunQC() { await api(`/api/projects/${state.project.id}/run/quality`, { method: "POST" }); state.after = "produce"; go("gen"); }

/* ---------------------------------------------------------------- 6. Prévisualisation */
const TABS = [["slides", "Diapositives"], ["activities", "Activités"], ["cases", "Cas pratiques"], ["evaluations", "Évaluations"],
  ["program", "Programme"], ["documents", "Documents"], ["versions", "Versions"]];
async function preview() {
  const p = await reload();
  $("#app").innerHTML = `<h1>Prévisualisation</h1>
    <div class="tabs">${TABS.map(([k, l]) => `<button class="${state.tab === k ? "on" : ""}" onclick="state.tab='${k}';preview()">${l}</button>`).join("")}</div>
    <div id="tab"></div>
    <div class="row" style="margin-top:16px"><button class="ghost" onclick="go('qc')">← Qualité</button>
    <button class="primary right" onclick="go('export')">Exporter →</button></div>`;
  ({ slides: tabSlides, activities: tabActivities, cases: tabCases, evaluations: tabEvals, program: tabProgram,
     documents: tabDocs, versions: tabVersions })[state.tab](p.course, p);
}
const ul = (a) => a && a.length ? `<ul>${a.map(x => `<li>${esc(x)}</li>`).join("")}</ul>` : "";
function tabSlides(c) {
  $("#tab").innerHTML = `<div class="row" style="margin-bottom:10px"><span class="muted">${c.slides.length} diapositives. Cochez pour régénérer uniquement celles-ci.</span>
    <button class="right warn small" onclick="guard(regenSlides)">Régénérer la sélection</button></div>` +
    c.sequences.map(seq => `<h2>${seq.id} · ${esc(seq.title)} <small class="muted">${seq.duration_min} min</small></h2>` +
      c.slides.filter(s => s.sequence_id === seq.id).map(s => `
      <div class="card slide"><div class="num">${s.number}</div><div>
        <b>${esc(s.title)}</b> <span class="pill">${s.layout}</span> ${s.nature !== "pedagogique" ? `<span class="pill warning">${s.nature}</span>` : ""} ${s.needs_review ? '<span class="pill error">à vérifier</span>' : ""}
        <span class="muted"> · ${s.duration_min} min</span>
        ${s.subtitle ? `<div class="muted">${esc(s.subtitle)}</div>` : ""}${ul(s.items)}
        ${s.table.length ? `<table>${s.table.map((r, i) => `<tr>${r.map(x => i ? `<td>${esc(x)}</td>` : `<th>${esc(x)}</th>`).join("")}</tr>`).join("")}</table>` : ""}
        ${s.quadrants.length ? `<div class="grid">${s.quadrants.map(q => `<div class="hint"><b>${esc(q.title)}</b><br>${esc(q.text)}</div>`).join("")}</div>` : ""}
        ${s.columns.length ? `<div class="grid2">${s.columns.map((col, i) => `<div><b>${esc(s.column_titles[i] || "")}</b>${ul(col)}</div>`).join("")}</div>` : ""}
        ${s.options.length ? `<ol type="A">${s.options.map((o, i) => `<li>${esc(o)} ${s.correct.includes(i) ? "✔" : ""}</li>`).join("")}</ol>` : ""}
        ${s.example ? `<p class="hint">${esc(s.example)}</p>` : ""}${s.instruction ? `<p><b>Consigne :</b> ${esc(s.instruction)}</p>` : ""}
        <details><summary>Notes formateur</summary><p>${esc(s.notes.script)}</p>${ul(s.notes.key_points)}
          ${s.notes.questions.length ? "<b>Questions</b>" + ul(s.notes.questions) : ""}${s.notes.pitfalls.length ? "<b>Erreurs à éviter</b>" + ul(s.notes.pitfalls) : ""}
          <p class="muted">${esc(s.notes.transition)}</p></details></div>
        <div><input type="checkbox" data-slide="${s.id}" style="width:auto"><br><button class="small ghost" onclick="editEl('slide','${s.id}')">Modifier</button></div></div>`).join("")).join("");
}
async function regenSlides() {
  const ids = [...document.querySelectorAll("[data-slide]:checked")].map(i => i.dataset.slide);
  if (!ids.length) return toast("Cochez au moins une diapositive.", true);
  await runAndBack("slides", { slide_ids: ids });
}
async function runAndBack(action, body) {
  await api(`/api/projects/${state.project.id}/run/${action}`, { method: "POST", body: body || {} });
  state.after = "preview-back"; go("gen");
}
function tabActivities(c) {
  $("#tab").innerHTML = c.activities.map(a => `<div class="card"><div class="row"><h3>${a.id} · ${esc(a.title)}</h3>
    <span class="pill">${esc(a.modality)}</span><span class="muted">${a.duration_min} min · ${a.objective_ids.join(", ")}</span>
    <span class="right"><button class="small ghost" onclick="editEl('activity','${a.id}')">Modifier</button>
    <button class="small warn" onclick="guard(()=>runAndBack('activities',{sequence_id:'${a.sequence_id}'}))">Régénérer (séquence ${a.sequence_id})</button></span></div>
    <p><b>Objectif :</b> ${esc(a.goal)}<br><b>Organisation :</b> ${esc(a.organisation)}</p><p class="hint"><b>Consigne :</b> ${esc(a.instruction)}</p>
    <b>Déroulé</b>${ul(a.steps)}<b>Production attendue :</b> ${esc(a.expected_output)}<br><b>Critères de réussite</b>${ul(a.success_criteria)}
    <details><summary>Restitution et débrief</summary><p>${esc(a.restitution)}</p><p>${esc(a.debrief)}</p>${ul(a.key_takeaways)}</details></div>`).join("");
}
function tabCases(c) {
  $("#tab").innerHTML = c.cases.length ? c.cases.map(k => `<div class="card"><div class="row"><h3>${k.id} · ${esc(k.title)}</h3><span class="pill warning">fictif</span>
    <span class="muted">${esc(k.kind)} · ${k.duration_min} min</span><button class="small ghost right" onclick="editEl('case','${k.id}')">Modifier</button></div>
    <p><b>Entreprise :</b> ${esc(k.company)}<br><b>Personnages :</b> ${esc(k.characters.join(" ; "))}</p>
    <p>${esc(k.context)}</p><p><b>Problème :</b> ${esc(k.problem)}</p><b>Données</b>${ul(k.data)}<b>Contraintes</b>${ul(k.constraints)}
    ${k.roles.length ? "<b>Rôles</b>" + ul(k.roles) : ""}<p class="hint"><b>Consigne :</b> ${esc(k.participant_instruction)}<br><b>Livrable :</b> ${esc(k.deliverable)}</p>
    <details><summary>Corrigé et débrief</summary>${ul(k.solution)}<p>${esc(k.debrief)}</p><b>Critères</b>${ul(k.evaluation_criteria)}
    <b>Niveaux</b>${ul(k.levels.map(l => l.level + " : " + l.variation))}</details></div>`).join("") : `<div class="card empty">Aucun cas pratique.</div>`;
}
function tabEvals(c) {
  $("#tab").innerHTML = `<div class="row"><button class="warn small right" onclick="guard(()=>runAndBack('evaluations'))">Régénérer les évaluations</button></div>` +
    c.evaluations.map(e => `<div class="card"><div class="row"><h3>${esc(e.title)}</h3><span class="pill">${e.kind}</span>
    <span class="muted">${e.questions.length} questions${e.pass_threshold ? " · seuil " + e.pass_threshold + " %" : ""}</span>
    <button class="small ghost right" onclick="editEl('evaluation','${e.id}')">Modifier</button></div>
    <ol>${e.questions.map(q => `<li>${esc(q.text)} <span class="muted">${q.type}${q.objective_id ? " · " + q.objective_id : ""}</span>
      ${q.options.length && q.type !== "echelle" ? `<ol type="A">${q.options.map((o, i) => `<li>${esc(o)} ${q.correct.includes(i) ? "✔" : ""}</li>`).join("")}</ol>` : ""}
      ${q.expected_answer ? `<div class="muted">Attendu : ${esc(q.expected_answer)}</div>` : ""}</li>`).join("")}</ol></div>`).join("");
}
function tabProgram(c) {
  const p = c.program;
  $("#tab").innerHTML = `<div class="card"><div class="row"><h3>${esc(p.title)}</h3><span class="right">
    <button class="small ghost" onclick="editEl('program','program')">Modifier</button>
    <button class="small warn" onclick="guard(()=>runAndBack('program'))">Régénérer</button></span></div>
    <p>${esc(p.context)}</p><b>Public :</b> ${esc(p.audience)}<br><b>Durée :</b> ${esc(p.duration_text)}<br><b>Modalités :</b> ${esc(p.modalities)}
    <h3>Prérequis</h3>${ul(p.prerequisites)}<h3>Objectifs généraux</h3>${ul(p.general_objectives)}<h3>Objectifs opérationnels</h3>${ul(p.operational_objectives)}
    <h3>Compétences</h3>${ul(p.competencies)}<h3>Évaluation</h3>${ul(p.evaluation_modalities)}<h3>Moyens</h3>${ul(p.resources)}<h3>Résultats attendus</h3>${ul(p.expected_results)}</div>`;
}
function tabDocs(c) {
  const d = c.documents;
  $("#tab").innerHTML = `<div class="row"><button class="warn small right" onclick="guard(()=>runAndBack('documents'))">Régénérer les documents</button></div>
    <div class="card"><h3>Fiche mémo</h3>${d.memo.map(m => `<b>${esc(m.title)}</b>${ul(m.points)}`).join("")}</div>
    <div class="card"><h3>Feuille de route</h3><table><tr><th>Échéance</th><th>Action</th><th>Indicateur</th></tr>${d.roadmap.map(r => `<tr><td>${esc(r.horizon)}</td><td>${esc(r.action)}</td><td>${esc(r.indicator)}</td></tr>`).join("")}</table></div>
    <div class="card"><h3>Glossaire</h3>${ul(d.glossary.map(g => g[0] + " : " + g[1]))}</div>`;
}
function tabVersions(c, p) {
  $("#tab").innerHTML = `<div class="card"><p class="muted">Une version est enregistrée automatiquement avant chaque modification ou régénération.</p>
    <table><tr><th>N°</th><th>Date</th><th>Description</th><th></th></tr>${p.versions.slice().reverse().map(v => `<tr><td>${v.number}</td><td>${esc(v.created_at.replace("T", " "))}</td>
    <td>${esc(v.label)}</td><td><button class="small ghost" onclick="guard(()=>restoreV(${v.number}))">Restaurer</button></td></tr>`).join("") || "<tr><td colspan=4>Aucune version.</td></tr>"}</table></div>`;
}
async function restoreV(n) { if (!confirm(`Restaurer la version ${n} ? L'état actuel sera lui aussi conservé.`)) return;
  state.project = await api(`/api/projects/${state.project.id}/restore/${n}`, { method: "POST" }); toast("Version restaurée."); preview(); }

/* Éditeur générique : construit un formulaire depuis l'objet JSON. */
function editEl(kind, id) {
  const c = state.project.course;
  const obj = kind === "program" ? c.program : ({ slide: c.slides, activity: c.activities, case: c.cases, evaluation: c.evaluations })[kind].find(x => x.id === id);
  const skip = new Set(["id", "number", "sequence_id", "kind", "objective_ids", "activity_id", "case_id", "layout", "methods", "detailed", "needs_review", "fictitious", "correct", "duration_min", "timing_min"]);
  const fieldFor = (k, v, path) => {
    if (skip.has(k)) return "";
    if (typeof v === "string") return `<label>${k}<textarea data-path="${path}" data-type="str">${esc(v)}</textarea></label>`;
    if (typeof v === "number") return `<label>${k}<input data-path="${path}" data-type="num" type="number" step="any" value="${v}"></label>`;
    if (Array.isArray(v) && v.every(x => typeof x === "string")) return `<label>${k} <small>(un élément par ligne)</small><textarea data-path="${path}" data-type="lines">${esc(v.join("\n"))}</textarea></label>`;
    if (v && typeof v === "object" && !Array.isArray(v)) return `<fieldset><legend>${k}</legend>${Object.entries(v).map(([k2, v2]) => fieldFor(k2, v2, path + "." + k2)).join("")}</fieldset>`;
    return `<label>${k} <small>(JSON)</small><textarea data-path="${path}" data-type="json">${esc(JSON.stringify(v, null, 1))}</textarea></label>`;
  };
  $("#modal-body").innerHTML = `<h2>Modifier ${kind} ${kind === "program" ? "" : id}</h2>
    ${Object.entries(obj).map(([k, v]) => fieldFor(k, v, k)).join("")}
    <div class="row" style="margin-top:14px"><button class="ghost" onclick="closeModal()">Annuler</button>
    <button class="primary right" onclick="guard(()=>saveEl('${kind}','${id}'))">Enregistrer</button></div>`;
  $("#modal").classList.remove("hidden");
}
function closeModal() { $("#modal").classList.add("hidden"); }
async function saveEl(kind, id) {
  const out = {};
  for (const el of document.querySelectorAll("#modal-body [data-path]")) {
    const t = el.dataset.type; let v = el.value;
    v = t === "num" ? Number(v) : t === "lines" ? v.split("\n").map(s => s.trim()).filter(Boolean) : t === "json" ? JSON.parse(v) : v;
    const parts = el.dataset.path.split("."); let o = out;
    parts.slice(0, -1).forEach(p => { o[p] = o[p] || {}; o = o[p]; }); o[parts.at(-1)] = v;
  }
  state.project = await api(`/api/projects/${state.project.id}/element/${kind}/${id}`, { method: "PUT", body: out });
  closeModal(); toast("Modification enregistrée (version précédente conservée)."); preview();
}

/* ---------------------------------------------------------------- 7. Export */
async function exportScreen() {
  const p = await reload(); const pr = await api(`/api/projects/${p.id}/progress`);
  const res = pr.result && pr.result.files ? pr.result : null;
  $("#app").innerHTML = `<h1>Export</h1>
  <div class="card"><p>Génère tous les livrables (PPTX, DOCX, PDF, XLSX) dans l'arborescence normée, puis un ZIP.</p>
    <div class="row"><button class="primary" onclick="guard(doExport)">${res || p.status === "exporté" ? "Régénérer les fichiers" : "Générer les fichiers"}</button>
    ${p.status === "exporté" ? `<a href="/api/projects/${p.id}/download"><button>Télécharger le ZIP</button></a>` : ""}
    <a href="/api/projects/${p.id}/json"><button class="ghost">Sauvegarder le projet (.json)</button></a></div></div>
  ${res ? `<div class="card"><h3>${res.files.length} fichiers</h3>${res.warnings.map(w => `<p class="q">${esc(w)}</p>`).join("")}
    <ul class="files">${res.files.map(f => `<li><a href="/api/projects/${p.id}/file?path=${encodeURIComponent(f)}">${esc(f)}</a></li>`).join("")}</ul></div>` : ""}
  <div class="row"><button class="ghost" onclick="go('preview')">← Prévisualisation</button><button class="ghost right" onclick="go('home')">Accueil</button></div>`;
}
async function doExport() { await api(`/api/projects/${state.project.id}/run/export`, { method: "POST" }); state.after = "export"; go("gen"); }

/* ---------------------------------------------------------------- Réglages */
async function openSettings() {
  const s = await api("/api/settings");
  $("#modal-body").innerHTML = `<h2>Réglages de l'IA</h2>
  <p class="hint">Sans IA, l'application produit la structure complète, les consignes et les évaluations normées ; les contenus métier sont à compléter. Avec une IA, tout est rédigé puis vérifié.</p>
  <label>Fournisseur<select id="s-provider">
    <option value="none" ${s.ai.provider === "none" ? "selected" : ""}>Aucun (hors ligne)</option>
    <option value="anthropic" ${s.ai.provider === "anthropic" ? "selected" : ""}>Anthropic (Claude)</option>
    <option value="openai_compatible" ${s.ai.provider === "openai_compatible" ? "selected" : ""}>Compatible OpenAI (Mistral, Ollama local…)</option></select></label>
  <label>Modèle<input id="s-model" value="${esc(s.ai.model)}"></label>
  <label>Clé API <small>${s.ai.api_key_set ? "(une clé est enregistrée)" : ""} : stockée uniquement sur cet ordinateur</small><input id="s-key" type="password" value="${esc(s.ai.api_key)}" placeholder="Coller la clé ici"></label>
  <label>Adresse de l'API <small>(compatible OpenAI uniquement)</small><input id="s-url" value="${esc(s.ai.base_url)}" placeholder="http://localhost:11434/v1"></label>
  <div class="grid2"><label>Effort de raisonnement<select id="s-effort">${["low", "medium", "high", "xhigh", "max"].map(e => `<option ${e === s.ai.effort ? "selected" : ""}>${e}</option>`).join("")}</select></label>
  <label>Plafond de dépense par projet ($)<input id="s-budget" type="number" step="1" value="${s.ai.budget_usd_per_project}"></label></div>
  <div class="row" style="margin-top:14px"><button class="ghost" onclick="closeModal()">Fermer</button>
  <button class="primary right" onclick="guard(saveSettings)">Enregistrer</button></div>`;
  $("#modal").classList.remove("hidden");
}
async function saveSettings() {
  await api("/api/settings", { method: "POST", body: { provider: $("#s-provider").value, model: $("#s-model").value.trim(),
    api_key: $("#s-key").value, base_url: $("#s-url").value.trim(), effort: $("#s-effort").value, budget_usd_per_project: Number($("#s-budget").value) } });
  closeModal(); toast("Réglages enregistrés.");
  if (state.screen === "params") params();
}

go("home");
