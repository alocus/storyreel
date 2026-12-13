// StoryReel studio page. Plain JavaScript, no build step: edit this file and reload the page.
// It talks to the server in app/server.py. Anything slow becomes a "job" the right-hand panel watches.

const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);

let P = null;            // the open project
let tab = "home";
let jobs = [];
let lastJobState = {};
let pendingRender = false;
const saveTimers = {};

async function api(method, url, body) {
  const opts = { method, headers: {} };
  if (body instanceof FormData) opts.body = body;
  else if (body !== undefined) { opts.body = JSON.stringify(body); opts.headers["Content-Type"] = "application/json"; }
  const r = await fetch(url, opts);
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(data.detail || `${r.status}`);
  return data;
}

function toast(msg, ms = 3500) {
  const t = $("#toast");
  t.textContent = msg;
  t.style.display = "block";
  clearTimeout(t._h);
  t._h = setTimeout(() => (t.style.display = "none"), ms);
}

// ---------- navigation ----------

function show(name) {
  tab = name;
  $$(".tab").forEach((s) => s.classList.toggle("show", s.id === `tab-${name}`));
  $$("#tabs a").forEach((a) => {
    a.classList.toggle("active", a.dataset.tab === name);
    a.classList.toggle("off", !P && a.dataset.tab !== "settings");
  });
  location.hash = P ? `${P.slug}/${name}` : name;
  render();
}

function render() {
  if (tab === "home") renderHome();
  if (tab === "story") renderStory();
  if (tab === "scenes") renderScenes();
  if (tab === "video") renderVideo();
  if (tab === "settings") renderSettings();
}

async function loadProjects() {
  const list = await api("GET", "/api/projects");
  $("#projectPick").innerHTML = `<option value="">— Home —</option>` +
    list.map((p) => `<option value="${esc(p.slug)}" ${P && P.slug === p.slug ? "selected" : ""}>${esc(p.title)}</option>`).join("");
  $("#projectList").innerHTML = list.length
    ? list.map((p) => `<div class="card projitem"><a data-open="${esc(p.slug)}">${esc(p.title)}</a>
        <span class="mut small">${p.scenes} scenes</span></div>`).join("")
    : `<p class="mut">No projects yet. Make your first one above!</p>`;
}

async function openProject(slug, toTab) {
  if (!slug) { P = null; show("home"); loadProjects(); return; }
  P = await api("GET", `/api/projects/${slug}`);
  await loadProjects();
  lastJobState = {};
  show(toTab || (P.scenes.length ? "scenes" : "story"));
  pollJobs();
}

async function reloadProject() {
  if (!P) return;
  P = await api("GET", `/api/projects/${P.slug}`);
  const typing = document.activeElement && ["INPUT", "TEXTAREA"].includes(document.activeElement.tagName) && $("main").contains(document.activeElement);
  if (typing) pendingRender = true; else render();
}

document.addEventListener("focusout", () => setTimeout(() => {
  if (pendingRender && !(document.activeElement && ["INPUT", "TEXTAREA"].includes(document.activeElement.tagName))) {
    pendingRender = false;
    render();
  }
}, 50));

// ---------- saving: every edit is saved a moment after you stop typing ----------

function saveSoon(part, delay = 700) {
  clearTimeout(saveTimers[part]);
  saveTimers[part] = setTimeout(() => save(part), delay);
}

async function save(part) {
  clearTimeout(saveTimers[part]);
  delete saveTimers[part];
  const body = {};
  if (part === "project") Object.assign(body, { title: P.title, idea: P.idea, audience: P.audience, minutes: P.minutes, language: P.language });
  if (part === "storyline") body.storyline = P.storyline;
  if (part === "scenes") body.scenes = P.scenes.map((s) => ({ id: s.id, title: s.title, narration: s.narration, picture: s.picture, onscreen: s.onscreen, picture_mode: s.picture_mode }));
  if (part === "look") Object.assign(body, { style: P.style, voice: P.voice, music_volume: P.music_volume });
  const fresh = await api("PUT", `/api/projects/${P.slug}`, body);
  P.status = fresh.status;
  P.scenes.forEach((s, i) => { s._done = fresh.scenes[i]?._done; });
  updateChips();
}

