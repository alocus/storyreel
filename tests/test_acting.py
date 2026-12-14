from app import acting, llm, pipeline, scene_html, store

INFO = {"width": 1344, "height": 768, "pieces": [{"file": "p1.png", "box": [0.2, 0.26, 0.2, 0.65]},
                                                 {"file": "p2.png", "box": [0.55, 0.25, 0.3, 0.6]}]}
LINES = ["The frisbee lands in Casey's hair,", "causing both to burst into laughter.", "They start a playful chase,"]


def test_check_keeps_only_sensible_moves():
    raw = [{"line": 1, "word": "lands", "who": "p2", "move": "squash"},
           {"line": 1, "word": "hair", "who": "p1", "move": "hop"},        # a second move for line 1
           {"line": 2, "word": "giggle", "who": "all", "move": "wiggle"},  # a word that isn't in the line
           {"line": 3, "word": "chase", "who": "p7", "move": "hop"},       # no such subject
           {"line": 9, "word": "x", "who": "p1", "move": "hop"},           # no such line
           {"line": 3, "word": "chase", "who": "p1", "move": "fly"}]       # no such move
    assert acting.check(raw, LINES, 2) == [
        {"line": 1, "word": "lands", "who": "p2", "move": "squash"},
        {"line": 2, "word": "causing", "who": "all", "move": "wiggle"}]
    assert acting.check("nonsense", LINES, 2) == []


def test_word_offset_finds_the_word_in_english_and_chinese():
    assert acting.word_offset("The frisbee lands in hair,", "lands") == 12 / 26
    assert acting.word_offset("The frisbee lands", "LANDS!") == 12 / 17
    assert acting.word_offset("They start running", "run") == 11 / 18     # part of a word
    assert acting.word_offset("金獅子變成了金子", "金子") == 6 / 8
    assert acting.word_offset("hello", "bye") is None


def test_a_move_said_before_a_subject_comes_to_life_becomes_how_it_does():
    plan = [{"line": 1, "word": "lands", "who": "p2", "move": "squash"},
            {"line": 2, "word": "burst", "who": "all", "move": "wiggle"}]
    beats = acting.timed(plan, LINES, [(0.4, 2.5), (2.9, 2.5), (5.4, 2.0)], 2, 10, 2.0)
    assert (2.0, 1, "hop") in beats and (2.15, 2, "squash") in beats
    wiggles = [b for b in beats if b[2] == "wiggle"]   # "all": one after the other
    assert [n for _, n, _ in wiggles] == [1, 2] and round(wiggles[1][0] - wiggles[0][0], 3) == 0.08


def test_moves_never_overlap_and_stop_before_the_end():
    plan = [{"line": i + 1, "word": LINES[i].split()[0], "who": "p1", "move": "bounce"} for i in range(3)]
    beats = acting.timed(plan, LINES, [(2.8, 0.3), (3.1, 0.3), (3.4, 5.0)], 1, 6.0, 2.0)
    ends = [(t, t + acting.length(m)) for t, _, m in beats]
    assert all(a[1] <= b[0] for a, b in zip(ends, ends[1:]))
    assert all(t + acting.length(m) <= 6.0 - acting.LAST + 0.6 for t, _, m in beats)


def test_standard_plan_moves_everyone_in_turn():
    plan = acting.standard(LINES, 2)
    assert [m["who"] for m in plan] == ["p1", "p2", "p1"]
    assert all(m["move"] in acting.MOVES for m in plan)
    assert acting.check(plan, LINES, 2) == plan


def test_acted_page_puts_the_subjects_on_the_plate():
    scene = {"title": "Chase", "narration": " ".join(LINES), "onscreen": ""}
    plan = [{"line": 2, "word": "burst", "who": "all", "move": "wiggle"}]
    page = scene_html.build(scene, 0, 8.0, True, True, {"motion": "acted", "captions": "paper", "transition": "fade"},
                            line=True, acting={"info": INFO, "plan": plan})
    assert 'src="assets/plate.png"' in page and 'src="assets/p2.png"' in page
    assert 'id="pc1" style="left:20.000%;top:26.000%' in page
    assert "assets/picture.png" not in page   # the plate replaces the picture, so nothing shows twice
    assert page.count('"rotation": -5') == 2  # both wiggle
    assert 'class="anim"' in page             # the paper look of the simple animation


