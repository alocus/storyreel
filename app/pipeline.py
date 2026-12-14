"""The steps that make a video, one scene at a time, then the whole thing.

  voice    narration text  → scenes/<id>/voice.wav      (VoiceStudio), then a listen-back check
  picture  picture prompt  → scenes/<id>/picture.png    (Draw Things), unless you uploaded your own
  animate  picture → scenes/<id>/clip.mp4              (Draw Things, a video model; only scenes whose motion is AI video)
  act      picture → scenes/<id>/pieces/, then a plan of who moves on which word  (the Mac's subject cut-out, then
           Ollama; only scenes whose motion is the acted-out animation. See app/acting.py)
  render   voice + picture (or clip) → scenes/<id>/scene.mp4  (HyperFrames)
  final    every scene.mp4 → final.mp4                  (ffmpeg: join, add music, even out the volume)

Each step remembers a fingerprint of what it used (scene["_done"]). A step whose fingerprint still
matches is skipped, so changing one scene's words redoes only that scene's voice and render.
"""
import json
import shutil
import subprocess
from pathlib import Path

from . import acting, cast, llm, pictures, scene_html, store, voice
from .config import GSAP, HYPERFRAMES, WIDTH, HEIGHT, settings

LAYOUT_VERSION = 2
ANIMATION_VERSION = 2   # in the render key of simple-animation scenes only: 2 = drawn the Golden Lion way
SILENT_SCENE = 3.0


def log(job, msg):
    if job is not None:
        job["log"].append(msg)


# ---------- fingerprints: what each step depends on ----------

def speakers(p: dict, s: dict) -> list:
    """The scene's turns, [(who, text)], or [] if only the narrator speaks (then it's recorded in one take,
    as before the cast existed)."""
    turns = cast.lines(s["narration"], cast.names(p))
    return turns if any(who != cast.NARRATOR for who, _ in turns) else []


def voice_key(p: dict, s: dict) -> str:
    # the voices of the speakers who talk in this scene, only when a character does: a scene with only the
    # narrator keeps its old key (no re-recording), and changing a character's voice re-records only their scenes
    turns = speakers(p, s)
    who = sorted({w for w, _ in turns})
    extra = [("cast", [(w, voice.character_settings(p, w)) for w in who])] if turns else []
    return store.fingerprint("voice", s["narration"].strip(), voice.voice_settings(p), s.get("voice_seed"), *extra)


def scene_style(p: dict, s: dict) -> str:
    """The picture look for this scene: its own (the Look row on its card) or, if it has none, the video's."""
    return (s.get("style") or "").strip() or p["style"].strip()


def picture_key(p: dict, s: dict) -> str:
    if s.get("picture_mode") == "upload":
        return store.fingerprint("upload", s.get("upload_id"))
    if s.get("picture_mode") == "none":
        return store.fingerprint("none")
    return store.fingerprint("ai", s["picture"].strip(), scene_style(p, s), s.get("picture_seed", 1))


def own_motion(s: dict) -> str:
    """The scene's own Motion choice: "" (same as the video), "camera", "animated" or "ai".
    (Older scenes marked with the 🎞 Animate switch count as "ai".)"""
    m = s.get("motion") or ("ai" if s.get("animate") else "")
    return m if m in scene_html.SCENE_MOTIONS else ""


def scene_motion(p: dict, s: dict) -> str:
    """How this scene actually moves: a camera move (gentle, lively, still), "animated" or "ai".
    AI video needs a picture painted by the illustrator; an uploaded picture or a title card gets the simple
    animation instead."""
    m = scene_html.scene_motion(scene_html.video_settings(p)["motion"], own_motion(s))
    if m == "ai" and s.get("picture_mode", "ai") != "ai":
        return "animated"
    return m


def animates(p: dict, s: dict) -> bool:
    return scene_motion(p, s) == "ai"


def animate_key(p: dict, s: dict) -> str:
    return store.fingerprint("animate", picture_key(p, s), s["picture"].strip(), settings()["video_model"].strip())


def variant(s: dict) -> int:
    """Which way a scene's camera moves. Taken from its id, never its position, so adding, deleting or
    moving a scene leaves every other scene's render up to date (pinned by tests/test_pipeline.py)."""
    return int(s["id"][1:]) % 4


