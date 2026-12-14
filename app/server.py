"""The web server behind the studio page (http://localhost:8765).

The page (static/) asks this server for projects and sends it edits; anything slow (writing, recording,
painting, rendering) becomes a job in the queue (app/jobs.py), which the page watches.
"""
import hashlib
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import cast, doctor, jobs, llm, pictures, pipeline, scene_html, store, voice
from .config import STATIC, save_settings, settings

app = FastAPI(title="StoryReel")
SERVED = {".wav", ".png", ".jpg", ".mp4", ".mp3", ".m4a"}


class NewProject(BaseModel):
    title: str
    idea: str
    audience: str = "high-school students"
    minutes: float = 3
    language: str = "en"


class JobRequest(BaseModel):
    kind: str
    scene: str | None = None
    instruction: str = ""


def _project(slug: str) -> dict:
    try:
        return store.load(slug)
    except (FileNotFoundError, ValueError):
        raise HTTPException(404, "no such project")


@app.get("/api/health")
def health():
    return [{"name": n, "ok": ok, "message": m} for n, ok, m in doctor.checks()]


@app.get("/api/settings")
def get_settings():
    return settings()


@app.put("/api/settings")
def put_settings(body: dict):
    return save_settings(body)


@app.get("/api/voices")
def voices():
    try:
        return voice.profiles()
    except Exception:
        return []


@app.get("/api/voice/understand")
def voice_understand(text: str = ""):
    try:
        return voice.understand(text)
    except Exception:
        return {"instruct": None, "unmatched": []}


@app.get("/api/drawthings-models")
def drawthings_models():
    return pictures.installed_models()


@app.get("/api/models")
def models():
    try:
        return llm.models()
    except Exception:
        return []


@app.get("/api/projects")
def projects():
    return store.list_projects()


@app.post("/api/projects")
def create_project(body: NewProject):
    if not body.title.strip() or not body.idea.strip():
        raise HTTPException(400, "Give your video a title and an idea.")
    return {"slug": store.create(body.title.strip(), body.idea.strip(), body.audience, body.minutes, body.language)}


def _sample(slug: str, name: str) -> str | None:
    f = store.project_dir(slug) / name
    return f"/files/{slug}/{name}?v={int(f.stat().st_mtime)}" if f.exists() else None


@app.get("/api/projects/{slug}")
def get_project(slug: str):
    p = _project(slug)
    root = store.project_dir(slug)
    final = root / "final.mp4"
    music = next(iter(sorted(root.glob("music.*"))), None)
    return {"slug": slug, **p, "tone": p.get("tone", store.DEFAULT_TONE), "video": scene_html.video_settings(p),
            "cast": [{**c, "voice_try": _sample(slug, pipeline.try_file(c["name"]))} for c in cast.members(p)],
            "voice_try": _sample(slug, "voice-try.wav"), "status": pipeline.status(slug, p),
            "final": f"/files/{slug}/final.mp4?v={int(final.stat().st_mtime)}" if final.exists() else None,
            "music": music.name if music else None}


@app.put("/api/projects/{slug}")
def put_project(slug: str, body: dict):
    """Save edits from the page. Scenes are matched by id; the page can reorder them but never sets
    the step fingerprints, which only the pipeline writes."""
    _project(slug)

    def fn(p):
        for k in ("title", "idea", "audience", "minutes", "language", "style", "tone", "music_volume"):
            if k in body:
                p[k] = body[k]
        if "video" in body:
            p["video"] = scene_html.video_settings({"video": {**p.get("video", {}), **body["video"]}})
        if "voice" in body:
            p["voice"] = {**p["voice"], **{k: body["voice"][k] for k in store.DEFAULT_VOICE if k in body["voice"]}}
        if "cast" in body:
            p["cast"] = cast.clean(body["cast"])
        if "storyline" in body:
            sl = body["storyline"]
            p["storyline"] = {"logline": str(sl.get("logline", "")),
                              "beats": [{"title": str(b.get("title", "")), "summary": str(b.get("summary", ""))}
                                        for b in sl.get("beats", [])]}
        if "scenes" in body:
            old = {s["id"]: s for s in p["scenes"]}
            new = []
            for incoming in body["scenes"]:
                s = old.get(incoming.get("id"))
                if s is None:
                    continue
                for k in store.SCENE_FIELDS:
                    if k in incoming:
                        s[k] = str(incoming[k])
                if incoming.get("motion") in ("",) + scene_html.SCENE_MOTIONS:
                    s["motion"] = incoming["motion"]
                    s.pop("animate", None)      # the older 🎞 Animate switch, now part of motion
                if isinstance(incoming.get("style"), str):   # the scene's own picture look; "" = the video's
                    s["style"] = incoming["style"].strip()[:500]
                if incoming.get("picture_mode") in ("ai", "upload", "none"):
                    if incoming["picture_mode"] != "upload" or s.get("upload_id"):
                        s["picture_mode"] = incoming["picture_mode"]
                new.append(s)
            p["scenes"] = new
    store.update(slug, fn)
    return get_project(slug)


