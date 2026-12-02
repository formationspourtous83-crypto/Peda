/* Studio pédagogique Mind Impact : interface (JavaScript sans dépendance). */
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const state = { screen: "home", project: null, tab: "deroule", poll: null, mode: "theme", importReport: null, after: "" };
const SCREENS = [["home", "Point de départ"], ["params", "Paramètres"], ["plan", "Programme"], ["gen", "Production"],
  ["qc", "Qualité"], ["preview", "Livrables"], ["export", "Export"]];
const MODES = {
  theme: { label: "Thème, durée, public", icon: "✦" },
  pdf: { label: "Programme PDF", icon: "📄" },
  pptx: { label: "PowerPoint existant", icon: "▶" },
  manuel: { label: "Saisie détaillée", icon: "☰" },
};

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
  clearTimeout(t._h); t._h = setTimeout(() => t.classList.add("hidden"), err ? 8000 : 3200);
}
async function guard(fn) { try { return await fn(); } catch (e) { toast(e.message, true); } }
const ul = (a) => a && a.length ? `<ul>${a.map(x => `<li>${esc(x)}</li>`).join("")}</ul>` : "";
const ol = (a) => a && a.length ? `<ol>${a.map(x => `<li>${esc(x)}</li>`).join("")}</ol>` : "";
const fmtMin = (m) => { m = Math.round(m); return m >= 60 ? `${Math.floor(m / 60)} h ${String(m % 60).padStart(2, "0")}` : `${m} min`; };

/* ---------------------------------------------------------------- navigation */
function reachable(screen) {
  const p = state.project; if (!p) return screen === "home" || screen === "params";
  const st = p.status, c = p.course;
  return { home: true, params: true, plan: c.sequences.length > 0, gen: true, qc: !!c.quality, preview: !!c.quality, export: !!c.quality }[screen];
}
function stepper() {
  const idx = SCREENS.findIndex(s => s[0] === state.screen);
  $("#stepper").innerHTML = SCREENS.map(([k, l], i) =>
    `<button class="${i === idx ? "on" : i < idx ? "done" : ""}" ${reachable(k) && k !== "gen" ? `onclick="go('${k}')"` : "disabled"}>${i < idx ? "✓ " : `${i + 1}. `}${l}</button>`).join("");
  const p = state.project, bar = $("#projectbar");
  if (p && state.screen !== "home") {
    const m = MODES[p.course.inputs.source_mode] || MODES.manuel;
    bar.innerHTML = `<span class="pill teal">${m.icon} ${esc(m.label)}</span><b>${esc(p.name)}</b>
      <span class="muted">${p.course.inputs.duration_hours} h · ${esc(p.course.inputs.audience || "public à préciser")}</span>
      ${p.course.quality ? `<span class="pill ${p.course.quality.score >= 85 ? "ok" : "warning"}">Qualité ${p.course.quality.score}/100</span>` : ""}
      <span class="right muted">${esc(p.status)}</span>`;
    bar.classList.remove("hidden");
  } else bar.classList.add("hidden");
}
function go(screen) {
  state.screen = screen; clearInterval(state.poll); stepper();
  ({ home, params, plan, gen, qc, preview, export: exportScreen })[screen]();
  window.scrollTo(0, 0);
}
async function reload() { state.project = await api(`/api/projects/${state.project.id}`); stepper(); return state.project; }
async function openProject(id) {
  state.project = await api(`/api/projects/${id}`);
  state.mode = state.project.course.inputs.source_mode; state.importReport = null;
  if (state.project.running) { state.after = "qc"; return go("gen"); }
  const st = state.project.status;
  go(st === "brouillon" ? "params" : st === "programme" ? "plan" : st === "exporté" ? "export" : "preview");
}

/* ---------------------------------------------------------------- 1. Point de départ */
async function home() {
  state.project = null; stepper();
  const list = await api("/api/projects");
  $("#app").innerHTML = `
  <div class="hero"><h1>Concevoir une formation complète</h1>
    <p>Choisissez votre point de départ. Le studio produit le déroulé pédagogique, le PowerPoint commenté, 10 cas pratiques avec le rôle de l'animateur, un QCM de validation de 30 à 50 questions, un site de fiches mémo et le dossier de preuves Qualiopi.</p></div>
  <div class="modes">
    <div class="mode" onclick="startTheme()"><span class="num">1</span><div class="ic">✦</div>
      <h3>Je donne un thème</h3><p>Thème, nombre d'heures, public et nombre de diapositives : le studio conçoit tout le reste.</p>
      <button class="cta big">Commencer</button></div>
    <div class="mode" id="drop-pdf" onclick="$('#f-pdf').click()"><span class="num">2</span><div class="ic">📄</div>
      <h3>J'ai un programme PDF</h3><p>Le studio lit objectifs, public, durée et contenus, puis produit les mêmes livrables en respectant votre programme.</p>
      <div class="drop">Glissez le PDF ici ou cliquez pour le choisir</div><input id="f-pdf" type="file" accept=".pdf" class="hidden" onchange="importFile('pdf', this.files[0])"></div>
    <div class="mode" id="drop-pptx" onclick="$('#f-pptx').click()"><span class="num">3</span><div class="ic">▶</div>
      <h3>J'ai déjà un PowerPoint</h3><p>Votre support est conservé tel quel et enrichi de notes formateur ; tous les autres livrables sont produits autour.</p>
      <div class="drop">Glissez le .pptx ici ou cliquez pour le choisir</div><input id="f-pptx" type="file" accept=".pptx" class="hidden" onchange="importFile('pptx', this.files[0])"></div>
  </div>
  <div class="row" style="margin-bottom:26px"><button class="link" onclick="startManual()">Saisie détaillée de tous les paramètres</button><span class="muted">·</span>
    <button class="link" onclick="guard(loadDemo)">Ouvrir la démonstration (sans clé d'IA)</button><span class="muted">·</span>
    <label class="link" style="margin:0;font-weight:600;color:var(--secondary);cursor:pointer"><input type="file" accept=".json" class="hidden" onchange="importProject(this)">Importer un projet (.json)</label></div>
  <h2>Livrables produits</h2>
  <div class="deliv"><div><b>Déroulé pédagogique</b>minuté, méthodes, supports, évaluations</div><div><b>PowerPoint</b>au nombre de diapositives voulu, notes formateur</div>
    <div><b>10 cas pratiques</b>déroulé et rôle de l'animateur</div><div><b>QCM 30 à 50 questions</b>projetable, imprimable, correction automatique</div>
    <div><b>Site de fiches mémo</b>fiches, glossaire, auto-évaluation</div><div><b>Dossier Qualiopi</b>preuves par indicateur et points à fournir</div></div>
  <h2>Mes formations</h2>
  ${list.length ? `<div class="grid">${list.map(p => `
    <div class="card proj"><span class="t">${esc(p.name)}</span>
      <span class="muted">${esc(p.status)} · ${p.slides} diapositives · ${p.versions} version(s)<br>${esc((p.updated_at || "").replace("T", " à "))}</span>
      <div>${p.score != null ? `<span class="pill ${p.score >= 85 ? "ok" : "warning"}">Qualité ${p.score}/100</span>` : `<span class="pill">À produire</span>`}</div>
      <div class="row" style="margin-top:6px"><button class="small" onclick="guard(()=>openProject('${p.id}'))">Ouvrir</button>
      <button class="small ghost" onclick="dupProject('${p.id}')">Dupliquer</button>
      <button class="small ghost" onclick="delProject('${p.id}', '${esc(p.name).replace(/'/g, "")}')">Supprimer</button></div>
    </div>`).join("")}</div>` : `<div class="card empty">Aucune formation pour l'instant. Choisissez un point de départ ci-dessus ou ouvrez la démonstration.</div>`}`;
  for (const kind of ["pdf", "pptx"]) {
    const z = $(`#drop-${kind}`);
    z.addEventListener("dragover", e => { e.preventDefault(); z.classList.add("drag"); });
    z.addEventListener("dragleave", () => z.classList.remove("drag"));
    z.addEventListener("drop", e => { e.preventDefault(); z.classList.remove("drag"); if (e.dataTransfer.files[0]) importFile(kind, e.dataTransfer.files[0]); });
  }
}
function startTheme() { state.project = null; state.mode = "theme"; state.importReport = null; go("params"); }
function startManual() { state.project = null; state.mode = "manuel"; state.importReport = null; go("params"); }
async function importFile(kind, file) {
  if (!file) return;
  toast(`Lecture de « ${file.name} »…`);
  const fd = new FormData(); fd.append("file", file);
  await guard(async () => {
    const p = await api(`/api/import/${kind}`, { method: "POST", body: fd });
    state.importReport = p.import_report; state.project = p; state.mode = kind; go("params");
  });
}
async function loadDemo() { toast("Création du projet de démonstration (quelques secondes)…"); state.project = await api("/api/demo", { method: "POST" }); state.mode = "theme"; go("preview"); }
async function dupProject(id) { await guard(() => api(`/api/projects/${id}/duplicate`, { method: "POST" })); home(); }
async function delProject(id, name) { if (confirm(`Supprimer définitivement « ${name} » ?`)) { await guard(() => api(`/api/projects/${id}`, { method: "DELETE" })); home(); } }
async function importProject(input) {
  const fd = new FormData(); fd.append("file", input.files[0]);
  await guard(async () => { state.project = await api("/api/projects/import", { method: "POST", body: fd }); go("preview"); });
}

