"""The narrator: VoiceStudio, running on this Mac, turns each scene's narration into speech.

After recording, the same app's speech-to-text listens back to the take. If what it hears is too far
from the script, the scene is flagged so you can re-record it (a new seed) or reword the line.
"""
import difflib
import re
import subprocess
import wave
from pathlib import Path

import requests

from .config import settings

CHECK_THRESHOLD = 0.85


class VoiceError(RuntimeError):
    pass


def _url(path: str) -> str:
    return settings()["voicestudio_url"].rstrip("/") + path


def spoken(text: str) -> str:
    """The text sent to the voice model. A semicolon becomes a comma: the model stops reading at a
    semicolon and drops the rest of the line (pinned by tests/test_voice.py)."""
    return text.replace(";", ",").replace("；", "，")


def voice_settings(p: dict) -> dict:
    v = p.get("voice", {})
    return {"profile_id": v.get("profile_id", ""), "describe": v.get("describe", ""),
            "seed": int(v.get("seed", 3)), "speed": float(v.get("speed", 1.0)), "language": p.get("language", "en")}


def character_settings(p: dict, who: str) -> dict:
    """The voice settings of one speaker: the narrator (who == "") or a character in the project's cast.
    A character speaks at the narrator's speed, in the project's language."""
    base = voice_settings(p)
    if not who:
        return base
    c = next((c for c in p.get("cast") or [] if c["name"] == who), None)
    if c is None:
        return base
    return {**base, "profile_id": c.get("profile_id", ""), "describe": c.get("describe", ""), "seed": int(c.get("seed", 11))}


def join(takes: list, out: Path, gap: float) -> list:
    """Join recordings into one, with gap seconds of quiet between them. All takes are made the first one's
    format (VoiceStudio gives 24 kHz mono, but don't count on it). Returns each take's (start, seconds)."""
    with wave.open(str(takes[0])) as w:
        params = w.getparams()
    times, frames, t = [], [], 0.0
    silence = b"\x00" * params.sampwidth * params.nchannels * int(gap * params.framerate)
    for i, take in enumerate(takes):
        with wave.open(str(take)) as w:
            same = (w.getnchannels(), w.getsampwidth(), w.getframerate()) == \
                   (params.nchannels, params.sampwidth, params.framerate)
        if not same:
            fixed = take.with_suffix(".fit.wav")
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(take), "-ac", str(params.nchannels),
                            "-ar", str(params.framerate), "-sample_fmt", "s16", str(fixed)], check=True, capture_output=True)
            take = fixed
        with wave.open(str(take)) as w:
            data = w.readframes(w.getnframes())
        if i:
            frames.append(silence)
            t += gap
        seconds = len(data) / (params.sampwidth * params.nchannels * params.framerate)
        times.append((round(t, 3), round(seconds, 3)))
        frames.append(data)
        t += seconds
    with wave.open(str(out), "wb") as w:
        w.setnchannels(params.nchannels)
        w.setsampwidth(params.sampwidth)
        w.setframerate(params.framerate)
        w.writeframes(b"".join(frames))
    return times


def understand(description: str) -> dict:
    """What the voice model makes of a description. It knows a fixed set of words (gender, age, pitch,
    whisper, English accent); VoiceStudio keeps those and reports the rest as unmatched."""
    if not description.strip():
        return {"instruct": "", "unmatched": []}
    r = requests.post(_url("/design/describe"), json={"description": description}, timeout=10)
    r.raise_for_status()
    d = r.json()
    return {"instruct": d.get("instruct", ""), "unmatched": d.get("unmatched", [])}


def speak(text: str, v: dict, out: Path, seed: int | None = None) -> float:
    form = {"text": spoken(text), "language": v["language"], "seed": str(seed if seed is not None else v["seed"]),
            "speed": str(v["speed"]), "num_step": "32"}
    if v["profile_id"]:
        form["profile_id"] = v["profile_id"]
    elif v["describe"]:
        form["instruct"] = understand(v["describe"])["instruct"] or v["describe"]
    try:
        r = requests.post(_url("/generate"), files={k: (None, val) for k, val in form.items()}, timeout=900)
    except requests.ConnectionError:
        raise VoiceError("Can't reach VoiceStudio. Is the VoiceStudio app open? (see docs/TROUBLESHOOTING.md)")
    if r.status_code != 200 or not r.content.startswith(b"RIFF"):
        raise VoiceError(f"VoiceStudio couldn't record this line ({r.status_code}): {r.text[:200]}")
    out.write_bytes(r.content)
    return duration(out)


def duration(path: Path) -> float:
    with wave.open(str(path)) as w:
        return w.getnframes() / w.getframerate()


def write_silence(path: Path, seconds: float, rate: int = 24000) -> None:
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(b"\x00\x00" * int(seconds * rate))


def normalize(text: str) -> str:
    return re.sub(r"[\W_]+", "", text.lower())


def similarity(script: str, heard: str) -> float:
    return difflib.SequenceMatcher(None, normalize(script), normalize(heard)).ratio()


def listen(path: Path, language: str) -> str:
    with open(path, "rb") as f:
        r = requests.post(_url("/v1/audio/transcriptions"), files={"file": (path.name, f, "audio/wav")},
                          data={"model": "whisper-1", "language": language}, timeout=300)
    r.raise_for_status()
    return r.json().get("text", "").strip()


def release() -> None:
    """Unload the voice model to free memory for the picture model; VoiceStudio reloads it when next needed."""
    try:
        requests.post(_url("/system/flush-memory"), params={"unload_model": "true"}, timeout=60)
    except requests.RequestException:
        pass


def profiles() -> list:
    r = requests.get(_url("/profiles"), timeout=5)
    r.raise_for_status()
    return [{"id": p["id"], "name": p.get("name", p["id"]), "language": p.get("language", "")} for p in r.json()]