def acts(p: dict, s: dict) -> bool:
    return scene_motion(p, s) == "acted" and s.get("picture_mode") != "none"


def act_key(p: dict, s: dict) -> str:
    """What the acted-out plan depends on: the narration and the picture (the subjects cut out of it)."""
    # with characters, also how the lines split by speaker: adding a character re-splits them, and an old plan's
    # line numbers would point at the wrong lines (only then, so narrator-only scenes keep their keys)
    split = [scene_html.spoken_groups(s["narration"], cast.names(p))] if speakers(p, s) else []
    return store.fingerprint("act", acting.VERSION, s["narration"].strip(), picture_key(p, s), *split)


def render_key(p: dict, s: dict) -> str:
    # extras only when used, so scenes with no motion of their own keep their old keys (no re-render for everyone)
    own = [own_motion(s)] if own_motion(s) else []
    clip = [animate_key(p, s)] if animates(p, s) else []
    drawn = [("animation", ANIMATION_VERSION)] if scene_motion(p, s) in ("animated", "acted") else []
    # the plan itself, so a plan the writing helper makes later (after a standard one) re-renders the scene
    acted = [("acting", acting.VERSION, (s.get("_acting") or {}).get("plan"))] if acts(p, s) else []
    return store.fingerprint("render", LAYOUT_VERSION, voice_key(p, s), picture_key(p, s),
                             s["title"], s["onscreen"], variant(s),
                             scene_html.video_settings(p), *own, *clip, *drawn, *acted)


def status(slug: str, p: dict) -> list:
    """For each scene: is each step done and still up to date?"""
    out = []
    for s in p["scenes"]:
        d = store.project_dir(slug) / "scenes" / s["id"]
        done = s.get("_done", {})
        out.append({
            "id": s["id"],
            "voice": "ok" if done.get("voice") == voice_key(p, s) and (d / "voice.wav").exists() else "todo",
            "picture": ("none" if s.get("picture_mode") == "none" else
                        "ok" if done.get("picture") == picture_key(p, s) and (d / "picture.png").exists() else "todo"),
            "motion": scene_motion(p, s),
            "animate": ("" if not animates(p, s) else
                        "ok" if done.get("animate") == animate_key(p, s) and (d / "clip.mp4").exists() else "todo"),
            "render": "ok" if done.get("render") == render_key(p, s) and (d / "scene.mp4").exists() else "todo",
            "check": s.get("_check"),
            "seconds": s.get("_seconds"),
        })
    return out


def _mark(slug: str, sid: str, step: str, key: str, **extra) -> None:
    def fn(p):
        s = store.find_scene(p, sid)
        s.setdefault("_done", {})[step] = key
        s.update(extra)
    store.update(slug, fn)


# ---------- the steps ----------

def do_voice(slug: str, sid: str, job=None, force=False) -> None:
    p = store.load(slug)
    s = store.find_scene(p, sid)
    key = voice_key(p, s)
    d = store.scene_dir(slug, sid)
    if not force and s.get("_done", {}).get("voice") == key and (d / "voice.wav").exists():
        return
    v = voice.voice_settings(p)
    text = s["narration"].strip()
    if not text:
        voice.write_silence(d / "voice.wav", SILENT_SCENE)
        _mark(slug, sid, "voice", key, _seconds=SILENT_SCENE, _check=None, _lines=None)
        return
    log(job, f"🎙  recording {sid}: {s['title']}")
    turns = speakers(p, s)
    timing = None
    if turns:
        seconds, timing = _record_turns(p, s, turns, d, job)
        text = " ".join(t for _, t in turns)
    else:
        seconds = voice.speak(text, v, d / "voice.wav", seed=s.get("voice_seed"))
    check = None
    try:
        heard = voice.listen(d / "voice.wav", v["language"])
        score = round(voice.similarity(text, heard), 2)
        check = {"ok": score >= voice.CHECK_THRESHOLD, "score": score, "heard": heard}
        if not check["ok"]:
            log(job, f"   ⚠ {sid} may be misread ({score}): heard “{heard}”")
    except Exception as e:  # the listen-back check is a helper; a failure never loses the recording
        log(job, f"   (couldn't check {sid}: {e})")
    _mark(slug, sid, "voice", key, _seconds=round(seconds, 3), _check=check, _lines=timing)


