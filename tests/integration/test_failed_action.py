"""The thread that runs the actions of the buttons and foot switches, when one of them fails."""

from queue import SimpleQueue

import pytest

from zyngine.zynthian_signal_manager import zynsigman
from zyngui import zynthian_gui_config
from zyngui.zynthian_gui import zynthian_gui


@pytest.fixture
def events(state_manager, monkeypatch):
    """What happens, in order: an action that was done, a message in the title bar, (error, seconds) on the loading
    screen, which are seconds without buttons."""
    events = []

    def send_queued(signal, subsignal, **kwargs):
        if (signal, subsignal) == (zynsigman.S_GUI, zynsigman.SS_GUI_SHOW_MESSAGE):
            events.append(kwargs["message"])

    monkeypatch.setattr(zynsigman, "send_queued", send_queued)
    monkeypatch.setattr("zyngui.zynthian_gui.sleep", lambda secs: events.append((state_manager.get_busy_error(), secs)))
    return events


@pytest.fixture
def press(state_manager, events, monkeypatch):
    """press(action, ...): one button after the other. 'broken' fails, and 'broken_load' while it shows it is busy."""
    monkeypatch.setattr(zynthian_gui_config, "num_zynswitches", 4, raising=False)

    def action(name, params):
        if name == "broken_load":
            state_manager.start_busy("load", "loading")
        if name.startswith("broken"):
            raise ValueError("no such preset")
        events.append(name)

    def press(*actions):
        gui = zynthian_gui.__new__(zynthian_gui)
        gui.state_manager, gui.callable_ui_action, gui.cuia_queue = state_manager, action, SimpleQueue()
        gui.exit_flag, gui.zynswitch_autolong_disabled = False, True
        for event in (*actions, "__EXIT__"):
            gui.cuia_queue.put(event)
        gui.task_cuia_thread()
    return press


def test_a_failed_action_is_shown_and_the_next_button_works_at_once(press, events):
    press("broken", "good")
    assert events == ["ERROR broken: no such preset", "good"]


def test_an_action_that_fails_while_busy_shows_its_error_on_the_loading_screen(press, events, state_manager):
    press("broken_load", "good")
    assert events == [("ERROR CUIA broken_load: None", 3), "good"]
    assert not state_manager.is_busy()
