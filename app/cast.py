"""The cast: the narrator plus any number of named characters, each with a voice of their own.

Who speaks is written in the scene's narration. A line that starts with a character's name and a colon is
spoken by that character; every other line by the narrator:

    What is this?
    Learner: A lion.
    Right. What is it made of?

Only names in the project's cast count (so "Remember: …" stays narration), in any upper or lower case, with
an ordinary or a Chinese colon (：). "Narrator:" may be written too. A scene with no character lines is
recorded, timed and captioned exactly as before the cast existed.

The narrator's voice is the project's "voice"; the characters are its "cast":
    [{"name": "Learner", "profile_id": "", "describe": "female, young adult, moderate pitch", "seed": 11}]
"""
import re

NARRATOR = ""          # who speaks a line with no name
GAP = 0.3              # seconds of quiet when the speaker changes
MAX = 12               # characters in one project
_TAG = re.compile(r"^\s*([^:：\n]{1,30}?)\s*[:：]\s*(.*)$")


def members(p: dict) -> list:
    return p.get("cast") or []


def names(p: dict) -> list:
    return [c["name"] for c in members(p)]


def clean(raw) -> list:
    """The cast as sent from the page, made safe: a name (no colon, unique, not "narrator") and a voice."""
    out, seen = [], set()
    for i, c in enumerate(raw if isinstance(raw, list) else []):
        if not isinstance(c, dict):
            continue
        name = re.sub(r"[:：\n]", "", str(c.get("name", ""))).strip()[:30]
        if not name or name.lower() in seen or name.lower() == "narrator":
            continue
        seen.add(name.lower())
        try:
            seed = int(c.get("seed", 11 + 10 * i))
        except (TypeError, ValueError):
            seed = 11 + 10 * i
        out.append({"name": name, "profile_id": str(c.get("profile_id", "")).strip(),
                    "describe": str(c.get("describe", "")).strip()[:300], "seed": seed})
    return out[:MAX]


def _join(a: str, b: str) -> str:
    """Two lines by the same speaker: with a space, unless the language writes without spaces."""
    return a + b if not (" " in a.strip() or " " in b.strip()) else f"{a} {b}"


def lines(narration: str, cast_names: list) -> list:
    """[(who, text)] in order: who is a cast name as written in the cast, or NARRATOR. Lines in a row by the
    same speaker are joined, so each speaker's turn is one recording."""
    known = {n.lower(): n for n in cast_names}
    out = []
    for raw in narration.splitlines():
        if not raw.strip():
            continue
        who, text = NARRATOR, raw.strip()
        m = _TAG.match(raw)
        if m and (m.group(1).strip().lower() in known or m.group(1).strip().lower() == "narrator"):
            who, text = known.get(m.group(1).strip().lower(), NARRATOR), m.group(2).strip()
        if not text:
            continue
        if out and out[-1][0] == who:
            out[-1] = (who, _join(out[-1][1], text))
        else:
            out.append((who, text))
    return out


def has_characters(narration: str, cast_names: list) -> bool:
    return any(who != NARRATOR for who, _ in lines(narration, cast_names)) if cast_names else False


def spoken(narration: str, cast_names: list) -> str:
    """What is actually said, without the names: for the listen-back check and the writing helper."""
    if not has_characters(narration, cast_names):
        return narration.strip()
    return " ".join(text for _, text in lines(narration, cast_names))


def tagged(parts: list) -> str:
    """[(who, text)] back to narration text: one line per turn, the narrator's without a name."""
    return "\n".join(text if who == NARRATOR else f"{who}: {text}" for who, text in parts if text.strip())


def number(p: dict, who: str) -> int:
    """0 for the narrator, 1… for the characters in cast order (for caption colours)."""
    return names(p).index(who) + 1 if who in names(p) else 0
