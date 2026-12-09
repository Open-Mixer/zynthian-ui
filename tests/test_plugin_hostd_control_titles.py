# -*- coding: utf-8 -*-
#
# The title of a plugin-hostd controller: its label, then its unit's symbol as the contract writes it. plugin-hostd's
# param_info and a descriptor's travel give the unit as the contract's WORD (omx-contract-data's param domain,
# PARAM_UNITS: `none`, `percent`, `dBPerOct`), and the screen showed that word: "Input none", "Mix percent", "Slope
# dBPerOct". The word is shown as its `x-symbol` ("", "%", "dB/oct"), verbatim. And the controller's title is never
# camel-split: zynthian_gui_controller splits a title at each lower-to-upper change for an LV2 symbol such as
# "CutoffFreq", which cut the symbol dB into "d B" ("Trim d B"); omx-panel's labels are words already.
# tests/fixtures/contract_dir/param/param.json is the file omx-contract-data 0.24.1 installs, byte for byte.
#
# Copyright (C) 2026 Pau Aliagas <linuxnow@gmail.com>
# SPDX-License-Identifier: GPL-2.0-or-later

import importlib.util
import os
import sys
import types
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [HERE, ROOT]
FIXTURE = os.path.join(HERE, "fixtures", "contract_dir")

from test_engine_plugin_hostd import ph  # noqa: E402
from zyngine.zynthian_controller import zynthian_controller  # noqa: E402


def load_gui_controller():
    """zyngui/zynthian_gui_controller.py over a stand-in Tk: the title it would draw, recorded."""
    config = mock.MagicMock(font_family="Audiowide", font_size=16, ui_look="stock")  # what the module reads at import
    modules = {"zyngui": types.ModuleType("zyngui"), "zyngui.zynthian_gui_config": config, "tkinter": mock.MagicMock(Canvas=type("Canvas", (), {})),
               "tkinter.font": mock.MagicMock()}
    modules["zyngui"].__path__ = []
    modules["zyngui"].zynthian_gui_config = config
    with mock.patch.dict(sys.modules, modules):
        spec = importlib.util.spec_from_file_location("gui_controller_under_test",
                                                      os.path.join(ROOT, "zyngui", "zynthian_gui_controller.py"))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    return module


class unit_symbols(unittest.TestCase):

    def setUp(self):
        os.environ["OMX_CONTRACT_PATH"] = FIXTURE
        self.addCleanup(os.environ.pop, "OMX_CONTRACT_PATH", None)
        ph.unit_symbols.cache_clear()

    def test_a_unit_word_is_shown_as_its_symbol(self):
        self.assertEqual([ph.unit_symbol(w) for w in ("none", "percent", "dBPerOct", "dB", "Hz", "ms")],
                         ["", "%", "dB/oct", "dB", "Hz", "ms"])

    def test_no_unit_is_no_text(self):
        for word in (None, "", "-", "unknown", "none"):
            self.assertEqual(ph.unit_symbol(word), "", word)

    def test_the_title_is_the_label_and_the_symbol(self):
        self.assertEqual(ph.control_title("Input", "none"), "Input")
        self.assertEqual(ph.control_title("Trim", "dB"), "Trim dB")
        self.assertEqual(ph.control_title("Comp Mix", "percent"), "Comp Mix %")
        self.assertEqual(ph.control_title("HPF Slope", "dBPerOct"), "HPF Slope dB/oct")
        self.assertNotIn("none", ph.control_title("EQ Bands", "none"))

    def test_a_word_the_contract_does_not_list_shows_no_unit(self):
        # PARAM_UNITS is the one list of units: a word it does not declare is no unit, and the title is the label alone
        self.assertEqual(ph.unit_symbol("furlongs"), "")
        self.assertEqual(ph.control_title("Reach", "furlongs"), "Reach")


class titles_are_not_camel_split(unittest.TestCase):

    def drawn_title(self, zctrl, title):
        module = load_gui_controller()
        drawn = []
        ctrl = types.SimpleNamespace(hidden=False, zctrl=zctrl, label_title=1, title_width=100, title_height=20,
                                     itemconfigure=lambda obj, text, font, **kw: drawn.append(text),
                                     winfo_width=lambda: 200)
        ctrl.set_text = lambda *a, **k: module.zynthian_gui_controller.set_text(ctrl, *a, **k)
        ctrl.word_wrap = lambda *a: 100
        with mock.patch.object(module, "get_cached_font_size", return_value=12), mock.patch.object(module, "tkFont"):
            module.zynthian_gui_controller.set_title(ctrl, title)
        return drawn[-1]

    def test_a_plugin_hostd_title_keeps_its_unit_symbol_whole(self):
        z = zynthian_controller(None, "1", {"name": "Trim dB", "camel_title": False})
        self.assertEqual(self.drawn_title(z, z.short_name), "Trim dB")
        self.assertNotIn("d B", self.drawn_title(z, "Gate Threshold dB"))

    def test_any_other_title_is_split_as_upstream_does(self):
        z = zynthian_controller(None, "CutoffFreq", {"name": "CutoffFreq"})
        self.assertEqual(self.drawn_title(z, z.short_name), "Cutoff Freq")


