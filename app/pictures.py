"""The illustrator: Draw Things, running on this Mac, paints one picture per scene.

Draw Things has to have its API server switched on (Settings → API Server, HTTP, port 7860; see
docs/INSTALL.md step 6). It uses whichever model is selected in the app, so pick the model there.
A scene can also use a picture you upload yourself, or no picture at all (a colored title card).
"""
import base64
from pathlib import Path

import requests

from .config import settings

NEGATIVE = "text, letters, words, caption, watermark, signature, logo, blurry, distorted, extra fingers"


class PictureError(RuntimeError):
    pass


def _url(path: str) -> str:
    return settings()["drawthings_url"].rstrip("/") + path


def full_prompt(picture: str, style: str) -> str:
    """The style goes first and last: image models weigh the start of a prompt most, and a style only at
    the end loses to a description that sounds like a photo (pinned by tests/test_pictures.py)."""
    picture, style = picture.strip().rstrip("."), style.strip().rstrip(".")
    return f"{style}. {picture}. {style}" if style else picture


def draw(picture: str, style: str, seed: int, out: Path) -> None:
    s = settings()
    body = {"prompt": full_prompt(picture, style), "negative_prompt": NEGATIVE,
            "width": s["picture_width"], "height": s["picture_height"], "seed": seed}
    if s["picture_steps"]:
        body["steps"] = s["picture_steps"]
    try:
        r = requests.post(_url("/sdapi/v1/txt2img"), json=body, timeout=1800)
    except requests.ConnectionError:
        raise PictureError("Can't reach Draw Things. Is the app open with its API Server switched on? "
                           "(docs/INSTALL.md step 6)")
    if r.status_code != 200:
        raise PictureError(f"Draw Things couldn't make this picture ({r.status_code}): {r.text[:200]}")
    images = r.json().get("images") or []
    if not images:
        raise PictureError("Draw Things answered with no picture. Is a model loaded in the app?")
    out.write_bytes(base64.b64decode(images[0]))


def available() -> bool:
    try:
        return requests.get(_url("/"), timeout=3).status_code < 500
    except requests.RequestException:
        return False