async function flushSaves() {
  await Promise.all(Object.keys(saveTimers).map((k) => save(k)));
}

async function job(kind, extra = {}) {
  await flushSaves();
  try {
    await api("POST", `/api/projects/${P.slug}/jobs`, { kind, ...extra });
    pollJobs();
  } catch (e) { toast(e.message); }
}

// ---------- home ----------

function renderHome() { loadProjects(); }

$("#createBtn").onclick = async () => {
  try {
    const r = await api("POST", "/api/projects", {
      title: $("#newTitle").value, idea: $("#newIdea").value, audience: $("#newAudience").value,
      minutes: parseFloat($("#newMinutes").value) || 3, language: $("#newLanguage").value,
    });
    $("#newTitle").value = $("#newIdea").value = "";
    await openProject(r.slug, "story");
  } catch (e) { toast(e.message); }
};

// ---------- 1 · Story ----------

function renderStory() {
  const el = $("#tab-story");
  const beats = P.storyline.beats;
  el.innerHTML = `
    <h2>Step 1 · The story</h2>
    <div class="card">
      <label>Title<input data-p="title" value="${esc(P.title)}"></label>
      <label>Your idea<textarea data-p="idea" rows="3">${esc(P.idea)}</textarea></label>
      <div class="row">
        <label>Who will watch it?<input data-p="audience" value="${esc(P.audience)}"></label>
        <label>How long? (minutes)<input data-p="minutes" type="number" min="1" max="30" step="0.5" value="${P.minutes}"></label>
      </div>
      <button class="primary" data-act="storyline">✍️ ${beats.length ? "Write a new storyline" : "Write the storyline"}</button>
      <span class="mut small">The writing helper drafts it. Then it's yours to change.</span>
    </div>
    ${beats.length ? `
      <h3>Storyline</h3>
      <div class="hint">This is the plan for the whole video: one sentence about what it's about, then the big parts in order.
        Change anything by typing, or ask the helper below. When you like it, write the script.</div>
      <label>In one sentence<textarea data-sl="logline" rows="2">${esc(P.storyline.logline)}</textarea></label>
      ${beats.map((b, i) => `
        <div class="card beat">
          <div class="num">${i + 1}</div>
          <div><input data-beat="${i}" data-k="title" value="${esc(b.title)}">
            <textarea data-beat="${i}" data-k="summary" rows="2">${esc(b.summary)}</textarea></div>
          <div><button class="small" data-act="beat-up" data-i="${i}" title="Move up">↑</button>
            <button class="small danger" data-act="beat-del" data-i="${i}" title="Remove this part">✕</button></div>
        </div>`).join("")}
      <button class="small" data-act="beat-add">+ Add a part</button>
      <div class="bar"><input id="slInstr" placeholder="Ask the helper to change it, e.g. “make the opening funnier” or “add a part about the scientist who discovered it”">
        <button data-act="storyline-edit">Change it</button></div>
      <div class="card">
        <button class="primary" data-act="script">✍️ Write the script from this storyline →</button>
        <span class="mut small">${P.scenes.length ? `⚠ This replaces your ${P.scenes.length} current scenes.` : "Each part becomes a few scenes of narration and a picture."}</span>
      </div>` : ""}`;
}

$("#tab-story").addEventListener("input", (e) => {
  const t = e.target;
  if (t.dataset.p) { P[t.dataset.p] = t.type === "number" ? parseFloat(t.value) || 1 : t.value; saveSoon("project"); }
  if (t.dataset.sl) { P.storyline.logline = t.value; saveSoon("storyline"); }
  if (t.dataset.beat) { P.storyline.beats[+t.dataset.beat][t.dataset.k] = t.value; saveSoon("storyline"); }
});

