"""zynseq: a snapshot can be loaded while patterns play (real libzynseq.so).

To load a snapshot, all scenes and patterns are deleted and made again. The audio thread walks the same lists to play them.
If it does so at that moment, the program crashes or hangs. So the test runs in its own process.
"""

import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

from tests.native.support import missing_lib_reason

pytestmark = [pytest.mark.native, pytest.mark.jack]

CHANNELS, LOADS = 8, 300

SCRIPT = textwrap.dedent("""
    import ctypes, os, sys, time
    from tests.jacktest import FreewheelRunner, JackTestServer
    from tests.native.zynseq.conftest import CLIENT, STARTING, load_libzynseq
    channels, loads = map(int, sys.argv[1:])
    server = JackTestServer("zyntest_load", die_with_parent=True)
    server.start()
    lib = load_libzynseq()
    lib.enableChannel.restype, lib.enableChannel.argtypes = None, [ctypes.c_uint8, ctypes.c_bool]
    lib.init(CLIENT.encode())
    lib.reset()
    lib.setTempo(400)
    for channel in range(channels):
        lib.enableChannel(channel, True)
        lib.selectPattern(lib.getPattern(0, 0, channel, 0, 0))
        for step in range(16):
            lib.addNote(step, 60, 100, 1.0, 0.0)
    state = lib.getState()
    runner = FreewheelRunner(server)
    runner.activate()
    runner.client.set_freewheel(True)  # The audio thread is always busy
    for load in range(loads):
        for channel in range(channels):
            lib.setPlayState(0, 0, channel, STARTING)
        time.sleep(0.002)
        lib.stop()
        lib.reset()
        lib.setState(state)
    print("loaded", loads, flush=True)
    server.proc.kill()
    os._exit(0)
""")


def test_load_a_snapshot_while_patterns_play():
    reason = missing_lib_reason("zynseq")
    if reason:
        pytest.skip(reason)
    child = subprocess.run([sys.executable, "-c", SCRIPT, str(CHANNELS), str(LOADS)], cwd=Path(__file__).parents[3],
                           capture_output=True, text=True, timeout=50)
    assert child.stdout.split() == ["loaded", str(LOADS)], child.stderr[-2000:]
