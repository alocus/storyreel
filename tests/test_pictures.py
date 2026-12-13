from app import pictures


def test_style_comes_first_and_last():
    # a style only at the end loses to a photo-like description; the image model weighs the start most
    prompt = pictures.full_prompt("a scientist watching bees.", "stick figure doodle on white paper")
    assert prompt.startswith("stick figure doodle on white paper. a scientist watching bees")
    assert prompt.endswith("stick figure doodle on white paper")


def test_no_style_leaves_the_description_alone():
    assert pictures.full_prompt("a cat on a mat", "") == "a cat on a mat"