def test_acted_without_pieces_is_the_simple_animation():
    scene = {"title": "Night", "narration": "Stars.", "onscreen": ""}
    page = scene_html.build(scene, 0, 2.0, True, True, {"motion": "acted", "captions": "paper", "transition": "fade"})
    assert '<img id="bg" src="assets/picture.png"' in page and "plate.png" not in page and 'class="anim"' in page


def test_stage_box_covers_the_frame():
    assert acting.stage_box(INFO, 1920, 1080) == (-0.0, -8.57, 1920.0, 1097.14)


def make(projects, motion="acted"):
    slug = store.create("Test", "an idea", "teens", 2, "en")

    def fn(p):
        p["video"]["motion"] = motion
        p["scenes"] = [store.new_scene(p, {"title": "A", "narration": " ".join(LINES), "picture": "two kids", "onscreen": ""})]
    store.update(slug, fn)
    p = store.load(slug)
    s = p["scenes"][0]
    (store.scene_dir(slug, s["id"]) / "picture.png").write_bytes(b"png")
    store.update(slug, lambda p: p["scenes"][0].setdefault("_done", {}).update(picture=pipeline.picture_key(p, p["scenes"][0])))
    return slug, s["id"]


def test_helper_plan_is_kept_and_marked_done(projects, monkeypatch):
    slug, sid = make(projects)
    monkeypatch.setattr(acting, "cut", lambda pic, out: (out.mkdir(parents=True, exist_ok=True), INFO)[1])
    monkeypatch.setattr(llm, "plan_acting", lambda s, lines, pieces, speakers=None: [{"line": 1, "word": "lands", "who": "p2", "move": "squash"}])
    pipeline.do_act(slug, sid)
    s = store.find_scene(store.load(slug), sid)
    assert s["_acting"]["plan"][0]["move"] == "squash" and s["_done"]["act"] == pipeline.act_key(store.load(slug), s)


def test_without_the_helper_a_standard_plan_is_used_and_asked_again_later(projects, monkeypatch):
    slug, sid = make(projects)
    monkeypatch.setattr(acting, "cut", lambda pic, out: (out.mkdir(parents=True, exist_ok=True), INFO)[1])

    def down(*a):
        raise llm.LLMError("Can't reach Ollama.")
    monkeypatch.setattr(llm, "plan_acting", down)
    pipeline.do_act(slug, sid)
    p = store.load(slug)
    s = store.find_scene(p, sid)
    assert len(s["_acting"]["plan"]) == len(LINES) and "act" not in s["_done"]
    before = pipeline.render_key(p, s)
    cuts = []
    monkeypatch.setattr(acting, "cut", lambda pic, out: cuts.append(1) or INFO)
    monkeypatch.setattr(llm, "plan_acting", lambda s, lines, pieces, speakers=None: [{"line": 2, "word": "burst", "who": "all", "move": "wiggle"}])
    pipeline.do_act(slug, sid)
    p = store.load(slug)
    s = store.find_scene(p, sid)
    assert s["_acting"]["plan"][0]["move"] == "wiggle" and s["_done"]["act"]
    assert pipeline.render_key(p, s) != before   # the helper's plan re-renders the scene
    assert cuts == []                            # the picture didn't change, so it isn't cut again


def test_nothing_to_cut_out_falls_back_quietly(projects, monkeypatch):
    slug, sid = make(projects)
    monkeypatch.setattr(acting, "cut", lambda pic, out: None)
    monkeypatch.setattr(llm, "plan_acting", lambda *a: (_ for _ in ()).throw(AssertionError("not asked")))
    pipeline.do_act(slug, sid)
    s = store.find_scene(store.load(slug), sid)
    assert s["_acting"]["info"] is None and s["_done"]["act"]


def test_only_acted_scenes_are_cut_out(projects, monkeypatch):
    slug, sid = make(projects, motion="animated")
    monkeypatch.setattr(acting, "cut", lambda pic, out: (_ for _ in ()).throw(AssertionError("not cut")))
    pipeline.do_act(slug, sid)
    assert "_acting" not in store.find_scene(store.load(slug), sid)


def test_other_motions_keep_their_render_keys(projects):
    slug, sid = make(projects, motion="gentle")
    p = store.load(slug)
    s = p["scenes"][0]
    key = pipeline.render_key(p, s)
    s["_acting"] = {"plan": [{"line": 1}]}
    assert pipeline.render_key(p, s) == key