$("#tab-story").addEventListener("click", async (e) => {
  const a = e.target.dataset.act;
  if (!a) return;
  const beats = P.storyline.beats, i = +e.target.dataset.i;
  if (a === "storyline") {
    if (beats.length && !confirm("Write a brand-new storyline? Your current one will be replaced.")) return;
    job("storyline");
  }
  if (a === "storyline-edit") {
    const v = $("#slInstr").value.trim();
    if (!v) return toast("Type what you'd like to change first.");
    job("storyline", { instruction: v });
  }
  if (a === "script") {
    if (P.scenes.length && !confirm("Write a new script? This replaces every scene, including voices and pictures.")) return;
    job("script");
  }
  if (a === "beat-add") { beats.push({ title: "New part", summary: "" }); await save("storyline"); renderStory(); }
  if (a === "beat-del") { beats.splice(i, 1); await save("storyline"); renderStory(); }
  if (a === "beat-up" && i > 0) { [beats[i - 1], beats[i]] = [beats[i], beats[i - 1]]; await save("storyline"); renderStory(); }
});

// ---------- 2 · Scenes ----------

const words = (t) => (t.trim().match(/\S+/g) || []).length;
const estSeconds = (t) => (/\s/.test(t.trim()) || !t.trim() ? words(t) / 2.5 : t.trim().length / 4);
const v = (s, step) => encodeURIComponent((s._done || {})[step] || "");

function sceneMedia(s, st) {
  const base = `/files/${P.slug}/scenes/${s.id}`;
  let pic = `<div class="empty">${s.picture_mode === "none" ? "No picture: a title card with the scene title" : "No picture yet"}</div>`;
  if (st.render === "ok") pic = `<video controls preload="none" poster="${base}/poster.jpg?v=${v(s, "render")}" src="${base}/scene.mp4?v=${v(s, "render")}"></video>`;
  else if (s.picture_mode !== "none" && ((s._done || {}).picture)) pic = `<img src="${base}/picture.png?v=${v(s, "picture")}" alt="" onerror="this.replaceWith(Object.assign(document.createElement('div'),{className:'empty',textContent:'No picture yet'}))">`;
  const audio = st.voice === "ok" ? `<audio controls preload="none" src="${base}/voice.wav?v=${v(s, "voice")}"></audio>` : "";
  return pic + audio;
}

function chips(st) {
  const c = (label, state) => `<span class="chip ${state === "ok" ? "ok" : state === "todo" ? "todo" : ""}">${label} ${state === "ok" ? "✓" : state === "todo" ? "to do" : "—"}</span>`;
  let check = "";
  if (st.check && !st.check.ok) check = `<span class="chip bad" title="What the listen-back heard: ${esc(st.check.heard)}">voice may be misread (${Math.round(st.check.score * 100)}%)</span>`;
  return c("🎙 voice", st.voice) + c("🎨 picture", st.picture === "none" ? "" : st.picture) + c("🎬 render", st.render) + check +
    (st.seconds ? `<span class="chip">${st.seconds.toFixed(1)} s</span>` : "");
}

function updateChips() {
  if (tab !== "scenes") return;
  (P.status || []).forEach((st) => { const el = $(`#chips-${st.id}`); if (el) el.innerHTML = chips(st); });
}

async function loadVoices() {
  try { return await api("GET", "/api/voices"); } catch { return []; }
}

