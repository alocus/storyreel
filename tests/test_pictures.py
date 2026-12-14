from app import pictures


def test_style_comes_first_and_last():
    # a style only at the end loses to a photo-like description; the image model weighs the start most
    prompt = pictures.full_prompt("a scientist watching bees.", "stick figure doodle on white paper")
    assert prompt.startswith("stick figure doodle on white paper. a scientist watching bees")
    assert prompt.endswith("stick figure doodle on white paper")


def test_no_style_leaves_the_description_alone():
    assert pictures.full_prompt("a cat on a mat", "") == "a cat on a mat"


def test_installed_models_split_picture_and_video(tmp_path):
    from app import pictures
    for n in ["flux_1_schnell_q8p.ckpt", "wan_v2.2_5b_ti2v_f16.ckpt", "skyreels_v2_i2v_1.3b_540p_q8p.ckpt",
              "umt5_xxl_encoder_q8p.ckpt", "wan_v2.2_video_vae_f16.ckpt", "clip_vit_l14_f16.ckpt", "x.ckpt.partial"]:
        (tmp_path / n).write_bytes(b"")
    assert pictures.installed_models(tmp_path) == {
        "picture": ["flux_1_schnell_q8p.ckpt"],
        "video": ["skyreels_v2_i2v_1.3b_540p_q8p.ckpt"]}  # Wan 2.2 5B can't start from a picture in Draw Things


def _picture(path, lavfi):
    import subprocess
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", lavfi, "-frames:v", "1", str(path)], check=True)
    return path


def test_outline_of_a_drawing_on_pale_paper_uses_that_paper(tmp_path):
    # a cream page with one dark brown shape, like a "Golden storybook" picture
    pic = _picture(tmp_path / "p.png", "color=0xFEF7D9:s=1344x768,drawbox=x=500:y=300:w=300:h=200:color=0x3A1E0A:t=fill")
    assert all(abs(a - b) <= 3 for a, b in zip(pictures._paper(pic), (254, 247, 217)))
    assert 0.04 < pictures._dark_share(pic) < 0.08
    assert pictures.outline(pic, tmp_path / "line.png") and (tmp_path / "line.png").stat().st_size > 0


def test_dark_picture_gets_no_outline(tmp_path):
    pic = _picture(tmp_path / "night.png", "color=0x101830:s=1344x768")
    assert pictures._paper(pic) == pictures.OUTLINE_PAPER      # not pale: falls back to cream
    assert not pictures.outline(pic, tmp_path / "line.png") and not (tmp_path / "line.png").exists()