def _record_turns(p: dict, s: dict, turns: list, d: Path, job=None) -> tuple:
    """Record each speaker's turn in their own voice and join them, with a short pause between speakers.
    A 🔁 New take changes every speaker's take. Returns (seconds, [{"who", "text", "start", "seconds"}])."""
    v = voice.voice_settings(p)
    bump = int(s["voice_seed"]) - v["seed"] if s.get("voice_seed") is not None else 0
    takes = []
    for i, (who, text) in enumerate(turns):
        sv = voice.character_settings(p, who)
        log(job, f"   {who or 'narrator'}: “{text[:60]}{'…' if len(text) > 60 else ''}”")
        take = d / f"turn-{i}.wav"
        voice.speak(text, sv, take, seed=sv["seed"] + bump)
        takes.append(take)
    times = voice.join(takes, d / "voice.wav", cast.GAP)
    for t in d.glob("turn-*.wav"):
        t.unlink()
    timing = [{"who": who, "text": text, "start": start, "seconds": sec}
              for (who, text), (start, sec) in zip(turns, times)]
    return voice.duration(d / "voice.wav"), timing


def do_picture(slug: str, sid: str, job=None, force=False) -> None:
    p = store.load(slug)
    s = store.find_scene(p, sid)
    if s.get("picture_mode") in ("upload", "none"):
        _mark(slug, sid, "picture", picture_key(p, s))
        return
    key = picture_key(p, s)
    d = store.scene_dir(slug, sid)
    if not force and s.get("_done", {}).get("picture") == key and (d / "picture.png").exists():
        return
    if not s["picture"].strip():
        raise pictures.PictureError(f"Scene {sid} has no picture description. Write one, upload a picture, "
                                    "or choose 'no picture'.")
    log(job, f"🎨 painting {sid}: {s['title']}")
    llm.unload()
    voice.release()
    pictures.draw(s["picture"], scene_style(p, s), s.get("picture_seed", 1), d / "picture.png")
    _mark(slug, sid, "picture", key)


def do_animate(slug: str, sid: str, job=None, force=False) -> None:
    """Make the short moving clip for one scene from its picture (only if the scene is marked Animate)."""
    p = store.load(slug)
    s = store.find_scene(p, sid)
    if not animates(p, s):
        return
    if not settings()["video_model"].strip():
        raise pictures.PictureError("AI video needs a video model: pick one in ⚙ Settings → Video model.")
    key = animate_key(p, s)
    d = store.scene_dir(slug, sid)
    if not force and s.get("_done", {}).get("animate") == key and (d / "clip.mp4").exists():
        return
    if s.get("_done", {}).get("picture") != picture_key(p, s) or not (d / "picture.png").exists():
        do_picture(slug, sid, job)
        p = store.load(slug)
        s = store.find_scene(p, sid)
    log(job, f"🎞 animating {sid}: {s['title']} (this takes minutes)")
    llm.unload()
    voice.release()
    pictures.animate(d / "picture.png", pictures.motion_prompt(s["picture"].strip() or s["title"], scene_style(p, s)),
                     s.get("picture_seed", 1), d / "clip.mp4")
    _mark(slug, sid, "animate", key)


