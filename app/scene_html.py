"""Turn one scene into a HyperFrames page: an HTML file that HyperFrames plays frame by frame into a video.

What's on screen (1920×1080):
  - the scene's picture, filling the frame, with a camera move (the "Ken Burns" effect), or held still
  - or, with no picture, a soft colored background with the scene title
  - an optional big heading (the scene's "onscreen" text)
  - captions, one short group of words at a time, timed to the narration
  - a change at each end (fade through black, white or cream paper, or a straight cut), so scenes join smoothly

The project's video settings (VIDEO_DEFAULTS) choose the camera move, the caption look and the change.

The "animated" choice (simple animation) moves the way the Golden Lion video does, from the same scene fields
as every other choice, so it needs no extra input: the picture first appears as an ink outline on cream paper,
its colour fills in from the top down, a band of light sweeps across it now and then as the narrator speaks,
and the camera pushes in very slowly; the heading's words come in one by one over a drawn underline; a title
card gets drawn shapes. It looks most like the lion with the "Golden storybook" picture look (flat drawing on
cream paper). It is a fixed pattern, not acting out what the scene means (that needs hand-written scenes).
"""
import html
import re

from . import acting as acting_mod
from . import cast as cast_mod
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
    "paper": """.cap { top: 850px; }
.cap span { color: #2A2119; font-size: 52px; font-weight: 600; background: rgba(243,234,211,.94);
  padding: 8px 28px; border-radius: 6px; font-family: "Palatino", "Songti TC", serif; }""",
    "none": """.cap { display: none; }""",
}

ANIMATED = "animated"
# Simple animation is drawn the way the Golden Lion video was: the scene first appears as an ink outline on
# cream paper (assets/picture-line.png, made from the picture), the colour fills in from the top down, a band
# of light sweeps across it, and the camera pushes in very slowly. No slides, no circles, no big zooms.
PUSH = 1.06          # how far the slow push-in goes over the whole scene
SHEEN_GAP = 5.0      # at most one sweep of light this often, on the narrator's caption cues

ACTED = "acted"      # acted-out animation: the simple animation, plus the subjects cut out of the picture move on
                     # the narrator's words (app/acting.py)
AI = "ai"            # AI video: a video model makes the picture itself move (assets/clip.mp4)
SCENE_MOTIONS = ("camera", ANIMATED, ACTED, AI)   # what a scene can pick for itself; "" means the same as the video

# the name in front of a character's caption, in a colour of its own (readable on the dark and the light captions)
SPEAKER_COLOURS = ["#E8A33D", "#4FA3D9", "#D9605A", "#6DBB63", "#B07CD8", "#D98AB8"]
PAPER = "#F3EAD3"   # the cream page of the Golden Lion look
INK = "#2A2119"
TRANSITIONS = {"fade": "#000", "dip-white": "#fff", "dip-paper": PAPER, "cut": None}

VIDEO_DEFAULTS = {"motion": "gentle", "captions": "classic", "transition": "fade"}


def video_settings(p: dict) -> dict:
    v = {**VIDEO_DEFAULTS, **(p.get("video") or {})}
    return {"motion": v["motion"] if v["motion"] in MOTIONS or v["motion"] in (ANIMATED, ACTED, AI) else "gentle",
            "captions": v["captions"] if v["captions"] in CAPTIONS else "classic",
            "transition": v["transition"] if v["transition"] in TRANSITIONS else "fade"}


def scene_motion(video_motion: str, own: str) -> str:
    """A scene's motion: its own choice, or the video's. A scene that picks "camera" in a video that isn't
    camera moves gets the gentle zoom."""
    m = own or video_motion
    if m == "camera":
        return video_motion if video_motion in MOTIONS else "gentle"
    return m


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


def spoken_groups(narration: str, names: list) -> list:
    """[(who, caption group)] for the whole scene: each speaker's turn split into caption groups on its own,
    so no caption holds two speakers or a character's name. A scene with only the narrator gives the same
    groups as caption_groups(narration)."""
    turns = cast_mod.lines(narration, names)
    if not any(who != cast_mod.NARRATOR for who, _ in turns):
        return [(cast_mod.NARRATOR, g) for g in caption_groups(narration)]
    return [(who, g) for who, text in turns for g in caption_groups(text)]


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


GOLD = "#E2B65A"
UNDERLINE = (f'<svg class="uline" viewBox="0 0 600 28"><path class="ul" '
             f'd="M6 18 C 120 6, 260 24, 380 12 S 560 8, 594 16" fill="none" stroke="{GOLD}" stroke-width="7" '
             f'stroke-linecap="round" pathLength="1" stroke-dasharray="1" '
             f'stroke-dashoffset="1" opacity="0"/></svg>')   # opacity 0 too: a round cap can paint a dot


