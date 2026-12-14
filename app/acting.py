"""The acted-out animation: the people, animals and things in a scene's picture move on their own, on the
narrator's words, the way the lion moves in the Golden Lion video.

  1. cut     the Mac's own subject cut-out (app/cutout.swift, Vision) lifts up to 3 subjects out of the
             picture: scenes/<id>/pieces/p1.png… (p1 is the leftmost), and plate.png, the picture with them
             filled in, so nothing shows twice when one moves.
  2. plan    the writing helper (Ollama) reads the narration and picks, for each caption line, who moves,
             how (from MOVES, a fixed list) and on which word. If it isn't running or answers nonsense, a
             standard plan is used instead, so a scene always moves.
  3. play    timed() and moves_js() turn the plan into GSAP, timed to the words when the scene is rendered.

The moves keep each subject on its own spot (hops, leans, squashes, a glow), because the filled-in plate
behind it is only a soft smudge of the colours around it. Nothing new is drawn: what moves is what the
illustrator painted. A picture with no clear subject (a night sky, a wide landscape) has nothing to cut out;
it gets the simple animation instead.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

from .config import ROOT

SOURCE = Path(__file__).with_name("cutout.swift")
TOOL = ROOT / ".cache" / "cutout"
VERSION = 1   # in the render key of acted scenes: bump when the moves or their timing change

# name: (what it looks like, for the writing helper; GSAP keyframes on the subject, which pivots at its feet)
MOVES = {
    "hop": ("jumps up a little: happy, excited, ready, arriving",
            [{"yPercent": -9, "duration": 0.25, "ease": "power2.out"}, {"yPercent": 0, "duration": 0.4, "ease": "bounce.out"}]),
    "bounce": ("bounces a few times: playful, full of energy, running, playing",
               [{"yPercent": -7, "duration": 0.2, "ease": "power2.out"}, {"yPercent": 0, "duration": 0.2, "ease": "power2.in"},
                {"yPercent": -5, "duration": 0.18, "ease": "power2.out"}, {"yPercent": 0, "duration": 0.18, "ease": "power2.in"},
                {"yPercent": -2.5, "duration": 0.15, "ease": "power2.out"}, {"yPercent": 0, "duration": 0.15, "ease": "power2.in"}]),
    "squash": ("squashes down and springs back: landing, a bump, surprise, being pushed",
               [{"scaleY": 0.84, "scaleX": 1.1, "duration": 0.16, "ease": "power2.out"},
                {"scaleY": 1, "scaleX": 1, "duration": 0.6, "ease": "elastic.out(1, 0.4)"}]),
    "stretch": ("stretches up tall: reaching, waking up, proud, growing",
                [{"scaleY": 1.12, "scaleX": 0.94, "duration": 0.3, "ease": "power2.out"},
                 {"scaleY": 1, "scaleX": 1, "duration": 0.5, "ease": "elastic.out(1, 0.5)"}]),
    "wiggle": ("wiggles side to side: laughing, silly, dancing, wagging",
               [{"rotation": -5, "duration": 0.12}, {"rotation": 5, "duration": 0.18}, {"rotation": -4, "duration": 0.16},
                {"rotation": 3, "duration": 0.14}, {"rotation": 0, "duration": 0.12}]),
    "lean-left": ("leans to the left: looking or pointing left, throwing or giving to the left",
                  [{"rotation": -7, "duration": 0.35, "ease": "power2.out"}, {"rotation": 0, "duration": 0.45, "delay": 0.4, "ease": "power2.inOut"}]),
    "lean-right": ("leans to the right: looking or pointing right, throwing or giving to the right",
                   [{"rotation": 7, "duration": 0.35, "ease": "power2.out"}, {"rotation": 0, "duration": 0.45, "delay": 0.4, "ease": "power2.inOut"}]),
    "nod": ("nods: agreeing, saying hello, understanding",
            [{"rotation": 3, "yPercent": 1.5, "duration": 0.18}, {"rotation": 0, "yPercent": 0, "duration": 0.28},
             {"rotation": 3, "yPercent": 1.5, "duration": 0.18}, {"rotation": 0, "yPercent": 0, "duration": 0.28}]),
    "grow": ("swells bigger for a moment: important, strong, big, powerful",
             [{"scale": 1.14, "duration": 0.35, "ease": "back.out(2)"}, {"scale": 1, "duration": 0.5, "delay": 0.5, "ease": "power2.inOut"}]),
    "shrink": ("shrinks a little for a moment: scared, shy, small, sad",
               [{"scale": 0.88, "duration": 0.3, "ease": "power2.out"}, {"scale": 1, "duration": 0.5, "delay": 0.5, "ease": "power2.inOut"}]),
    "shake": ("trembles: cold, afraid, angry, a shock",
              [{"xPercent": d, "duration": 0.05} for d in (-2, 2, -2, 2, -1.5, 1.5, -1, 0)]),
    "shine": ("glows with light: special, magic, gold, an idea, the answer",
              [{"filter": "brightness(1.3) drop-shadow(0px 0px 28px rgba(255,214,110,0.95))", "duration": 0.35, "ease": "power2.out"},
               {"filter": "brightness(1) drop-shadow(0px 0px 0px rgba(255,214,110,0))", "duration": 0.6, "delay": 0.5, "ease": "power2.inOut"}]),
    "pop": ("pops for attention: look at this, appears, a sudden thought",
            [{"scale": 1.18, "duration": 0.14, "ease": "power2.out"}, {"scale": 1, "duration": 0.45, "ease": "elastic.out(1, 0.35)"}]),
}
# the standard plan, used when the writing helper can't make one: one move per caption line, taking turns
STANDARD = ["hop", "lean-right", "pop", "wiggle", "stretch", "nod", "shine", "squash", "bounce", "lean-left"]
GAP = 0.15         # a subject finishes one move this long before its next one starts
LATE = 1.0         # a move whose word comes while its subject is still busy waits this long at most
LAST = 0.9         # no move starts this close to the end of the scene (it would be cut off by the fade)


def length(move: str) -> float:
    return round(sum(k["duration"] + k.get("delay", 0) for k in MOVES[move][1]), 3)


# ---------- 1. cut ----------

def tool() -> Path | None:
    """The compiled cut-out helper, compiled from app/cutout.swift the first time (about 10 seconds) and again
    whenever that file changes. None if this Mac can't (no Xcode command line tools)."""
    if TOOL.exists() and TOOL.stat().st_mtime >= SOURCE.stat().st_mtime:
        return TOOL
    if not shutil.which("xcrun"):
        return None
    TOOL.parent.mkdir(parents=True, exist_ok=True)
    r = subprocess.run(["xcrun", "swiftc", "-O", str(SOURCE), "-o", str(TOOL)], capture_output=True, text=True)
    return TOOL if r.returncode == 0 and TOOL.exists() else None