/* ---------------------------------------------------------------- 2. Paramètres */
const DEFAULTS = { level: "intermédiaire", participants: 10, duration_hours: 7, days: 1, slides_target: 30, modality: "presentiel",
  difficulty: "standard", tone: "professionnel et concret", visual_style: "sobre et structuré", start_time: "09:00",
  cases_target: 10, qcm_target: 40, objectives: [], imposed_methods: [], tools_concepts: [] };
const MORE = [
  ["level", "Niveau des participants", "select", ["débutant", "intermédiaire", "avancé"]],
  ["participants", "Nombre de participants", "number"],
  ["days", "Nombre de jours", "number", "0,5 = une demi-journée"],
  ["modality", "Modalité", "select", ["presentiel", "distanciel", "hybride"]],
  ["difficulty", "Niveau de difficulté", "select", ["accessible", "standard", "exigeant"]],
  ["start_time", "Heure de début", "text", "09:00"],
  ["sector", "Secteur d'activité", "text", "Ex. : industrie, santé, services…"],
  ["tone", "Ton pédagogique", "text", "Ex. : professionnel, concret, bienveillant"],
  ["visual_style", "Style visuel", "text", "Ex. : sobre et structuré"],
  ["context", "Contexte ou contraintes du client", "area", "Ex. : déploiement d'un nouvel outil en janvier, équipes en tension…"],
  ["imposed_methods", "Méthodes pédagogiques imposées", "lines", "Une par ligne"],
  ["tools_concepts", "Outils ou concepts à intégrer", "lines", "Un par ligne"],
];
const QUALIOPI = [
  ["price", "Tarif", "text", "Ex. : 1 200 € HT par jour en intra"],
  ["access_delay", "Délai d'accès", "text", "Ex. : 15 jours après signature de la convention"],
  ["location", "Lieu ou modalité d'accès", "text", "Ex. : dans vos locaux ; lien envoyé 48 h avant"],
  ["contact", "Contact", "text", "Ex. : nom, téléphone, courriel"],
  ["handicap_referent", "Référent handicap", "text", "Nom et coordonnées"],
];
function field([k, label, type, extra], inp, attrs = "") {
  const v = inp[k];
  if (type === "select") return `<label>${label}<select name="${k}" ${attrs}>${extra.map(o => `<option ${o === v ? "selected" : ""}>${o}</option>`).join("")}</select></label>`;
  if (type === "lines") return `<label>${label} <small>${esc(extra || "")}</small><textarea name="${k}">${esc((v || []).join("\n"))}</textarea></label>`;
  if (type === "area") return `<label>${label}<textarea name="${k}" placeholder="${esc(extra)}">${esc(v || "")}</textarea></label>`;
  return `<label>${label}${type === "number" && extra ? ` <small>${esc(extra)}</small>` : ""}<input name="${k}" type="${type === "number" ? "number" : "text"}" step="any" value="${esc(v ?? "")}" placeholder="${esc(type === "number" ? "" : extra || "")}" ${attrs}></label>`;
}
async function params() {
  const p = state.project;
  const inp = p ? { ...DEFAULTS, ...p.course.inputs } : { ...DEFAULTS, source_mode: state.mode };
  const mode = p ? inp.source_mode : state.mode;
  state.mode = mode;
  const [tpls, settings] = await Promise.all([api("/api/templates"), api("/api/settings")]);
  const aiOn = settings.ai.provider !== "none";
  const rep = state.importReport;
  const isPptx = mode === "pptx";
  const banner = mode === "pdf" || isPptx ? `<div class="banner ${rep && rep.missing.length ? "warn" : ""}">
      <b>${isPptx ? `PowerPoint « ${esc(inp.source_file)} » importé : ${p.course.imported_deck.length} diapositives conservées.` : `Programme « ${esc(inp.source_file)} » lu.`}</b>
      ${rep ? `Repéré : ${rep.objectives} objectif(s), ${rep.outline} ${isPptx ? "titre(s) de diapositive" : "élément(s) de contenu"}. ` : ""}
      ${rep && rep.missing.length ? `<br>À vérifier ou compléter : <b>${esc(rep.missing.join(", "))}</b>.` : ""}
      ${inp.source_outline.length ? `<details><summary>Contenus repérés (${inp.source_outline.length})</summary>${ul(inp.source_outline.slice(0, 40))}</details>` : ""}</div>` : "";
  const title = { theme: "Votre formation en quatre informations", manuel: "Paramètres détaillés", pdf: "Vérifiez les informations lues dans le programme", pptx: "Complétez les informations sur votre PowerPoint" }[mode];
  $("#app").innerHTML = `
  <h1>${title}</h1>
  <p class="lead">${mode === "theme" ? "Seules les informations de la première carte sont nécessaires. Le reste est facultatif et affine le résultat." :
    mode === "manuel" ? "Renseignez la formation en détail. Les objectifs sont obligatoires dans ce mode." :
    "Le studio a pré-rempli ce qu'il a trouvé. Rien n'est inventé : corrigez et complétez avant de lancer la conception."}</p>
  ${banner}
  <form id="f" onsubmit="return false">
    <div class="card"><div class="section-title"><span class="n">1</span><h3>L'essentiel</h3></div>
      <div class="grid2">
        ${field(["title", "Thème ou titre de la formation", "text", "Ex. : Manager avec l'IA générative"], inp)}
        ${field(["audience", "Public", "text", "Ex. : managers de proximité de PME industrielles"], inp)}
        ${field(["duration_hours", "Durée totale (heures)", "number"], inp, `oninput="syncDays(this.value)"`)}
        ${isPptx ? `<label>Nombre de diapositives<input value="${p.course.imported_deck.length} (support fourni, conservé)" disabled><input type="hidden" name="slides_target" value="${p.course.imported_deck.length}"></label>`
          : field(["slides_target", "Nombre de diapositives du PowerPoint", "number"], inp)}
      </div></div>
    <div class="card"><div class="section-title"><span class="n">2</span><h3>Livrables</h3></div>
      <div class="grid2">
        <label>Cas pratiques complets (mises en situation)<div class="rangebox"><input type="range" name="cases_target" min="3" max="15" value="${inp.cases_target}" oninput="this.nextElementSibling.value=this.value"><output>${inp.cases_target}</output></div><small class="muted">Chacun avec déroulé, rôle de l'animateur, corrigé et variantes.</small></label>
        <label>Questions du QCM de validation<div class="rangebox"><input type="range" name="qcm_target" min="30" max="50" value="${Math.min(50, Math.max(30, inp.qcm_target))}" oninput="this.nextElementSibling.value=this.value"><output>${Math.min(50, Math.max(30, inp.qcm_target))}</output></div><small class="muted">Projetable (PowerPoint), imprimable et corrigé automatiquement (Excel).</small></label>
      </div>
      <p class="muted" style="margin:10px 0 0">Toujours inclus : déroulé pédagogique, guide d'animation, évaluations, livret participant, site de fiches mémo et dossier Qualiopi.</p></div>
    <div class="card"><div class="section-title"><span class="n">3</span><h3>Objectifs ${mode === "manuel" ? "" : "<small class='muted'>(facultatif)</small>"}</h3></div>
      ${field(["objectives", "Ce que les participants sauront FAIRE à l'issue de la formation", "lines",
        mode === "manuel" ? "un par ligne, avec un verbe d'action" : "un par ligne ; laissez vide pour que le studio les propose (vous les validerez ensuite)"], inp)}
    </div>
    <details class="more"><summary>Précisions sur le public et l'animation (facultatif)</summary><div class="grid2">${MORE.map(f => field(f, inp)).join("")}</div></details>
    <details class="more"><summary>Informations Qualiopi du programme : tarif, délais, contact, référent handicap (facultatif)</summary>
      <p class="muted" style="margin-top:0">Indicateur 1 du référentiel : ces mentions figurent sur le programme. Laissées vides, elles sont signalées « à compléter ».</p>
      <div class="grid2">${QUALIOPI.map(f => field(f, inp)).join("")}</div></details>
    <details class="more"><summary>Moteur de contenu et identité visuelle</summary><div class="grid2">
      <label>Template visuel<select name="_template">${tpls.map(t => `<option value="${t.name}" ${p?.template === t.name ? "selected" : ""}>${esc(t.label)}</option>`).join("")}</select></label>
      <label>Moteur de contenu<select name="_generator">
        <option value="auto" ${!p || p.generator === "auto" ? "selected" : ""}>Automatique (IA si configurée, sinon hors ligne)</option>
        <option value="llm" ${p?.generator === "llm" ? "selected" : ""}>IA uniquement</option>
        <option value="rules" ${p?.generator === "rules" ? "selected" : ""}>Hors ligne (structure complète, contenus métier à compléter)</option></select></label></div></details>
  </form>
  <p class="hint" style="margin-top:16px">${aiOn ? `IA configurée : <b>${esc(settings.ai.provider)}</b> · ${esc(settings.ai.model)}. Les contenus métier seront rédigés puis contrôlés.` :
    `Aucune IA configurée : la conception se fera hors ligne (structure, déroulé, consignes, rôle de l'animateur et grilles complets ; contenus métier marqués « à compléter »). <a href="#" onclick="openSettings();return false">Configurer une clé d'IA</a> pour un contenu entièrement rédigé.`}</p>
  <div id="questions" class="questions"></div>
  <div class="sticky-actions row">
    <button class="ghost" onclick="go('home')">← Retour</button>
    <label class="right" style="margin:0;font-weight:500;display:flex;gap:8px;align-items:center"><input type="checkbox" id="validate-first" checked> Valider le programme avant la production <small class="muted">(recommandé)</small></label>
    <button class="primary big" onclick="guard(()=>submitParams(false))">Concevoir la formation →</button></div>`;
}
function syncDays(h) {  // le nombre de jours suit la durée (modifiable ensuite dans les précisions)
  const v = Number(String(h).replace(",", ".")); const d = $("#f").elements.days;
  if (v > 0 && d) d.value = Math.max(0.5, Math.round(v / 7 * 2) / 2);
}
function readForm() {
  const f = $("#f"); const inp = {};
  for (const [k, , type] of [...MORE, ...QUALIOPI, ["title", "", "text"], ["audience", "", "text"], ["duration_hours", "", "number"],
    ["slides_target", "", "number"], ["objectives", "", "lines"], ["cases_target", "", "number"], ["qcm_target", "", "number"]]) {
    const v = f.elements[k].value;
    inp[k] = type === "lines" ? v.split("\n").map(s => s.trim()).filter(Boolean) : type === "number" ? Number(String(v).replace(",", ".")) : v.trim();
  }
  inp.participants = Math.round(inp.participants) || 10;
  inp.slides_target = Math.round(inp.slides_target) || 30;
  if (!inp.days || inp.days <= 0) inp.days = Math.max(0.5, Math.round(inp.duration_hours / 7 * 2) / 2);
  inp.source_mode = state.mode;
  inp.auto_objectives = state.mode !== "manuel";
  return { inputs: inp, template: f.elements._template.value, generator: f.elements._generator.value };
}
async function submitParams(confirmed) {
  const { inputs } = readForm();
  const qs = await api("/api/check", { method: "POST", body: inputs });
  const blocking = qs.filter(q => q.blocking);
  $("#questions").innerHTML = qs.length ? `<h2>Avant de lancer</h2>` + qs.map(q =>
    `<div class="q ${q.blocking ? "block" : ""}"><b>${q.blocking ? "Obligatoire" : "À noter"} :</b> ${esc(q.question)}${q.suggestion ? `<br><span class="muted">${esc(q.suggestion)}</span>` : ""}</div>`).join("")
    + (blocking.length ? "" : `<div class="row"><button class="warn" onclick="guard(createAndPlan)">C'est noté, lancer la conception</button></div>`) : "";
  if (blocking.length) { toast("Complétez les informations obligatoires.", true); $("#questions").scrollIntoView({ behavior: "smooth" }); return; }
  if (qs.length && !confirmed) { $("#questions").scrollIntoView({ behavior: "smooth" }); return; }
  await createAndPlan();
}
async function createAndPlan() {
  const { inputs, template, generator } = readForm();
  const validateFirst = $("#validate-first").checked;
  if (!state.project) {
    state.project = await api("/api/projects", { method: "POST", body: { name: inputs.title, inputs, template, generator } });
  } else {
    await api(`/api/projects/${state.project.id}/inputs`, { method: "PUT", body: { inputs, template, generator, name: inputs.title } });
  }
  await api(`/api/projects/${state.project.id}/run/${validateFirst ? "plan" : "all"}`, { method: "POST" });
  state.after = validateFirst ? "plan" : "all"; go("gen");
}

/* ---------------------------------------------------------------- 3. Validation du programme */
async function plan() {
  const p = await reload(); const c = p.course;
  const sched = Object.fromEntries(p.schedule.filter(r => r.sequence_id).map(r => [r.sequence_id, r]));
  $("#app").innerHTML = `
  <h1>Validation du programme</h1>
  <p class="lead">Relisez et corrigez avant la production : c'est le moment où une modification coûte le moins cher. Durées, nombre de diapositives et de cas sont calculés pour respecter vos paramètres.</p>
  ${c.inputs.auto_objectives ? `<div class="banner"><b>Objectifs proposés par le studio.</b> Ajustez-les librement : ils structurent tout le reste (séquences, cas, QCM, évaluation).</div>` : ""}
  <div class="kpis"><div class="kpi"><b>${c.sequences.length}</b><span>séquences</span></div><div class="kpi"><b>${c.slides.length}</b><span>diapositives${c.imported_deck.length ? " (fournies)" : ""}</span></div>
    <div class="kpi"><b>${c.activities.length}</b><span>activités</span></div><div class="kpi"><b>${c.cases.length}</b><span>cas pratiques</span></div>
    <div class="kpi"><b>${Math.min(50, Math.max(30, c.inputs.qcm_target))}</b><span>questions de QCM</span></div><div class="kpi"><b>${Math.round(c.analysis.practice_ratio_target * 100)} %</b><span>de pratique visée</span></div></div>
  <div class="card"><h2 style="margin-top:0">Objectifs opérationnels</h2>
    ${c.objectives.map(o => `<label>${o.id} <span class="pill">${esc(o.bloom_label)}</span> ${o.original && o.original !== o.text ? `<small>(saisi : ${esc(o.original)})</small>` : ""}
      <input data-obj="${o.id}" value="${esc(o.text)}"></label><small class="muted">Critère de réussite : ${esc(o.criterion)}</small>`).join("")}</div>
  <div class="card"><h2 style="margin-top:0">Séquences</h2><div class="tablewrap">
    <table><tr><th>Horaire</th><th>Séquence</th><th>Messages clés (un par ligne)</th><th>Méthodes</th><th>Diap.</th></tr>
    ${c.sequences.map(s => `<tr><td>${sched[s.id] ? esc(sched[s.id].session) + "<br>" + sched[s.id].start + "-" + sched[s.id].end : ""}<br><span class="muted">${s.duration_min} min</span></td>
      <td><input data-seq="${s.id}" value="${esc(s.title)}"><small class="muted">${s.objective_ids.join(", ")}</small></td>
      <td><textarea data-msg="${s.id}">${esc(s.key_messages.join("\n"))}</textarea></td>
      <td><small>${esc(s.methods.join(", "))}</small></td><td>${s.slide_budget}</td></tr>`).join("")}</table></div></div>
  <div class="grid2"><div class="card"><h3>Analyse du besoin</h3><p>${esc(c.analysis.summary)}</p>
    ${c.analysis.vigilance.length ? `<h3>Points de vigilance</h3>${ul(c.analysis.vigilance)}` : ""}<h3>Hypothèses</h3>${ul(c.analysis.assumptions)}</div>
    <div class="card"><h3>Méthodes pédagogiques retenues</h3><ul>${c.program.methods.map(m => `<li><b>${esc(m.name)}</b>${m.imposed ? " (imposée)" : ""} : ${esc(m.rationale)}</li>`).join("")}</ul></div></div>
  <div class="sticky-actions row"><button class="ghost" onclick="go('params')">← Paramètres</button>
    <button class="ghost" onclick="guard(savePlan)">Enregistrer les corrections</button>
    <button class="primary big right" onclick="guard(validatePlan)">Valider et produire les livrables →</button></div>`;
}
function planEdits() {
  return {
    objectives: $$("[data-obj]").map(i => ({ id: i.dataset.obj, text: i.value })),
    sequences: $$("[data-seq]").map(i => ({ id: i.dataset.seq, title: i.value, key_messages: $(`[data-msg="${i.dataset.seq}"]`).value.split("\n") })),
  };
}
async function savePlan() { await api(`/api/projects/${state.project.id}/plan`, { method: "PUT", body: planEdits() }); toast("Programme enregistré (version précédente conservée)."); }
async function validatePlan() {
  await savePlan();
  await api(`/api/projects/${state.project.id}/run/produce`, { method: "POST" });
  state.after = "produce"; go("gen");
}

/* ---------------------------------------------------------------- 4. Production */
async function gen() {
  $("#app").innerHTML = `<h1>Production en cours</h1><p class="lead">Chaque étape terminée est enregistrée : en cas d'interruption, la reprise repart de là où elle s'était arrêtée.</p>
    <div class="card"><div class="row"><b id="detail">Démarrage…</b><span class="right muted" id="cost"></span></div>
    <div class="progress"><i id="bar" style="width:0"></i></div><div id="err"></div></div>
    <div class="grid2"><div class="card"><ul class="stages" id="stages"></ul></div>
    <div class="card"><h3 style="margin-top:0">Journal</h3><div class="log" id="log"></div></div></div>`;
  const tick = async () => {
    const pr = await api(`/api/projects/${state.project.id}/progress`);
    const ic = { done: "✓", running: "●", pending: "○", error: "✗" };
    $("#stages").innerHTML = pr.stages.map(s => `<li class="${s.status}"><span class="ic">${ic[s.status]}</span>${esc(s.label)}</li>`).join("");
    const done = pr.stages.filter(s => s.status === "done").length;
    $("#bar").style.width = `${Math.round(100 * done / pr.stages.length)}%`;
    $("#detail").textContent = pr.running ? (pr.detail || "En cours…") : (pr.error ? "Interrompu" : "Terminé");
    $("#cost").textContent = pr.cost_usd ? `Coût IA estimé : ${pr.cost_usd.toFixed(3)} $` : "";
    $("#log").textContent = pr.log.join("\n"); $("#log").scrollTop = 1e6;
    $("#err").innerHTML = pr.error ? `<div class="questions"><div class="q block"><b>Erreur :</b> ${esc(pr.error)}<br>
      <span class="muted">Les étapes terminées sont conservées. Corrigez la cause (réglages, réseau, budget), puis reprenez.</span></div>
      <div class="row"><button class="warn" onclick="guard(resume)">Reprendre</button> <button class="ghost" onclick="go('params')">Paramètres</button> <button class="ghost" onclick="openSettings()">Réglages de l'IA</button></div></div>` : "";
    if (!pr.running) {
      clearInterval(state.poll);
      if (!pr.error) {
        await reload();
        const next = { plan: "plan", produce: "preview", all: "preview", export: "export", "preview-back": "preview", qc: "qc" }[state.after] || "preview";
        setTimeout(() => go(next), 500);
      }
    }
  };
  await guard(tick); state.poll = setInterval(() => guard(tick), 1000);
}
async function resume() {
  const action = { plan: "plan", export: "export", all: "all" }[state.after] || "produce";
  await api(`/api/projects/${state.project.id}/run/${action === "all" && state.project.course.sequences.length ? "produce" : action}`, { method: "POST" }); gen();
}

/* ---------------------------------------------------------------- 5. Qualité */
async function qc() {
  const p = await reload(); const q = p.course.quality;
  if (!q) { $("#app").innerHTML = `<h1>Contrôle qualité</h1><div class="card empty">Production non terminée.<br><br><button onclick="go('plan')">Aller au programme</button></div>`; return; }
  const lbl = { ok: "Conforme", warning: "À surveiller", error: "À corriger" };
  $("#app").innerHTML = `
  <h1>Contrôle qualité</h1>
  <div class="grid2"><div class="card"><div class="score">${q.score}<small style="font-size:20px">/100</small></div>
     <p class="muted">${q.checks.filter(c => c.status === "ok").length} contrôles conformes sur ${q.checks.length} · moteur : ${esc(p.course.meta.generator)} ${p.course.meta.model ? "· " + esc(p.course.meta.model) : ""} ${p.course.meta.cost_usd ? "· coût IA cumulé " + p.course.meta.cost_usd.toFixed(2) + " $" : ""}</p></div>
   <div class="card"><h3 style="margin-top:0">Validation humaine nécessaire</h3>${ul(q.human_validation)}</div></div>
  <div class="card"><div class="tablewrap"><table><tr><th>Contrôle</th><th>Statut</th><th>Détail</th></tr>
    ${q.checks.map(c => `<tr><td>${esc(c.label)}</td><td><span class="pill ${c.status}">${lbl[c.status]} ${Math.round(c.score * 100)} %</span></td>
    <td><small>${c.details.slice(0, 5).map(esc).join("<br>")}${c.details.length > 5 ? "<br>…" : ""}</small></td></tr>`).join("")}</table></div></div>
  <div class="grid2"><div class="card"><h3>Points forts</h3>${ul(q.strengths)}</div>
   <div class="card"><h3>Corrections appliquées automatiquement</h3>${ul(q.corrections.length ? q.corrections : ["Aucune"])}</div></div>
  <div class="card"><h3>Matrice de cohérence objectifs × livrables</h3><div class="tablewrap"><table><tr><th>Objectif</th><th>Séquences</th><th>Diapositives</th><th>Activités</th><th>Éval. finale</th><th>QCM</th></tr>
    ${p.course.objectives.map(o => { const r = q.coverage[o.id] || {}; const nq = (p.course.evaluations.find(e => e.kind === "qcm")?.questions || []).filter(x => x.objective_id === o.id).length;
      return `<tr><td>${o.id} ${esc(o.text)}</td>${["séquences", "diapositives", "activités", "évaluation finale"].map(k => `<td>${r[k] ? r[k] : '<span class="pill error">0</span>'}</td>`).join("")}<td>${nq || '<span class="pill error">0</span>'}</td></tr>`; }).join("")}</table></div></div>
  <div class="row"><button class="ghost" onclick="guard(rerunQC)">Relancer le contrôle</button><button class="ghost" onclick="state.tab='qualiopi';go('preview')">Voir le dossier Qualiopi</button>
    <button class="primary big right" onclick="go('preview')">Voir les livrables →</button></div>`;
}
async function rerunQC() { await api(`/api/projects/${state.project.id}/run/quality`, { method: "POST" }); state.after = "qc"; go("gen"); }

/* ---------------------------------------------------------------- 6. Livrables */
function tabsFor(c) {
  const qcm = c.evaluations.find(e => e.kind === "qcm");
  return [["deroule", "Déroulé", ""], ["slides", "PowerPoint", c.slides.length], ["cases", "Cas pratiques", c.cases.length],
    ["qcm", "QCM", qcm ? qcm.questions.length : 0], ["site", "Site fiches mémo", c.documents.cards.length],
    ["qualiopi", "Qualiopi", ""], ["activities", "Activités", c.activities.length], ["evaluations", "Évaluations", ""],
    ["program", "Programme", ""], ["documents", "Documents", ""], ["versions", "Versions", ""]];
}
async function preview() {
  const p = await reload(); const c = p.course;
  if (!c.quality) return go(c.sequences.length ? "plan" : "params");
  const tabs = tabsFor(c);
  if (!tabs.some(t => t[0] === state.tab)) state.tab = "deroule";
  $("#app").innerHTML = `<div class="row"><h1 style="margin:0">Livrables</h1><span class="right"><button class="primary" onclick="go('export')">Exporter les fichiers →</button></span></div>
    <p class="lead" style="margin-top:6px">Chaque élément est modifiable ou régénérable seul ; une version est enregistrée avant chaque changement.</p>
    <div class="tabs">${tabs.map(([k, l, n]) => `<button class="${state.tab === k ? "on" : ""}" onclick="state.tab='${k}';preview()">${l}${n !== "" ? `<span class="c">${n}</span>` : ""}</button>`).join("")}</div>
    <div id="tab"></div>`;
  ({ deroule: tabDeroule, slides: tabSlides, activities: tabActivities, cases: tabCases, qcm: tabQcm, site: tabSite, qualiopi: tabQualiopi,
     evaluations: tabEvals, program: tabProgram, documents: tabDocs, versions: tabVersions })[state.tab](c, p);
}
function tabDeroule(c, p) {
  const rows = p.schedule.map(r => {
    if (!r.sequence_id) return `<tr><td>${r.start}-${r.end}</td><td colspan="5" class="muted">Pause</td></tr>`;
    const s = c.sequences.find(x => x.id === r.sequence_id);
    const slides = c.slides.filter(x => x.sequence_id === s.id).map(x => x.number);
    const acts = c.activities.filter(a => a.sequence_id === s.id);
    const cases = c.cases.filter(k => k.sequence_id === s.id && k.in_session).map(k => k.id);
    return `<tr><td><b>${r.start}-${r.end}</b><br><span class="muted">${esc(r.session)} · ${fmtMin(r.duration)}</span></td>
      <td><b>${esc(s.title)}</b><br><span class="muted">${s.objective_ids.join(", ")}</span></td><td>${ul(s.key_messages)}</td>
      <td><small>${esc(s.methods.join(", "))}</small>${acts.map(a => `<div><span class="pill">${a.id}</span> ${esc(a.modality)} · ${a.duration_min} min</div>`).join("")}</td>
      <td>${slides.length ? `Diap. ${slides[0]}${slides.length > 1 ? "-" + slides.at(-1) : ""}` : "-"}${cases.length ? `<br>Cas ${cases.join(", ")}` : ""}</td></tr>`;
  }).join("");
  const prac = c.activities.reduce((a, x) => a + x.duration_min, 0), tot = c.sequences.reduce((a, x) => a + x.duration_min, 0) || 1;
  $("#tab").innerHTML = `<div class="card"><div class="row"><h3 style="margin:0">Scénario minuté</h3><span class="pill teal">Pratique : ${Math.round(100 * prac / tot)} % du temps</span>
    <span class="right muted">Exporté en Word, PDF (paysage) et Excel</span></div><div class="tablewrap" style="margin-top:10px"><table>
    <tr><th>Horaire</th><th>Séquence</th><th>Contenus</th><th>Méthodes et activités</th><th>Supports</th></tr>${rows}</table></div></div>`;
}
function tabSlides(c) {
  const imported = c.imported_deck.length > 0;
  $("#tab").innerHTML = `${imported ? `<div class="banner">Support fourni : le contenu des diapositives est conservé tel quel. Le studio a rédigé les notes formateur, ajoutées à une copie de votre fichier à l'export.</div>` : ""}
    <div class="row" style="margin-bottom:10px"><span class="muted">${c.slides.length} diapositives. Cochez-en pour régénérer uniquement celles-ci${imported ? " (notes formateur)" : ""}.</span>
    <button class="right warn small" onclick="guard(regenSlides)">Régénérer la sélection</button></div>` +
    c.sequences.map(seq => `<h2>${seq.id} · ${esc(seq.title)} <small class="muted">${seq.duration_min} min</small></h2>` +
      c.slides.filter(s => s.sequence_id === seq.id).map(s => `
      <div class="card slide"><div class="num">${s.number}</div><div>
        <b>${esc(s.title)}</b> ${imported ? "" : `<span class="pill">${s.layout}</span>`} ${s.nature !== "pedagogique" ? `<span class="pill warning">${s.nature}</span>` : ""} ${s.needs_review ? '<span class="pill error">à vérifier</span>' : ""}
        <span class="muted"> · ${s.duration_min} min</span>
        ${s.subtitle ? `<div class="muted">${esc(s.subtitle)}</div>` : ""}${ul(s.items)}
        ${s.table.length ? `<div class="tablewrap"><table>${s.table.map((r, i) => `<tr>${r.map(x => i ? `<td>${esc(x)}</td>` : `<th>${esc(x)}</th>`).join("")}</tr>`).join("")}</table></div>` : ""}
        ${s.quadrants.length ? `<div class="grid">${s.quadrants.map(q => `<div class="hint"><b>${esc(q.title)}</b><br>${esc(q.text)}</div>`).join("")}</div>` : ""}
        ${s.columns.length ? `<div class="grid2">${s.columns.map((col, i) => `<div><b>${esc(s.column_titles[i] || "")}</b>${ul(col)}</div>`).join("")}</div>` : ""}
        ${s.options.length ? `<ol type="A">${s.options.map((o, i) => `<li>${esc(o)} ${s.correct.includes(i) ? "✔" : ""}</li>`).join("")}</ol>` : ""}
        ${s.example ? `<p class="hint">${esc(s.example)}</p>` : ""}${s.instruction ? `<p><b>Consigne :</b> ${esc(s.instruction)}</p>` : ""}
        <details><summary>Notes formateur</summary><p>${esc(s.notes.script)}</p>${ul(s.notes.key_points)}
          ${s.notes.questions.length ? "<b>Questions</b>" + ul(s.notes.questions) : ""}${s.notes.pitfalls.length ? "<b>Erreurs à éviter</b>" + ul(s.notes.pitfalls) : ""}
          <p class="muted">${esc(s.notes.transition)}</p></details></div>
        <div><input type="checkbox" data-slide="${s.id}"><br><button class="small ghost" onclick="editEl('slide','${s.id}')">Modifier</button></div></div>`).join("")).join("");
}
async function regenSlides() {
  const ids = $$("[data-slide]:checked").map(i => i.dataset.slide);
  if (!ids.length) return toast("Cochez au moins une diapositive.", true);
  await runAndBack("slides", { slide_ids: ids });
}
async function runAndBack(action, body) {
  await api(`/api/projects/${state.project.id}/run/${action}`, { method: "POST", body: body || {} });
  state.after = "preview-back"; go("gen");
}
function tabCases(c) {
  const inSession = c.cases.filter(k => k.in_session).length;
  $("#tab").innerHTML = `<div class="row" style="margin-bottom:12px"><span class="muted">${c.cases.length} cas : ${inSession} joués en session, ${c.cases.length - inSession} en banque complémentaire (alternatives, entraînement, distanciel). Entreprises et personnages fictifs.</span>
    <button class="warn small right" onclick="guard(()=>runAndBack('cases'))">Régénérer tous les cas</button></div>` +
    (c.cases.length ? c.cases.map(k => { const f = k.facilitator; return `<div class="card">
    <div class="case-head"><h3 style="margin:0">${k.id} · ${esc(k.title)}</h3><span class="pill">${esc(k.kind)}</span><span class="pill ${k.in_session ? "teal" : ""}">${k.in_session ? "En session" : "Banque"}</span>
      <span class="muted">${k.duration_min} min · ${k.sequence_id} · ${k.objective_ids.join(", ")}</span>
      <span class="right"><button class="small ghost" onclick="editEl('case','${k.id}')">Modifier</button>
      <button class="small warn" onclick="guard(()=>runAndBack('cases',{sequence_id:'${k.sequence_id}'}))">Régénérer (${k.sequence_id})</button></span></div>
    <div class="case-cols" style="margin-top:10px"><div>
      <p><b>Entreprise :</b> ${esc(k.company)}<br><b>Personnages :</b> ${esc(k.characters.join(" ; "))}</p>
      <p>${esc(k.context)}</p><p><b>Problème :</b> ${esc(k.problem)}</p>${k.data.length ? "<b>Données</b>" + ul(k.data) : ""}${k.constraints.length ? "<b>Contraintes</b>" + ul(k.constraints) : ""}
      ${k.roles.length ? "<b>Rôles</b>" + ul(k.roles) : ""}<p class="hint"><b>Consigne :</b> ${esc(k.participant_instruction)}<br><b>Livrable :</b> ${esc(k.deliverable)}</p>
      ${k.steps.length ? "<b>Déroulé participants</b>" + ol(k.steps) : ""}</div>
    <div class="anim"><b style="color:#007878">Rôle de l'animateur</b>
      ${f.preparation.length ? `<h4>Préparation</h4>${ul(f.preparation)}` : ""}${f.launch ? `<h4>Lancement</h4><p style="margin:2px 0"><i>${esc(f.launch)}</i></p>` : ""}
      ${f.timeline.length ? `<h4>Déroulé minuté</h4>${ol(f.timeline)}` : ""}${f.posture.length ? `<h4>Posture</h4>${ul(f.posture)}` : ""}
      ${f.observation_points.length ? `<h4>Points à observer</h4>${ul(f.observation_points)}` : ""}${f.relaunch_questions.length ? `<h4>Relances</h4>${ul(f.relaunch_questions)}` : ""}
      ${f.debrief_questions.length ? `<h4>Débrief</h4>${ol(f.debrief_questions)}` : ""}${f.pitfalls.length ? `<h4>Erreurs à éviter</h4>${ul(f.pitfalls)}` : ""}
      ${f.adaptation.length ? `<h4>Adaptations</h4>${ul(f.adaptation)}` : ""}</div></div>
    <details><summary>Corrigé, critères et niveaux</summary>${ul(k.solution)}<p>${esc(k.debrief)}</p><b>Critères</b>${ul(k.evaluation_criteria)}
      <b>Niveaux</b>${ul(k.levels.map(l => l.level + " : " + l.variation))}</details></div>`; }).join("") : `<div class="card empty">Aucun cas pratique.</div>`);
}
function tabQcm(c) {
  const e = c.evaluations.find(x => x.kind === "qcm");
  if (!e) { $("#tab").innerHTML = `<div class="card empty">QCM non produit.<br><br><button onclick="guard(()=>runAndBack('qcm'))">Produire le QCM</button></div>`; return; }
  const per = {}; e.questions.forEach(q => per[q.objective_id] = (per[q.objective_id] || 0) + 1);
  const diff = {}; e.questions.forEach(q => diff[q.difficulty || "moyen"] = (diff[q.difficulty || "moyen"] || 0) + 1);
  $("#tab").innerHTML = `<div class="card"><div class="row"><h3 style="margin:0">${esc(e.title)}</h3><span class="pill teal">${e.questions.length} questions</span><span class="pill">seuil ${e.pass_threshold} %</span>
      <span class="right"><button class="small ghost" onclick="editEl('evaluation','${e.id}')">Modifier</button> <button class="small warn" onclick="guard(()=>runAndBack('qcm'))">Régénérer le QCM</button></span></div>
    <p class="muted">${esc(e.instructions)}</p>
    <div class="row">${c.objectives.map(o => `<span class="pill" title="${esc(o.text)}">${o.id} : ${per[o.id] || 0} q.</span>`).join("")}
      ${Object.entries(diff).map(([k, v]) => `<span class="pill warning">${esc(k)} : ${v}</span>`).join("")}</div>
    <p class="muted" style="margin-bottom:0">Exporté en PowerPoint (une question par diapositive, réponse dans les notes), Word/PDF participant, corrigé et classeur Excel de correction automatique avec résultat par objectif.</p></div>` +
    e.questions.map((q, i) => `<div class="qcm-q"><b>${i + 1}. ${esc(q.text)}</b> ${q.correct.length > 1 ? '<span class="pill">plusieurs réponses</span>' : ""}
      <span class="muted"> · ${q.objective_id} · ${esc(q.difficulty || "moyen")}</span>
      <ol type="A">${q.options.map((o, k) => `<li class="${q.correct.includes(k) ? "good" : ""}">${esc(o)} ${q.correct.includes(k) ? "✔" : ""}</li>`).join("")}</ol>
      ${q.explanation ? `<small class="muted">${esc(q.explanation)}</small>` : ""}</div>`).join("");
}
function tabSite(c, p) {
  $("#tab").innerHTML = `<div class="card"><div class="row"><h3 style="margin:0">Site des fiches mémo</h3><span class="pill teal">${c.documents.cards.length} fiches</span>
      <span class="right"><a href="/api/projects/${p.id}/site" target="_blank"><button class="small">Ouvrir en plein écran ↗</button></a>
      <button class="small warn" onclick="guard(()=>runAndBack('cards'))">Régénérer les fiches</button></span></div>
    <p class="muted">Un fichier HTML unique, consultable hors ligne : fiches (l'essentiel, à retenir, comment faire, pièges, situation type, défi), glossaire, auto-évaluation tirée du QCM et feuille de route. À envoyer aux participants ou à déposer sur votre intranet ou LMS.</p></div>
    <iframe class="siteframe" src="/api/projects/${p.id}/site" title="Aperçu du site"></iframe>
    <h2>Modifier une fiche</h2><div class="grid">${c.documents.cards.map(k => `<div class="card"><b>${k.id} · ${esc(k.title)}</b><p class="muted">${esc(k.essential)}</p>
      <button class="small ghost" onclick="editEl('card','${k.id}')">Modifier</button></div>`).join("")}</div>`;
}
function tabQualiopi(c) {
  const items = c.quality?.qualiopi || [];
  const lbl = { couvert: "Couvert", partiel: "Partiel", a_fournir: "À fournir", hors_perimetre: "Hors périmètre" };
  const cnt = (s) => items.filter(x => x.status === s).length;
  $("#tab").innerHTML = `<div class="banner warn">Aide à la préparation de l'audit : le pack fournit des éléments de preuve pour les indicateurs liés à la conception pédagogique. Il ne vaut pas certification ; les indicateurs propres à l'organisme sont signalés « hors périmètre ».</div>
    <div class="kpis" style="grid-template-columns:repeat(4,1fr)"><div class="kpi"><b>${cnt("couvert")}</b><span>indicateurs couverts</span></div><div class="kpi"><b>${cnt("partiel")}</b><span>partiels</span></div>
      <div class="kpi"><b>${cnt("a_fournir")}</b><span>à fournir</span></div><div class="kpi"><b>${cnt("hors_perimetre")}</b><span>hors périmètre</span></div></div>
    <div class="card"><div class="tablewrap"><table><tr><th>Ind.</th><th>Exigence</th><th>Statut</th><th>Éléments de preuve du pack</th><th>À faire par l'organisme</th></tr>
    ${items.map(x => `<tr><td><b>${x.indicator}</b></td><td>${esc(x.label)}</td><td><span class="status-dot ${x.status}"></span>${lbl[x.status] || x.status}</td><td><small>${x.evidence.map(esc).join("<br>")}</small></td><td><small>${x.todo.map(esc).join("<br>")}</small></td></tr>`).join("")}</table></div></div>
    <button class="ghost" onclick="go('params')">Compléter les informations Qualiopi du programme</button>`;
}
function tabActivities(c) {
  $("#tab").innerHTML = c.activities.map(a => `<div class="card"><div class="row"><h3 style="margin:0">${a.id} · ${esc(a.title)}</h3>
    <span class="pill">${esc(a.modality)}</span><span class="muted">${a.duration_min} min · ${a.objective_ids.join(", ")}</span>
    <span class="right"><button class="small ghost" onclick="editEl('activity','${a.id}')">Modifier</button>
    <button class="small warn" onclick="guard(()=>runAndBack('activities',{sequence_id:'${a.sequence_id}'}))">Régénérer (${a.sequence_id})</button></span></div>
    <p><b>Objectif :</b> ${esc(a.goal)}<br><b>Organisation :</b> ${esc(a.organisation)}</p><p class="hint"><b>Consigne :</b> ${esc(a.instruction)}</p>
    <b>Déroulé</b>${ul(a.steps)}<b>Production attendue :</b> ${esc(a.expected_output)}<br><b>Critères de réussite</b>${ul(a.success_criteria)}
    <details><summary>Restitution et débrief</summary><p>${esc(a.restitution)}</p><p>${esc(a.debrief)}</p>${ul(a.key_takeaways)}</details></div>`).join("");
}
function tabEvals(c) {
  $("#tab").innerHTML = `<div class="row" style="margin-bottom:10px"><span class="muted">Le QCM de validation a son propre onglet.</span><button class="warn small right" onclick="guard(()=>runAndBack('evaluations'))">Régénérer les évaluations</button></div>` +
    c.evaluations.filter(e => e.kind !== "qcm").map(e => `<div class="card"><div class="row"><h3 style="margin:0">${esc(e.title)}</h3><span class="pill">${e.kind}</span>
    <span class="muted">${e.questions.length} questions${e.pass_threshold ? " · seuil " + e.pass_threshold + " %" : ""}</span>
    <button class="small ghost right" onclick="editEl('evaluation','${e.id}')">Modifier</button></div>
    <ol>${e.questions.map(q => `<li>${esc(q.text)} <span class="muted">${q.type}${q.objective_id ? " · " + q.objective_id : ""}</span>
      ${q.options.length && q.type !== "echelle" ? `<ol type="A">${q.options.map((o, i) => `<li>${esc(o)} ${q.correct.includes(i) ? "✔" : ""}</li>`).join("")}</ol>` : ""}
      ${q.expected_answer ? `<div class="muted">Attendu : ${esc(q.expected_answer)}</div>` : ""}</li>`).join("")}</ol></div>`).join("");
}
function tabProgram(c) {
  const p = c.program, i = c.inputs;
  $("#tab").innerHTML = `<div class="card"><div class="row"><h3 style="margin:0">${esc(p.title)}</h3><span class="right">
    <button class="small ghost" onclick="editEl('program','program')">Modifier</button>
    <button class="small warn" onclick="guard(()=>runAndBack('program'))">Régénérer</button></span></div>
    <p>${esc(p.context)}</p><b>Public :</b> ${esc(p.audience)}<br><b>Durée :</b> ${esc(p.duration_text)}<br><b>Modalités :</b> ${esc(p.modalities)}
    <h3>Prérequis</h3>${ul(p.prerequisites)}<h3>Objectifs généraux</h3>${ul(p.general_objectives)}<h3>Objectifs opérationnels</h3>${ul(p.operational_objectives)}
    <h3>Compétences</h3>${ul(p.competencies)}<h3>Évaluation</h3>${ul(p.evaluation_modalities)}<h3>Moyens</h3>${ul(p.resources)}<h3>Résultats attendus</h3>${ul(p.expected_results)}
    <h3>Informations pratiques</h3><p>Tarif : ${esc(i.price || "à compléter")}<br>Délai d'accès : ${esc(i.access_delay || "à compléter")}<br>Lieu : ${esc(i.location || "à compléter")}<br>Contact : ${esc(i.contact || "à compléter")}<br>Référent handicap : ${esc(i.handicap_referent || "à compléter")}</p></div>`;
}
function tabDocs(c) {
  const d = c.documents;
  $("#tab").innerHTML = `<div class="row" style="margin-bottom:10px"><button class="warn small right" onclick="guard(()=>runAndBack('documents'))">Régénérer les documents</button></div>
    <div class="card"><h3>Fiche mémo (livret)</h3>${d.memo.map(m => `<b>${esc(m.title)}</b>${ul(m.points)}`).join("")}</div>
    <div class="card"><h3>Feuille de route</h3><table><tr><th>Échéance</th><th>Action</th><th>Indicateur</th></tr>${d.roadmap.map(r => `<tr><td>${esc(r.horizon)}</td><td>${esc(r.action)}</td><td>${esc(r.indicator)}</td></tr>`).join("")}</table></div>
    <div class="card"><h3>Glossaire</h3>${ul(d.glossary.map(g => g[0] + " : " + g[1]))}</div>`;
}
function tabVersions(c, p) {
  $("#tab").innerHTML = `<div class="card"><p class="muted">Une version est enregistrée automatiquement avant chaque modification ou régénération.</p>
    <table><tr><th>N°</th><th>Date</th><th>Description</th><th></th></tr>${p.versions.slice().reverse().map(v => `<tr><td>${v.number}</td><td>${esc(v.created_at.replace("T", " "))}</td>
    <td>${esc(v.label)}</td><td><button class="small ghost" onclick="guard(()=>restoreV(${v.number}))">Restaurer</button></td></tr>`).join("") || "<tr><td colspan=4>Aucune version.</td></tr>"}</table></div>`;
}
async function restoreV(n) {
  if (!confirm(`Restaurer la version ${n} ? L'état actuel sera lui aussi conservé.`)) return;
  state.project = await api(`/api/projects/${state.project.id}/restore/${n}`, { method: "POST" }); toast("Version restaurée."); preview();
}

/* Éditeur générique : construit un formulaire depuis l'objet JSON. */
const FIELD_LABELS = { title: "Titre", subtitle: "Sous-titre", items: "Contenu", instruction: "Consigne", example: "Exemple", visual: "Visuel suggéré",
  script: "Ce que je dis", context: "Contexte", problem: "Problème", data: "Données", constraints: "Contraintes", goal: "Objectif", company: "Entreprise",
  characters: "Personnages", participant_instruction: "Consigne participants", deliverable: "Livrable", steps: "Déroulé", solution: "Corrigé", debrief: "Débrief",
  evaluation_criteria: "Critères d'évaluation", roles: "Rôles", facilitator: "Rôle de l'animateur", preparation: "Préparation", launch: "Lancement",
  timeline: "Déroulé minuté", posture: "Posture", observation_points: "Points à observer", relaunch_questions: "Relances", debrief_questions: "Questions de débrief",
  pitfalls: "Pièges / erreurs", adaptation: "Adaptations", essential: "L'essentiel", key_points: "À retenir", how_to: "Comment faire", action: "Défi", keywords: "Mots-clés",
  questions: "Questions", instructions: "Consignes", grading: "Barème", text: "Texte", options: "Options", explanation: "Explication" };
function editEl(kind, id) {
  const c = state.project.course;
  const obj = kind === "program" ? c.program : kind === "card" ? c.documents.cards.find(x => x.id === id)
    : ({ slide: c.slides, activity: c.activities, case: c.cases, evaluation: c.evaluations })[kind].find(x => x.id === id);
  const skip = new Set(["id", "number", "sequence_id", "sequence_ids", "kind", "objective_ids", "activity_id", "case_id", "layout", "methods", "detailed", "needs_review",
    "fictitious", "correct", "duration_min", "timing_min", "imported", "source_number", "in_session"]);
  const fieldFor = (k, v, path) => {
    if (skip.has(k)) return "";
    const lab = FIELD_LABELS[k] || k;
    if (typeof v === "string") return `<label>${lab}<textarea data-path="${path}" data-type="str">${esc(v)}</textarea></label>`;
    if (typeof v === "number") return `<label>${lab}<input data-path="${path}" data-type="num" type="number" step="any" value="${v}"></label>`;
    if (typeof v === "boolean") return "";
    if (Array.isArray(v) && v.every(x => typeof x === "string")) return `<label>${lab} <small>(un élément par ligne)</small><textarea data-path="${path}" data-type="lines">${esc(v.join("\n"))}</textarea></label>`;
    if (v && typeof v === "object" && !Array.isArray(v)) return `<fieldset><legend>${lab}</legend>${Object.entries(v).map(([k2, v2]) => fieldFor(k2, v2, path + "." + k2)).join("")}</fieldset>`;
    return `<label>${lab} <small>(JSON)</small><textarea data-path="${path}" data-type="json" style="min-height:160px">${esc(JSON.stringify(v, null, 1))}</textarea></label>`;
  };
  $("#modal-body").innerHTML = `<h2 style="margin-top:0">Modifier ${kind === "program" ? "le programme" : id}</h2>
    ${Object.entries(obj).map(([k, v]) => fieldFor(k, v, k)).join("")}
    <div class="row" style="margin-top:14px"><button class="ghost" onclick="closeModal()">Annuler</button>
    <button class="primary right" onclick="guard(()=>saveEl('${kind}','${id}'))">Enregistrer</button></div>`;
  $("#modal").classList.remove("hidden");
}
function closeModal() { $("#modal").classList.add("hidden"); }
async function saveEl(kind, id) {
  const out = {};
  for (const el of $$("#modal-body [data-path]")) {
    const t = el.dataset.type; let v = el.value;
    v = t === "num" ? Number(v) : t === "lines" ? v.split("\n").map(s => s.trim()).filter(Boolean) : t === "json" ? JSON.parse(v) : v;
    const parts = el.dataset.path.split("."); let o = out;
    parts.slice(0, -1).forEach(p => { o[p] = o[p] || {}; o = o[p]; }); o[parts.at(-1)] = v;
  }
  state.project = await api(`/api/projects/${state.project.id}/element/${kind}/${id}`, { method: "PUT", body: out });
  closeModal(); toast("Modification enregistrée (version précédente conservée)."); preview();
}

/* ---------------------------------------------------------------- 7. Export */
const FOLDER_LABELS = { "01_PROGRAMME": "Programme", "02_POWERPOINT": "PowerPoint", "03_NOTES_FORMATEUR": "Déroulé et notes formateur", "04_ACTIVITES": "Activités",
  "05_CAS_PRATIQUES": "Cas pratiques", "06_EVALUATIONS": "Évaluations et QCM", "07_LIVRET_PARTICIPANT": "Livret participant", "08_CORRIGES": "Corrigés",
  "09_EXPORT_FINAL": "Essentiels réunis", "10_CONTROLE_QUALITE": "Contrôle qualité", "11_SITE_FICHES_MEMO": "Site des fiches mémo", "12_DOSSIER_QUALIOPI": "Dossier Qualiopi" };
async function exportScreen() {
  const p = await reload(); const pr = await api(`/api/projects/${p.id}/progress`);
  const res = pr.result && pr.result.files ? pr.result : null;
  const groups = {};
  (res ? res.files : []).forEach(f => { const [dir, ...rest] = f.split("/"); (groups[dir] = groups[dir] || []).push(rest.join("/")); });
  $("#app").innerHTML = `<h1>Export</h1>
  <div class="card"><p style="margin-top:0">Génère tous les livrables (PowerPoint, Word, PDF, Excel, site HTML) dans une arborescence normée, puis un ZIP unique.</p>
    <div class="row"><button class="primary big" onclick="guard(doExport)">${res || p.status === "exporté" ? "Régénérer les fichiers" : "Générer les fichiers"}</button>
    ${p.status === "exporté" ? `<a href="/api/projects/${p.id}/download"><button class="big">⬇ Télécharger le ZIP</button></a>` : ""}
    <a href="/api/projects/${p.id}/site" target="_blank"><button class="ghost">Ouvrir le site des fiches ↗</button></a>
    <a href="/api/projects/${p.id}/json"><button class="ghost">Sauvegarder le projet (.json)</button></a></div></div>
  ${res ? `${res.warnings.map(w => `<div class="banner warn">${esc(w)}</div>`).join("")}<div class="grid">${Object.entries(groups).map(([dir, files]) => `<div class="card">
      <h3 style="margin-top:0">${esc(FOLDER_LABELS[dir] || dir)}</h3><ul class="files">${files.map(f => { const ext = f.split(".").pop().toLowerCase();
        return `<li><span class="ext ${ext}">${ext.toUpperCase()}</span><a href="/api/projects/${p.id}/file?path=${encodeURIComponent(dir + "/" + f)}">${esc(f.replace(/_/g, " "))}</a></li>`; }).join("")}</ul></div>`).join("")}</div>` :
    (p.status === "exporté" ? `<div class="card muted">Fichiers déjà générés : téléchargez le ZIP ou régénérez pour afficher la liste.</div>` : "")}
  <div class="row"><button class="ghost" onclick="go('preview')">← Livrables</button><button class="ghost right" onclick="go('home')">Accueil</button></div>`;
}
async function doExport() { await api(`/api/projects/${state.project.id}/run/export`, { method: "POST" }); state.after = "export"; go("gen"); }

/* ---------------------------------------------------------------- Réglages */
async function openSettings() {
  const s = await api("/api/settings");
  $("#modal-body").innerHTML = `<h2 style="margin-top:0">Réglages de l'IA</h2>
  <p class="hint">Sans IA, le studio produit la structure complète, le déroulé, les consignes, le rôle de l'animateur et les grilles ; les contenus métier sont marqués « à compléter ». Avec une IA, tout est rédigé puis contrôlé.</p>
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
document.addEventListener("keydown", e => { if (e.key === "Escape") closeModal(); });
go("home");
