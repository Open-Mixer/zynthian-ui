#!/usr/bin/python3
# -*- coding: utf-8 -*-
# Stage 3 of the Tk look (docs/ui-look-tk-widgets.md, zynthian-ui#93, #117): the plugin panel is drawn in Tk
# (zyngui/zynthian_omx_panel_tk.py) and its meters through omx-dsp's view law (zyngine/zynthian_meter_view.py), so
# omx-panel's renderer and its door go. No file of the tree names the renderer's library, its ctypes door, the image
# blitter, the switch that selected them or the renderer's look table; the panel's data helpers (what a screen shows,
# the curve's words and binding, the spectrum feed) are read from their own module. The design note keeps the history
# and is not held here.
#
# Copyright (C) 2026 Pau Aliagas <linuxnow@gmail.com>
# SPDX-License-Identifier: GPL-2.0-or-later

import importlib.util
import os
import re
import subprocess
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

GONE = ("libomx-panel-render", "zynthian_omx_panel_view", "ZYNTHIAN_OMX_PANEL_RENDER", "zynthian_gui_omx_panel_image",
        "ZYNTHIAN_OMX_PANEL_DRAW", "PANEL_DRAW=image", "zynthian_ui_look", "omx_panel_render.h")
NOT_HELD = ("docs/ui-look-tk-widgets.md", "tests/test_panel_renderer_gone.py")
DATA = os.path.join(ROOT, "zyngine", "zynthian_omx_panel_data.py")


def tracked():
    out = subprocess.run(["git", "-C", ROOT, "ls-files", "-z"], capture_output=True, check=True).stdout
    return [p for p in out.decode().split("\0") if p and p not in NOT_HELD and not p.startswith("docs/panels/")]


class TheRendererIsGone(unittest.TestCase):

    def test_no_file_names_the_renderer_or_its_door(self):
        pattern = re.compile("|".join(re.escape(w) for w in GONE))
        found = []
        for path in tracked():
            full = os.path.join(ROOT, path)
            if not os.path.isfile(full) or os.path.islink(full):
                continue
            with open(full, "rb") as f:
                text = f.read().decode("utf-8", "replace")
            found += [f"{path}: {m.group(0)}" for m in pattern.finditer(text)]
            if any(w in os.path.basename(path) for w in GONE):
                found.append(f"{path}: the file itself")
        self.assertEqual(found, [], "the renderer is still named")

    def test_the_data_helpers_are_read_from_their_own_module(self):
        self.assertTrue(os.path.isfile(DATA), "no zyngine/zynthian_omx_panel_data.py")
        spec = importlib.util.spec_from_file_location("omx_panel_data_gone", DATA)
        data = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(data)
        for name in ("drawn_parts", "screen_part", "curve_words", "panel_words", "panel_word", "curve_bind_line",
                     "curve_points", "curve_stems", "output_set", "rta_argv", "rta_taps", "rta_window", "rta_bands",
                     "rta_frame", "SpectrumFeed"):
            self.assertTrue(hasattr(data, name), name)


if __name__ == "__main__":
    unittest.main()