def ready() -> tuple:
    """For ./check.sh: (works, message). Doesn't compile, so the check stays quick."""
    if TOOL.exists() and TOOL.stat().st_mtime >= SOURCE.stat().st_mtime:
        return True, "Ready."
    if shutil.which("xcrun") and subprocess.run(["xcrun", "--find", "swiftc"], capture_output=True).returncode == 0:
        return True, "Will be built the first time a scene is acted out (about 10 seconds)."
    return False, ("Missing Apple's command line tools. Run: xcode-select --install. "
                   "Optional: without it, acted-out scenes get the simple animation.")


def cut(picture: Path, out: Path) -> dict | None:
    """Cut the picture's subjects into out/ (see the top of this file). Returns
    {"width", "height", "pieces": [{"file", "box": [x, y, w, h]}]} with boxes in 0..1 of the picture, or None
    when there is nothing to cut out (or the Mac can't)."""
    t = tool()
    if t is None:
        return None
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    try:
        r = subprocess.run([str(t), str(picture), str(out)], capture_output=True, text=True, timeout=120)
        info = json.loads(r.stdout.strip().splitlines()[-1])
    except (subprocess.TimeoutExpired, json.JSONDecodeError, IndexError):
        return None
    if not info.get("ok") or not info.get("pieces"):
        return None
    return {"width": info["width"], "height": info["height"],
            "pieces": [{"file": p["file"], "box": p["box"]} for p in info["pieces"]]}