async function renderScenes() {
  const el = $("#tab-scenes");
  if (!P.scenes.length) {
    el.innerHTML = `<h2>Step 2 · Scenes</h2><div class="hint">No scenes yet. Go to <b>1 · Story</b>, write the storyline, then “Write the script”.
      Or add scenes by hand:</div><button data-act="add">+ Add a scene</button>`;
    return;
  }
  const total = P.scenes.reduce((n, s) => n + estSeconds(s.narration), 0);
  const status = Object.fromEntries((P.status || []).map((s) => [s.id, s]));
  let lastPart = -1;
  el.innerHTML = `
    <h2>Step 2 · Scenes <span class="mut small">${P.scenes.length} scenes · about ${Math.round(total / 60 * 10) / 10} minutes of narration</span></h2>
    <div class="card">
      <div class="row">
        <label>Narrator voice<select id="voicePick"><option value="">Describe a voice →</option></select></label>
        <label>Voice description (used when no saved voice is picked)<input id="voiceDescribe" value="${esc(P.voice.describe)}" placeholder="female, young adult, moderate pitch"></label>
        <label>Speed<input id="voiceSpeed" type="number" min="0.7" max="1.3" step="0.05" value="${P.voice.speed}"></label>
      </div>
      <label>Picture style (added to every picture prompt, so the whole video looks like one piece)
        <textarea id="styleBox" rows="2">${esc(P.style)}</textarea></label>
      <button class="primary" data-act="make_all">⚡ Make everything</button>
      <span class="mut small">Records, paints and renders every scene that isn't done yet, then builds the final video. Takes a while; watch the panel on the right →</span>
    </div>
    ${P.scenes.map((s, i) => {
      const st = status[s.id] || {};
      let partHead = "";
      if (s.part !== undefined && s.part !== lastPart && P.storyline.beats[s.part]) {
        lastPart = s.part;
        partHead = `<div class="part">Part ${s.part + 1} · ${esc(P.storyline.beats[s.part].title)}</div>`;
      }
      return `${partHead}
      <div class="card scene" id="scene-${s.id}">
        <div class="media">${sceneMedia(s, st)}</div>
        <div>
          <div class="head"><span class="num">${i + 1}</span><input data-sid="${s.id}" data-k="title" value="${esc(s.title)}">
            <button class="small" data-act="up" data-sid="${s.id}" title="Move up">↑</button>
            <button class="small" data-act="down" data-sid="${s.id}" title="Move down">↓</button>
            <button class="small danger" data-act="del" data-sid="${s.id}" title="Delete scene">✕</button></div>
          <div class="chips" id="chips-${s.id}">${chips(st)}</div>
          <label>🎙 Narration: what the narrator says <span class="mut" id="wc-${s.id}">(${words(s.narration)} words, ~${Math.round(estSeconds(s.narration))} s)</span>
            <textarea data-sid="${s.id}" data-k="narration" rows="3">${esc(s.narration)}</textarea></label>
          <label>🎨 Picture: describe the image
            <textarea data-sid="${s.id}" data-k="picture" rows="2" ${s.picture_mode !== "ai" ? "disabled" : ""}>${esc(s.picture)}</textarea></label>
          <div class="modes">Picture comes from:
            <label><input type="radio" name="pm-${s.id}" data-pm="ai" data-sid="${s.id}" ${s.picture_mode === "ai" ? "checked" : ""}> the illustrator</label>
            <label><input type="radio" name="pm-${s.id}" data-pm="upload" data-sid="${s.id}" ${s.picture_mode === "upload" ? "checked" : ""}> my own picture</label>
            <label><input type="radio" name="pm-${s.id}" data-pm="none" data-sid="${s.id}" ${s.picture_mode === "none" ? "checked" : ""}> no picture (title card)</label>
            <input type="file" accept="image/png,image/jpeg" data-upload="${s.id}" style="display:none">
          </div>
          <label>🔤 On-screen heading (optional, short)<input data-sid="${s.id}" data-k="onscreen" value="${esc(s.onscreen)}"></label>
          <div class="bar">
            <button class="small" data-act="voice" data-sid="${s.id}">🎙 Record</button>
            <button class="small" data-act="retake-voice" data-sid="${s.id}" title="Same words, a different take">🔁 New take</button>
            <button class="small" data-act="picture" data-sid="${s.id}" ${s.picture_mode !== "ai" ? "disabled" : ""}>🎨 Paint</button>
            <button class="small" data-act="retake-picture" data-sid="${s.id}" ${s.picture_mode !== "ai" ? "disabled" : ""} title="Same description, a different picture">🔁 New picture</button>
            <button class="small" data-act="render" data-sid="${s.id}">🎬 Render scene</button>
            <button class="small" data-act="add" data-sid="${s.id}">+ Scene after</button>
          </div>
          <div class="bar"><input data-instr="${s.id}" placeholder="✍️ Change this scene with words, e.g. “make it more dramatic”, “explain it simpler”, “show it at night”">
            <button class="small" data-act="edit" data-sid="${s.id}">Change</button>
            ${s._undo ? `<button class="small" data-act="undo" data-sid="${s.id}" title="Go back to before the last change">↶ Undo</button>` : ""}</div>
        </div>
      </div>`;
    }).join("")}
    <button data-act="add">+ Add a scene at the end</button>`;

  const voices = await loadVoices();
  const pick = $("#voicePick");
  if (pick) {
    pick.innerHTML += voices.map((x) => `<option value="${esc(x.id)}" ${P.voice.profile_id === x.id ? "selected" : ""}>${esc(x.name)}${x.language ? ` (${esc(x.language)})` : ""}</option>`).join("");
  }
}

