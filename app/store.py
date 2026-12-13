"""Projects on disk.

projects/<slug>/project.json   the whole project: idea, storyline, voice, style and the scene list
projects/<slug>/scenes/<id>/   one folder per scene: voice.wav, picture.png, scene.mp4, poster.jpg
projects/<slug>/final.mp4      the finished video

Each scene keeps a "_done" record: a fingerprint of the inputs each step last used. When a fingerprint
no longer matches the scene's current text, that step is out of date and "Make everything" redoes it.
"""
import hashlib
import json
import re
import shutil
import threading
from pathlib import Path

from .config import PROJECTS

LOCK = threading.RLock()
SCENE_FIELDS = ("title", "narration", "picture", "onscreen")

DEFAULT_VOICE = {"profile_id": "", "describe": "female, young adult, moderate pitch", "seed": 3, "speed": 1.0}
DEFAULT_TONE = "friendly and clear, like a favorite teacher"
DEFAULT_STYLE = "storybook illustration, soft warm light, rich colors, detailed, cinematic composition"


def slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s[:40] or "project"


def fingerprint(*parts) -> str:
    return hashlib.sha256(json.dumps(parts, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]


def project_dir(slug: str) -> Path:
    d = (PROJECTS / slug).resolve()
    if d.parent != PROJECTS.resolve():
        raise ValueError("bad project name")
    return d


def scene_dir(slug: str, sid: str) -> Path:
    if not re.fullmatch(r"s\d+", sid):
        raise ValueError("bad scene id")
    d = project_dir(slug) / "scenes" / sid
    d.mkdir(parents=True, exist_ok=True)
    return d


def list_projects() -> list:
    PROJECTS.mkdir(exist_ok=True)
    out = []
    for f in sorted(PROJECTS.glob("*/project.json"), key=lambda p: p.stat().st_mtime, reverse=True):
        p = json.loads(f.read_text(encoding="utf-8"))
        out.append({"slug": f.parent.name, "title": p.get("title", f.parent.name), "scenes": len(p.get("scenes", []))})
    return out


def create(title: str, idea: str, audience: str, minutes: float, language: str) -> str:
    with LOCK:
        base = slugify(title)
        slug, n = base, 2
        while (PROJECTS / slug).exists():
            slug, n = f"{base}-{n}", n + 1
        d = project_dir(slug)
        d.mkdir(parents=True)
        save(slug, {
            "title": title, "idea": idea, "audience": audience, "minutes": minutes, "language": language,
            "storyline": {"logline": "", "beats": []},
            "voice": dict(DEFAULT_VOICE), "style": DEFAULT_STYLE, "tone": DEFAULT_TONE, "music_volume": 0.12,
            "video": {"motion": "gentle", "captions": "classic", "transition": "fade"},
            "next_id": 1, "scenes": [],
        })
        return slug


def load(slug: str) -> dict:
    return json.loads((project_dir(slug) / "project.json").read_text(encoding="utf-8"))


def save(slug: str, p: dict) -> None:
    f = project_dir(slug) / "project.json"
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(p, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(f)


def update(slug: str, fn):
    """Load, change with fn(project), save, under one lock so the web page and the worker never clash."""
    with LOCK:
        p = load(slug)
        result = fn(p)
        save(slug, p)
        return result


def delete(slug: str) -> None:
    with LOCK:
        shutil.rmtree(project_dir(slug))


def new_scene(p: dict, fields: dict) -> dict:
    sid = f"s{p['next_id']:03d}"
    p["next_id"] += 1
    scene = {"id": sid, **{k: str(fields.get(k, "")) for k in SCENE_FIELDS}, "picture_mode": "ai", "_done": {}}
    return scene


def find_scene(p: dict, sid: str) -> dict:
    for s in p["scenes"]:
        if s["id"] == sid:
            return s
    raise KeyError(sid)
