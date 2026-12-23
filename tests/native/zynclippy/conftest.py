"""zynclippy: the real libzynclippy.so (the clip launcher) on the session's dummy jackd.

The library opens its JACK client (``clippy``) once per session. Every test gets one column of the launcher: it loads
clips as the engine does, sends what the sequencer sends (a note starts the clip of that number, note 0 stops, channel
pressure is the beat) and compares what is heard at an exact frame time. Clips are constant (DC) levels, so a gap, a
jump or the wrong clip shows at once.

What is heard is captured in freewheel. In between, the library works in real time: loading a clip waits for JACK.
"""

import contextlib
import ctypes
import functools

import numpy as np
import pytest

from tests.jacktest import FreewheelRunner, MidiSource, TestClient
from tests.native.support import lib_path, missing_lib_reason
from tests.native.zynaudioplayer.conftest import RATE, write_wav

u8, u16, u32, flt, cstr = ctypes.c_uint8, ctypes.c_uint16, ctypes.c_uint32, ctypes.c_float, ctypes.c_char_p

SIGNATURES = {
    "init": (ctypes.c_int, []),
    "addPlayer": (u8, [u8]),
    "removePlayer": (u8, [u8]),
    "loadClip": (u8, [u8, u8, cstr, u16, u32, u32, u8, flt, u8]),
    "unloadClip": (u8, [u8, u8]),
    "insertClip": (u8, [u8, u8]),
    "removeClip": (u8, [u8, u8]),
    "nudgeClip": (u8, [u8, u8, u8]),
    "idlePlayers": (None, []),
    "changeTempo": (None, [flt]),
    "setGain": (u8, [u8, u8, flt]),
    "getGain": (flt, [u8, u8]),
    "getClipPath": (cstr, [u8, u8]),
    "getClipFrames": (u32, [u8, u8]),
    "getClipTempo": (flt, [u8, u8]),
}


def load_libzynclippy():
    lib = ctypes.CDLL(str(lib_path("zynclippy")))
    for name, (restype, argtypes) in SIGNATURES.items():
        func = getattr(lib, name)
        func.restype, func.argtypes = restype, argtypes
    assert lib.init() == 0, "libzynclippy failed to start its JACK client"
    return lib


class LostCycle(Exception):
    """JACK lost a cycle, or an event was sent late, on a busy machine: this says nothing about the library."""


def again_on_lost_cycle(test):
    """Run a test again, up to 5 times in all, when JACK lost a cycle."""
    @functools.wraps(test)
    def run(*args, **kwargs):
        for _ in range(4):
            with contextlib.suppress(LostCycle):
                return test(*args, **kwargs)
        return test(*args, **kwargs)
    return run


class AudioCapture(TestClient):
    """Keeps every cycle of one audio port, with its frame time."""

    def __init__(self, server, name="zyntest_clip_cap"):
        super().__init__(server, name)
        self.port = self.client.inports.register("in")
        self.cycles = []

    def process(self, frame, nframes):
        self.cycles.append((frame, np.frombuffer(self.port.get_buffer(), dtype=np.float32).copy()))


class Column:
    """One column of the clip launcher (a player of the library), with its MIDI input and its left output."""

    def __init__(self, lib, server, channel=0):
        self.lib, self.channel, self.period = lib, channel, server.period
        self.runner = FreewheelRunner(server, "zyntest_clip_run")
        self.source = MidiSource(server, "zyntest_clip_src")
        self.capture = AudioCapture(server)
        self.lost = 0
        assert lib.addPlayer(channel) == channel
        for client in (self.runner, self.source, self.capture):
            client.activate()
        self.source.port.connect("clippy:in")
        self.capture.port.connect(f"clippy:out_{channel + 1:02d}a")

    def load(self, note, path, beats=4, start=0, end=0, quality=1, tempo=0.0, lock=0):
        """Load a file as clip ``note`` (1 is the first phrase), as zynthian_engine_clippy.load_clip() does."""
        assert self.lib.loadClip(self.channel, note, path.encode(), beats, start, end, quality, tempo, lock) == note

    def note(self, note):
        return bytes([0x90 | self.channel, note, 1])

    def beat(self):
        return bytes([0xD0 | self.channel, 1])

    def send(self, *messages):
        """Send (frames after 'now', message) pairs; returns the frame time of 'now', the start of a cycle to come."""
        self.source.clear()
        self.lost = self.capture.discontinuities
        now = self.capture.frame_time + 16 * self.period
        self.source.schedule([(now + frames, message) for frames, message in messages])
        return now

    def heard(self, start, nframes):
        """The left output, ``nframes`` samples from frame time ``start`` on (after the last send())."""
        self.runner.run_until(start + nframes + 2 * self.period)
        if self.source.late or self.capture.discontinuities != self.lost:
            raise LostCycle
        cycles = [cycle for cycle in list(self.capture.cycles) if cycle[0] + self.period > start]
        skip = start - cycles[0][0]
        return np.concatenate([samples for _, samples in cycles])[skip:skip + nframes]

    def level(self, frame):
        """The level heard at a frame time (the median of the cycle that begins there)."""
        return float(np.median(self.heard(frame, self.period)))

    def close(self):
        for client in (self.source, self.capture, self.runner):
            client.close()
        self.lib.removePlayer(self.channel)


@pytest.fixture(scope="session")
def libclippy(jack_server):
    reason = missing_lib_reason("zynclippy")
    if reason:
        pytest.skip(reason)
    return load_libzynclippy()


@pytest.fixture
def column(libclippy, jack_server):
    column = Column(libclippy, jack_server)
    yield column
    column.close()


@pytest.fixture
def wav(tmp_path):
    """wav(name, level, seconds): the path of a new mono file with a constant level."""
    def make(name, level, seconds=1.0):
        return write_wav(tmp_path / name, np.full(int(seconds * RATE), level))
    return make