$("#tab-scenes").addEventListener("input", (e) => {
  const t = e.target, sid = t.dataset.sid;
  if (sid && t.dataset.k) {
    P.scenes.find((s) => s.id === sid)[t.dataset.k] = t.value;
    if (t.dataset.k === "narration") $(`#wc-${sid}`).textContent = `(${words(t.value)} words, ~${Math.round(estSeconds(t.value))} s)`;
    saveSoon("scenes");
  }
  if (t.id === "voiceDescribe") { P.voice.describe = t.value; saveSoon("look"); }
  if (t.id === "voiceSpeed") { P.voice.speed = parseFloat(t.value) || 1; saveSoon("look"); }
  if (t.id === "styleBox") { P.style = t.value; saveSoon("look"); }
});

$("#tab-scenes").addEventListener("change", async (e) => {
  const t = e.target;
  if (t.id === "voicePick") { P.voice.profile_id = t.value; await save("look"); }
  if (t.dataset.pm) {
    const s = P.scenes.find((x) => x.id === t.dataset.sid);
    if (t.dataset.pm === "upload") { $(`input[data-upload="${s.id}"]`).click(); return; }
    s.picture_mode = t.dataset.pm;
    await save("scenes");
    renderScenes();
  }
  if (t.dataset.upload) {
    const fd = new FormData();
    fd.append("file", t.files[0]);
    try {
      await api("POST", `/api/projects/${P.slug}/scenes/${t.dataset.upload}/upload`, fd);
      await reloadProject();
      renderScenes();
    } catch (err) { toast(err.message); renderScenes(); }
  }
});

$("#tab-scenes").addEventListener("click", async (e) => {
  const a = e.target.dataset.act, sid = e.target.dataset.sid;
  if (!a) return;
  const idx = P.scenes.findIndex((s) => s.id === sid);
  if (a === "make_all") return job("make_all");
  if (["voice", "picture", "render"].includes(a)) return job(a, { scene: sid });
  if (a === "retake-voice" || a === "retake-picture") {
    await flushSaves();
    try { await api("POST", `/api/projects/${P.slug}/scenes/${sid}/retake`, { what: a.split("-")[1] }); pollJobs(); }
    catch (err) { toast(err.message); }
  }
  if (a === "edit") {
    const instr = $(`input[data-instr="${sid}"]`).value.trim();
    if (!instr) return toast("Type what you'd like to change first.");
    job("edit_scene", { scene: sid, instruction: instr });
  }
  if (a === "undo") { await api("POST", `/api/projects/${P.slug}/scenes/${sid}/undo`); await reloadProject(); renderScenes(); }
  if (a === "add") { await flushSaves(); await api("POST", `/api/projects/${P.slug}/scenes`, { after: sid }); await reloadProject(); renderScenes(); }
  if (a === "del") {
    if (!confirm("Delete this scene?")) return;
    await flushSaves(); await api("DELETE", `/api/projects/${P.slug}/scenes/${sid}`); await reloadProject(); renderScenes();
  }
  if ((a === "up" && idx > 0) || (a === "down" && idx < P.scenes.length - 1)) {
    const j = a === "up" ? idx - 1 : idx + 1;
    [P.scenes[idx], P.scenes[j]] = [P.scenes[j], P.scenes[idx]];
    await save("scenes"); await reloadProject(); renderScenes();
  }
});

// ---------- 3 · Video ----------

