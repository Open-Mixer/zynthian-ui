"""zynseq: notes that are played from several threads at once all end (real libzynseq.so).

playNote() starts a thread that sends the end of the note. So the ends of a chord come from several threads at the same
moment, while the audio thread sends what is due. All of them change the schedule, so only one at a time may be in it.
If two are, the schedule breaks: a note never ends, or the program crashes. So the test runs in its own process.
"""

import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

from tests.native.support import missing_lib_reason

pytestmark = [pytest.mark.native, pytest.mark.jack]

NOTES, CHORDS = 60, 200  # Large chords, so that two threads meet soon

SCRIPT = textwrap.dedent("""
    import ctypes, os, sys, time
    from tests.jacktest import FreewheelRunner, JackTestServer, Recorder
    from tests.native.zynseq.conftest import CLIENT, load_libzynseq
    notes, chords = map(int, sys.argv[1:])
    server = JackTestServer("zyntest_lock", die_with_parent=True)
    server.start()
    lib = load_libzynseq()
    lib.playNote.argtypes = [ctypes.c_uint8, ctypes.c_uint8, ctypes.c_uint8, ctypes.c_uint32]
    lib.init(CLIENT.encode())
    lib.reset()
    runner, rec = FreewheelRunner(server), Recorder(server, midi_ports=["in"])
    runner.activate()
    rec.activate()
    rec.midi_ports["in"].connect(f"{CLIENT}:output")

    def count(status):
        return sum(data[0] == status for _, data in rec.midi["in"])

    # In freewheel the audio thread is always busy, and no event is lost by an xrun
    runner.client.set_freewheel(True)
    start = runner.frame_time
    while runner.frame_time < start + server.seconds(5):
        time.sleep(0.01)
    for chord in range(chords):
        for note in range(notes):
            lib.playNote(note, 100, 0, 5)
        time.sleep(0.01)
    end = time.monotonic() + 10
    while count(0x80) < notes * chords and time.monotonic() < end:
        time.sleep(0.01)
    print("on", count(0x90), "off", count(0x80), flush=True)
    server.proc.kill()
    os._exit(0)
""")


def test_every_note_of_a_chord_ends():
    reason = missing_lib_reason("zynseq")
    if reason:
        pytest.skip(reason)
    child = subprocess.run([sys.executable, "-c", SCRIPT, str(NOTES), str(CHORDS)], cwd=Path(__file__).parents[3],
                           capture_output=True, text=True, timeout=50)
    assert child.stdout.split() == ["on", str(NOTES * CHORDS), "off", str(NOTES * CHORDS)], child.stderr[-2000:]
