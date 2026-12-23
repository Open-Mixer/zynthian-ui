"""The clip launcher when a new phrase is inserted: the clips behind it move on by one, with their settings."""

import pytest


@pytest.fixture
def inserted(launcher):
    """A launcher with the clips a, b, c and d, and then a new phrase between a and b."""
    launcher.load("a", "b", "c", "d")
    for phrase, crop_start in enumerate((100, 200, 300, 400)):
        launcher.control("crop_start", phrase).value = crop_start
    launcher.set_phrases(5)
    launcher.lib.log.clear()
    launcher.zynseq.insert_phrase(0, 1)
    return launcher


def test_the_clips_keep_their_files_and_settings(inserted):
    """This is what the screen shows, and what a snapshot saves."""
    files = [inserted.control("file", phrase).value or None for phrase in range(5)]
    assert files == ["/clips/a.wav", None, "/clips/b.wav", "/clips/c.wav", "/clips/d.wav"]
    assert [inserted.control("crop_start", phrase).value for phrase in range(5)] == [100, 0, 200, 300, 400]


def test_every_control_works_on_its_own_clip(inserted):
    symbols = [inserted.control("crop_start", phrase).symbol for phrase in range(5)]
    assert symbols == [f"crop_start {note}" for note in range(1, 6)]


def test_the_new_phrase_has_no_clip(inserted):
    assert not inserted.lib.calls_to("loadClip")
