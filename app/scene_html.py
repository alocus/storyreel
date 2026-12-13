"""Turn one scene into a HyperFrames page: an HTML file that HyperFrames plays frame by frame into a video.

What's on screen (1920×1080):
  - the scene's picture, filling the frame, with a camera move (the "Ken Burns" effect), or held still
  - or, with no picture, a soft colored background with the scene title
  - an optional big heading (the scene's "onscreen" text)
  - captions, one short group of words at a time, timed to the narration
  - a change at each end (fade through black or white, or a straight cut), so scenes join smoothly

The project's video settings (VIDEO_DEFAULTS) choose the camera move, the caption look and the change.
"""
import html
import re

from .config import FPS, HEIGHT, WIDTH

LEAD = 0.4          # seconds of picture before the narrator starts
TAIL = 0.6          # seconds after the narrator stops
FADE = 0.35
CAPTION_WORDS = 8   # words per caption group (languages with spaces)
CAPTION_CHARS = 16  # characters per caption group (languages without spaces, e.g. Chinese)

# Camera moves: (smallest zoom, largest zoom, sideways drift in % of the width, easing).
# The smallest zoom is never below 1 + 2·drift/100, or the drift shows the frame's edge (tests/test_scene_html.py).
MOTIONS = {
    "gentle": (1.06, 1.16, 2, "none"),
    "lively": (1.10, 1.30, 4, "sine.inOut"),
    "still": (1.0, 1.0, 0, "none"),
}

CAPTIONS = {
    "classic": """.cap { top: 860px; }
.cap span { color: #fff; font-size: 56px; font-weight: 600; text-shadow: 0 3px 12px rgba(0,0,0,.85); }""",
    "bold": """.cap { top: 840px; }
.cap span { color: #ffe14d; font-size: 66px; font-weight: 900; letter-spacing: .01em;
  -webkit-text-stroke: 3px #111; paint-order: stroke fill; text-shadow: 0 5px 0 #111; }""",
    "marker": """.cap { top: 850px; }
.cap span { color: #1d1d1f; font-size: 54px; font-weight: 700; background: rgba(255,255,255,.93);
  padding: 10px 28px; border-radius: 18px; box-shadow: 0 6px 18px rgba(0,0,0,.25);
  font-family: "Chalkboard SE", "Marker Felt", "Avenir Next", sans-serif; }""",
    "typewriter": """.cap { top: 850px; }
.cap span { color: #f4ead5; font-size: 50px; font-weight: 400; background: rgba(20,16,10,.78);
  padding: 10px 26px; font-family: "American Typewriter", "Courier New", serif; }""",
    "none": """.cap { display: none; }""",
}

TRANSITIONS = {"fade": "#000", "dip-white": "#fff", "cut": None}

VIDEO_DEFAULTS = {"motion": "gentle", "captions": "classic", "transition": "fade"}


def video_settings(p: dict) -> dict:
    v = {**VIDEO_DEFAULTS, **(p.get("video") or {})}
    return {"motion": v["motion"] if v["motion"] in MOTIONS else "gentle",
            "captions": v["captions"] if v["captions"] in CAPTIONS else "classic",
            "transition": v["transition"] if v["transition"] in TRANSITIONS else "fade"}


def scene_length(voice_seconds: float) -> float:
    return round(LEAD + voice_seconds + TAIL, 3)


def caption_groups(text: str) -> list:
    """Split narration into short caption groups, breaking after punctuation where possible."""
    text = " ".join(text.split())
    if not text:
        return []
    if " " not in text.strip() and len(text) > CAPTION_CHARS:
        parts = [p for p in re.split(r"(?<=[，。？！；：、,.?!;:])", text) if p]
        out = []
        for p in parts:
            while len(p) > CAPTION_CHARS:
                out.append(p[:CAPTION_CHARS])
                p = p[CAPTION_CHARS:]
            if out and len(out[-1]) + len(p) <= CAPTION_CHARS:
                out[-1] += p
            else:
                out.append(p)
        return out
    out, cur = [], []
    for w in text.split():
        cur.append(w)
        if len(cur) >= CAPTION_WORDS or (w[-1] in ".?!" and len(cur) >= 3) or (w[-1] in ",:;" and len(cur) >= 5):
            out.append(" ".join(cur))
            cur = []
    if cur:
        if out and len(cur) <= 2:
            out[-1] += " " + " ".join(cur)
        else:
            out.append(" ".join(cur))
    return out


def caption_times(groups: list, start: float, end: float) -> list:
    """(start, duration) for each group: the narration's time shared out by each group's length."""
    if not groups:
        return []
    weights = [max(1, len(g)) for g in groups]
    total, t, out = sum(weights), start, []
    for i, w in enumerate(weights):
        d = (end - start) * w / total
        out.append((round(t, 3), round(d + (0.3 if i == len(groups) - 1 else 0), 3)))
        t += d
    return out


