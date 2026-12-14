import wave

from app import cast, llm, pipeline, scene_html, store, voice

DIALOGUE = "What is this?\nLearner: A lion.\nRight.\nWhat is it made of?\nlearner： Gold."


def test_lines_follow_the_names_in_the_cast():
    assert cast.lines(DIALOGUE, ["Learner"]) == [
        ("", "What is this?"), ("Learner", "A lion."), ("", "Right. What is it made of?"), ("Learner", "Gold.")]


def test_a_colon_in_ordinary_narration_is_not_a_speaker():
    text = "Remember: bees can't see red.\nHere's the thing: they dance."
    assert cast.lines(text, ["Casey"]) == [("", "Remember: bees can't see red. Here's the thing: they dance.")]
    assert not cast.has_characters(text, ["Casey"])
    assert not cast.has_characters("Casey: hi", [])        # no cast: nobody but the narrator


def test_narrator_can_be_named_and_chinese_lines_join_without_spaces():
    assert cast.lines("Narrator: Look.\nCasey: Wow!", ["Casey"]) == [("", "Look."), ("Casey", "Wow!")]
    assert cast.lines("小明：這是什麼？\n小明：獅子。", ["小明"]) == [("小明", "這是什麼？獅子。")]


def test_spoken_and_tagged_round_trip():
    turns = cast.lines(DIALOGUE, ["Learner"])
    assert cast.spoken(DIALOGUE, ["Learner"]) == "What is this? A lion. Right. What is it made of? Gold."
    assert cast.lines(cast.tagged(turns), ["Learner"]) == turns


def test_clean_keeps_a_safe_cast():
    out = cast.clean([{"name": "Ca:sey", "describe": "teen girl"}, {"name": "casey"}, {"name": "Narrator"},
                      {"name": " "}, "junk", {"name": "Alex", "seed": "x"}])
    assert [c["name"] for c in out] == ["Casey", "Alex"]
    assert out[1]["seed"] == 11 + 10 * 5


def make(projects, narration=DIALOGUE, cast_list=None):
    slug = store.create("Test", "an idea", "teens", 2, "en")

    def fn(p):
        p["cast"] = cast_list if cast_list is not None else [{"name": "Learner", "profile_id": "", "describe": "teen girl", "seed": 11}]
        p["scenes"] = [store.new_scene(p, {"title": "A", "narration": narration, "picture": "", "onscreen": ""}),
                       store.new_scene(p, {"title": "B", "narration": "Only the narrator here.", "picture": "", "onscreen": ""})]
    store.update(slug, fn)
    return slug


def test_scenes_with_only_the_narrator_keep_their_voice_key(projects):
    slug = make(projects)
    p = store.load(slug)
    plain = p["scenes"][1]
    key = pipeline.voice_key(p, plain)
    p["cast"] = []
    assert pipeline.voice_key(p, plain) == key   # adding a cast never re-records a narrator-only scene
    assert key == store.fingerprint("voice", plain["narration"].strip(), voice.voice_settings(p), None)


def test_changing_a_characters_voice_rerecords_only_their_scenes(projects):
    slug = make(projects)
    p = store.load(slug)
    keys = [pipeline.voice_key(p, s) for s in p["scenes"]]
    p["cast"][0]["describe"] = "old man"
    assert pipeline.voice_key(p, p["scenes"][0]) != keys[0]
    assert pipeline.voice_key(p, p["scenes"][1]) == keys[1]


def _tone(path, seconds, rate=24000):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(b"\x01\x00" * int(seconds * rate))


def test_each_turn_is_recorded_in_its_speakers_voice_and_joined(projects, monkeypatch):
    slug = make(projects)
    said = []

    def fake_speak(text, v, out, seed=None):
        said.append((text, v["describe"], seed))
        _tone(out, 1.0)
        return 1.0
    monkeypatch.setattr(voice, "speak", fake_speak)
    monkeypatch.setattr(voice, "listen", lambda path, lang: "What is this? A lion. Right. What is it made of? Gold.")
    sid = store.load(slug)["scenes"][0]["id"]
    pipeline.do_voice(slug, sid)
    s = store.find_scene(store.load(slug), sid)
    assert said == [("What is this?", store.DEFAULT_VOICE["describe"], 3), ("A lion.", "teen girl", 11),
                    ("Right. What is it made of?", store.DEFAULT_VOICE["describe"], 3), ("Gold.", "teen girl", 11)]
    assert [(t["who"], t["start"]) for t in s["_lines"]] == [("", 0.0), ("Learner", 1.3), ("", 2.6), ("Learner", 3.9)]
    assert round(voice.duration(store.scene_dir(slug, sid) / "voice.wav"), 2) == 4.9
    assert s["_check"]["ok"]                     # checked against the words, not the names
    assert not list(store.scene_dir(slug, sid).glob("turn-*.wav"))