def do_act(slug: str, sid: str, job=None, force=False) -> bool:
    """For the acted-out animation: cut the subjects out of the picture, then ask the writing helper who moves
    on which word (only scenes whose motion is the acted-out animation). If the helper can't be reached the
    scene gets a standard plan now, and the helper is asked again next time.
    Returns True if it asked the helper (whose model is then still in memory)."""
    p = store.load(slug)
    s = store.find_scene(p, sid)
    if not acts(p, s):
        return False
    d = store.scene_dir(slug, sid)
    key = act_key(p, s)
    current = s.get("_acting") or {}
    if not force and s.get("_done", {}).get("act") == key and current.get("key") == key:
        return False
    if s.get("_done", {}).get("picture") != picture_key(p, s) or not (d / "picture.png").exists():
        do_picture(slug, sid, job)
        p = store.load(slug)
        s = store.find_scene(p, sid)
    info = current.get("info") if current.get("cut") == picture_key(p, s) and (d / "pieces").exists() else None
    if info is None or force:
        info = acting.cut(d / "picture.png", d / "pieces")
    if not info:
        log(job, f"🎭 {sid}: nothing in the picture to cut out, so it gets the simple animation")
        _mark(slug, sid, "act", key, _acting={"key": key, "cut": picture_key(p, s), "info": None, "plan": None})
        return False
    said = scene_html.spoken_groups(s["narration"], cast.names(p))
    lines = [g for _, g in said] or [s["title"] or "…"]
    count = len(info["pieces"])
    by, retry = "helper", False
    try:
        plan = llm.plan_acting(s, lines, info["pieces"], [w for w, _ in said] if said else None)
    except Exception as e:   # the helper is a nice-to-have here: a standard plan still moves the scene
        plan, by, retry = [], f"standard plan (the writing helper couldn't: {e})", True
    if not plan:
        plan = acting.standard(lines, count)
        by = by if retry else "standard plan (the writing helper's had no usable moves)"
    names = acting.describe(info["pieces"])
    log(job, f"🎭 {sid}: {count} to move ({'; '.join(names)}), {len(plan)} moves, "
             f"planned by {'the writing helper' if by == 'helper' else 'a ' + by}")
    extra = {"_acting": {"key": key, "cut": picture_key(p, s), "info": info, "plan": plan, "by": by}}
    if not retry:
        _mark(slug, sid, "act", key, **extra)
    else:   # saved, but not marked done: the helper is asked again next time
        store.update(slug, lambda p: store.find_scene(p, sid).update(extra))
    return True


def do_render(slug: str, sid: str, job=None, force=False) -> None:
    p = store.load(slug)
    s = store.find_scene(p, sid)
    d = store.scene_dir(slug, sid)
    if acts(p, s):   # the plan is part of what's rendered, so it comes first
        if do_act(slug, sid, job):
            llm.unload()   # room for the renderer on a 16 GB Mac
        p = store.load(slug)
        s = store.find_scene(p, sid)
    key = render_key(p, s)
    if not force and s.get("_done", {}).get("render") == key and (d / "scene.mp4").exists():
        return
    if s.get("_done", {}).get("voice") != voice_key(p, s) or not (d / "voice.wav").exists():
        do_voice(slug, sid, job)
    if s.get("picture_mode", "ai") == "ai" and (
            s.get("_done", {}).get("picture") != picture_key(p, s) or not (d / "picture.png").exists()):
        do_picture(slug, sid, job)
    if animates(p, s):
        do_animate(slug, sid, job)
    p = store.load(slug)
    s = store.find_scene(p, sid)
    log(job, f"🎬 rendering {sid}: {s['title']}")
    build = d / "build"
    shutil.rmtree(build, ignore_errors=True)
    (build / "assets").mkdir(parents=True)
    shutil.copy(d / "voice.wav", build / "assets" / "voice.wav")
    shutil.copy(GSAP, build / "assets" / "gsap.min.js")
    has_picture = s.get("picture_mode") != "none" and (d / "picture.png").exists()
    has_clip = animates(p, s) and (d / "clip.mp4").exists()
    motion = scene_motion(p, s) if has_clip or scene_motion(p, s) != "ai" else "animated"
    if has_clip:
        shutil.copy(d / "clip.mp4", build / "assets" / "clip.mp4")
    elif has_picture:
        shutil.copy(d / "picture.png", build / "assets" / "picture.png")
    line = (motion in ("animated", "acted") and has_picture and not has_clip
            and pictures.outline(d / "picture.png", build / "assets" / "picture-line.png"))
    acted = s.get("_acting") or {}
    play = None
    if motion == "acted" and has_picture and acted.get("info") and acted.get("plan"):
        for f in [x["file"] for x in acted["info"]["pieces"]] + ["plate.png"]:
            shutil.copy(d / "pieces" / f, build / "assets" / f)
        play = {"info": acted["info"], "plan": acted["plan"]}
    seconds = voice.duration(d / "voice.wav")
    page = scene_html.build(s, variant(s), seconds, has_picture, bool(s["narration"].strip()),
                           {**scene_html.video_settings(p), "motion": motion}, clip=has_clip, line=line,
                           acting=play, turns=_turns_for_page(p, s))
    (build / "index.html").write_text(page, encoding="utf-8")
    (build / "hyperframes.json").write_text(json.dumps({"paths": {"assets": "assets"}}, indent=1))
    (build / "meta.json").write_text(json.dumps({"id": f"{slug}-{sid}", "name": f"{slug}-{sid}"}))
    run([str(HYPERFRAMES), "render", str(build), "-o", str(d / "scene.mp4"), "--crf", "20", "--quiet"], job)
    run(["ffmpeg", "-loglevel", "error", "-y", "-ss", str(min(1.5, seconds / 2 + 0.5)), "-i", str(d / "scene.mp4"),
         "-frames:v", "1", "-vf", "scale=480:-1", str(d / "poster.jpg")], job)
    _mark(slug, sid, "render", key)