def _words(escaped: str) -> str:
    """Wrap each word (or, in a language without spaces, each character) so it can come in on its own."""
    if " " in escaped.strip():
        return " ".join(f'<span class="w">{w}</span>' for w in escaped.split())
    return "".join(f'<span class="w">{c}</span>' for c in escaped.strip())


def _doodles(variant: int) -> str:
    """Hand-drawn-looking rings, dots and a wave around the edge of a title card, placed by the scene's variant."""
    # around the edges: clear of the title in the middle and of the captions along the bottom
    spots = [(260, 200), (1660, 190), (150, 560), (1770, 600), (960, 110), (620, 250), (1300, 240), (280, 760)]
    out = []
    for i, (x, y) in enumerate(spots):
        k = (i + variant) % 3
        if k == 0:
            out.append(f'<circle class="dd" cx="{x}" cy="{y}" r="{46 + 9 * (i % 3)}" fill="none" stroke="{GOLD}" '
                       f'stroke-width="6" opacity="0" pathLength="1" stroke-dasharray="1" stroke-dashoffset="1"/>')
        elif k == 1:
            out.append(f'<circle class="dd dot" cx="{x}" cy="{y}" r="{12 + 4 * (i % 2)}" fill="{GOLD}" opacity=".8"/>')
        else:
            out.append(f'<path class="dd" d="M{x - 90} {y} q 30 -28 60 0 t 60 0 t 60 0" fill="none" stroke="#6B5A43" '
                       f'stroke-width="5" stroke-linecap="round" opacity="0" pathLength="1" '
                       f'stroke-dasharray="1" stroke-dashoffset="1"/>')
    return "".join(out)


def sheen_times(total: float, cues: list) -> list:
    """When the band of light sweeps across: once after the colour fills in, then on the narrator's caption
    cues, never more often than every SHEEN_GAP seconds, and not in the last moments of the scene."""
    out = [2.2] if total > 4.0 else []
    for c in cues:
        if c > total - 2.0:
            break
        if not out or c - out[-1] >= SHEEN_GAP:
            out.append(round(c, 3))
    return out


