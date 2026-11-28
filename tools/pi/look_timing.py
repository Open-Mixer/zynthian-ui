# -*- coding: utf-8 -*-
#
# How long the look takes to draw, on the device it runs on (by hand, not collected by CI): the timing proof of
# docs/ui-look-tk-widgets.md (zynthian-ui#93), stage 1 (the controller) and stage 2 (the plugin panel). The control
# screen is the UI's own (zyngui/zynthian_gui_control.py) over a REAL plugin in plugin-hostd, built exactly as
# tools/panel_screens.py builds it (this file reuses its harness and its settings: W H LOOK VINTAGE WIRING PHD_PORT
# PHD_URIS PANEL_DRAW). For each plugin, on its first page:
#
#   controller  each of the page's controllers turned through N values (TIMING_N, 200): the value is set outside the
#               clock, then that controller's plot (calculate_plot_values, plot_value) and Tk's idle drawing are timed
#   plot-task   the same values, the whole plot task's call (plot_zctrls: the page's controllers and its widget)
#   face        the knob's face built from a cold cache at the controller's size (vintage only), and its Tk photo
#   panel       a plugin with its own panel screen: one of its controls turned through N values, the widget's refresh
#               (refresh_gui) and Tk's idle drawing timed
#
# Each measure prints one line "TIMING {json}" (count, p50, p99, max in ms) and they are all written to
# $OUT/timing-<W>x<H>-<LOOK>.json. The budgets: a controller update p99 under 1 ms (docs/ui-look-tk-widgets.md,
# "Cost on the Pi 5"), a panel update p99 at most one display frame, 16.7 ms (docs/blit-per-frame-on-the-pi.md). Over
# budget fails the run, naming the measure; TIMING_REPORT=1 reports and never fails (the base's own walk, to compare).
#
#   On x86, the smoke run: tools/shots/capture.sh --script tools/pi/look_timing.py --plugins "comp eq8" --sizes 800x480
#   On the Pi (Xvfb or the device's own display, the UI stopped, a plugin-hostd on PHD_PORT):
#     DISPLAY=:9 W=800 H=480 LOOK=vintage VINTAGE=/zynthian/zynthian-sys/config/ui-looks/vintage.sh OUT=/tmp/timing \
#     PHD_PORT=17556 PHD_URIS="clap:/usr/lib/clap/omx-comp.clap#org.openmixer.comp" \
#     python3 -m pytest -s -o timeout=0 tools/pi/look_timing.py
#
# Copyright (C) 2026 Pau Aliagas <linuxnow@gmail.com>
# SPDX-License-Identifier: GPL-2.0-or-later

import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import panel_screens as ps  # noqa: E402  the screens' harness and settings, the native layer's fakes first

N = int(os.environ.get("TIMING_N", "200"))
REPORT_ONLY = os.environ.get("TIMING_REPORT") == "1"
BUDGET_MS = {"controller": 1.0, "panel": 1000.0 / 60}


def stats(samples):
    s = sorted(samples)
    pick = lambda q: s[min(len(s) - 1, int(round(q * (len(s) - 1))))]  # noqa: E731
    return {"count": len(s), "p50": round(pick(0.5), 4), "p99": round(pick(0.99), 4), "max": round(s[-1], 4)}


