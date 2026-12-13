import base64

from app import pictures, pipeline, scene_html


def test_clip_page_plays_the_video_instead_of_the_still():
    page = scene_html.build({"title": "Bees", "narration": "", "onscreen": ""}, 0, 2.0, True, False, clip=True)
    assert '<video id="bg" class="clip" src="assets/clip.mp4" data-start="0"' in page  # HyperFrames times it
    assert "picture.png" not in page
    assert 'scale: 1.0' in page  # the camera move is switched off


def test_still_page_unchanged_without_clip():
    page = scene_html.build({"title": "Bees", "narration": "", "onscreen": ""}, 0, 2.0, True, False)
    assert 'src="assets/picture.png"' in page and "clip.mp4" not in page


def test_draw_things_mp4_is_saved_as_is(tmp_path, monkeypatch):
    picture = tmp_path / "picture.png"
    picture.write_bytes(b"png")
    fake_mp4 = b"\x00\x00\x00\x18ftypisom" + b"\x00" * 20
    seen = {}

    class R:
        status_code = 200
        text = ""

        def json(self):
            return {"images": [base64.b64encode(fake_mp4).decode()]}

    def fake_post(url, json, timeout):
        seen.update(url=url, body=json)
        return R()

    monkeypatch.setattr(pictures.requests, "post", fake_post)
    monkeypatch.setattr(pictures, "_encode", lambda src, out, *gains: out.write_bytes(src.read_bytes()))
    monkeypatch.setattr(pictures, "_fit", lambda src, out: src)  # no ffmpeg on fake bytes
    out = tmp_path / "clip.mp4"
    pictures.animate(picture, "the bee waves", 7, out)
    assert out.read_bytes() == fake_mp4
    assert seen["url"].endswith("/sdapi/v1/img2img")
    assert seen["body"]["num_frames"] == pictures.ANIMATE_FRAMES


P = {"style": "", "voice": {}, "video": {"motion": "gentle"}, "scenes": []}


def scene(**kw):
    return {"id": "s001", "title": "Bees", "narration": "x", "onscreen": "", "picture": "bee", "picture_mode": "ai", **kw}


def test_a_scene_follows_the_video_unless_it_picks_its_own_motion():
    assert pipeline.scene_motion(P, scene()) == "gentle"
    assert pipeline.scene_motion(P, scene(motion="animated")) == "animated"
    assert pipeline.scene_motion(P, scene(motion="ai")) == "ai"
    lively = {**P, "video": {"motion": "lively"}}
    assert pipeline.scene_motion(lively, scene(motion="camera")) == "lively"
    simple = {**P, "video": {"motion": "animated"}}
    assert pipeline.scene_motion(simple, scene(motion="camera")) == "gentle"  # camera in a non-camera video
    assert pipeline.scene_motion(simple, scene()) == "animated"


def test_older_animate_switch_means_ai_video():
    assert pipeline.scene_motion(P, scene(animate=True)) == "ai"


def test_only_illustrator_pictures_get_ai_video():
    up = scene(picture_mode="upload", motion="ai")
    assert not pipeline.animates(P, up) and pipeline.scene_motion(P, up) == "animated"
    assert pipeline.animates({**P, "video": {"motion": "ai"}}, scene())
    assert not pipeline.animates({**P, "video": {"motion": "ai"}}, scene(picture_mode="none"))


def test_scenes_without_their_own_motion_keep_their_render_key():
    s = scene()
    before = pipeline.render_key(P, s)
    s["motion"] = ""
    assert pipeline.render_key(P, s) == before          # "same as the video" changes nothing
    s["motion"] = "animated"
    assert pipeline.render_key(P, s) != before          # picking its own motion re-renders the scene


def test_each_step_asks_draw_things_for_its_own_model(tmp_path, monkeypatch):
    seen = []

    class R:
        status_code = 200
        text = ""

        def json(self):
            return {"images": [base64.b64encode(b"\x00\x00\x00\x18ftypisom").decode()]}

    monkeypatch.setattr(pictures.requests, "post", lambda url, json, timeout: seen.append(json) or R())
    monkeypatch.setattr(pictures, "_encode", lambda src, out, *gains: out.write_bytes(src.read_bytes()))
    monkeypatch.setattr(pictures, "_fit", lambda src, out: src)
    monkeypatch.setattr(pictures, "settings", lambda: {
        "drawthings_url": "http://x", "picture_width": 64, "picture_height": 64, "picture_steps": 0,
        "picture_model": "flux.ckpt", "video_model": "wan.ckpt"})
    pictures.draw("a bee", "", 1, tmp_path / "p.png")
    (tmp_path / "p.png").write_bytes(b"png")
    pictures.animate(tmp_path / "p.png", "the bee waves", 1, tmp_path / "clip.mp4")
    assert [b["model"] for b in seen] == ["flux.ckpt", "wan.ckpt"]


def test_picture_is_fitted_to_the_clip_size(tmp_path):
    import subprocess
    pic = tmp_path / "picture.png"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "color=red:s=1344x768", "-frames:v", "1", str(pic)],
                   check=True)
    out = pictures._fit(pic, tmp_path / "start.png")
    probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height", "-of", "csv=p=0", str(out)],
                           capture_output=True, text=True, check=True).stdout.strip()
    assert probe == f"{pictures.ANIMATE_WIDTH},{pictures.ANIMATE_HEIGHT}"
