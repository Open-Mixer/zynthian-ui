"""zynseq: a MIDI Song Select message selects a scene and the sound goes on (real libzynseq.so).

The library takes its lock at the start of every JACK period. If the handling of a message waits for that lock, the
period never ends and the whole JACK graph stops with it. So the test runs in its own process, on its own server.
"""

import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

from tests.native.support import missing_lib_reason

pytestmark = [pytest.mark.native, pytest.mark.jack]

SONG_SELECT, START = 0xF3, 0xFA

SCRIPT = textwrap.dedent("""
    import ctypes, os, sys
    from tests.jacktest import FreewheelRunner, JackTestServer, MidiSource
    from tests.native.zynseq.conftest import CLIENT, load_libzynseq
    server = JackTestServer("zyntest_song_select", die_with_parent=True)
    server.start()
    lib = load_libzynseq()
    lib.insertPhrase.argtypes = [ctypes.c_uint8, ctypes.c_uint8]
    lib.init(CLIENT.encode())
    lib.reset()                       # scene 0
    lib.insertPhrase(1, 0)            # and scene 1
    runner, source = FreewheelRunner(server), MidiSource(server)
    runner.activate()
    source.activate()
    source.port.connect(f"{CLIENT}:input")
    runner.run_seconds(0.5)
    print("runs", flush=True)
    source.schedule([(runner.frame_time + 4096, bytes(map(int, sys.argv[1:])))])
    try:
        runner.run_seconds(0.5, timeout=10)
        print("still runs, scene", lib.getScene(), flush=True)
    except TimeoutError:
        print("stopped", flush=True)
    server.proc.kill()
    os._exit(0)                       # no clean end: a stopped library would wait for ever
""")


@pytest.mark.parametrize("message, scene", [
    ([SONG_SELECT, 0], 0),
    ([SONG_SELECT, 1], 1),
    ([SONG_SELECT, 99], 0),           # no such scene: the message is ignored
    ([START], 0),
], ids=["song 0", "song 1", "song 99", "start"])
def test_the_sound_goes_on_after_a_song_select(message, scene):
    reason = missing_lib_reason("zynseq")
    if reason:
        pytest.skip(reason)
    child = subprocess.run([sys.executable, "-c", SCRIPT, *map(str, message)], cwd=Path(__file__).parents[3],
                           capture_output=True, text=True, timeout=50)
    assert child.stdout.splitlines() == ["runs", f"still runs, scene {scene}"], child.stderr[-2000:]
