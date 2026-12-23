"""Saving a cropped recording over itself when the card is full: the recording must not be lost."""

import resource
from contextlib import contextmanager
from pathlib import Path

import numpy as np
import pytest

from tests.native.zynaudioplayer.conftest import RATE, write_wav

pytestmark = [pytest.mark.native, pytest.mark.jack]


@contextmanager
def full_card(limit=100_000):
    """While this lasts, no file of this process can grow over ``limit`` bytes: the write fails as on a full card."""
    old = resource.getrlimit(resource.RLIMIT_FSIZE)
    resource.setrlimit(resource.RLIMIT_FSIZE, (limit, old[1]))
    try:
        yield
    finally:
        resource.setrlimit(resource.RLIMIT_FSIZE, old)


def test_a_full_card_keeps_the_recording(player, tmp_path):
    path = write_wav(tmp_path / "recording.wav", np.full(4 * RATE, 0.5), np.full(4 * RATE, 0.25))
    recording = Path(path).read_bytes()
    assert player.load(path.encode())
    player.set_crop_start_time(1.0)
    with full_card():
        assert player.save(path.encode()) == 0, "save() says that the file is written"
    assert Path(path).read_bytes() == recording
    assert [f.name for f in tmp_path.iterdir()] == ["recording.wav"]


def test_the_player_goes_on_after_a_failed_save(player, tmp_path):
    path = write_wav(tmp_path / "recording.wav", np.full(4 * RATE, 0.5), np.full(4 * RATE, 0.25))
    assert player.load(path.encode())
    player.set_crop_start_time(1.0)
    with full_card():
        player.save(path.encode())
    assert player.get_duration() == pytest.approx(4.0)
    player.play()
    assert player.heard() == pytest.approx((0.5, 0.25), abs=0.02)
