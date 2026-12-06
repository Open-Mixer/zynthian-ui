# -*- coding: utf-8 -*-
#
# The UI look's switch (zynthian-ui#53, docs/ui-look-tk-widgets.md): ZYNTHIAN_UI_LOOK chooses the drawing. The
# controller and the plugin panel are drawn in Tk and PIL: tests/test_tk_controller.py and tests/test_omx_panel_tk.py
# hold them. Here ui_look is the real zynthian_gui_config.py's own lines, run under each look's environment; the helpers
# (Canvas, Font, Zctrl) are shared.
#
# Copyright (C) 2026 Pau Aliagas <linuxnow@gmail.com>
# SPDX-License-Identifier: GPL-2.0-or-later

import ast
import importlib.util
import json
import os
import types
import unittest


try:
    from PIL import Image
except ImportError:  # the Pi has PIL, CI installs it
    Image = None

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CONFIG = os.path.join(ROOT, "zyngui", "zynthian_gui_config.py")
CONTROLLER = os.path.join(ROOT, "zyngui", "zynthian_gui_controller.py")
CI = os.environ.get("CI") == "true"  # where a skip is a test that ran nothing: refused

# The looks as zynthian-sys declares them (config/ui-looks/*.sh): the ZYNTHIAN_UI_COLOR_* each sets
STOCK = {"ZYNTHIAN_UI_COLOR_BG": "#000000", "ZYNTHIAN_UI_COLOR_TX": "#ffffff", "ZYNTHIAN_UI_COLOR_TX_OFF": "#e0e0e0",
         "ZYNTHIAN_UI_COLOR_ON": "#ff0000", "ZYNTHIAN_UI_COLOR_OFF": "#5a626d", "ZYNTHIAN_UI_COLOR_LOW_ON": "#b00000",
         "ZYNTHIAN_UI_COLOR_HL": "#00c000", "ZYNTHIAN_UI_COLOR_ML": "#f0f000", "ZYNTHIAN_UI_COLOR_PANEL_BG": "#3a424d",
         "ZYNTHIAN_UI_COLOR_PANEL_HL": "#2a323d", "ZYNTHIAN_UI_COLOR_INFO": "#8080ff", "ZYNTHIAN_UI_COLOR_MIDI": "#19b1f7",
         "ZYNTHIAN_UI_COLOR_ALT": "#ff00ff", "ZYNTHIAN_UI_COLOR_ALT2": "#ff9000", "ZYNTHIAN_UI_COLOR_ERROR": "#ff0000",
         "ZYNTHIAN_UI_COLOR_WARN": "#ff9000"}
# the knob's metal as the vintage preset carries it (zynthian-sys config/ui-looks/vintage.sh)
KNOB = {"ZYNTHIAN_UI_COLOR_KNOB_FACE": "#7d848b", "ZYNTHIAN_UI_COLOR_KNOB_EDGE": "#a9b0b7",
        "ZYNTHIAN_UI_COLOR_KNOB_CAP_HI": "#b9c0c6", "ZYNTHIAN_UI_COLOR_KNOB_KNURL": "#5d646b",
        "ZYNTHIAN_UI_COLOR_KNOB_POINTER": "#f4efe2", "ZYNTHIAN_UI_COLOR_SWITCH_TRACK": "#3b4046",
        "ZYNTHIAN_UI_COLOR_SWITCH_THUMB": "#a9b0b7"}
VINTAGE = {"ZYNTHIAN_UI_COLOR_BG": "#0b0e11", "ZYNTHIAN_UI_COLOR_TX": "#eaf0f4", "ZYNTHIAN_UI_COLOR_TX_OFF": "#8a97a3",
           "ZYNTHIAN_UI_COLOR_ON": "#e8732c", "ZYNTHIAN_UI_COLOR_OFF": "#0d1115", "ZYNTHIAN_UI_COLOR_LOW_ON": "#693d24",
           "ZYNTHIAN_UI_COLOR_HL": "#e9dfc6", "ZYNTHIAN_UI_COLOR_ML": "#f2b03a", "ZYNTHIAN_UI_COLOR_PANEL_BG": "#15191e",
           "ZYNTHIAN_UI_COLOR_PANEL_HL": "#242b33", "ZYNTHIAN_UI_COLOR_INFO": "#8a97a3", "ZYNTHIAN_UI_COLOR_MIDI": "#34d17b",
           "ZYNTHIAN_UI_COLOR_ALT": "#34d17b", "ZYNTHIAN_UI_COLOR_ALT2": "#f2b632", "ZYNTHIAN_UI_COLOR_ERROR": "#ff5a4d",
           "ZYNTHIAN_UI_COLOR_WARN": "#ffbf3d", "ZYNTHIAN_UI_LOOK": "vintage", **KNOB}
# The Tk drawing's tokens as omx-panel declares them (schema/tk-skin.json) and its vintage skin values them
# (skins/vintage/tk.json): both copied from omx-panel lane/skin-zynthian-look (598595b, ab11a0e) into tests/fixtures/omx_panel.
TK_DECLARATION = json.load(open(os.path.join(HERE, "fixtures", "omx_panel", "tk-skin.json")))
TK_DRAWING = [t for t in TK_DECLARATION["tokens"] if t["readBy"] == "tk-drawing"]
_VINTAGE_SKIN = json.load(open(os.path.join(HERE, "fixtures", "omx_panel", "skins", "vintage", "tk.json")))["values"]
# the geometry, as the generated preset writes it: every value a string, the number's own text
GEOMETRY = {t["name"]: str(_VINTAGE_SKIN[t["name"]]) for t in TK_DRAWING if t["type"] in ("number", "integer")}
VINTAGE.update(GEOMETRY)