def describe(pieces: list) -> list:
    """Where each subject is, in words the writing helper can match to the picture description."""
    out = []
    for i, p in enumerate(pieces):
        x, y, w, h = p["box"]
        mid = x + w / 2
        side = "on the left" if mid < 0.38 else "on the right" if mid > 0.62 else "in the middle"
        size = "big" if w * h > 0.12 else "small" if w * h < 0.03 else "medium-sized"
        out.append(f"p{i + 1}: {side}, {size}")
    return out


# ---------- 2. plan ----------

def schema(count: int) -> dict:
    who = [f"p{i + 1}" for i in range(count)] + ["all"]
    return {"type": "object", "properties": {"moves": {"type": "array", "items": {
        "type": "object",
        "properties": {"line": {"type": "integer"}, "word": {"type": "string"},
                       "who": {"type": "string", "enum": who}, "move": {"type": "string", "enum": list(MOVES)}},
        "required": ["line", "word", "who", "move"]}}}, "required": ["moves"]}


def prompt(narration_lines: list, picture: str, pieces: list, speakers: list | None = None) -> str:
    """speakers: who says each line ("" for the narrator), when characters speak in the scene."""
    said = [f"({w} says) " if w else "" for w in speakers] if speakers else [""] * len(narration_lines)
    lines = "\n".join(f"{i + 1}. {said[i]}{g}" for i, g in enumerate(narration_lines))
    moves = "\n".join(f"- {name}: {meaning}" for name, (meaning, _) in MOVES.items())
    who = "\n".join(describe(pieces))
    return f"""We are animating one scene of a narrated video, like a picture book that comes to life.
The picture shows: {picture or '(no description)'}
The things in the picture that can move, cut out of it, from left to right:
{who}
(Match them to the picture description by where they are. "all" moves every one of them.)

The narrator says these lines, one after another:
{lines}

Choose how the things in the picture act out what the narrator says. For each line, give at most one move:
- line: the line's number
- word: one word copied exactly from that line; the move starts as the narrator says it. Pick the word the
  move is about (an action, a feeling, a key thing), not a small word like "the" or "and".
- who: which thing moves (p1, p2, … or all)
- move: one of these
{moves}

When a line says who speaks it, the one speaking is usually the one who moves.
Give a move for most lines, and use different moves, so the scene stays lively. Pick moves that fit the
meaning (a happy word gets a hop, a scary one a shake or a shrink). Answer with the JSON asked for."""


def _clean(word: str) -> str:
    return re.sub(r"[^\w]", "", word.lower())


def check(raw: list, narration_lines: list, count: int) -> list:
    """Keep only sensible moves: a real line, a known move and subject, at most one per line. A word that
    isn't in its line is replaced by the line's first word."""
    who = {f"p{i + 1}" for i in range(count)} | {"all"}
    out, used = [], set()
    for m in raw if isinstance(raw, list) else []:
        try:
            line = int(m.get("line")) - 1
        except (TypeError, ValueError, AttributeError):
            continue
        if not 0 <= line < len(narration_lines) or line in used:
            continue
        if m.get("move") not in MOVES or m.get("who") not in who:
            continue
        word = str(m.get("word", "")).strip()
        if not word or word_offset(narration_lines[line], word) is None:
            word = narration_lines[line].split()[0] if " " in narration_lines[line] else narration_lines[line][:1]
        used.add(line)
        out.append({"line": line + 1, "word": word, "who": m["who"], "move": m["move"]})
    return sorted(out, key=lambda m: m["line"])


def standard(narration_lines: list, count: int) -> list:
    """One move per caption line, the subjects taking turns: for when the writing helper can't plan."""
    out = []
    for i, g in enumerate(narration_lines):
        word = g.split()[0] if " " in g else g[:1]
        out.append({"line": i + 1, "word": word, "who": f"p{i % count + 1}" if count else "all",
                    "move": STANDARD[i % len(STANDARD)]})
    return out


# ---------- 3. play ----------

