"""The audio recorder: the recording status follows the program that writes the file (jack_capture)."""

import time

import pytest

from zyngine.zynthian_signal_manager import zynsigman


class Program:
    """Stands in for jack_capture: it runs, or it ended by itself with an exit code."""

    def __init__(self, returncode=None):
        self.returncode = returncode

    def poll(self):
        return self.returncode

    def terminate(self):
        self.returncode = 0


@pytest.fixture
def recorder(state_manager, monkeypatch):
    """The recorder of the running state manager. record(program): start a recording with this program."""
    recorder = state_manager.audio_recorder

    def record(program):
        monkeypatch.setattr("zyngine.zynthian_audio_recorder.Popen", lambda cmd: program)
        return recorder.start_recording()

    recorder.record = record
    return recorder


@pytest.fixture
def states():
    """The recording states that were signalled."""
    states = []

    def cb(state):
        states.append(state)

    zynsigman.register(zynsigman.S_AUDIO_RECORDER, zynsigman.SS_AUDIO_RECORDER_STATE, cb)
    yield states
    zynsigman.unregister(zynsigman.S_AUDIO_RECORDER, zynsigman.SS_AUDIO_RECORDER_STATE, cb)


def test_a_recording_that_ended_by_itself_is_not_shown_any_more(recorder, states):
    """jack_capture ends at once when it can't create the file."""
    assert recorder.record(Program(returncode=254))
    end = time.monotonic() + 5
    while recorder.status and time.monotonic() < end:
        time.sleep(0.02)
    assert not recorder.status
    assert states == [True, False]
    assert recorder.record(Program()), "a new recording can't be started"


def test_a_running_recording_goes_on_until_it_is_stopped(recorder, states):
    assert recorder.record(Program())
    time.sleep(0.6)
    assert recorder.status and states == [True]
    assert recorder.stop_recording()
    assert not recorder.status and states == [True, False]