class a_word_is_never_broken(unittest.TestCase):
    """zynthian-ui#172: at 480x320 and on the V5 layout a word wider than its place at the smallest font was wrapped
    by Tk inside the word: the value "Compresso r" (omx-comp's Kind), the title "Detector Oversam pling". A text wraps
    at its place, or at its widest word's own width up to the widget's less 8 px; and the value, centred on the knob
    at the V5 layout's right edge, is moved along until it is whole on the widget."""

    class Font:
        def __init__(self, *a, **kw):
            pass

        def measure(self, text):
            return 7 * len(text)  # a character 7 px wide at the smallest font

        def copy(self):
            return self

        def config(self, **kw):
            pass

    def ctrl(self, widget=110, at=(55, 40)):
        module = load_gui_controller()
        items = {7: {"xy": at}, 1: {"xy": (4, 4)}}

        def itemconfig(item, **kw):
            items[item].update(kw)

        def bbox(item):
            o = items[item]
            w = min(o.get("width") or 1e9, 7 * max(len(l) for l in str(o.get("text", "")).split(" ")) if o.get("text") else 0)
            return (o["xy"][0] - w / 2, o["xy"][1] - 8, o["xy"][0] + w / 2, o["xy"][1] + 8)

        def coords(item, *xy):
            if xy:
                items[item]["xy"] = xy
            return list(items[item]["xy"])

        c = types.SimpleNamespace(selector_counter=True, zctrl=None, value_font=self.Font(), value_width=60, value_text=7,
                                  label_title=1, hidden=False, graph_type=1, GUI_CTRL_ARC=1, winfo_width=lambda: widget,
                                  itemconfig=itemconfig, itemconfigure=itemconfig, coords=coords, bbox=bbox)
        cls = module.zynthian_gui_controller
        for name in ("word_wrap", "keep_on_widget", "set_text"):
            setattr(c, name, (lambda f: lambda *a, **k: f(c, *a, **k))(getattr(cls, name)))
        c.plot = lambda value: (setattr(c, "value_print", value), cls.plot_value_arc(c))
        return module, c, items

    def test_a_value_word_wider_than_the_arc_wraps_at_its_own_width(self):
        _, c, items = self.ctrl()
        c.plot("Compressor")
        self.assertEqual(items[7]["text"], "Compressor")
        self.assertGreaterEqual(items[7]["width"], 70, "the whole word: Tk breaks none at its width")
        self.assertLessEqual(items[7]["width"], 102, "within the widget")

    def test_words_that_fit_wrap_at_the_arc_as_upstream(self):
        _, c, items = self.ctrl()
        c.plot("Peak Hold")
        self.assertEqual(items[7]["width"], 60)
        self.assertEqual(items[7]["xy"], (55, 40), "a value that fits stays on the knob's centre")

    def test_never_past_the_widget(self):
        _, c, items = self.ctrl()
        c.plot("Compressorcompressor")
        self.assertEqual(items[7]["width"], 102)

    def test_the_value_at_the_right_edge_is_moved_until_whole_and_back_when_it_fits(self):
        _, c, items = self.ctrl(widget=118, at=(80, 40))  # V5: the knob's centre at ww - radius - 2
        c.plot("Compressor")
        l, _, r, _ = c.bbox(7)
        self.assertGreaterEqual(l, 2)
        self.assertLessEqual(r, 116, "whole on the widget")
        c.plot("Gate")
        self.assertEqual(items[7]["xy"][0], 80, "a shorter value is centred on the knob again")

    def test_a_title_word_wider_than_its_place_wraps_at_its_own_width(self):
        module, c, items = self.ctrl(widget=118)
        with mock.patch.object(module, "tkFont", types.SimpleNamespace(Font=self.Font)), \
                mock.patch.object(module, "get_cached_font_size", return_value=8):
            c.set_text(1, "Detector Oversampling", 46, 60, False)
        self.assertEqual(items[1]["text"], "Detector Oversampling")
        self.assertGreaterEqual(items[1]["width"], 84, "Oversampling whole")
        self.assertLessEqual(items[1]["width"], 110)


if __name__ == "__main__":
    unittest.main()
