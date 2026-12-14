// StoryReel studio page. Plain JavaScript, no build step: edit this file and reload the page.
// It talks to the server in app/server.py. Anything slow becomes a "job" the right-hand panel watches.

const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);

// Starting points for the three "style" choices. Pick one, then change the words to make it yours.
const LOOKS = [
  ["Stick figures", "simple black stick figure drawing on plain white paper, hand-drawn marker doodle, minimal, lots of white space"],
  ["Cartoon", "bright cartoon illustration, thick clean outlines, simple rounded shapes, cheerful saturated colors"],
  ["Classic painting", "classic oil painting, old master style, rich brushwork, dramatic warm light, museum quality"],
  ["Whiteboard sketch", "hand-drawn marker sketch on a whiteboard, simple diagrams and arrows, black and blue ink"],
  ["Storybook", "storybook illustration, soft warm light, rich colors, detailed, cinematic composition"],
  ["Watercolor", "loose watercolor painting, soft edges, visible paper texture, pastel colors, gentle light"],
  ["Paper cut-out", "layered paper cut-out collage, bold simple shapes, textured craft paper, soft shadows"],
  ["Nature documentary", "realistic nature documentary photograph, natural light, shallow depth of field, sharp detail"],
  ["Comic book", "comic book panel, bold ink outlines, flat bright colors, halftone shading, dynamic angle"],
  ["Anime", "anime style illustration, clean line art, vibrant colors, soft cel shading, detailed background"],
  ["Pixel art", "16-bit pixel art, retro video game style, limited color palette, crisp pixels"],
  ["Clay animation", "claymation style, cute clay figures, handmade texture, soft studio lighting, miniature set"],
  ["Old engraving", "antique engraving, sepia ink on aged parchment, fine cross-hatching, museum print"],
  ["Sci-fi", "cinematic science-fiction concept art, glowing lights, deep blues and purples, epic scale"],
  ["Chalkboard", "white chalk drawing on a dark green chalkboard, simple hand-drawn shapes, classroom feel"],
  ["Golden storybook", "flat vector illustration, simple rounded shapes, thick dark brown outlines, flat gold, ochre and ink colors, plain cream paper background, no border, no frame, one centered subject, lots of empty space, no texture, no shading"],
];
// A video style sets the look of the pictures AND how the video moves: camera, captions, and the change between scenes.
const VIDEO_STYLES = [
  ["Stick figures", "Stick figures", { motion: "still", captions: "marker", transition: "dip-white" }],
  ["Cartoon", "Cartoon", { motion: "lively", captions: "bold", transition: "cut" }],
  ["Classic documentary", "Nature documentary", { motion: "gentle", captions: "classic", transition: "fade" }],
  ["Old classic", "Classic painting", { motion: "gentle", captions: "typewriter", transition: "fade" }],
  ["Whiteboard explainer", "Whiteboard sketch", { motion: "gentle", captions: "marker", transition: "dip-white" }],
  ["Storybook", "Storybook", { motion: "gentle", captions: "classic", transition: "fade" }],
  ["Anime", "Anime", { motion: "lively", captions: "bold", transition: "cut" }],
  ["Comic book", "Comic book", { motion: "lively", captions: "bold", transition: "cut" }],
  ["Retro game", "Pixel art", { motion: "still", captions: "bold", transition: "cut" }],
  ["Clay animation", "Clay animation", { motion: "gentle", captions: "bold", transition: "fade" }],
  ["Chalk lesson", "Chalkboard", { motion: "still", captions: "classic", transition: "fade" }],
  ["Golden Lion", "Golden storybook", { motion: "acted", captions: "paper", transition: "dip-paper" }],
  ["Animated storybook", "Storybook", { motion: "animated", captions: "classic", transition: "fade" }],
];
const MOTION_NAMES = { gentle: "Gentle zoom", lively: "Lively zoom and pan", still: "Still (no movement)" };
// The ways a video can move. "camera" covers the three camera moves above.
const MOVES = [
  ["camera", "📷 Camera moves", "The picture stays still; the camera glides over it, like a documentary.", "fast"],
  ["animated", "✏️ Simple animation", "Like the Golden Lion: each picture draws itself in ink, the colour fills in, light sweeps across it, and words write themselves in. Looks best with the Golden storybook pictures.", "fast"],
  ["acted", "🎭 Acted-out animation", "The simple animation, and then the people, animals and things in the picture move on their own, on the narrator's words: a hop on “happy”, a shake on “scared”. The writing helper picks the moves. Best when the picture has a few clear characters.", "fast"],
  ["ai", "🎞 AI video", "A video model in Draw Things makes the picture itself move. About 20 minutes per scene on a 16 GB Mac, so use it for a few important scenes.", "slow"],
];
const moveOf = (motion) => (["animated", "acted", "ai"].includes(motion) ? motion : "camera");
const MOVE_SHORT = { camera: "camera moves", animated: "simple animation", acted: "acted-out animation", ai: "AI video" };
let lastCamera = "gentle";   // remembered so switching away from camera moves and back keeps the choice
let videoModel = "";         // from Settings; AI video needs one
const CAPTION_NAMES = { classic: "Classic (white)", bold: "Bold cartoon (yellow, pops in)", marker: "Marker (dark on white)", paper: "Paper (dark on cream, Golden Lion)", typewriter: "Typewriter (old film)", none: "No captions" };
const TRANSITION_NAMES = { fade: "Fade through black", "dip-white": "Fade through white", "dip-paper": "Fade through cream paper", cut: "Straight cut" };
const choice = (id, names, current) => `<select id="${id}">` +
  Object.entries(names).map(([k, n]) => `<option value="${k}" ${k === current ? "selected" : ""}>${esc(n)}</option>`).join("") + "</select>";

