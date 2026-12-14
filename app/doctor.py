"""Check that every part of the studio is installed and running.

Run it from the repo folder:   ./check.sh
The web page shows the same checks as the colored dots at the top.
"""
import shutil
import subprocess
import sys
from pathlib import Path

import requests

from . import acting
from .config import GSAP, HYPERFRAMES, settings


def _get(url: str, timeout: float = 3):
    try:
        return requests.get(url, timeout=timeout)
    except requests.RequestException:
        return None


def checks() -> list:
    s = settings()
    out = []

    r = _get(s["ollama_url"] + "/api/tags")
    if r is None:
        out.append(("Ollama (writing helper)", False, "Not running. Open the Ollama app."))
    else:
        names = [m["name"] for m in r.json().get("models", [])]
        want = s["ollama_model"]
        has = want in names or f"{want}:latest" in names
        out.append(("Ollama (writing helper)", has,
                    f"Running, model {want} ready." if has else f"Running, but the model is missing. Run: ollama pull {want}"))

    r = _get(s["voicestudio_url"] + "/health")
    out.append(("VoiceStudio (narrator)", bool(r and r.ok),
                "Running." if r and r.ok else "Not running. Open the VoiceStudio app and wait until it says it's ready."))

    r = _get(s["drawthings_url"] + "/")
    out.append(("Draw Things (illustrator)", r is not None,
                "Running with the API Server on." if r is not None else
                "Not reachable. Open Draw Things and switch on Settings → API Server (HTTP, port 7860). "
                "Optional: without it, upload your own pictures or use title cards."))

    ff = shutil.which("ffmpeg") and shutil.which("ffprobe")
    out.append(("ffmpeg (video stitcher)", bool(ff), "Installed." if ff else "Missing. Run: brew install ffmpeg"))

    if not (HYPERFRAMES.exists() and GSAP.exists()):
        out.append(("HyperFrames (scene renderer)", False, "Missing. Run: npm install   (in this folder)"))
    else:
        r = subprocess.run([str(HYPERFRAMES), "browser", "path"], capture_output=True, text=True)
        lines = r.stdout.strip().splitlines()
        chrome = r.returncode == 0 and bool(lines) and Path(lines[-1]).exists()
        out.append(("HyperFrames (scene renderer)", chrome,
                    "Installed, with its Chrome." if chrome else
                    "Installed, but its Chrome is missing. Run: ./node_modules/.bin/hyperframes browser ensure"))

    ok, msg = acting.ready()
    out.append(("Subject cut-out (acted-out animation)", ok, msg))

    node = shutil.which("node")
    ok, msg = False, "Missing. Run: brew install node"
    if node:
        v = subprocess.run([node, "--version"], capture_output=True, text=True).stdout.strip().lstrip("v")
        major, minor = (int(x) for x in v.split(".")[:2])
        ok = (major, minor) >= (22, 19)
        msg = f"Version {v}." if ok else f"Version {v} is too old; HyperFrames needs 22.19 or newer. Run: brew upgrade node"
    out.append(("Node.js (runs HyperFrames)", ok, msg))
    return out


def main() -> int:
    required_missing = 0
    print("\nStoryReel check\n")
    for name, ok, msg in checks():
        optional = name.startswith(("Draw Things", "Subject cut-out"))
        mark = "✅" if ok else ("🟡" if optional else "❌")
        if not ok and not optional:
            required_missing += 1
        print(f"  {mark}  {name:38} {msg}")
    print()
    if required_missing:
        print(f"  {required_missing} thing(s) to fix. See docs/TROUBLESHOOTING.md\n")
        return 1
    print("  All set! Start the studio with:  ./start.sh\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