def _turns_for_page(p: dict, s: dict) -> list | None:
    """The recorded turns, for captions timed to each speaker, with each speaker's number for its colour.
    None for a scene with only the narrator (or recorded before it had characters)."""
    rec = s.get("_lines")
    if not rec or not speakers(p, s):
        return None
    return [{**t, "n": cast.number(p, t["who"])} for t in rec]


def do_final(slug: str, job=None) -> None:
    p = store.load(slug)
    if not p["scenes"]:
        raise ValueError("This project has no scenes yet.")
    for s in p["scenes"]:
        do_render(slug, s["id"], job)
    p = store.load(slug)
    root = store.project_dir(slug)
    listing = root / "concat.txt"
    listing.write_text("".join(f"file '{root / 'scenes' / s['id'] / 'scene.mp4'}'\n" for s in p["scenes"]))
    joined = root / "joined.mp4"
    log(job, "🧵 stitching the scenes together")
    run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(listing),
         "-c", "copy", str(joined)], job)
    music = next(iter(sorted(root.glob("music.*"))), None)
    final = root / "final.mp4"
    log(job, "🔊 adding music and evening out the volume" if music else "🔊 evening out the volume")
    if music:
        vol = float(p.get("music_volume", 0.12))
        run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(joined), "-stream_loop", "-1", "-i", str(music),
             "-filter_complex",
             f"[1:a]volume={vol},afade=t=in:d=2[m];[0:a][m]amix=inputs=2:duration=first:dropout_transition=0,"
             f"loudnorm=I=-16:TP=-1.5:LRA=11[a]",
             "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
             "-movflags", "+faststart", str(final)], job)
    else:
        run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(joined), "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
             "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", str(final)], job)
    joined.unlink(missing_ok=True)
    listing.unlink(missing_ok=True)
    log(job, f"✅ done: {final.name} ({probe_seconds(final):.0f} seconds)")


def probe_seconds(path: Path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                         capture_output=True, text=True)
    try:
        return float(out.stdout.strip())
    except ValueError:
        return 0.0


def run(argv: list, job=None) -> None:
    r = subprocess.run(argv, capture_output=True, text=True)
    if r.returncode:
        tail = (r.stderr or r.stdout).strip().splitlines()[-12:]
        raise RuntimeError(f"{Path(argv[0]).name} failed:\n" + "\n".join(tail))


# ---------- writing steps (the language model) ----------

def do_storyline(slug: str, job=None, instruction: str = "") -> None:
    p = store.load(slug)
    log(job, "✍️  asking the writing helper for a storyline…" if not instruction else f"✍️  changing the storyline: {instruction}")
    out = llm.edit_storyline(p, instruction) if instruction else llm.write_storyline(p)

    def fn(p):
        p["title"] = out["title"] or p["title"]
        p["storyline"] = {"logline": out["logline"], "beats": out["beats"]}
    store.update(slug, fn)
    log(job, f"   {len(out['beats'])} parts: " + " · ".join(b["title"] for b in out["beats"]))


def do_script(slug: str, job=None) -> None:
    p = store.load(slug)
    beats = p["storyline"]["beats"]
    if not beats:
        raise ValueError("Write the storyline first (step 1).")
    written = []
    for i, b in enumerate(beats):
        log(job, f"✍️  writing part {i + 1} of {len(beats)}: {b['title']}")
        written.append(llm.write_scenes_for_beat(p, i))

    def fn(p):
        p["scenes"] = []
        for i, scenes in enumerate(written):
            for j, fields in enumerate(scenes):
                sc = store.new_scene(p, fields)
                sc["part"] = i
                p["scenes"].append(sc)
    store.update(slug, fn)
    shutil.rmtree(store.project_dir(slug) / "scenes", ignore_errors=True)
    log(job, f"   {sum(len(s) for s in written)} scenes written")


