"""Where things live, and the settings a user can change from the Settings panel.

Settings are stored in settings.json at the repo root (created on first save). Anything missing
falls back to DEFAULTS, so a fresh clone works with no file at all.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROJECTS = ROOT / "projects"
STATIC = ROOT / "static"
SETTINGS_FILE = ROOT / "settings.json"
HYPERFRAMES = ROOT / "node_modules" / ".bin" / "hyperframes"
GSAP = ROOT / "node_modules" / "gsap" / "dist" / "gsap.min.js"

WIDTH, HEIGHT, FPS = 1920, 1080, 30

DEFAULTS = {
    "ollama_url": "http://localhost:11434",
    "ollama_model": "qwen2.5:7b",
    "voicestudio_url": "http://localhost:3900",
    "drawthings_url": "http://localhost:7860",
    "picture_width": 1344,
    "picture_height": 768,
    "picture_steps": 0,
    # Draw Things model files to ask for by name (blank = whatever model is selected in the app). Naming them
    # lets one run paint with an image model and animate with a video model, without switching in the app.
    "picture_model": "",
    "video_model": "",
}


def settings() -> dict:
    saved = {}
    if SETTINGS_FILE.exists():
        saved = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
    return {**DEFAULTS, **{k: v for k, v in saved.items() if k in DEFAULTS}}


def save_settings(updates: dict) -> dict:
    current = settings()
    for k, v in updates.items():
        if k in DEFAULTS:
            current[k] = type(DEFAULTS[k])(v)
    SETTINGS_FILE.write_text(json.dumps(current, indent=2), encoding="utf-8")
    return current