@app.delete("/api/projects/{slug}")
def delete_project(slug: str):
    _project(slug)
    store.delete(slug)
    return {"ok": True}


@app.post("/api/projects/{slug}/scenes")
def add_scene(slug: str, body: dict):
    def fn(p):
        sc = store.new_scene(p, {"title": "New scene", "narration": "", "picture": "", "onscreen": ""})
        after = body.get("after")
        idx = next((i + 1 for i, s in enumerate(p["scenes"]) if s["id"] == after), len(p["scenes"]))
        p["scenes"].insert(idx, sc)
        return sc["id"]
    return {"id": store.update(slug, fn)}


@app.delete("/api/projects/{slug}/scenes/{sid}")
def delete_scene(slug: str, sid: str):
    def fn(p):
        p["scenes"] = [s for s in p["scenes"] if s["id"] != sid]
    store.update(slug, fn)
    return {"ok": True}


@app.post("/api/projects/{slug}/scenes/{sid}/undo")
def undo_scene(slug: str, sid: str):
    def fn(p):
        s = store.find_scene(p, sid)
        if s.get("_undo"):
            current = {k: s[k] for k in store.SCENE_FIELDS}
            s.update(s["_undo"])
            s["_undo"] = current
    store.update(slug, fn)
    return {"ok": True}


@app.post("/api/projects/{slug}/scenes/{sid}/retake")
def retake(slug: str, sid: str, body: dict):
    """A new take: the same words with a different seed, so the voice or the picture comes out differently."""
    field = {"voice": "voice_seed", "picture": "picture_seed"}.get(body.get("what"))
    if not field:
        raise HTTPException(400, "what must be voice or picture")

    def fn(p):
        s = store.find_scene(p, sid)
        s[field] = int(s.get(field) or (3 if field == "voice_seed" else 1)) + 1
    store.update(slug, fn)
    return jobs.enqueue("voice" if field == "voice_seed" else "picture", slug, scene=sid)


@app.post("/api/projects/{slug}/scenes/{sid}/upload")
async def upload_picture(slug: str, sid: str, file: UploadFile = File(...)):
    data = await file.read()
    if not data[:8].startswith(b"\x89PNG") and not data[:3] == b"\xff\xd8\xff":
        raise HTTPException(400, "Pictures must be PNG or JPEG.")
    d = store.scene_dir(slug, sid)
    tmp = d / "upload.tmp"
    tmp.write_bytes(data)
    pipeline.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(tmp), str(d / "picture.png")])
    tmp.unlink()

    def fn(p):
        s = store.find_scene(p, sid)
        s["picture_mode"] = "upload"
        s["upload_id"] = hashlib.sha256(data).hexdigest()[:16]
        s.setdefault("_done", {})["picture"] = pipeline.picture_key(p, s)
    store.update(slug, fn)
    return {"ok": True}


@app.post("/api/projects/{slug}/music")
async def upload_music(slug: str, file: UploadFile = File(...)):
    ext = Path(file.filename or "").suffix.lower()
    if ext not in (".mp3", ".m4a", ".wav"):
        raise HTTPException(400, "Music must be an .mp3, .m4a or .wav file.")
    root = store.project_dir(slug)
    for old in root.glob("music.*"):
        old.unlink()
    (root / f"music{ext}").write_bytes(await file.read())
    return {"ok": True}


@app.delete("/api/projects/{slug}/music")
def delete_music(slug: str):
    for old in store.project_dir(slug).glob("music.*"):
        old.unlink()
    return {"ok": True}


@app.post("/api/projects/{slug}/jobs")
def start_job(slug: str, body: JobRequest):
    _project(slug)
    if body.kind == "edit_scene" and not body.instruction.strip():
        raise HTTPException(400, "Say what to change.")
    try:
        return jobs.enqueue(body.kind, slug, scene=body.scene, instruction=body.instruction.strip())
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.get("/api/jobs")
def list_jobs(project: str | None = None):
    return jobs.listing(project)


@app.delete("/api/jobs/{jid}")
def cancel_job(jid: int):
    return {"cancelled": jobs.cancel(jid)}


@app.get("/files/{slug}/{path:path}")
def files(slug: str, path: str):
    root = store.project_dir(slug)
    f = (root / path).resolve()
    if not f.is_relative_to(root) or f.suffix not in SERVED or not f.is_file():
        raise HTTPException(404)
    return FileResponse(f, headers={"Cache-Control": "no-cache"})


app.mount("/", StaticFiles(directory=STATIC, html=True), name="static")
