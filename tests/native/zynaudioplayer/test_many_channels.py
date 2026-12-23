"""zynaudioplayer: a multitrack recording with many channels loads and plays (real libzynaudioplayer.so).

The recorder makes two channels for each armed chain, so 12 chains make a file with 24. If a file is too big for the
library, the whole program ends. So the test runs in its own process.
"""

import subprocess
import sys
import textwrap
import wave
from pathlib import Path

import numpy as np
import pytest

from tests.native.support import missing_lib_reason
from tests.native.zynaudioplayer.conftest import RATE

pytestmark = [pytest.mark.native, pytest.mark.jack]

CHANNELS = 24

SCRIPT = textwrap.dedent("""
    import ctypes, os, sys
    import numpy as np
    from tests.jacktest import JackTestServer
    from tests.native.support import lib_path
    from tests.native.zynaudioplayer.conftest import SIGNATURES, AudioCapture, Player
    path, channels = sys.argv[1], int(sys.argv[2])
    server = JackTestServer("zyntest_channels", die_with_parent=True)
    server.start()
    lib = ctypes.CDLL(str(lib_path("zynaudioplayer")))
    for name, (restype, argtypes) in SIGNATURES.items():
        getattr(lib, name).restype, getattr(lib, name).argtypes = restype, argtypes
    lib.init(None)
    capture = AudioCapture(server)
    capture.activate()
    player = Player(lib, capture, server)
    player.load(path.encode())
    player.set_track_a(channels - 2)
    player.set_track_b(channels - 1)
    player.play()
    print(*(round(float(np.median(side)), 2) for side in capture.capture(0.5)), flush=True)
    server.proc.kill()
    os._exit(0)
""")


def test_the_last_two_of_many_channels_are_heard(tmp_path):
    reason = missing_lib_reason("zynaudioplayer")
    if reason:
        pytest.skip(reason)
    levels = (np.arange(CHANNELS) + 1) / 100  # Every channel has its own constant level
    with wave.open(str(tmp_path / "multitrack.wav"), "wb") as w:
        w.setnchannels(CHANNELS)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(np.tile((levels * 32767).round().astype("<i2"), (3 * RATE, 1)).tobytes())
    child = subprocess.run([sys.executable, "-c", SCRIPT, str(tmp_path / "multitrack.wav"), str(CHANNELS)],
                           cwd=Path(__file__).parents[3], capture_output=True, text=True, timeout=50)
    assert child.stdout.split() == ["0.23", "0.24"], (child.returncode, child.stderr[-2000:])