function renderVideo() {
  const el = $("#tab-video");
  const status = Object.fromEntries((P.status || []).map((s) => [s.id, s]));
  const done = P.scenes.filter((s) => (status[s.id] || {}).render === "ok").length;
  el.innerHTML = `
    <h2>Step 3 · The finished video</h2>
    <div class="card">
      <div class="strip">${P.scenes.map((s, i) => `<div>${(status[s.id] || {}).render === "ok"
        ? `<img src="/files/${P.slug}/scenes/${s.id}/poster.jpg?v=${v(s, "render")}" alt="">` : `<div class="ph"></div>`}${i + 1}. ${esc(s.title)}</div>`).join("")}</div>
      <p class="mut small">${done} of ${P.scenes.length} scenes rendered. Building the video renders any that are missing first.</p>
      <h3>Background music (optional)</h3>
      <p class="mut small">Use music you're allowed to use: your own, or free music such as the YouTube Audio Library. It plays quietly under the narrator and loops if it's short.</p>
      <div class="bar">
        ${P.music ? `<span>🎵 ${esc(P.music)}</span><button class="small danger" data-act="music-del">Remove</button>` : `<input type="file" id="musicFile" accept=".mp3,.m4a,.wav">`}
        <label style="margin:0">Music volume <input type="range" id="musicVol" min="0" max="0.4" step="0.02" value="${P.music_volume}"></label>
      </div>
      <button class="primary" data-act="final">🎞 Build the final video</button>
    </div>
    ${P.final ? `<div class="final card"><h3>Your video</h3><video controls src="${P.final}"></video>
      <p><a href="${P.final}" download="${esc(P.slug)}.mp4"><button>⬇ Download the video</button></a>
      <span class="mut small">It's also saved on this Mac in projects/${esc(P.slug)}/final.mp4</span></p></div>` : ""}`;
}

$("#tab-video").addEventListener("click", async (e) => {
  const a = e.target.dataset.act;
  if (a === "final") job("final");
  if (a === "music-del") { await api("DELETE", `/api/projects/${P.slug}/music`); await reloadProject(); }
});

$("#tab-video").addEventListener("change", async (e) => {
  if (e.target.id === "musicFile") {
    const fd = new FormData();
    fd.append("file", e.target.files[0]);
    try { await api("POST", `/api/projects/${P.slug}/music`, fd); await reloadProject(); } catch (err) { toast(err.message); }
  }
  if (e.target.id === "musicVol") { P.music_volume = parseFloat(e.target.value); await save("look"); }
});

// ---------- settings ----------

async function renderSettings() {
  const el = $("#tab-settings");
  const [s, models, health] = await Promise.all([api("GET", "/api/settings"), api("GET", "/api/models"), api("GET", "/api/health")]);
  el.innerHTML = `
    <h2>Settings</h2>
    <h3>Is everything running?</h3>
    <div class="card checks">${health.map((h) => `<div>${h.ok ? "✅" : h.name.startsWith("Draw") ? "🟡" : "❌"} <b>${esc(h.name)}</b>: <span class="mut">${esc(h.message)}</span></div>`).join("")}</div>
    <h3>Writing helper</h3>
    <div class="card">
      <label>Model (bigger models write better but need more memory)<select data-s="ollama_model">
        ${[...new Set([s.ollama_model, ...models])].map((m) => `<option ${m === s.ollama_model ? "selected" : ""}>${esc(m)}</option>`).join("")}
      </select></label>
      <label>Ollama address<input data-s="ollama_url" value="${esc(s.ollama_url)}"></label>
    </div>
    <h3>Narrator and illustrator</h3>
    <div class="card">
      <label>VoiceStudio address<input data-s="voicestudio_url" value="${esc(s.voicestudio_url)}"></label>
      <label>Draw Things address<input data-s="drawthings_url" value="${esc(s.drawthings_url)}"></label>
      <div class="row">
        <label>Picture width<input data-s="picture_width" type="number" value="${s.picture_width}"></label>
        <label>Picture height<input data-s="picture_height" type="number" value="${s.picture_height}"></label>
        <label>Steps (0 = use the app's setting)<input data-s="picture_steps" type="number" value="${s.picture_steps}"></label>
      </div>
    </div>
    <button class="primary" data-act="save-settings">Save settings</button>`;
}

