from app import pipeline, store


def make(projects):
    slug = store.create("Test", "an idea", "teens", 2, "en")

    def fn(p):
        p["scenes"] = [store.new_scene(p, {"title": "A", "narration": "Hello there.", "picture": "a cat", "onscreen": ""}),
                       store.new_scene(p, {"title": "B", "narration": "Bye now.", "picture": "a dog", "onscreen": ""})]
    store.update(slug, fn)
    return slug


def test_new_project_starts_with_nothing_done(projects):
    slug = make(projects)
    st = pipeline.status(slug, store.load(slug))
    assert [s["voice"] for s in st] == ["todo", "todo"]
    assert [s["render"] for s in st] == ["todo", "todo"]


def test_changing_words_makes_only_that_scene_out_of_date(projects):
    slug = make(projects)
    p = store.load(slug)
    for i, s in enumerate(p["scenes"]):
        d = store.scene_dir(slug, s["id"])
        for f in ("voice.wav", "picture.png", "scene.mp4"):
            (d / f).write_bytes(b"x")
        s["_done"] = {"voice": pipeline.voice_key(p, s), "picture": pipeline.picture_key(p, s),
                      "render": pipeline.render_key(p, s)}
    store.save(slug, p)
    assert {x["voice"] for x in pipeline.status(slug, p)} == {"ok"}

    p["scenes"][0]["narration"] = "Hello again."
    st = pipeline.status(slug, p)
    assert (st[0]["voice"], st[0]["picture"], st[0]["render"]) == ("todo", "ok", "todo")
    assert (st[1]["voice"], st[1]["render"]) == ("ok", "ok")


def test_changing_the_style_redoes_every_picture(projects):
    slug = make(projects)
    p = store.load(slug)
    before = [pipeline.picture_key(p, s) for s in p["scenes"]]
    p["style"] = "pencil sketch"
    assert all(a != pipeline.picture_key(p, s) for a, s in zip(before, p["scenes"]))


def test_deleting_or_moving_a_scene_keeps_the_others_rendered(projects):
    slug = make(projects)
    p = store.load(slug)
    keys = {s["id"]: pipeline.render_key(p, s) for s in p["scenes"]}
    p["scenes"].insert(0, store.new_scene(p, {"title": "New", "narration": "First!"}))
    p["scenes"].reverse()
    p["scenes"] = [s for s in p["scenes"] if s["id"] != "s001"]
    assert pipeline.render_key(p, store.find_scene(p, "s002")) == keys["s002"]


def test_changing_the_video_style_rerenders_but_keeps_voices(projects):
    slug = make(projects)
    p = store.load(slug)
    s = p["scenes"][0]
    voice_before, render_before = pipeline.voice_key(p, s), pipeline.render_key(p, s)
    p["video"] = {"motion": "still", "captions": "bold", "transition": "cut"}
    assert pipeline.voice_key(p, s) == voice_before
    assert pipeline.render_key(p, s) != render_before


def test_scene_ids_are_never_reused(projects):
    slug = make(projects)

    def fn(p):
        p["scenes"].pop()
        p["scenes"].append(store.new_scene(p, {}))
    store.update(slug, fn)
    assert [s["id"] for s in store.load(slug)["scenes"]] == ["s001", "s003"]


def test_a_scene_can_have_its_own_look(projects):
    slug = make(projects)
    p = store.load(slug)
    a, b = p["scenes"]
    before = (pipeline.picture_key(p, a), pipeline.render_key(p, a), pipeline.picture_key(p, b))
    a["style"] = ""                                  # "same as the video": nothing changes, nothing is redone
    assert pipeline.picture_key(p, a) == before[0] and pipeline.render_key(p, a) == before[1]
    a["style"] = "flat gold drawing on cream paper"
    assert pipeline.scene_style(p, a) == "flat gold drawing on cream paper"
    assert pipeline.picture_key(p, a) != before[0] and pipeline.picture_key(p, b) == before[2]
    p["style"] = "pencil sketch"                     # the video's look changes the other scene, not this one
    assert pipeline.scene_style(p, a) == "flat gold drawing on cream paper" and pipeline.scene_style(p, b) == "pencil sketch"
