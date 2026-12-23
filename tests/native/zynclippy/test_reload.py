"""Clip launcher: a clip that is loaded again (new tempo, crop or file) replaces the old one, and only that one."""

import ctypes

import pytest

from tests.native.zynclippy.conftest import again_on_lost_cycle

pytestmark = [pytest.mark.native, pytest.mark.jack]


class Mallinfo2(ctypes.Structure):
    _fields_ = [(name, ctypes.c_size_t) for name in ("arena", "ordblks", "smblks", "hblks", "hblkhd", "usmblks",
                                                     "fsmblks", "uordblks", "fordblks", "keepcost")]


def memory_in_use():
    libc = ctypes.CDLL(None)
    libc.mallinfo2.restype = Mallinfo2
    info = libc.mallinfo2()
    return info.uordblks + info.hblkhd


def test_the_memory_of_the_old_clip_is_given_back(column, wav):
    path = wav("a.wav", 0.5, seconds=10)
    for _ in range(3):
        column.load(1, path)
    before = memory_in_use()
    for _ in range(20):
        column.load(1, path)
    kept = (memory_in_use() - before) / (column.lib.getClipFrames(0, 0) * ctypes.sizeof(ctypes.c_float))
    assert kept < 1, f"after loading a clip 20 times again, the memory of {kept:.1f} clips is still in use"


@again_on_lost_cycle
def test_the_playing_clip_goes_on_after_its_phrase_was_moved_and_the_tempo_changed(column, wav):
    column.load(1, wav("a.wav", 0.5), beats=2, tempo=120.0)
    column.load(2, wav("b.wav", 0.25), beats=2, tempo=120.0)
    start = column.send((0, column.note(1)))
    assert column.level(start + 1024) == pytest.approx(0.5, abs=0.001)
    column.lib.nudgeClip(0, 0, True)
    column.lib.idlePlayers()
    column.lib.changeTempo(100.0)
    beat = column.send((0, column.beat()))
    assert column.level(beat + 1024) == pytest.approx(0.5, abs=0.05), "the other clip is heard"


@again_on_lost_cycle
def test_clearing_a_clip_stops_only_that_one_after_the_playing_phrase_was_moved(column, wav):
    column.load(1, wav("a.wav", 0.5, seconds=60))
    column.load(2, wav("b.wav", 0.25, seconds=60))
    start = column.send((0, column.note(1)))
    assert column.level(start + 1024) == pytest.approx(0.5, abs=0.001)
    column.lib.nudgeClip(0, 0, True)  # Clip 1 is now b.wav, and a.wav, which plays, is clip 2
    column.lib.unloadClip(0, 1)
    assert column.level(column.send()) == pytest.approx(0.5, abs=0.001), "clearing the other clip stopped this one"
    column.lib.unloadClip(0, 2)
    assert column.level(column.send()) == 0, "the clip is still heard after it was cleared"
