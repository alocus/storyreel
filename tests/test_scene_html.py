import re

from app import scene_html


def test_captions_cover_every_word_in_order():
    text = "Honeybees dance to share where the flowers are. How do they do it? Scientists spent years finding out."
    groups = scene_html.caption_groups(text)
    assert " ".join(groups).split() == text.split()
    assert all(len(g.split()) <= scene_html.CAPTION_WORDS + 2 for g in groups)


def test_chinese_captions_are_split_by_characters():
    text = "蜜蜂用一種舞蹈告訴同伴花在哪裡。科學家花了很多年才弄明白這件事情的原理。"
    groups = scene_html.caption_groups(text)
    assert "".join(groups) == text
    assert all(len(g) <= scene_html.CAPTION_CHARS for g in groups)


def test_caption_times_fill_the_narration():
    times = scene_html.caption_times(["one two", "three four five", "six"], 0.4, 4.4)
    assert times[0][0] == 0.4
    starts = [s for s, _ in times]
    assert starts == sorted(starts)
    assert abs(times[-1][0] + times[-1][1] - 4.4 - 0.3) < 0.01


def test_no_camera_move_shows_the_frame_edge():
    # sliding sideways by drift% needs the picture scaled at least 1 + 2·drift/100 to keep both edges covered
    for name, (low, high, drift, _) in scene_html.MOTIONS.items():
        assert low >= 1 + 2 * drift / 100, name


def test_every_video_setting_builds_a_page():
    scene = {"title": "Bees", "narration": "Bees dance in the hive.", "onscreen": ""}
    for motion in scene_html.MOTIONS:
        for captions in scene_html.CAPTIONS:
            for transition in scene_html.TRANSITIONS:
                video = {"motion": motion, "captions": captions, "transition": transition}
                page = scene_html.build(scene, 1, 2.0, True, True, video)
                assert ('class="clip cap"' in page) == (captions != "none")


def test_unknown_video_settings_fall_back_to_defaults():
    assert scene_html.video_settings({"video": {"motion": "spin", "captions": "huge"}}) == scene_html.VIDEO_DEFAULTS


def test_scene_page_has_its_parts():
    scene = {"title": "Bees", "narration": "Bees dance.", "onscreen": "The waggle dance"}
    page = scene_html.build(scene, 0, 2.0, has_picture=True, has_voice=True)
    assert 'src="assets/picture.png"' in page
    assert 'src="assets/voice.wav"' in page
    assert "The waggle dance" in page
    assert re.search(r'data-duration="3\.0"', page)  # LEAD + 2.0 + TAIL


def test_title_card_when_there_is_no_picture():
    page = scene_html.build({"title": "Part <2>", "narration": "", "onscreen": ""}, 1, 3.0, False, False)
    assert "picture.png" not in page
    assert "Part &lt;2&gt;" in page
    assert 'class="clip cap"' not in page