def values(z, n):
    """n values across the controller's travel, end to end and back, never two equal in a row."""
    if z.ticks:
        ticks = list(z.ticks)
        return [ticks[k % len(ticks)] for k in range(n)]
    lo, hi = z.value_min, z.value_max
    out = []
    for k in range(n):
        u = (k % 50) / 49
        u = u if (k // 50) % 2 == 0 else 1 - u
        out.append(lo + (hi - lo) * u)
    return out


class Timing(ps.Screens):
    test_every_page_of_each_plugin = None  # the screens' own walk is not this file's

    def clock(self, fn):
        t0 = time.perf_counter()
        fn()
        ps.cfg.top.update_idletasks()
        return (time.perf_counter() - t0) * 1000.0

    def test_the_look_within_its_budget(self):
        results, over = [], []
        for n, uri in enumerate(ps.URIS, 1):
            proc = self.add_real(uri, n)
            engine = proc.engine
            deadline = time.monotonic() + 30
            while not engine.drawn and time.monotonic() < deadline and not engine._ctrl_screens:
                time.sleep(1)
                engine.set_drawn_view()
            screen = self.control_screen(proc)
            screen.build_view()
            screen.fill_list()
            screen.show()
            pages = [i for i, row in enumerate(screen.list_data) if len(row) >= 5 and row[1] != -1]
            screen.set_mode_control()
            screen.select(pages[0])
            for _ in range(3):
                ps.cfg.top.update()
                screen.plot_zctrls(force=True)
            stem = ps.slug(uri.rpartition("/")[2].split(".")[0])
            # the controllers: a value set, then what the plot task does for that controller and Tk's drawing
            samples, plots = [], []
            for g in screen.zgui_controllers or []:
                z = g.zctrl
                if z is None or z.readonly:
                    continue
                for v in values(z, N):
                    z.set_value(v)
                    samples.append(self.clock(lambda g=g: (g.calculate_plot_values(), g.plot_value())))
                    z.is_dirty = True
                    plots.append(self.clock(screen.plot_zctrls))  # the whole task: the page's controllers and widget
            if samples:
                results.append(dict(plugin=stem, measure="controller", **stats(samples)))
                results.append(dict(plugin=stem, measure="plot-task", **stats(plots)))
            # the knob's face from a cold cache, at the controllers' size, and its photo (vintage: the PIL face)
            tk_look = sys.modules.get("zyngui.zynthian_gui_controller_tk")
            knobs = [g for g in screen.zgui_controllers or [] if getattr(g, "kind", None) == "knob"]
            if tk_look and knobs:
                size = 2 * knobs[0].geometry()[2]
                builds, photos = [], []
                for _ in range(10):
                    tk_look.FACES.clear()
                    t0 = time.perf_counter()
                    face = tk_look.knob_face(size, tk_look.tokens(), tk_look.geometry())
                    builds.append((time.perf_counter() - t0) * 1000.0)
                    t0 = time.perf_counter()
                    knobs[0].photo_of(face)
                    photos.append((time.perf_counter() - t0) * 1000.0)
                results.append(dict(plugin=stem, measure="face", size=size, **stats(builds)))
                results.append(dict(plugin=stem, measure="face-photo", size=size, **stats(photos)))
            # the plugin's own panel screen: one of its controls through N values, the widget's refresh timed
            widgets = [w for w in screen.widgets.values() if hasattr(w, "refresh_drawn") and w.shown]
            if widgets:
                w = widgets[0]
                ps.cfg.top.update()
                w.refresh_gui()
                zs = [z for _, z in getattr(w, "controls", []) if not z.readonly] or [z for z in w.zctrls() if z]
                samples = []
                for v in values(zs[0], N):
                    zs[0].set_value(v)
                    samples.append(self.clock(w.refresh_gui))
                results.append(dict(plugin=stem, measure="panel", drawn=type(w.drawn).__name__ if w.drawn else "strips",
                                    **stats(samples)))
            screen.hide()
            screen.destroy()
        for r in results:
            r.update(W=ps.W, H=ps.H, look=ps.LOOK, draw=getattr(ps, "PANEL_DRAW", "image"))
            print("TIMING " + json.dumps(r), flush=True)
            budget = BUDGET_MS.get(r["measure"])
            if budget is not None and r["p99"] > budget:
                over.append(f"{r['plugin']} {r['measure']}: p99 {r['p99']} ms over {budget:.1f} ms")
        os.makedirs(ps.OUT, exist_ok=True)
        with open(os.path.join(ps.OUT, f"timing-{ps.W}x{ps.H}-{ps.LOOK}.json"), "w") as f:
            json.dump(results, f, indent=1)
        self.assertTrue(results, "nothing was measured")
        if not REPORT_ONLY:
            self.assertEqual(over, [], "over budget")


if __name__ == "__main__":
    import unittest
    unittest.main()
