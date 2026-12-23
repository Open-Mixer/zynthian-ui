"""What the loading screen shows while the state manager is busy: the title, and the details below it."""

import threading
from unittest.mock import MagicMock

import pytest

from zyngui import zynthian_gui_config
from zyngui.zynthian_gui import zynthian_gui
from zyngui.zynthian_gui_loading import zynthian_gui_loading


class Canvas(dict):
    def itemconfig(self, item, text, fill):
        self[item] = str(text)


@pytest.fixture
def gui(state_manager, monkeypatch):
    """The UI on the snapshot screen, without its window, with the real loading screen: its two texts are gui.texts."""
    for name in ("color_error", "color_header_tx", "color_tx_off"):
        monkeypatch.setattr(zynthian_gui_config, name, name, raising=False)
    loading = zynthian_gui_loading.__new__(zynthian_gui_loading)
    loading.canvas, loading.title_text, loading.details_text, loading.show = Canvas(), "title", "details", MagicMock()
    gui = zynthian_gui.__new__(zynthian_gui)
    gui.state_manager, gui.screen_lock = state_manager, threading.RLock()
    gui.screens, gui.current_screen, gui.hide_screens = {"loading": loading}, "snapshot", MagicMock()
    gui.texts = loading.canvas
    return gui


@pytest.mark.parametrize("opened", [False, True], ids=["fails_at_once", "fails_later"])
def test_the_reason_is_shown_when_the_card_is_full(gui, state_manager, monkeypatch, opened):
    """The error comes before or after the UI has opened the loading screen. It must stay for the 2 s it is shown."""
    shown = []

    def sleep(secs):
        for _ in range(3):
            gui.busy_screen_update()
            shown.append(dict(gui.texts))

    monkeypatch.setattr("zyngine.zynthian_state_manager.sleep", sleep)
    if opened:
        monkeypatch.setattr(state_manager, "get_state", lambda: gui.busy_screen_update() or {})
    assert not state_manager.save_snapshot("/dev/full")
    assert shown == [{"title": "ERROR saving snapshot", "details": "[Errno 28] No space left on device"}] * 3


@pytest.mark.parametrize("kind", ["message", "error", "warning", "success"])
def test_the_details_of_a_message_are_kept(state_manager, kind):
    state_manager.start_busy("test")
    getattr(state_manager, f"set_busy_{kind}")("title", "the details")
    assert getattr(state_manager, f"get_busy_{kind}")() == "title"
    assert state_manager.get_busy_details() == "the details"


def test_a_message_opens_the_loading_screen(gui, state_manager):
    state_manager.start_busy("test")
    gui.busy_screen_update()
    assert gui.current_screen == "snapshot"
    state_manager.set_busy_message("loading snapshot")
    state_manager.set_busy_details("001-Song")
    gui.busy_screen_update()
    assert gui.current_screen == "loading"
    assert gui.texts == {"title": "loading snapshot", "details": "001-Song"}