const NARRATORS = [
  ["Friendly young woman", "female, young adult, moderate pitch"],
  ["Calm young man", "male, young adult, low pitch"],
  ["Wise grandmother", "female, elderly, low pitch"],
  ["Storytelling grandfather", "male, elderly, very low pitch"],
  ["Teen girl", "female, teenager, high pitch"],
  ["Teen boy", "male, teenager, moderate pitch"],
  ["British documentary", "male, middle-aged, low pitch, british accent"],
  ["Australian guide", "female, middle-aged, moderate pitch, australian accent"],
  ["Secret whisper", "female, young adult, whisper"],
];
const TONES = [
  ["Favorite teacher", "friendly and clear, like a favorite teacher"],
  ["Mystery", "mysterious, like a detective story, building suspense"],
  ["Funny", "funny and playful, with light jokes"],
  ["Movie trailer", "epic and dramatic, like a movie trailer"],
  ["Bedtime story", "calm and gentle, like a bedtime story"],
  ["Sports commentator", "excited, like a sports commentator calling a big game"],
  ["Nature documentary", "serious and full of wonder, like a nature documentary"],
  ["News report", "short and factual, like a TV news report"],
];
const presetOptions = (list, current, first) => `<option value="">${first}</option>` +
  list.map(([name, text]) => `<option value="${esc(text)}" ${text === current ? "selected" : ""}>${esc(name)}</option>`).join("");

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
  syncBusyButtons();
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
  if (part === "project") Object.assign(body, { title: P.title, idea: P.idea, audience: P.audience, minutes: P.minutes, language: P.language, tone: P.tone });
  if (part === "storyline") body.storyline = P.storyline;
  if (part === "scenes") body.scenes = P.scenes.map((s) => ({ id: s.id, title: s.title, narration: s.narration, picture: s.picture, onscreen: s.onscreen, picture_mode: s.picture_mode, motion: s.motion || "", style: s.style || "" }));
  if (part === "look") Object.assign(body, { style: P.style, voice: P.voice, music_volume: P.music_volume, video: P.video, cast: P.cast || [] });
  const fresh = await api("PUT", `/api/projects/${P.slug}`, body);
  P.status = fresh.status;
  P.scenes.forEach((s, i) => { s._done = fresh.scenes[i]?._done; });
  updateChips();
}

async function flushSaves() {
  await Promise.all(Object.keys(saveTimers).map((k) => save(k)));
}

// Each click starts one job. A job that is already queued or running is not started twice:
// the server hands back the one in progress, and the buttons for it are greyed out until it ends.
const starting = new Set();
async function job(kind, extra = {}) {
  const key = [kind, extra.scene || "", extra.instruction || ""].join("|");
  if (starting.has(key)) return;            // a second click while the first is still being sent
  starting.add(key);
  try {
    await flushSaves();
    const r = await api("POST", `/api/projects/${P.slug}/jobs`, { kind, ...extra });
    if (r.already) toast("That is already running or waiting. Watch it on the right.");
    else toast("Started. Watch it on the right.", 2500);
    pollJobs();
  } catch (e) { toast(e.message); }
  finally { starting.delete(key); }
}

