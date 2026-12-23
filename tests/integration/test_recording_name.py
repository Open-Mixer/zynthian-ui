"""The file name of a new recording: date, time and the name of the snapshot."""

import re
from pathlib import Path

import pytest


@pytest.mark.parametrize(("snapshot", "expected"), [
    ("001-Song", "001-Song"),
    ("002-Rock ; Piano > Pad", "002-Rock;Piano;Pad"),
    ("003-What?", "003-What;"),
    ('004-"Live": 1*2|3', "004-;Live;; 1;2;3"),
    ("005-A\\B<C", "005-A;B;C"),
])
def test_a_recording_gets_a_name_that_a_usb_stick_accepts(state_manager, snapshot, expected):
    """FAT and exFAT refuse \\ / : * ? " < > | in a name, and then nothing is recorded."""
    state_manager.last_snapshot_fpath = f"/snapshots/000/{snapshot}.zss"
    name = Path(state_manager.get_new_capture_fpath("wav")).name
    assert re.sub(r"^\d{4}-\d\d-\d\d_\d{6}_", "", name) == expected + ".wav"
