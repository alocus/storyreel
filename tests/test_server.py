from fastapi.testclient import TestClient

from app import store
from app.server import app

client = TestClient(app)


def test_create_edit_and_reorder(projects):
    r = client.post("/api/projects", json={"title": "My Film", "idea": "cats", "minutes": 2})
    slug = r.json()["slug"]
    a = client.post(f"/api/projects/{slug}/scenes", json={}).json()["id"]
    b = client.post(f"/api/projects/{slug}/scenes", json={}).json()["id"]
    p = client.put(f"/api/projects/{slug}", json={"scenes": [
        {"id": b, "narration": "second"}, {"id": a, "narration": "first", "_done": {"render": "forged"}}]}).json()
    assert [s["id"] for s in p["scenes"]] == [b, a]
    assert p["scenes"][1]["narration"] == "first"
    assert p["scenes"][1]["_done"] == {}  # the page can never mark a step done


def test_project_names_cannot_escape_the_projects_folder(projects):
    assert client.get("/api/projects/..%2F..%2Fetc").status_code == 404
    assert client.get("/files/x/../../settings.json").status_code == 404


def test_upload_must_be_a_picture(projects):
    slug = store.create("Pics", "idea", "", 1, "en")
    sid = client.post(f"/api/projects/{slug}/scenes", json={}).json()["id"]
    r = client.post(f"/api/projects/{slug}/scenes/{sid}/upload", files={"file": ("x.png", b"not a picture")})
    assert r.status_code == 400


def test_edit_needs_an_instruction(projects):
    slug = store.create("Edit", "idea", "", 1, "en")
    r = client.post(f"/api/projects/{slug}/jobs", json={"kind": "edit_scene", "scene": "s001", "instruction": " "})
    assert r.status_code == 400


def test_same_job_twice_is_not_queued_twice(projects, monkeypatch):
    from threading import Event

    from app import jobs

    release = Event()
    monkeypatch.setitem(jobs.KINDS, "storyline", lambda j: release.wait(5))  # hold the worker busy
    slug = store.create("Dup", "idea", "", 1, "en")
    first = client.post(f"/api/projects/{slug}/jobs", json={"kind": "storyline"}).json()
    again = client.post(f"/api/projects/{slug}/jobs", json={"kind": "storyline"}).json()
    assert again["id"] == first["id"] and again["already"] is True
    release.set()


def test_scene_look_is_saved(projects):
    slug = client.post("/api/projects", json={"title": "Mix", "idea": "cats", "minutes": 2}).json()["slug"]
    a = client.post(f"/api/projects/{slug}/scenes", json={}).json()["id"]
    p = client.put(f"/api/projects/{slug}", json={"scenes": [{"id": a, "style": "  flat gold drawing  "}]}).json()
    assert p["scenes"][0]["style"] == "flat gold drawing"
    p = client.put(f"/api/projects/{slug}", json={"scenes": [{"id": a, "style": ""}]}).json()
    assert p["scenes"][0]["style"] == ""


def test_the_cast_is_saved_safely(projects):
    slug = client.post("/api/projects", json={"title": "Talk", "idea": "lions", "minutes": 1}).json()["slug"]
    assert client.get(f"/api/projects/{slug}").json()["cast"] == []
    p = client.put(f"/api/projects/{slug}", json={"cast": [
        {"name": "Learner:", "describe": "female, teenager", "seed": 11, "extra": "dropped"}, {"name": "learner"}]}).json()
    assert p["cast"] == [{"name": "Learner", "profile_id": "", "describe": "female, teenager", "seed": 11, "voice_try": None}]
    p = client.put(f"/api/projects/{slug}", json={"cast": p["cast"]}).json()   # the page sends it back as it got it
    assert store.load(slug)["cast"][0] == {"name": "Learner", "profile_id": "", "describe": "female, teenager", "seed": 11}