def _animated_js(total: float, cues: list, picture: bool, line: bool, clip: bool, acted: str = "") -> str:
    """GSAP for the simple animation. cues are the times the narrator starts each caption group."""
    sweeps = "".join(f'  tl.fromTo("#band", {{ xPercent: 0 }}, {{ xPercent: 640, duration: 1.6, ease: "power1.inOut" }}, {t});\n'
                     for t in sheen_times(total, cues))
    floats = max(1, int(total // 3))
    return f"""// Simple animation (the Golden Lion way): ink outline, then the colour fills in from the top, light sweeps across.
const cam = document.getElementById("cam");
if (cam && {"true" if picture else "false"}) {{
  tl.fromTo(cam, {{ scale: 1.0 }}, {{ scale: {PUSH}, duration: total, ease: "none" }}, 0);
  // The outline (or, for a dark picture with no outline, the picture) is there from the first frame and the
  // scene's own fade brings it in: fading it in over the page would flash cream after a fade through black.
  if ({"true" if line else "false"})
    tl.fromTo(bg, {{ clipPath: "inset(0% 0% 100% 0%)" }}, {{ clipPath: "inset(0% 0% 0% 0%)", duration: 1.3, ease: "power1.inOut" }}, 0.7);
{sweeps}}}
{acted}
const card = document.getElementById("card");
if (card && !{"true" if clip else "false"}) {{
  tl.fromTo(card, {{ scale: 1.0 }}, {{ scale: 1.04, duration: total, ease: "none" }}, 0);
  tl.fromTo("#cardtitle .w", {{ opacity: 0, y: 50 }}, {{ opacity: 1, y: 0, duration: 0.5, stagger: 0.09, ease: "back.out(1.6)" }}, 0.3);
  tl.fromTo("#card .ul", {{ opacity: 1, strokeDashoffset: 1 }}, {{ strokeDashoffset: 0, duration: 0.8, ease: "power2.inOut" }}, 0.9);
  tl.fromTo("#doodles .dd:not(.dot)", {{ opacity: 1, strokeDashoffset: 1 }}, {{ strokeDashoffset: 0, duration: 0.9, stagger: 0.15, ease: "power1.inOut" }}, 0.2);
  tl.fromTo("#doodles .dot", {{ scale: 0, transformOrigin: "50% 50%" }}, {{ scale: 1, duration: 0.4, stagger: 0.12, ease: "back.out(3)" }}, 0.4);
  tl.to("#doodles .dd", {{ y: -14, duration: 1.5, ease: "sine.inOut", yoyo: true, repeat: {floats * 2 - 1}, stagger: 0.2 }}, 1.4);
}}
const hw = document.querySelectorAll("#heading .w");
if (hw.length) {{
  tl.fromTo("#heading > span", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.3 }}, 0.3);
  tl.fromTo(hw, {{ opacity: 0, y: 40 }}, {{ opacity: 1, y: 0, duration: 0.45, stagger: 0.08, ease: "back.out(1.6)" }}, 0.35);
  tl.fromTo("#heading .ul", {{ opacity: 1, strokeDashoffset: 1 }}, {{ strokeDashoffset: 0, duration: 0.7, ease: "power2.inOut" }}, 0.55 + hw.length * 0.08);
  tl.to("#heading > span, #heading .uline", {{ opacity: 0, duration: 0.4 }}, total - 0.8);
}}
"""


def build(scene: dict, variant: int, voice_seconds: float, has_picture: bool, has_voice: bool,
          video: dict | None = None, clip: bool = False, line: bool = False, acting: dict | None = None,
          turns: list | None = None) -> str:
    """variant (0-3) picks the direction of the camera move, so neighbouring scenes don't all move alike.
    clip=True plays the scene's own short video (assets/clip.mp4, from a video model) instead of the still
    picture; the clip already moves, so the camera move is switched off.
    line=True: assets/picture-line.png (the picture as an ink outline) is there for the simple animation.
    acting: for the acted-out animation, {"info": what acting.cut() returned, "plan": the moves}; the cut-out
    pieces and plate are in assets/. Without it (or without a picture) the scene gets the simple animation.
    turns: for a scene where characters speak, the recorded turns [{"who", "text", "start", "seconds", "n"}]
    (start in seconds into the recording, n the speaker's number for the caption colour): each caption is
    timed inside its own turn and a character's captions show the name."""
    e = lambda s: html.escape(s or "", quote=True)
    video = {**VIDEO_DEFAULTS, **(video or {})}
    if video["motion"] == AI and not clip:      # no clip (yet): the simple animation stands in
        video["motion"] = ANIMATED
    total = scene_length(voice_seconds)
    if video["motion"] == ACTED and (clip or not has_picture or not acting):
        video["motion"] = ANIMATED
    acted = video["motion"] == ACTED
    animated = video["motion"] in (ANIMATED, ACTED)
    if turns and has_voice:
        spoken, spoken_times, who = [], [], []
        for t in turns:
            g = caption_groups(t["text"])
            spoken += g
            spoken_times += caption_times(g, LEAD + t["start"], LEAD + t["start"] + t["seconds"])
            who += [(t.get("n", 0), t["who"])] * len(g)
    else:
        spoken = caption_groups(scene.get("narration", "")) if has_voice else []
        spoken_times = caption_times(spoken, LEAD, LEAD + voice_seconds)
        who = [(0, "")] * len(spoken)
    groups = spoken if video["captions"] != "none" else []
    name = lambda n, w: f'<b class="who who{(n - 1) % len(SPEAKER_COLOURS) + 1}">{e(w)}</b> ' if n else ""
    caps = "".join(
        f'<div id="cap{i}" class="clip cap" data-start="{s}" data-duration="{d}" data-track-index="3">'
        f'<span>{name(*who[i])}{e(g)}</span></div>'
        for i, (g, (s, d)) in enumerate(zip(groups, spoken_times)))
    if clip:
        backdrop = (f'<video id="bg" class="clip" src="assets/clip.mp4" data-start="0" data-duration="{total}" '
                    f'data-track-index="1" muted loop playsinline></video>')
    elif acted:
        left, top, w, h = acting_mod.stage_box(acting["info"], WIDTH, HEIGHT)
        backdrop = (f'<div id="bg" style="left:{left}px;top:{top}px;width:{w}px;height:{h}px">'
                    f'{acting_mod.markup(acting["info"])}</div>')
    elif has_picture:
        backdrop = '<img id="bg" src="assets/picture.png" alt="">'
    elif animated:
        backdrop = (f'<div id="card"><svg id="doodles" viewBox="0 0 {WIDTH} {HEIGHT}">{_doodles(variant)}</svg>'
                    f'<div id="cardtitle">{_words(e(scene.get("title", "")))}</div>{UNDERLINE}</div>')
    else:
        backdrop = f'<div id="card"><div id="cardtitle">{e(scene.get("title", ""))}</div></div>'
    line = line and animated and has_picture and not clip
    if animated and (has_picture or clip):
        outline = '<img id="line" src="assets/picture-line.png" alt="">' if line else ""
        sheen = '<div id="sheen"><div id="band"></div></div>' if has_picture and not clip else ""
        backdrop = f'<div id="cam">{outline}{backdrop}{sheen}</div>'
    heading = scene.get("onscreen", "").strip()
    heading_html = (f'<div id="heading" class="clip" data-start="0" data-duration="{total}" data-track-index="2">'
                    f'<span>{_words(e(heading)) if animated else e(heading)}</span>{UNDERLINE if animated else ""}</div>'
                    ) if heading else ""
    low, high, drift, ease = (1.0, 1.0, 0, "none") if clip or animated else MOTIONS.get(video["motion"], MOTIONS["gentle"])
    acted_js = ""
    if acted:
        count = len(acting["info"]["pieces"])
        start = 2.0 if line else 0.6   # once the colour has filled in (or the picture has faded in)
        beats = acting_mod.timed(acting["plan"], spoken, spoken_times, count, total, start)
        acted_js = acting_mod.moves_js(beats, count, total, start)
    motion_js = _animated_js(total, [s for s, _ in spoken_times], has_picture and not clip, line,
                             clip, acted_js) if animated else ""
    zoom_in = variant % 2 == 0
    drift = -drift if variant % 4 in (0, 3) else drift
    fade_color = TRANSITIONS[video["transition"]]
    pop = "true" if video["captions"] == "bold" else "false"
    shade = "none" if video["captions"] in ("marker", "paper", "none") else "block"
    return f"""<!doctype html>
<html>
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width={WIDTH}, height={HEIGHT}">
<script src="assets/gsap.min.js"></script>
<style>
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
html, body {{ width: {WIDTH}px; height: {HEIGHT}px; overflow: hidden; background: #000; }}
#root {{ position: relative; width: {WIDTH}px; height: {HEIGHT}px; overflow: hidden; background: {PAPER if animated else "#000"};
  font-family: "Avenir Next", "Helvetica Neue", "PingFang TC", "Hiragino Sans", sans-serif; }}
#bg {{ position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; transform-origin: 50% 50%; }}
#card {{ position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center;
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
#cam, #line, #sheen {{ position: absolute; inset: 0; width: 100%; height: 100%; }}
#line {{ object-fit: cover; }}
#sheen {{ overflow: hidden; mix-blend-mode: screen; pointer-events: none; }}
#band {{ position: absolute; top: -20%; left: -60%; width: 30%; height: 140%; background: rgba(255,246,214,.45);
  transform: rotate(18deg); }}
.anim #card {{ background: {PAPER}; }}
.anim #cardtitle {{ color: {INK}; font-family: "Palatino", "Songti TC", serif; font-weight: 600; }}
.anim #heading span {{ color: {INK}; text-shadow: none; }}
.anim #heading > span {{ color: {INK}; text-shadow: none; background: rgba(243,234,211,.92); padding: 6px 30px 10px;
  border-radius: 8px; font-family: "Palatino", "Songti TC", serif; font-weight: 600; }}
#plate {{ position: absolute; inset: 0; width: 100%; height: 100%; }}
.pc {{ position: absolute; }}
.act, .idle {{ display: block; width: 100%; height: 100%; transform-origin: 50% 100%; }}
{"".join(f".who{i + 1} {{ color: {c}; }}" for i, c in enumerate(SPEAKER_COLOURS))}
.who {{ font-weight: 800; margin-right: .2em; }}
#doodles {{ position: absolute; inset: 0; width: 100%; height: 100%; }}
.uline {{ display: block; width: 620px; height: 29px; margin: 12px auto 0; overflow: visible; }}
.w {{ display: inline-block; }}
#fade {{ position: absolute; inset: 0; background: {fade_color or "#000"}; pointer-events: none; opacity: 0; }}
</style>
</head>
<body>
<div id="root" class="{"anim" if animated else ""}" data-composition-id="main" data-start="0" data-duration="{total}" data-width="{WIDTH}" data-height="{HEIGHT}" data-fps="{FPS}">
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
const animated = {"true" if animated else "false"};
if (!animated) tl.fromTo(bg, {{ scale: {low if zoom_in else high}, xPercent: 0 }},
              {{ scale: {high if zoom_in else low}, xPercent: {drift}, duration: total, ease: "{ease}" }}, 0);
{motion_js}
const heading = document.querySelector("#heading span");
if (heading && !animated) {{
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