def test_a_new_take_changes_every_speakers_take(projects, monkeypatch):
    slug = make(projects)
    seeds = []
    monkeypatch.setattr(voice, "speak", lambda t, v, out, seed=None: (seeds.append(seed), _tone(out, 0.5))[1] or 0.5)
    monkeypatch.setattr(voice, "listen", lambda *a: "")
    sid = store.load(slug)["scenes"][0]["id"]
    store.update(slug, lambda p: p["scenes"][0].update(voice_seed=4))
    pipeline.do_voice(slug, sid)
    assert seeds == [4, 12, 4, 12]


def test_join_makes_every_take_the_first_ones_format(tmp_path):
    _tone(tmp_path / "a.wav", 1.0, 24000)
    _tone(tmp_path / "b.wav", 1.0, 48000)
    times = voice.join([tmp_path / "a.wav", tmp_path / "b.wav"], tmp_path / "out.wav", 0.5)
    assert times == [(0.0, 1.0), (1.5, 1.0)]
    with wave.open(str(tmp_path / "out.wav")) as w:
        assert w.getframerate() == 24000 and round(w.getnframes() / 24000, 2) == 2.5


def test_captions_are_timed_in_each_turn_and_show_the_name():
    turns = [{"who": "", "text": "What is this?", "start": 0.0, "seconds": 1.0, "n": 0},
             {"who": "Learner", "text": "A lion.", "start": 1.3, "seconds": 0.8, "n": 1}]
    page = scene_html.build({"title": "t", "narration": "What is this?\nLearner: A lion.", "onscreen": ""},
                            0, 2.1, False, True, turns=turns)
    assert '<b class="who who1">Learner</b> A lion.' in page
    assert 'data-start="1.7"' in page                # LEAD + the turn's start
    assert "Learner:" not in page


def test_spoken_groups_without_characters_are_the_old_captions():
    text = "Bees dance to tell each other where the flowers are. It's called the waggle dance."
    assert [g for _, g in scene_html.spoken_groups(text, ["Casey"])] == scene_html.caption_groups(text)
    assert scene_html.spoken_groups(DIALOGUE, ["Learner"])[1] == ("Learner", "A lion.")


def test_writing_helper_turns_become_named_lines(projects):
    slug = make(projects)
    p = store.load(slug)
    schema = llm.scene_schema(p)
    assert schema["properties"]["narration"]["items"]["properties"]["speaker"]["enum"] == ["narrator", "Learner"]
    out = llm.scene_fields(p, {"title": "T", "picture": "a lion", "onscreen": "",
                               "narration": [{"speaker": "narrator", "text": "What is this?"},
                                             {"speaker": "learner", "text": "A lion."},
                                             {"speaker": "Zed", "text": "Who am I?"}]})
    assert out["narration"] == "What is this?\nLearner: A lion.\nWho am I?"
    assert "Learner (teen girl)" in llm.scene_rules(p, "English", 50, "")
    p["cast"] = []
    assert llm.scene_schema(p) is llm.SCENE_SCHEMA


def test_adding_a_character_replans_the_acting_but_not_narrator_scenes(projects):
    slug = make(projects, cast_list=[])
    p = store.load(slug)
    keys = [pipeline.act_key(p, s) for s in p["scenes"]]
    p["cast"] = [{"name": "Learner", "profile_id": "", "describe": "", "seed": 11}]
    assert pipeline.act_key(p, p["scenes"][0]) != keys[0]
    assert pipeline.act_key(p, p["scenes"][1]) == keys[1]


def test_each_speaker_has_its_own_sample():
    assert pipeline.try_file("") == "voice-try.wav"
    assert pipeline.try_file("Casey") != pipeline.try_file("Alex") != "voice-try.wav"
