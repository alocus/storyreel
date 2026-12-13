"""Turn one scene into a HyperFrames page: an HTML file that HyperFrames plays frame by frame into a video.

What's on screen (1920×1080):
  - the scene's picture, filling the frame, slowly zooming and drifting (the "Ken Burns" effect)
  - or, with no picture, a soft colored background with the scene title
  - an optional big heading (the scene's "onscreen" text)
  - captions along the bottom, one short group of words at a time, timed to the narration
  - a short fade from and to black, so scenes join smoothly when they're stitched together
"""
import html
import re

from .config import FPS, HEIGHT, WIDTH

LEAD = 0.4          # seconds of picture before the narrator starts
TAIL = 0.6          # seconds after the narrator stops
FADE = 0.35
ZOOM = (1.06, 1.16)  # never below 1 + 2·DRIFT/100, or the drift shows the frame's edge (tests/test_scene_html.py)
DRIFT = 2            # percent of the width the picture slides sideways
CAPTION_WORDS = 8   # words per caption group (languages with spaces)
CAPTION_CHARS = 16  # characters per caption group (languages without spaces, e.g. Chinese)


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


def build(scene: dict, motion: int, voice_seconds: float, has_picture: bool, has_voice: bool) -> str:
    e = lambda s: html.escape(s or "", quote=True)
    total = scene_length(voice_seconds)
    groups = caption_groups(scene.get("narration", "")) if has_voice else []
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
    zoom_in = motion % 2 == 0
    drift = -DRIFT if motion % 4 in (0, 3) else DRIFT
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
#shade {{ position: absolute; left: 0; right: 0; bottom: 0; height: 420px;
  background: linear-gradient(to top, rgba(0,0,0,.75), rgba(0,0,0,0)); }}
#heading {{ position: absolute; left: 120px; right: 120px; top: 110px; text-align: center; }}
#heading span {{ display: inline-block; color: #fff; font-size: 84px; font-weight: 700; line-height: 1.15;
  text-shadow: 0 4px 24px rgba(0,0,0,.6); text-wrap: balance; }}
.cap {{ position: absolute; left: 160px; right: 160px; top: 860px; height: 160px; display: flex;
  align-items: center; justify-content: center; text-align: center; }}
.cap span {{ color: #fff; font-size: 56px; font-weight: 600; line-height: 1.25;
  text-shadow: 0 3px 12px rgba(0,0,0,.85); text-wrap: balance; }}
#fade {{ position: absolute; inset: 0; background: #000; pointer-events: none; }}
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
tl.fromTo(bg, {{ scale: {ZOOM[0] if zoom_in else ZOOM[1]}, xPercent: 0 }},
              {{ scale: {ZOOM[1] if zoom_in else ZOOM[0]}, xPercent: {drift}, duration: total, ease: "none" }}, 0);
const heading = document.querySelector("#heading span");
if (heading) {{
  tl.fromTo(heading, {{ opacity: 0, y: 30 }}, {{ opacity: 1, y: 0, duration: 0.6, ease: "power2.out" }}, 0.3);
  tl.to(heading, {{ opacity: 0, duration: 0.4 }}, total - 0.8);
}}
document.querySelectorAll(".cap").forEach((el) => {{
  const t = parseFloat(el.dataset.start), d = parseFloat(el.dataset.duration), s = el.querySelector("span");
  tl.fromTo(s, {{ opacity: 0 }}, {{ opacity: 1, duration: 0.12 }}, t);
  tl.to(s, {{ opacity: 0, duration: 0.12 }}, t + d - 0.12);
}});
const fade = document.getElementById("fade");
tl.fromTo(fade, {{ opacity: 1 }}, {{ opacity: 0, duration: {FADE} }}, 0);
tl.to(fade, {{ opacity: 1, duration: {FADE} }}, total - {FADE});
window.__timelines = window.__timelines || {{}};
window.__timelines["main"] = tl;
tl.seek(0);
</script>
</body>
</html>
"""
