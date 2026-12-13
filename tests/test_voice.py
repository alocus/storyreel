from app import voice


def test_semicolons_are_sent_as_commas():
    # the voice model stops reading at a semicolon and drops the rest of the line
    assert voice.spoken("First this; then that") == "First this, then that"
    assert voice.spoken("先這樣；再那樣") == "先這樣，再那樣"


def test_similarity_ignores_case_and_punctuation():
    assert voice.similarity("Hello, world!", "hello world") == 1.0
    assert voice.similarity("Karl von Frisch", "Carl von Frisch") > 0.85
    assert voice.similarity("The bees dance", "Completely different words") < 0.5


def test_silence_has_the_right_length(tmp_path):
    f = tmp_path / "s.wav"
    voice.write_silence(f, 2.5)
    assert abs(voice.duration(f) - 2.5) < 0.01