def build(scene: dict, variant: int, voice_seconds: float, has_picture: bool, has_voice: bool,
          video: dict | None = None) -> str:
    """variant (0-3) picks the direction of the camera move, so neighbouring scenes don't all move alike."""
    e = lambda s: html.escape(s or "", quote=True)
    video = {**VIDEO_DEFAULTS, **(video or {})}
    total = scene_length(voice_seconds)
    groups = caption_groups(scene.get("narration", "")) if has_voice and video["captions"] != "none" else []
    caps = "".join(
        f'<div id="cap{i}" class="clip cap" data-start="{s}" data-duration="{d}" data-track-index="3"><span>{e(g)}</span></div>'
        for i, (g, (s, d)) in enumerate(zip(groups, caption_times(groups, LEAD, LEAD + voice_seconds))))
    if has_picture:
        backdrop = '<img id="bg" src="assets/picture.png" alt="">'
    else:
        backdrop = f'<div id="card"><div id="cardtitle">{e(scene.get("title", ""))}</div></div>'
    heading = scene.get("onscreen", "").strip()
    heading_html = (f'<div id="heading" class="clip" data-start="0" data-duration="{total}" data-track-index="2">'
                    f'<span>{e(heading)}</span></div>') if heading else ""
    low, high, drift, ease = MOTIONS[video["motion"]]
    zoom_in = variant % 2 == 0
    drift = -drift if variant % 4 in (0, 3) else drift
    fade_color = TRANSITIONS[video["transition"]]
    pop = "true" if video["captions"] == "bold" else "false"
    shade = "none" if video["captions"] in ("marker", "none") else "block"
    return f"""<!doctype html>
<html>
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width={WIDTH}, height={HEIGHT}">
<script src="assets/gsap.min.js"></script>
<style>
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
html, body {{ width: {WIDTH}px; height: {HEIGHT}px; overflow: hidden; background: #000; }}
#root {{ position: relative; width: {WIDTH}px; height: {HEIGHT}px; overflow: hidden; background: #000;
  font-family: "Avenir Next", "Helvetica Neue", "PingFang TC", "Hiragino Sans", sans-serif; }}
#bg {{ position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; transform-origin: 50% 50%; }}
#card {{ position: absolute; inset: 0; display: flex; align-items: center; justify-content: center;
  background: radial-gradient(circle at 30% 30%, #3b4a7a, #141a2e 70%); }}
#cardtitle {{ color: #f3efe6; font-size: 96px; font-weight: 700; text-align: center; padding: 0 160px; text-wrap: balance; }}
#shade {{ display: {shade}; position: absolute; left: 0; right: 0; bottom: 0; height: 420px;
  background: linear-gradient(to top, rgba(0,0,0,.75), rgba(0,0,0,0)); }}
#heading {{ position: absolute; left: 120px; right: 120px; top: 110px; text-align: center; }}
#heading span {{ display: inline-block; color: #fff; font-size: 84px; font-weight: 700; line-height: 1.15;
  text-shadow: 0 4px 24px rgba(0,0,0,.6); text-wrap: balance; }}
.cap {{ position: absolute; left: 160px; right: 160px; height: 160px; display: flex;
  align-items: center; justify-content: center; text-align: center; }}
.cap span {{ line-height: 1.25; text-wrap: balance; }}
{CAPTIONS[video["captions"]]}
#fade {{ position: absolute; inset: 0; background: {fade_color or "#000"}; pointer-events: none; opacity: 0; }}
</style>
</head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{total}" data-width="{WIDTH}" data-height="{HEIGHT}" data-fps="{FPS}">
  {backdrop}
  <div id="shade"></div>
  {heading_html}
  {caps}
  <div id="fade"></div>
  <audio id="voice" src="assets/voice.wav" data-start="{LEAD}" data-duration="{round(voice_seconds, 3)}" data-track-index="4"></audio>
</div>
<script>
const total = {total};
const tl = gsap.timeline({{ paused: true }});
const bg = document.getElementById("bg") || document.getElementById("card");
tl.fromTo(bg, {{ scale: {low if zoom_in else high}, xPercent: 0 }},
              {{ scale: {high if zoom_in else low}, xPercent: {drift}, duration: total, ease: "{ease}" }}, 0);
const heading = document.querySelector("#heading span");
if (heading) {{
  tl.fromTo(heading, {{ opacity: 0, y: 30 }}, {{ opacity: 1, y: 0, duration: 0.6, ease: "power2.out" }}, 0.3);
  tl.to(heading, {{ opacity: 0, duration: 0.4 }}, total - 0.8);
}}
const pop = {pop};
document.querySelectorAll(".cap").forEach((el) => {{
  const t = parseFloat(el.dataset.start), d = parseFloat(el.dataset.duration), s = el.querySelector("span");
  if (pop) tl.fromTo(s, {{ opacity: 0, scale: 0.6 }}, {{ opacity: 1, scale: 1, duration: 0.18, ease: "back.out(2.5)" }}, t);
  else tl.fromTo(s, {{ opacity: 0 }}, {{ opacity: 1, duration: 0.12 }}, t);
  tl.to(s, {{ opacity: 0, duration: 0.12 }}, t + d - 0.12);
}});
if ({"true" if fade_color else "false"}) {{
  const fade = document.getElementById("fade");
  tl.fromTo(fade, {{ opacity: 1 }}, {{ opacity: 0, duration: {FADE} }}, 0);
  tl.to(fade, {{ opacity: 1, duration: {FADE} }}, total - {FADE});
}}
window.__timelines = window.__timelines || {{}};
window.__timelines["main"] = tl;
tl.seek(0);
</script>
</body>
</html>
"""