def word_offset(line: str, word: str) -> float | None:
    """Where the word starts in its line, 0..1 of the way through (None if it isn't there)."""
    want = _clean(word)
    if not want:
        return None
    if " " in line.strip():
        pos = 0
        for w in line.split(" "):
            if _clean(w) == want:
                return pos / max(1, len(line))
            pos += len(w) + 1
        hit = line.lower().find(word.lower())
    else:   # a language without spaces: find the characters
        hit = line.find(word.strip())
    return hit / max(1, len(line)) if hit >= 0 else None


def timed(plan: list, lines: list, times: list, count: int, total: float, start: float) -> list:
    """(seconds, piece number, move) for every move, including each subject coming to life at start, one
    after another. A planned move goes on its word, found in its caption line, whose (start, duration) is in
    times. One whose word comes before its subject has come to life becomes the way it comes to life; one
    whose subject is still busy with its last move waits, up to LATE seconds; one that would wait longer, or
    run into the end of the scene, is left out."""
    enter = [round(start + 0.15 * n, 3) for n in range(count)]
    first = ["hop"] * count
    busy = [enter[n] + length("hop") + GAP for n in range(count)]
    out = []
    for m in plan:
        i = m["line"] - 1
        if not 0 <= i < min(len(times), len(lines)):
            continue
        line_start, dur = times[i]
        t = line_start + dur * (word_offset(lines[i], m["word"]) or 0)
        targets = range(count) if m["who"] == "all" else [int(m["who"][1:]) - 1]
        for k, n in enumerate(targets):
            if not 0 <= n < count:
                continue
            at = round(t + 0.08 * k, 3)
            if at < enter[n] + 0.3 and first[n] == "hop":   # said before (or as) it comes to life
                first[n] = m["move"]
                busy[n] = enter[n] + length(m["move"]) + GAP
                continue
            if busy[n] - LATE <= at < busy[n]:   # still busy: a moment late beats not at all
                at = round(busy[n], 3)
            if at < busy[n] or at + length(m["move"]) > total - LAST + 0.6:
                continue
            busy[n] = at + length(m["move"]) + GAP
            out.append((at, n + 1, m["move"]))
    return sorted(out + [(enter[n], n + 1, first[n]) for n in range(count)])


def markup(info: dict) -> str:
    """The plate with the subjects on it, each where it was in the picture. Sized like object-fit: cover."""
    pcs = "".join(
        f'<div class="pc" id="pc{i + 1}" style="left:{p["box"][0] * 100:.3f}%;top:{p["box"][1] * 100:.3f}%;'
        f'width:{p["box"][2] * 100:.3f}%;height:{p["box"][3] * 100:.3f}%"><div class="act">'
        f'<img class="idle" src="assets/{p["file"]}" alt=""></div></div>'
        for i, p in enumerate(info["pieces"]))
    return f'<img id="plate" src="assets/plate.png" alt="">{pcs}'


def stage_box(info: dict, width: int, height: int) -> tuple:
    """(left, top, width, height) in pixels of the picture scaled to cover the frame, centred."""
    s = max(width / info["width"], height / info["height"])
    w, h = info["width"] * s, info["height"] * s
    return round((width - w) / 2, 2), round((height - h) / 2, 2), round(w, 2), round(h, 2)


def moves_js(beats: list, count: int, total: float, start: float) -> str:
    """GSAP for the subjects: they breathe gently once they have come to life at start, and make the moves
    in beats (from timed())."""
    js = [f'gsap.set("#bg .act", {{ filter: "brightness(1) drop-shadow(0px 0px 0px rgba(255,214,110,0))" }});']
    for n in range(1, count + 1):
        at = round(start + 0.15 * (n - 1), 3)
        breath = round(1.5 + 0.2 * n, 2)
        repeat = max(0, int((total - at) / breath) * 2 - 1)
        js.append(f'tl.fromTo("#pc{n} .idle", {{ scaleY: 1 }}, {{ scaleY: 1.018, duration: {breath}, '
                  f'ease: "sine.inOut", yoyo: true, repeat: {repeat} }}, {at});')
    for t, n, move in beats:
        js.append(f'tl.to("#pc{n} .act", {{ keyframes: {json.dumps(MOVES[move][1])} }}, {t});')
    return "\n".join(js)