def do_edit_scene(slug: str, sid: str, instruction: str, job=None) -> None:
    p = store.load(slug)
    idx = next(i for i, x in enumerate(p["scenes"]) if x["id"] == sid)
    s = p["scenes"][idx]
    before = p["scenes"][idx - 1]["narration"] if idx > 0 else ""
    after = p["scenes"][idx + 1]["narration"] if idx + 1 < len(p["scenes"]) else ""
    log(job, f"✍️  changing {sid}: {instruction}")
    out = llm.edit_scene(p, s, before, after, instruction)

    def fn(p):
        sc = store.find_scene(p, sid)
        sc["_undo"] = {k: sc[k] for k in store.SCENE_FIELDS}
        sc.update(out)
    store.update(slug, fn)
    changed = [k for k in store.SCENE_FIELDS if out.get(k, "") != s.get(k, "")]
    log(job, "   changed: " + (", ".join(changed) if changed else "nothing"))


TRY_LINE = {"en": "Hi! This is how I'll sound as the narrator of your video.",
            "zh": "你好！我會用這個聲音為你的影片旁白。"}


TRY_CHARACTER = {"en": "Hi! I'm {name}. This is how I'll sound in your video.",
                 "zh": "你好！我是{name}。這是我在影片裡的聲音。"}


def do_try_voice(slug: str, job=None, who: str = "") -> None:
    """A short sample of one speaker's voice (the narrator, or the character named who):
    projects/<slug>/voice-try.wav. It says the first thing that speaker says in the script, if anything."""
    p = store.load(slug)
    who = who if who in cast.names(p) else cast.NARRATOR
    v = voice.character_settings(p, who)
    said = [t for s in p["scenes"] for w, t in cast.lines(s["narration"], cast.names(p)) if w == who]
    if said:
        text = said[0].split(".")[0].strip() + ("." if "." in said[0] else "")
    elif who:
        text = TRY_CHARACTER.get(v["language"], TRY_CHARACTER["en"]).format(name=who)
    else:
        text = TRY_LINE.get(v["language"], TRY_LINE["en"])
    log(job, f"🎙  trying {who or 'the narrator'}'s voice: “{text}”")
    voice.speak(text, v, store.project_dir(slug) / try_file(who))


def try_file(who: str) -> str:
    """Where a speaker's voice sample is kept: one file each, so each plays next to its own voice."""
    return "voice-try.wav" if not who else f"voice-try-{store.fingerprint(who)[:10]}.wav"


def do_restyle_pictures(slug: str, job=None) -> None:
    """Rewrite every illustrated scene's picture description to fit the current picture style."""
    p = store.load(slug)
    for s in p["scenes"]:
        if s.get("picture_mode", "ai") != "ai":
            continue
        log(job, f"✍️  rewriting the picture for {s['id']}: {s['title']}")
        new = llm.restyle_picture(p, s, scene_style(p, s))

        def fn(p, sid=s["id"], new=new):
            sc = store.find_scene(p, sid)
            sc["_undo"] = {k: sc[k] for k in store.SCENE_FIELDS}
            sc["picture"] = new
        store.update(slug, fn)
        log(job, f"   {new}")


def do_make_all(slug: str, job=None) -> None:
    """Every scene's voice, then every picture, then every render, then the final video.
    Grouped by step so each app loads its model once; each model is unloaded before the next one
    loads, because a 16 GB Mac can't hold the writing, voice and picture models together."""
    llm.unload()
    p = store.load(slug)
    for s in p["scenes"]:
        do_voice(slug, s["id"], job)
    voice.release()
    for s in store.load(slug)["scenes"]:
        do_picture(slug, s["id"], job)
    for s in store.load(slug)["scenes"]:
        do_animate(slug, s["id"], job)   # only scenes that move by AI video; does nothing for the rest
    for s in store.load(slug)["scenes"]:
        do_act(slug, s["id"], job)       # only scenes with the acted-out animation: the writing helper plans them
    llm.unload()
    for s in store.load(slug)["scenes"]:
        do_render(slug, s["id"], job)
    do_final(slug, job)