// Which job kinds each button starts (a button can also start a job for one scene).
const JOBS_OF_ACT = {
  storyline: ["storyline"], "storyline-edit": ["storyline"], script: ["script"], make_all: ["make_all"],
  try_voice: ["try_voice"], "try-character": ["try_voice"], restyle_pictures: ["restyle_pictures"], final: ["final"],
  voice: ["voice"], "retake-voice": ["voice"], picture: ["picture"], "retake-picture": ["picture"],
  render: ["render"], edit: ["edit_scene"], animate: ["animate"],
};

// Grey out a button while its job is queued or running; put it back when the job ends.
function syncBusyButtons() {
  const active = jobs.filter((j) => ["running", "queued"].includes(j.status));
  $$("main [data-act]").forEach((b) => {
    const kinds = JOBS_OF_ACT[b.dataset.act];
    if (!kinds) return;
    const sid = b.dataset.sid;
    const busy = active.some((j) => kinds.includes(j.kind) && (!sid || j.scene === sid));
    if (busy) {
      if (!b.disabled || b.dataset.busy) { b.disabled = true; b.dataset.busy = "1"; b.title = "Already running. Watch it on the right."; }
    } else if (b.dataset.busy) {
      b.disabled = false; delete b.dataset.busy; b.removeAttribute("title");
    }
  });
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
      <div class="row">
        <label style="flex:0 0 220px">Tone of the writing<select id="tonePick">${presetOptions(TONES, P.tone, "Pick a tone…")}</select></label>
        <label>…or describe it in your own words<input data-p="tone" value="${esc(P.tone)}"></label>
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

$("#tab-story").addEventListener("change", (e) => {
  if (e.target.id === "tonePick" && e.target.value) {
    P.tone = e.target.value;
    $("#tab-story input[data-p=tone]").value = P.tone;
    save("project");
  }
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

// A scene's own Motion choice, in the same style as "Picture comes from:". AI video needs an illustrator picture.
function sceneMotionRow(s) {
  const own = s.motion || (s.animate ? "ai" : "");
  const noAI = s.picture_mode !== "ai" ? "AI video needs a picture painted by the illustrator" : !videoModel ? "First pick a video model in ⚙ Settings" : "";
  const opt = (k, label, extra = "") => `<label ${extra}><input type="radio" name="mv-${s.id}" data-mv="${k}" data-sid="${s.id}" ${own === k ? "checked" : ""} ${k === "ai" && noAI ? "disabled" : ""}> ${label}</label>`;
  return `<div class="modes">Motion:
    ${opt("", `same as the video (${MOVE_SHORT[moveOf(P.video.motion)]})`)}
    ${opt("camera", "📷 camera moves")}
    ${opt("animated", "✏️ simple animation")}
    ${opt("acted", "🎭 acted out")}
    ${opt("ai", "🎞 AI video <span class='mut'>(slow)</span>", noAI ? `title="${noAI}"` : "")}
  </div>`;
}

// A scene's own picture look, so one video can mix looks (e.g. Golden storybook for the story, a photo for the facts).
function sceneLookRow(s) {
  if (s.picture_mode !== "ai") return "";
  const own = (s.style || "").trim();
  const preset = LOOKS.find(([, words]) => words === own);
  const videoLook = LOOKS.find(([, words]) => words === (P.style || "").trim());
  const opts = `<option value="" ${own ? "" : "selected"}>same as the video${videoLook ? ` (${esc(videoLook[0])})` : ""}</option>` +
    LOOKS.map(([name, words]) => `<option value="${esc(words)}" ${own === words ? "selected" : ""}>${esc(name)}</option>`).join("") +
    (own && !preset ? `<option value="${esc(own)}" selected>my own: ${esc(own.slice(0, 40))}…</option>` : "");
  return `<div class="modes">Look: <select data-look="${s.id}">${opts}</select>
    ${own ? `<span class="mut small">only this scene; 🎨 Paint to see it</span>` : ""}</div>`;
}

function chips(st) {
  const c = (label, state) => `<span class="chip ${state === "ok" ? "ok" : state === "todo" ? "todo" : ""}">${label} ${state === "ok" ? "✓" : state === "todo" ? "to do" : "—"}</span>`;
  let check = "";
  if (st.check && !st.check.ok) check = `<span class="chip bad" title="What the listen-back heard: ${esc(st.check.heard)}">voice may be misread (${Math.round(st.check.score * 100)}%)</span>`;
  return c("🎙 voice", st.voice) + c("🎨 picture", st.picture === "none" ? "" : st.picture) +
    (st.animate ? c("🎞 AI clip", st.animate) : "") + c("🎬 render", st.render) + check +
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
  try { videoModel = (await api("GET", "/api/settings")).video_model || ""; } catch { videoModel = ""; }
  if (MOTION_NAMES[P.video.motion]) lastCamera = P.video.motion;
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
      <h3 style="margin-top:4px">🎙 The narrator</h3>
      <div class="row">
        <label style="flex:0 0 220px">Saved voice (from VoiceStudio)<select id="voicePick"><option value="">None: describe one →</option></select></label>
        <label style="flex:0 0 220px">Pick a narrator<select id="narratorPick" ${P.voice.profile_id ? "disabled" : ""}>${presetOptions(NARRATORS, P.voice.describe, "Pick a narrator…")}</select></label>
        <label>…or describe the voice<input id="voiceDescribe" value="${esc(P.voice.describe)}" ${P.voice.profile_id ? "disabled" : ""} placeholder="female, young adult, moderate pitch"></label>
        <label style="flex:0 0 110px">Speed<input id="voiceSpeed" type="number" min="0.7" max="1.3" step="0.05" value="${P.voice.speed}"></label>
      </div>
      <div class="bar"><span id="voiceHeard" class="mut small"></span></div>
      <div class="bar"><button class="small" data-act="try_voice">▶ Hear this voice</button>
        ${P.voice_try ? `<audio controls src="${P.voice_try}" style="height:32px"></audio>` : ""}</div>
      ${castSection()}
      <h3>🎬 Video style</h3>
      <div class="row">
        <label style="flex:0 0 220px">Pick a video style<select id="videoStylePick"><option value="">Pick a style…</option>
          ${VIDEO_STYLES.map(([name]) => `<option>${esc(name)}</option>`).join("")}</select></label>
        <label>Captions ${choice("captionsPick", CAPTION_NAMES, P.video.captions)}</label>
        <label>Between scenes ${choice("transitionPick", TRANSITION_NAMES, P.video.transition)}</label>
      </div>
      <h3>🎞 Motion: how the pictures move</h3>
      <div class="moves">${MOVES.map(([k, name, desc, speed]) => {
        const on = moveOf(P.video.motion) === k, blocked = k === "ai" && !videoModel;
        return `<label class="move ${on ? "on" : ""} ${blocked ? "blocked" : ""}">
          <span class="movehead"><input type="radio" name="move" data-move="${k}" ${on ? "checked" : ""} ${blocked ? "disabled" : ""}> <b>${name}</b>
            <span class="speed ${speed === "fast" ? "fast" : "slow"}">${speed}</span></span>
          <span class="movedesc">${desc}${blocked ? ` <b>First pick a video model in ⚙ Settings.</b>` : ""}</span>
          ${k === "camera" ? `<span class="movesub">${choice("motionPick", MOTION_NAMES, MOTION_NAMES[P.video.motion] ? P.video.motion : lastCamera)}</span>` : ""}
        </label>`;
      }).join("")}</div>
      <p class="mut small">This is for the whole video. Each scene can pick its own below (e.g. 🎞 AI video for one or two important scenes).</p>
      <div class="bar"><button class="small" data-act="restyle_pictures">✍️ Rewrite every picture description to fit this style</button>
        <span class="mut small">Do this after switching to a very different style (e.g. photos → stick figures). Each scene's ↶ Undo brings its old one back.</span></div>
      <p class="mut small">A video style sets the look of the pictures and how the video moves. Then change any part of it.
        Camera, captions and between-scenes only re-render the scenes (fast); a new look repaints every picture (slow).</p>
      <h3>🎨 The look of the pictures</h3>
      <div class="row">
        <label style="flex:0 0 220px">Pick a look<select id="lookPick">${presetOptions(LOOKS, P.style, "Pick a look…")}</select></label>
        <label>Picture style (added to every picture, so the whole video looks like one piece)
          <textarea id="styleBox" rows="2">${esc(P.style)}</textarea></label>
      </div>
      <p class="mut small">Tip: paint one scene to try a look before you paint them all. Changing the style marks every picture “to do”.</p>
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
          <label>🎙 Narration: what the narrator says${(P.cast || []).length ? ` <span class="mut small">(a line starting with a name, like “${esc(P.cast[0].name)}: …”, is that character’s)</span>` : ""} <span class="mut" id="wc-${s.id}">(${words(s.narration)} words, ~${Math.round(estSeconds(s.narration))} s)</span>
            <textarea data-sid="${s.id}" data-k="narration" rows="3">${esc(s.narration)}</textarea></label>
          <label>🎨 Picture: describe the image
            <textarea data-sid="${s.id}" data-k="picture" rows="2" ${s.picture_mode !== "ai" ? "disabled" : ""}>${esc(s.picture)}</textarea></label>
          <div class="modes">Picture comes from:
            <label><input type="radio" name="pm-${s.id}" data-pm="ai" data-sid="${s.id}" ${s.picture_mode === "ai" ? "checked" : ""}> the illustrator</label>
            <label><input type="radio" name="pm-${s.id}" data-pm="upload" data-sid="${s.id}" ${s.picture_mode === "upload" ? "checked" : ""}> my own picture</label>
            <label><input type="radio" name="pm-${s.id}" data-pm="none" data-sid="${s.id}" ${s.picture_mode === "none" ? "checked" : ""}> no picture (title card)</label>
            <input type="file" accept="image/png,image/jpeg" data-upload="${s.id}" style="display:none">
          </div>
          ${sceneLookRow(s)}
          ${sceneMotionRow(s)}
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

  showVoiceHeard();
  const voices = await loadVoices();
  const pick = $("#voicePick");
  if (pick) {
    pick.innerHTML += voices.map((x) => `<option value="${esc(x.id)}" ${P.voice.profile_id === x.id ? "selected" : ""}>${esc(x.name)}${x.language ? ` (${esc(x.language)})` : ""}</option>`).join("");
  }
  $$(".castVoice").forEach((sel) => {
    const c = (P.cast || [])[+sel.dataset.ci];
    sel.innerHTML += voices.map((x) => `<option value="${esc(x.id)}" ${c && c.profile_id === x.id ? "selected" : ""}>${esc(x.name)}${x.language ? ` (${esc(x.language)})` : ""}</option>`).join("");
  });
}

// ---------- characters: other voices, named in the narration ----------

// Names written before a colon at the start of a narration line that aren't in the cast yet, e.g. "Casey" in
// "Casey: Look out!", so they can be added with one click. Only names used in at least one scene.
function unknownSpeakers() {
  const known = new Set([...(P.cast || []).map((c) => c.name.toLowerCase()), "narrator"]);
  const found = new Map();
  for (const s of P.scenes) {
    for (const line of (s.narration || "").split("\n")) {
      const m = line.match(/^\s*([A-Z\u4e00-\u9fff][\w\u4e00-\u9fff' .-]{0,20}?)\s*[:：]\s*\S/u);
      const name = m && m[1].trim();
      if (name && !known.has(name.toLowerCase()) && !NOT_NAMES.has(name.toLowerCase()) && !name.includes("'") && name.split(" ").length <= 2)
        found.set(name.toLowerCase(), name);
    }
  }
  return [...found.values()];
}

// Words often written before a colon in ordinary narration, never offered as characters
const NOT_NAMES = new Set(["remember", "note", "warning", "tip", "fact", "question", "answer", "step", "hint", "example",
  "look", "listen", "why", "how", "what", "so", "but", "here", "now", "today", "first", "next", "finally", "imagine", "think"]);

// A new character gets a ready-made voice that nobody else in the video has yet, so it sounds different.
function freshVoice() {
  const used = new Set([P.voice.describe, ...(P.cast || []).map((c) => c.describe)]);
  return (NARRATORS.find(([, d]) => !used.has(d)) || NARRATORS[0])[1];
}

function castSection() {
  const cast = P.cast || [];
  const unknown = unknownSpeakers();
  return `<h3>🗣 Characters: other voices</h3>
    <p class="mut small">Give a character a voice, then in a scene's narration start a line with their name and a colon:
      <code>Casey: Look out!</code> That line is spoken in Casey's voice; lines without a name are the narrator's.
      With characters here, ✍️ the writing helper also writes them lines.</p>
    ${cast.map((c, i) => `<div class="row castrow">
      <label style="flex:0 0 150px">Name<input data-ci="${i}" data-ck="name" value="${esc(c.name)}"></label>
      <label style="flex:0 0 200px">Saved voice<select class="castVoice" data-ci="${i}" data-ck="profile_id"><option value="">None: describe one →</option></select></label>
      <label style="flex:0 0 200px">Pick a voice<select data-ci="${i}" data-ck="preset" ${c.profile_id ? "disabled" : ""}>${presetOptions(NARRATORS, c.describe, "Pick a voice…")}</select></label>
      <label>…or describe it<input data-ci="${i}" data-ck="describe" value="${esc(c.describe)}" ${c.profile_id ? "disabled" : ""}></label>
      <div class="bar" style="align-self:end"><button class="small" data-act="try-character" data-ci="${i}">▶ Hear</button>
        <button class="small danger" data-act="del-character" data-ci="${i}" title="Remove this character">✕</button>
        ${c.voice_try ? `<audio controls src="${c.voice_try}" style="height:32px"></audio>` : ""}</div>
    </div>`).join("")}
    <div class="bar"><button class="small" data-act="add-character">+ Add a character</button>
      ${unknown.length ? `<span class="mut small">Speaking in your scenes without a voice yet:</span>
        ${unknown.map((n) => `<button class="small" data-act="add-character" data-name="${esc(n)}">+ ${esc(n)}</button>`).join("")}` : ""}</div>`;
}

let heardTimer = null;
function showVoiceHeard() {
  clearTimeout(heardTimer);
  heardTimer = setTimeout(async () => {
    const el = $("#voiceHeard");
    if (!el) return;
    if (P.voice.profile_id) { el.textContent = "Using a saved voice from VoiceStudio."; return; }
    const r = await api("GET", `/api/voice/understand?text=${encodeURIComponent(P.voice.describe)}`).catch(() => null);
    if (!r || r.instruct === null) { el.textContent = ""; return; }
    el.innerHTML = `The narrator understands: <b>${esc(r.instruct || "nothing yet")}</b>` +
      (r.unmatched.length ? ` · it ignores: <span style="color:var(--warn)">${esc(r.unmatched.join(", "))}</span> (see the Styles guide for words it knows)` : "");
  }, 400);
}

$("#tab-scenes").addEventListener("input", (e) => {
  const t = e.target, sid = t.dataset.sid;
  if (sid && t.dataset.k) {
    P.scenes.find((s) => s.id === sid)[t.dataset.k] = t.value;
    if (t.dataset.k === "narration") $(`#wc-${sid}`).textContent = `(${words(t.value)} words, ~${Math.round(estSeconds(t.value))} s)`;
    saveSoon("scenes");
  }
  if (t.id === "voiceDescribe") { P.voice.describe = t.value; saveSoon("look"); showVoiceHeard(); }
  if (t.dataset.ci !== undefined && ["name", "describe"].includes(t.dataset.ck)) {
    P.cast[+t.dataset.ci][t.dataset.ck] = t.value;
    saveSoon("look");
  }
  if (t.id === "voiceSpeed") { P.voice.speed = parseFloat(t.value) || 1; saveSoon("look"); }
  if (t.id === "styleBox") { P.style = t.value; saveSoon("look"); }
});

$("#tab-scenes").addEventListener("change", async (e) => {
  const t = e.target;
  if (t.id === "voicePick") { P.voice.profile_id = t.value; await save("look"); renderScenes(); }
  if (t.dataset.ci !== undefined && t.dataset.ck === "profile_id") { P.cast[+t.dataset.ci].profile_id = t.value; await save("look"); renderScenes(); }
  if (t.dataset.ci !== undefined && t.dataset.ck === "preset" && t.value) {
    P.cast[+t.dataset.ci].describe = t.value; await save("look"); renderScenes();
  }
  if (t.id === "narratorPick" && t.value) { P.voice.describe = t.value; $("#voiceDescribe").value = t.value; await save("look"); showVoiceHeard(); }
  if (t.id === "videoStylePick" && t.value) {
    const [, look, video] = VIDEO_STYLES.find(([n]) => n === t.value);
    P.style = LOOKS.find(([n]) => n === look)[1];
    P.video = { ...video };
    await save("look");
    renderScenes();
    toast(`Video style: ${t.value}. Paint one scene to try it, then ⚡ Make everything.`);
  }
  if (t.dataset.move) {
    P.video = { ...P.video, motion: t.dataset.move === "camera" ? lastCamera : t.dataset.move };
    await save("look");
    renderScenes();
    return;
  }
  if (t.dataset.look !== undefined) {
    P.scenes.find((x) => x.id === t.dataset.look).style = t.value;
    await save("scenes");
    renderScenes();
    return;
  }
  if (t.dataset.mv !== undefined) {
    P.scenes.find((x) => x.id === t.dataset.sid).motion = t.dataset.mv;
    await save("scenes");
    renderScenes();
    return;
  }
  if (t.id === "motionPick") lastCamera = t.value;
  if (["motionPick", "captionsPick", "transitionPick"].includes(t.id)) {
    P.video = { ...P.video, [{ motionPick: "motion", captionsPick: "captions", transitionPick: "transition" }[t.id]]: t.value };
    await save("look");
  }
  if (t.id === "lookPick" && t.value) { P.style = t.value; $("#styleBox").value = t.value; await save("look"); }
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
  if (a === "try_voice") return job("try_voice");
  if (a === "try-character") { await flushSaves(); return job("try_voice", { instruction: P.cast[+e.target.dataset.ci].name }); }
  if (a === "add-character") {
    P.cast = P.cast || [];
    const name = e.target.dataset.name || `Character ${P.cast.length + 1}`;
    P.cast.push({ name, profile_id: "", describe: freshVoice(), seed: 11 + 10 * P.cast.length });
    await save("look"); await reloadProject(); return renderScenes();
  }
  if (a === "del-character") {
    const c = P.cast[+e.target.dataset.ci];
    if (!confirm(`Remove ${c.name}? Their lines will be read by the narrator, name and all, until you take “${c.name}:” out of the narration.`)) return;
    P.cast.splice(+e.target.dataset.ci, 1);
    await save("look"); await reloadProject(); return renderScenes();
  }
  if (a === "restyle_pictures") return job("restyle_pictures");
  if (["voice", "picture", "render", "animate"].includes(a)) return job(a, { scene: sid });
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
  const [s, models, health, dt] = await Promise.all([api("GET", "/api/settings"), api("GET", "/api/models"), api("GET", "/api/health"),
    api("GET", "/api/drawthings-models").catch(() => ({ picture: [], video: [] }))]);
  const pick = (key, list, blank) => `<select data-s="${key}"><option value="">${blank}</option>` +
    [...new Set([...list, s[key]].filter(Boolean))].map((m) => `<option ${m === s[key] ? "selected" : ""}>${esc(m)}</option>`).join("") + "</select>";
  el.innerHTML = `
    <h2>Settings</h2>
    <h3>Is everything running?</h3>
    <div class="card checks">${health.map((h) => `<div>${h.ok ? "✅" : (h.name.startsWith("Draw") || h.name.startsWith("Subject")) ? "🟡" : "❌"} <b>${esc(h.name)}</b>: <span class="mut">${esc(h.message)}</span></div>`).join("")}</div>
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
      <div class="row">
        <label>Picture model ${pick("picture_model", dt.picture, "The one selected in Draw Things")}</label>
        <label>Video model, for 🎞 AI video ${pick("video_model", dt.video, "None: AI video is off")}</label>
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
  syncBusyButtons();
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
      "ffmpeg (video stitcher)": "ffmpeg", "HyperFrames (scene renderer)": "renderer", "Node.js (runs HyperFrames)": "node",
      "Subject cut-out (acted-out animation)": "cut-out" };
    $("#health").innerHTML = h.map((x) => `<span class="${x.ok ? "ok" : x.name.startsWith("Draw") || x.name.startsWith("Subject") ? "opt" : "no"}" title="${esc(x.message)}">${short[x.name] || x.name}</span>`).join("");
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
