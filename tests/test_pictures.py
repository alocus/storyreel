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
