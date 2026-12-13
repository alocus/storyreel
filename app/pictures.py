"""The illustrator: Draw Things, running on this Mac, paints one picture per scene.

Draw Things has to have its API server switched on (Settings → API Server, HTTP, port 7860; see
docs/INSTALL.md step 6). It uses whichever model is selected in the app, so pick the model there.
A scene can also use a picture you upload yourself, or no picture at all (a colored title card).
"""
import base64
import shutil
import subprocess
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
    if s["picture_model"].strip():
        body["model"] = s["picture_model"].strip()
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


ANIMATE_FRAMES = 33   # about 1.4 seconds at 24 frames a second (played forwards then back); longer clips take far longer
ANIMATE_FPS = 24
ANIMATE_WIDTH, ANIMATE_HEIGHT = 896, 512   # small (multiples of 64); the scene page scales the clip to fill the frame
# Sent with every clip, so the video model doesn't inherit the picture model's settings from the app
# (4 steps suits Flux Schnell; a video model needs more). Values recommended for SkyReels v2 I2V in Draw Things.
ANIMATE_SETTINGS = {"steps": 20, "guidance_scale": 3.0, "shift": 5.0, "sampler": "Euler A Trailing", "strength": 1.0}


# Video models like to add things (in one test, realistic gloved hands reached into a stick-figure drawing):
# ask for gentle movement of what is already there, in the picture's own style.
ANIMATE_ASK = "gentle subtle motion of what is already in the picture, same drawing style, still camera, nothing new appears"
ANIMATE_AVOID = NEGATIVE + ", hands, gloves, arms entering the frame, new people, new objects, photograph, realistic, camera movement"


def motion_prompt(picture: str, style: str) -> str:
    return f"{full_prompt(picture, style)}. {ANIMATE_ASK}"


def animate(picture: Path, prompt: str, seed: int, out: Path) -> None:
    """Turn a finished picture into a short clip with the video model chosen in Settings (an image-to-video
    model, e.g. SkyReels v2 I2V in Draw Things). The picture is the first frame; the prompt says what moves.
    Draw Things answers with a list of frames (PNG), or possibly a finished mp4; either becomes clip.mp4.
    Tested with SkyReels v2 I2V 1.3B on a 16 GB M1 Pro: 17 frames took 8½ minutes, 33 frames (the default) 19."""
    s = settings()
    start = _fit(picture, out.with_suffix(".start.png"))   # Draw Things wants the picture at the clip's size
    body = {"prompt": prompt, "negative_prompt": ANIMATE_AVOID, "init_images": [base64.b64encode(start.read_bytes()).decode()],
            "width": ANIMATE_WIDTH, "height": ANIMATE_HEIGHT, "seed": seed,
            "num_frames": ANIMATE_FRAMES, "fps": ANIMATE_FPS, **ANIMATE_SETTINGS}
    if s["video_model"].strip():
        body["model"] = s["video_model"].strip()
    try:
        try:
            r = requests.post(_url("/sdapi/v1/img2img"), json=body, timeout=3600)
        except requests.ConnectionError:
            raise PictureError("Can't reach Draw Things. Is the app open with its API Server switched on?")
        if r.status_code != 200:
            raise PictureError(f"Draw Things couldn't animate this picture ({r.status_code}): {r.text[:200]}")
        images = r.json().get("images") or []
        if not images:
            raise PictureError("Draw Things answered with no clip. Is the video model in Settings downloaded?")
        joined = out.with_suffix(".joined.mp4")
        data = base64.b64decode(images[0])
        if len(images) == 1 and data[4:8] == b"ftyp":        # already an mp4
            joined.write_bytes(data)
        else:                                                # frames: write them out and join them
            tmp = out.parent / "frames"
            tmp.mkdir(exist_ok=True)
            for i, x in enumerate(images):
                (tmp / f"{i:04d}.png").write_bytes(base64.b64decode(x))
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", str(ANIMATE_FPS),
                            "-i", str(tmp / "%04d.png"), "-c:v", "libx264", "-pix_fmt", "yuv420p", str(joined)], check=True)
            shutil.rmtree(tmp, ignore_errors=True)
        _encode(joined, out, _color_gains(start, joined))
        joined.unlink(missing_ok=True)
    finally:
        start.unlink(missing_ok=True)


def _fit(picture: Path, out: Path) -> Path:
    """The picture scaled to fill ANIMATE_WIDTH × ANIMATE_HEIGHT, trimming any edge that doesn't fit."""
    w, h = ANIMATE_WIDTH, ANIMATE_HEIGHT
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(picture), "-vf",
                    f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}", str(out)], check=True)
    return out


def _mean_rgb(path: Path) -> tuple:
    """The average red, green and blue of an image (or a video's first frame): ffmpeg shrinks it to one pixel."""
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(path), "-frames:v", "1", "-vf",
                          "scale=1:1:flags=area", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True).stdout
    return tuple(raw[:3])


def _color_gains(picture: Path, clip: Path) -> tuple:
    """How much to scale each color so the clip matches the picture. The video model can tint the whole clip
    (SkyReels turned a cream background pale blue-green); the first frame should look like the picture."""
    try:
        want, got = _mean_rgb(picture), _mean_rgb(clip)
    except (subprocess.CalledProcessError, ValueError):
        return (1.0, 1.0, 1.0)
    if len(want) < 3 or len(got) < 3:
        return (1.0, 1.0, 1.0)
    return tuple(round(min(1.3, max(0.77, w / max(g, 1))), 3) for w, g in zip(want, got))


def _encode(src: Path, out: Path, gains: tuple = (1.0, 1.0, 1.0)) -> None:
    """Fix the colors, then play the clip forwards then backwards, so it loops through a long scene without a
    jump at the seam. A keyframe every second: long gaps between keyframes make the preview slow to seek."""
    r, g, b = gains
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(src),
                    "-filter_complex", f"[0:v]colorchannelmixer=rr={r}:gg={g}:bb={b},split[a][b];[b]reverse[r];"
                                       "[a][r]concat=n=2:v=1:a=0",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-r", str(ANIMATE_FPS), "-g", str(ANIMATE_FPS), "-keyint_min", str(ANIMATE_FPS), "-an",
                    "-movflags", "+faststart", str(out)], check=True)


MODELS_DIR = Path.home() / "Library/Containers/com.liuliu.draw-things/Data/Documents/Models"
HELPERS = ("encoder", "vae", "clip_", "open_clip", "lora", "controlnet", "upscaler", "face_restorer")
VIDEO_WORDS = ("wan", "skyreels", "hunyuan", "ltx", "svd", "video", "anisora", "i2v", "t2v")


def installed_models(folder: Path = MODELS_DIR) -> dict:
    """The model files downloaded in Draw Things: picture models, and video models that can start from a
    picture (image-to-video, "i2v"). Helper files (text encoders, VAEs, LoRAs), unfinished downloads and
    video models that only work from text (like Wan 2.2 5B "ti2v" in Draw Things) are left out."""
    out = {"picture": [], "video": []}
    if not folder.is_dir():
        return out
    for f in sorted(folder.glob("*.ckpt")):
        name = f.name.lower()
        if any(h in name for h in HELPERS):
            continue
        if not any(w in name for w in VIDEO_WORDS):
            out["picture"].append(f.name)
        elif ("i2v" in name and "ti2v" not in name) or "fun_inp" in name:
            out["video"].append(f.name)
    return out


def available() -> bool:
    try:
        return requests.get(_url("/"), timeout=3).status_code < 500
    except requests.RequestException:
        return False
