"""One job at a time, in order.

The writing model, the voice model and the picture model each need several GB of memory. Running
them together on a laptop makes everything crawl or crash, so every job waits its turn in one queue.
"""
import itertools
import queue
import threading
import time
import traceback

from . import pipeline

KINDS = {
    "storyline": lambda j: pipeline.do_storyline(j["project"], j, j.get("instruction", "")),
    "script": lambda j: pipeline.do_script(j["project"], j),
    "edit_scene": lambda j: pipeline.do_edit_scene(j["project"], j["scene"], j["instruction"], j),
    "voice": lambda j: pipeline.do_voice(j["project"], j["scene"], j, force=True),
    "picture": lambda j: pipeline.do_picture(j["project"], j["scene"], j, force=True),
    "animate": lambda j: pipeline.do_animate(j["project"], j["scene"], j, force=True),
    "render": lambda j: pipeline.do_render(j["project"], j["scene"], j, force=True),
    "final": lambda j: pipeline.do_final(j["project"], j),
    "make_all": lambda j: pipeline.do_make_all(j["project"], j),
    "try_voice": lambda j: pipeline.do_try_voice(j["project"], j, j.get("instruction", "")),   # instruction: who
    "restyle_pictures": lambda j: pipeline.do_restyle_pictures(j["project"], j),
}

LABELS = {
    "storyline": "Write the storyline", "script": "Write the script", "edit_scene": "Change a scene",
    "voice": "Record voice", "picture": "Paint picture", "animate": "Animate picture", "render": "Render scene",
    "final": "Build final video", "make_all": "Make everything", "try_voice": "Try the voice", "restyle_pictures": "Rewrite pictures for the style",
}

_jobs: dict = {}
_queue: queue.Queue = queue.Queue()
_ids = itertools.count(1)
_lock = threading.Lock()


def _same_work(job: dict, kind: str, project: str, params: dict) -> bool:
    return (job["kind"] == kind and job["project"] == project
            and job.get("scene") == params.get("scene") and job.get("instruction", "") == params.get("instruction", ""))


def enqueue(kind: str, project: str, **params) -> dict:
    """Queue a job. If the exact same job is already queued or running, return that one instead:
    a double-click must not stack up identical runs that overwrite each other."""
    if kind not in KINDS:
        raise ValueError(f"unknown job: {kind}")
    with _lock:
        for old in _jobs.values():
            if old["status"] in ("queued", "running") and _same_work(old, kind, project, params):
                return {**old, "already": True}
        job = {"id": next(_ids), "kind": kind, "label": LABELS[kind], "project": project, **params,
               "status": "queued", "log": [], "error": "", "created": time.time(), "started": None, "ended": None}
        _jobs[job["id"]] = job
    _queue.put(job["id"])
    return job


def cancel(jid: int) -> bool:
    with _lock:
        job = _jobs.get(jid)
        if job and job["status"] == "queued":
            job["status"] = "cancelled"
            return True
    return False


def listing(project: str | None = None) -> list:
    with _lock:
        jobs = [j for j in _jobs.values() if project is None or j["project"] == project]
    return sorted(jobs, key=lambda j: j["id"], reverse=True)[:30]


def _worker():
    while True:
        jid = _queue.get()
        job = _jobs[jid]
        if job["status"] == "cancelled":
            continue
        job["status"], job["started"] = "running", time.time()
        try:
            KINDS[job["kind"]](job)
            job["status"] = "done"
        except Exception as e:
            job["status"], job["error"] = "failed", str(e)
            job["log"].append("❌ " + str(e))
            traceback.print_exc()
        job["ended"] = time.time()


threading.Thread(target=_worker, daemon=True, name="storyreel-worker").start()