def config_under(environ):
    """zynthian_gui_config's colour roles and ui_look under <environ>: its own module-level lines, run in order."""
    tree = ast.parse(open(CONFIG).read())
    names = lambda n: {x.id for x in ast.walk(n) if isinstance(x, ast.Name)}
    lines = [n for n in tree.body if (isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)
                                      and (n.targets[0].id.startswith(("color_", "tk_", "TK_")) or n.targets[0].id == "ui_look"))
             or (isinstance(n, ast.FunctionDef) and n.name.startswith("_tk_"))
             or (isinstance(n, ast.If) and "ui_look" in names(n.test))]
    said = []
    log = types.SimpleNamespace(warning=lambda msg, *a: said.append(msg % a if a else msg), error=lambda *a: said.append(a))
    space = {"os": types.SimpleNamespace(environ=dict(environ)), "logging": log}
    exec(compile(ast.Module(body=lines, type_ignores=[]), CONFIG, "exec"), space)
    values = {k: v for k, v in space.items() if k.startswith(("color_", "tk_", "TK_")) or k == "ui_look"}
    values["said"] = said
    return values


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# ---- Tk, as the controller sees it: a canvas that records its items

class Canvas:
    """A Tk canvas as a dict of items, each its options; tags, state and coords as the widget sets them."""

    def __init__(self, parent=None, **kw):
        self.kw, self.items, self.n = kw, {}, 0
        self.order = []  # the stacking order, bottom first
        self._w = self._h = 1

    def _item(self, kind, *xy, **kw):
        self.n += 1
        self.items[self.n] = {"kind": kind, "coords": xy, "state": "normal", **kw}
        self.order.append(self.n)
        return self.n

    def create_arc(self, *xy, **kw): return self._item("arc", *xy, **kw)
    def create_text(self, *xy, **kw): return self._item("text", *xy, **kw)
    def create_rectangle(self, *xy, **kw): return self._item("rectangle", *xy, **kw)
    def create_polygon(self, *xy, **kw): return self._item("polygon", *xy, **kw)
    def create_image(self, *xy, **kw): return self._item("image", *xy, **kw)

    def _ids(self, item):
        if isinstance(item, str):
            return [i for i, o in self.items.items() if item in (o.get("tags") or ())]
        return [item]

    def itemconfig(self, item, **kw):
        for i in self._ids(item):
            self.items[i].update(kw)

    itemconfigure = itemconfig

    def coords(self, item, *xy):
        """Tk's: with no coordinates, the item's as a list (a query moves nothing)."""
        if not xy:
            return list(self.items[item]["coords"])
        self.items[item]["coords"] = xy

    def delete(self, item):
        for i in self._ids(item):
            self.items.pop(i, None)
            self.order.remove(i)

    def tag_raise(self, item, above=None):
        for i in self._ids(item):
            self.order.remove(i)
            self.order.append(i)
    def bind(self, *a, **kw): pass
    def winfo_width(self): return self._w
    def winfo_height(self): return self._h
    def bbox(self, item):
        """Tk's: the item's box where it stands, a 10 px square about its first point."""
        xy = self.items[item]["coords"] if item in self.items else ()
        x, y = (xy[0], xy[1]) if len(xy) >= 2 else (5, 5)
        return (x - 5, y - 5, x + 5, y + 5)

    def of(self, kind):
        return [o for o in self.items.values() if o["kind"] == kind]


class Font:
    def __init__(self, family=None, size=12, **kw): self.size = size
    def copy(self): return Font(size=self.size)
    def measure(self, text): return 6 * len(text)
    def metrics(self, name): return {"linespace": int(1.2 * abs(self.size)) + 1}[name]
    def config(self, size=None, **kw):
        if size is not None:
            self.size = size
    configure = config


class Zctrl:
    def __init__(self, **kw):
        self.symbol, self.short_name, self.name = "cutoff", "Cutoff", "Cutoff"
        self.value, self.value_min, self.value_max, self.value_default = 0.25, 0.0, 1.0, 0.5
        self.ticks = self.labels = None
        self.is_logarithmic = self.is_path = self.is_integer = self.is_toggle = self.readonly = False
        self.position_law = None
        self.toggle_declared = None  # the engine's own word on toggles (zynthian_controller): None where it said none
        self.nudge_factor = self.nudge_factor_fine = 0.01
        self.midi_cc_mode = -1  # zynthian_controller's default: no CC mode detected (the learn indicator reads it)
        self.__dict__.update(kw)
        self.value_range = self.value_max - self.value_min

    def get_value2index(self): return self.ticks.index(self.value)
    def get_value2label(self): return self.labels[self.get_value2index()] if self.labels else str(self.value)
    def set_value(self, v, *a): self.value = v


# ---- The switch

class LookSwitch(unittest.TestCase):
    def test_unset_is_stock(self):
        self.assertEqual(config_under(STOCK)["ui_look"], "stock")

    def test_stock_and_vintage_are_the_looks(self):
        self.assertEqual(config_under({**STOCK, "ZYNTHIAN_UI_LOOK": "stock"})["ui_look"], "stock")
        self.assertEqual(config_under(VINTAGE)["ui_look"], "vintage")

    def test_a_word_that_is_no_look_is_refused_by_name_and_draws_stock(self):
        values = config_under({**STOCK, "ZYNTHIAN_UI_LOOK": "chrome"})
        self.assertEqual(values["ui_look"], "stock")
        self.assertTrue(any("chrome" in str(s) for s in values["said"]), values["said"])


if __name__ == "__main__":
    unittest.main()
