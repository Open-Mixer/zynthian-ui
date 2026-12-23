"""The clip launcher when a phrase is moved up or down: its clip goes with it, with all settings and knobs."""

import pytest

CROP = {"a": 100, "b": 200, "c": 300, "d": 400}


@pytest.fixture(params=[(1, True, "acbd"), (2, False, "acbd"), (3, False, "abdc")], ids=["down", "up", "the last one"])
def moved(launcher, request):
    """A launcher with the clips a, b, c and d, of which one was moved, and the order they must have then."""
    phrase, down, order = request.param
    launcher.load(*CROP)
    for n, crop_start in enumerate(CROP.values()):
        launcher.control("crop_start", n).value = crop_start
    launcher.zynseq.nudge_phrase(0, phrase, down)
    return launcher, order


def test_the_clip_keeps_its_settings(moved):
    launcher, order = moved
    assert [launcher.control("file", n).value for n in range(4)] == [f"/clips/{name}.wav" for name in order]
    assert [launcher.control("crop_start", n).value for n in range(4)] == [CROP[name] for name in order]


def test_every_knob_works_on_its_own_clip(moved):
    launcher, _ = moved
    launcher.lib.log.clear()
    for n in range(4):
        launcher.control("gain", n).set_value(0.5)
    assert [clip for _, clip, _ in launcher.lib.calls_to("setGain")] == [0, 1, 2, 3]