$("#tab-settings").addEventListener("click", async (e) => {
  if (e.target.dataset.act !== "save-settings") return;
  const body = {};
  $$("[data-s]", $("#tab-settings")).forEach((i) => (body[i.dataset.s] = i.value));
  try { await api("PUT", "/api/settings", body); toast("Saved."); renderSettings(); checkHealth(); } catch (err) { toast(err.message); }
});

// ---------- jobs panel ----------

function renderJobs() {
  $("#jobList").innerHTML = jobs.length ? jobs.map((j) => {
    const scene = j.scene && P ? P.scenes.findIndex((s) => s.id === j.scene) + 1 : 0;
    const secs = j.started ? Math.round((j.ended || Date.now() / 1000) - j.started) : 0;
    return `<div class="job ${j.status}"><div class="t"><span>${esc(j.label)}${scene ? ` · scene ${scene}` : ""}</span>
      <span>${j.status === "running" ? `⏳ ${secs}s` : j.status === "queued" ? `waiting <button class="small" data-cancel="${j.id}">cancel</button>` : j.status}</span></div>
      ${j.log.length ? `<pre>${esc(j.log.slice(-14).join("\n"))}</pre>` : ""}</div>`;
  }).join("") : `<p class="mut">Nothing yet. Jobs you start show up here, one at a time.</p>`;
}

$("#jobList").addEventListener("click", async (e) => {
  if (e.target.dataset.cancel) { await api("DELETE", `/api/jobs/${e.target.dataset.cancel}`); pollJobs(); }
});

let pollHandle = null;
async function pollJobs() {
  clearTimeout(pollHandle);
  if (!P) { jobs = []; renderJobs(); return; }
  try { jobs = await api("GET", `/api/jobs?project=${encodeURIComponent(P.slug)}`); } catch { return; }
  // a job counts as just finished only if this page saw it before it finished
  const primed = lastJobState.primed;
  let changed = false;
  for (const j of jobs) {
    const before = lastJobState[j.id];
    if (primed && before !== j.status && ["done", "failed"].includes(j.status)) changed = true;
    lastJobState[j.id] = j.status;
  }
  lastJobState.primed = true;
  renderJobs();
  if (changed) {
    await reloadProject();
    const fresh = jobs.find((j) => j.status === "done");
    if (fresh && ["storyline"].includes(fresh.kind) && tab === "story") renderStory();
    if (fresh && fresh.kind === "script" && tab === "story") show("scenes");
    if (fresh && ["final", "make_all"].includes(fresh.kind) && tab !== "video" && !jobs.some((j) => ["running", "queued"].includes(j.status))) show("video");
  }
  const busy = jobs.some((j) => ["running", "queued"].includes(j.status));
  pollHandle = setTimeout(pollJobs, busy ? 1500 : 6000);
}

// ---------- health dots ----------

async function checkHealth() {
  try {
    const h = await api("GET", "/api/health");
    const short = { "Ollama (writing helper)": "writer", "VoiceStudio (narrator)": "voice", "Draw Things (illustrator)": "pictures",
      "ffmpeg (video stitcher)": "ffmpeg", "HyperFrames (scene renderer)": "renderer", "Node.js (runs HyperFrames)": "node" };
    $("#health").innerHTML = h.map((x) => `<span class="${x.ok ? "ok" : x.name.startsWith("Draw") ? "opt" : "no"}" title="${esc(x.message)}">${short[x.name] || x.name}</span>`).join("");
  } catch { $("#health").innerHTML = `<span class="no">server stopped</span>`; }
}
$("#health").onclick = () => show("settings");

// ---------- start ----------

$$("#tabs a").forEach((a) => (a.onclick = () => show(a.dataset.tab)));
$("#projectPick").onchange = (e) => openProject(e.target.value);
document.addEventListener("click", (e) => { if (e.target.dataset.open) openProject(e.target.dataset.open); });

(async () => {
  checkHealth();
  setInterval(checkHealth, 15000);
  const [slug, t] = location.hash.slice(1).split("/");
  if (slug && !["home", "settings"].includes(slug)) {
    try { await openProject(slug, t); } catch { show("home"); }
  } else { await loadProjects(); show(slug === "settings" ? "settings" : "home"); }
  pollJobs();
})();
