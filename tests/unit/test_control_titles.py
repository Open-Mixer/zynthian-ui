"""zyngui.zynthian_gui_controller.set_title(): the title is split at case changes, except if the zctrl says no."""

import types

import pytest

from zyngui.zynthian_gui_controller import zynthian_gui_controller


def shown_title(monkeypatch, title, **zctrl_attrs):
    """Title that set_title() draws on the canvas"""
    import zyngui.zynthian_gui_controller as module
    monkeypatch.setattr(module, "get_cached_font_size", lambda *args: 10)
    monkeypatch.setattr(module.tkFont, "Font", lambda **kwargs: None)
    drawn = {}
    gc = object.__new__(zynthian_gui_controller)
    gc.__dict__.update(hidden=False, zctrl=types.SimpleNamespace(**zctrl_attrs), label_title="title",
                       title_width=100, title_height=30,
                       itemconfigure=lambda obj, text=None, font=None: drawn.update({obj: text}))
    gc.set_title(title)
    return drawn["title"]


@pytest.mark.parametrize("title,shown", [("CutoffFreq", "Cutoff Freq"), ("Trim dB", "Trim d B")])
def test_title_is_split_at_case_changes_by_default(monkeypatch, title, shown):
    assert shown_title(monkeypatch, title) == shown
    assert shown_title(monkeypatch, title, camel_title=True) == shown


@pytest.mark.parametrize("title", ["CutoffFreq", "Trim dB", "16kHz"])
def test_title_is_shown_as_it_is_when_camel_title_is_false(monkeypatch, title):
    assert shown_title(monkeypatch, title, camel_title=False) == title
