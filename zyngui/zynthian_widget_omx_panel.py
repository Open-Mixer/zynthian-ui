#!/usr/bin/python3
# -*- coding: utf-8 -*-
# ******************************************************************************
# ZYNTHIAN PROJECT: Zynthian GUI
#
# Zynthian Widget: a page of an OpenMixer panel's controls on a Tk canvas
#
# A plugin whose panel has a bar group, a curve or a meter is drawn by omx-panel's renderer, the one library every
# OpenMixer surface draws a panel with (zynthian_omx_panel_view): the sections of the controls on the screen, a curve's
# section above them on every page, and the meters, the same for a CLAP and an LV2 plugin. The renderer answers the
# pointer, the wheel and the keys with the same gesture vocabulary; plugin-hostd computes each curve's points and its
# feedback port gives the meters. Without the renderer the strips below are drawn, and the reason is logged once.
#
# Under a curve the renderer can draw the measured spectrum (the Zynthian RTA's wiring): while the
# panel is shown and a display takes one, omx-rta-read runs as the panel's child, reading the taps the mode shows
# (the console's pre | post | both, and the delta), and the newest frame is handed to the view on each refresh. The
# child is ended and reaped when the panel is hidden, rebuilt or destroyed; a tap the mode shows that the engine
# does not answer, or a missing reader, leaves the curve without a spectrum, said once.
#
# Each control is a strip that moves with omx-panel's one gesture vocabulary (zynthian_panel_gestures): press and drag,
# Shift for fine, the wheel and the arrow keys for a step (Shift for five), double-click or Backspace for the declared
# default, a tap to select, a long press for `more`. The unit and the taper are the control's own; every number is
# read from omx-panel's schema/gestures.json at run time. Without it the strips are drawn and move with nothing.
#
# Copyright (C) 2026 Pau Aliagas <linuxnow@gmail.com>
#
# This program is free software; you can redistribute it and/or modify it under the terms
# of the GNU General Public License as published by the Free Software Foundation; either
# version 2 of the License, or any later version. See the LICENSE.txt file.
# ******************************************************************************

import logging
import os
import time
import tkinter
import types

import zynautoconnect

from zyngine import zynthian_omx_panel_view as panel_view
from zyngine import zynthian_panel_gestures as gestures
from zyngine import zynthian_position_law as position_law
from zyngine import zynthian_touch_layer as touch
from zyngine import zynthian_ui_look as ui_look
from zyngui import zynthian_gui_config
from zyngui import zynthian_gui_omx_panel_image as panel_image
from zyngui import zynthian_omx_panel_tk as panel_tk
from zyngui.zynthian_widget_base import zynthian_widget_base

MARGIN = 10
# A Zynthian makes Tk pointer events of its touch screen's touches (zyngui.multitouch, ~100 ms after the finger; X's own
# pointer too where xinput did not disable it). While the panel reads the screen's fingers itself (EvdevSource), a
# pointer event while a finger is down, or this long after the last finger moved or lifted, is one of those: dropped.
TOUCH_ECHO_S = 0.3
_said = set()


def draws_with():
    """How the panel is drawn: "tk", Zynthian's own drawing (zynthian_omx_panel_tk), unless ZYNTHIAN_OMX_PANEL_DRAW is
    "image", omx-panel's renderer, kept only until zynthian-ui#93 stage 3 removes it (the reference pictures)."""
    return "image" if os.environ.get("ZYNTHIAN_OMX_PANEL_DRAW") == "image" else "tk"


def log_once(key, msg, *args):
    if key not in _said:
        _said.add(key)
        logging.warning(msg, *args)


class zynthian_widget_omx_panel(zynthian_widget_base):

    def __init__(self, parent):
        super().__init__(parent)
        self.widget_canvas = tkinter.Canvas(self, bd=0, highlightthickness=0, relief=tkinter.FLAT,
                                            bg=zynthian_gui_config.color_bg)
        self.widget_canvas.grid(sticky="news")
        self.panel = None
        self.table_error = None
        self.selected = None
        self.shown_until = {}
        c = self.widget_canvas
        c.bind("<ButtonPress-1>", self.on_press)
        c.bind("<B1-Motion>", self.on_motion)
        c.bind("<ButtonRelease-1>", self.on_release)
        c.bind("<MouseWheel>", self.on_wheel)
        c.bind("<Button-4>", self.on_wheel)
        c.bind("<Button-5>", self.on_wheel)
        c.bind("<Key>", self.on_key)
        self.touch = self.slots = None
        self.reader = None  # the device's slots, one for the widget's life: a slot's position outlives a build
        self.touch_route = None  # where the reader's fingers go, see listen_touch
        self.touch_held = set()
        self.pointer_held = False  # a press of the pointer the panel took and has not released  # the fingers the panel holds: those that landed on it while it was on the screen
        self.polling = False
        self.touch_at = float("-inf")  # time.monotonic() of the last finger the slots gave the panel
        self.drawn = None  # the renderer's view of the screen's part of the panel, see build_drawn
        self.build_due = False  # a build asked from another thread waits for Tk's
        self.stopped = None  # how the renderer stopped: the panel is strips until it is opened again
        self.drawn_page = None
        self.drawn_state = None
        self.panel_image = None  # the panel on the canvas, blitted where a draw changed (panel_image.PanelImage)
        self.meter_at = {}
        self.spectrum = None  # the panel's omx-rta-read child (panel_view.SpectrumFeed) while it is shown
        self.rta_mode, self.rta_delta = "post", False
        try:  # Tk sees one pointer; a multi-touch screen's fingers come from the evdev slots (a pinch needs two), see listen_touch
            self.touch = touch.EvdevSource()
        except touch.NoTouchDevice as e:
            logging.info("no multi-touch for the panel's pinch: %s", e)

    def zctrls(self):
        """The page's slots, in order: a controller, or None for a slot the page leaves blank."""
        return [z for z in self.zyngui_control.zcontrollers if not getattr(z, "not_on_gui", False)]

    def build(self):
        if not panel_view.in_owner_thread():
            # the page change's thread (CUIA): the view is closed and opened by Tk's thread, which draws it
            # (zynthian-ui#79); by the first of its idle time and the plot task's next refresh
            self.build_due = True
            self.after_idle(self.build_if_due)
            return
        self.build_due = False
        if self.build_drawn():
            self.listen_touch(self.tk_view() if self.touch else None)  # the renderer's image takes the pointer alone
            return
        try:
            self.panel = gestures.Panel(self.zctrls(), self.width, self.height, MARGIN, on_word=self.on_word)
            self.table_error = None
        except gestures.GestureTableAbsent as e:
            self.panel, self.table_error = None, str(e)
            logging.error(e)
        self.listen_touch(self.panel)

    def listen_touch(self, target):
        """The screen's fingers to <target>, the Tk view or the strips, whichever this build made (never one it replaced);
        self.slots is the reader while there is a target, else None. The reader is made once, from the positions the device
        holds then, and its positions outlive a build: the kernel sends a slot's value only when it changes, so a finger
        that lands where its slot's last one lifted carries no position. The device's range is the display's."""
        self.slots = self.touch_route = None
        if not (self.touch and target):
            return
        if self.reader is None:
            size = (zynthian_gui_config.display_width, zynthian_gui_config.display_height)
            try:
                held = self.touch.positions() if hasattr(self.touch, "positions") else None
            except OSError as e:  # the slots start empty: a finger at its slot's last place is missed until one moves
                held = None
                log_once(("touch-positions", str(e)), "the touch device's slot positions are not read: %s", e)
            self.reader = touch.Slots(self.finger, self.touch.ranges, size, held)
        self.touch_route = touch.route(target)
        self.slots = self.reader
        if not self.polling:
            self.polling = True
            self.after(15, self.poll_touch)

    def finger(self, kind, pid, x, y, t):
        """A finger of the reader to the target, on the canvas (where the canvas is on the screen), timed as the pointer is
        (time.monotonic, not the device's clock), only while the panel is on the screen (touch_visible). A finger that
        lands while it is not is never its; one that began on it is followed to its lift, or ended when the panel leaves
        the screen."""
        self.touch_at = time.monotonic()
        route = self.touch_route
        if route is None:
            return
        if not self.touch_visible():
            if kind != "down" and pid in self.touch_held:
                # its screen went away under it (a long press opened the options): the finger is ended there, outside
                # every target, so no drag, pinch or tap goes on, and what it does next is the other screen's
                self.touch_held.discard(pid)
                route("up", pid, -1e6, -1e6, self.touch_at * 1000.0)
            return
        if kind == "down":
            self.touch_held.add(pid)
        elif kind == "up":
            self.touch_held.discard(pid)
        elif pid not in self.touch_held:
            return  # a finger that landed while the panel was not on the screen
        c = self.widget_canvas
        route(kind, pid, x - c.winfo_rootx(), y - c.winfo_rooty(), self.touch_at * 1000.0)

    def touch_visible(self):
        """The panel is the screen the user touches: the widget shown and its control screen shown. A screen opened
        over it (the Processor Options) hides the control screen and leaves the widget shown (zynthian-ui#178)."""
        control = getattr(self, "zyngui_control", None)
        return bool(self.shown) and bool(getattr(control, "shown", True))

    def pointer_is_touch(self):
        """Whether this pointer event is a touch the slots gave the panel already (see TOUCH_ECHO_S); the slots are read
        first, so a finger that came before the event is known."""
        if not self.slots:
            return False
        if self.touch.poll(self.slots):
            self.refresh_gui()
        return bool(self.slots.live) or time.monotonic() - self.touch_at < TOUCH_ECHO_S

    def build_if_due(self):
        if self.build_due:
            self.build()

    def poll_touch(self):
        if not self.slots:
            self.polling = False  # a later build with a target starts it again
            return
        if self.touch.poll(self.slots):
            self.refresh_gui()
        self.after(15, self.poll_touch)

    def on_size(self, event):
        if super().on_size(event):
            self.build()
            return True
        return False

    def set_processor(self, processor):
        super().set_processor(processor)
        self.stopped = None  # opened again: the renderer is started again
        self.build()

    def on_word(self, zctrl, word):
        if word == "select":
            self.selected = zctrl.symbol
        elif word == "more":
            self.zyngui_control.show_menu()  # the surface's menu: never a value change

    # ---- The renderer's view ----

    def page_keys(self):
        """The layout symbols of the controls on the screen, by their controller."""
        engine = self.processor.engine if self.processor else None
        drawn = getattr(engine, "drawn", None)
        by_param = layout_keys(drawn[0]) if drawn else {}
        keys = {}
        for z in self.zctrls():
            if z is None:  # a blank slot
                continue
            keys[engine_key(str(z.symbol), by_param)] = z
        return keys

    def build_drawn(self):
        """The renderer's view of the part of the panel this screen shows; False when there is none to draw."""
        engine = self.processor.engine if self.processor else None
        drawn = getattr(engine, "drawn", None)
        self.stop_spectrum()
        if self.drawn:
            self.drawn.close()
        self.drawn = self.drawn_state = None
        if self.panel_image:
            self.panel_image.forget()
        if not drawn or self.width < 2 or self.height < 2 or self.stopped:
            return False
        keys = self.page_keys()
        part, self.display_map = panel_view.screen_part(drawn[0], set(keys))
        by_param = layout_keys(drawn[0])
        all_zctrls = {engine_key(str(sym), by_param): z for sym, z in engine.zctrls.items()}
        if draws_with() == "tk":
            view = panel_tk.TkPanel(self.widget_canvas, part, self.width, self.height, all_zctrls, on_word=self.on_word)
            return self.opened(view, all_zctrls, keys)
        try:
            look = ui_look.look_for(zynthian_gui_config, panel_view.tools_dir())
            view = panel_view.View(part, look=look)
        except panel_view.RendererStopped as e:
            self.renderer_stopped(e)
            return False
        except (panel_view.RendererAbsent, ui_look.LookShort) as e:
            if not getattr(zynthian_widget_omx_panel, "said", False):
                zynthian_widget_omx_panel.said = True
                logging.warning("%s: the panel is drawn as strips", e)
            return False
        view.set_title("", engine.name)
        view.set_surface(self.width, self.height)
        return self.opened(view, all_zctrls, keys)

    def opened(self, view, all_zctrls, keys):
        """The view is the screen's: its controls by index, its travels, the spectrum when shown."""
        self.controls = []  # (view index, controller)
        for i, key in enumerate(view.symbols):
            z = all_zctrls.get(key)
            if z is None:
                continue
            self.controls.append((i, z))
            if not z.labels:
                view.set_travel(i, z.value_min, z.value_max, z.value_default, (z.position_law or {}).get("step", 0.0),
                                bool(z.is_logarithmic), bool(z.is_integer))
        self.drawn = view
        self.drawn_page = tuple(sorted(keys))
        self.meter_at = {}
        if self.shown:
            self.start_spectrum()
        return True

    # ---- The spectrum under a curve ----

    def start_spectrum(self):
        """Start the reader for the shown view when one of its displays takes a spectrum (the renderer says which: an
        empty spectrum is refused on a display with no log axis) and the engine answers the taps the mode shows."""
        self.stop_spectrum()
        engine = self.processor.engine
        engine.rta_offered = False  # until a reader starts: the options list the modes of a panel that shows a spectrum
        if hasattr(engine, "rta"):  # the processor's mode, chosen in its options (zynthian_gui_processor_options)
            self.rta_mode, self.rta_delta = engine.rta()
        view = self.drawn
        window = panel_view.rta_window()
        if not view or not window:
            return False
        displays = [k for k in self.display_map if view.set_spectrum(k, None, self.rta_mode, self.rta_delta, window)]
        if not displays:
            return False
        post, pre, refusal = panel_view.rta_taps(self.processor.get_jackname(), getattr(engine, "rta_sharing", lambda p: [])(self.processor),
                                                 getattr(engine, "instance", None), zynautoconnect.get_ports)
        argv = panel_view.rta_argv(self.rta_mode, post, pre, panel_view.rta_bands(self.width))
        if argv is None:
            log_once(("rta", engine.name, self.rta_mode), "%s shows no %s spectrum: %s", engine.name, self.rta_mode,
                     refusal or "its taps are not answered")
            return False
        self.spectrum = panel_view.SpectrumFeed(view, displays, argv, self.rta_mode, self.rta_delta, window)
        if not self.spectrum.start():
            self.spectrum = None
            return False
        engine.rta_offered = True  # kept while the panel is hidden: the options are opened over it
        return True

    def stop_spectrum(self):
        """End and reap the reader, if one runs."""
        feed, self.spectrum = self.spectrum, None
        if feed:
            feed.stop()

    def set_rta_mode(self, mode, delta=False):
        """The console's mode and delta, chosen on the processor (what its options do): a change ends the reader and
        starts it with the taps the new mode shows."""
        choose = getattr(self.processor.engine, "choose_rta", None)
        if choose:
            choose(panel_view.rta_choice_word(mode, delta))
        if (mode, bool(delta)) != (self.rta_mode, self.rta_delta):
            self.rta_mode, self.rta_delta = mode, bool(delta)
            if self.spectrum or self.shown:
                self.start_spectrum()

    def follow_rta_mode(self):
        """The processor's mode, chosen in its options while this panel stays shown under them (the control screen
        hides, its widget does not): a mode that differs from the reader's starts the reader again."""
        rta = getattr(self.processor.engine, "rta", None)
        if rta and self.shown and rta() != (self.rta_mode, self.rta_delta):
            self.start_spectrum()

    def show(self):
        was = self.shown
        super().show()
        if not was and self.drawn:
            self.start_spectrum()

    def hide(self):
        self.stop_spectrum()
        super().hide()

    def destroy(self):
        self.stop_spectrum()
        self.processor.engine.rta_offered = False
        super().destroy()

    def fraction(self, z):
        if z.position_law:
            return position_law.scale_position(z.position_law, z.value)
        span = z.value_max - z.value_min
        return (z.value - z.value_min) / span if span else 0.0

    def refresh_drawn(self):
        """Give the view the values, the curves and the meters as they are now, and draw it when anything moved."""
        view, engine = self.drawn, self.processor.engine
        if tuple(sorted(self.page_keys())) != self.drawn_page:
            self.build()
            view = self.drawn
            if not view:
                return False
        self.follow_rta_mode()
        values = tuple(z.value for _, z in self.controls)
        changed = values != self.drawn_state
        if changed:
            self.drawn_state = values
            for i, z in self.controls:
                if z.labels and len(z.labels) > 2 and z.ticks:
                    at = min(range(len(z.ticks)), key=lambda k: abs(z.ticks[k] - z.value))
                    view.set_choice(i, at, len(z.ticks), z.labels[at])
                else:
                    view.set_value(i, self.fraction(z), z.get_value2label())
            for k, display in self.display_map.items():
                points, stems = engine.curve_drawing(display)
                if len(points) >= 2:
                    view.set_curve(k, points)
                if stems is not None:  # a delay's taps: its time_response has no point but these
                    view.set_stems(k, stems)
        if self.spectrum and self.spectrum.apply():
            changed = True
        now = time.monotonic()
        for i, sym in enumerate(view.meters):
            value = engine.meter(sym)
            if value is not None:
                elapsed = now - self.meter_at.get(sym, now)
                self.meter_at[sym] = now
                view.set_meter(i, value, elapsed)
                changed = True
        if changed or self.panel_image is None or self.panel_image.last is None:
            self.paint(view)
        return True

    def paint(self, view):
        """The draw on the canvas: only what it changed is converted and blitted, the renderer's own rectangles when it
        gives them (omx-panel#78), else the rows that differ from the draw before. The Tk panel has nothing to blit:
        its values moved its items."""
        if isinstance(view, panel_tk.TkPanel):
            return
        w, h = self.width, self.height
        if self.panel_image is None:
            self.panel_image = panel_image.PanelImage(zynthian_gui_config.color_bg, self.widget_canvas)
        self.panel_image.background = zynthian_gui_config.color_bg
        pixels, dirty = view.draw(w, h)
        self.panel_image.show(pixels, w, h, dirty)

    def drawn_input(self, kind, e=None, **kw):
        """An event to the renderer; the controls it moved are set, and `more` opens the surface's menu."""
        x, y = (e.x, e.y) if e is not None else (0, 0)
        try:
            changes, word, _ = self.drawn.input(kind, time.monotonic() * 1000.0, x, y, **kw)
        except panel_view.RendererStopped as e:
            self.renderer_stopped(e)
            self.refresh_gui()
            return
        by_index = dict(self.controls)
        for index, fraction, value in changes:
            z = by_index.get(index)
            if z is None:
                continue
            if z.position_law:
                value = position_law.scale_value(z.position_law, fraction)
            z.set_value(value)
        if word == "more":
            self.zyngui_control.show_menu()
        self.refresh_gui()

    # ---- Pointer, wheel and keys ----

    def tk_view(self):
        return self.drawn if isinstance(self.drawn, panel_tk.TkPanel) else None

    def on_press(self, e):
        self.widget_canvas.focus_set()
        if self.pointer_is_touch() or not self.touch_visible():
            return
        self.pointer_held = True
        if self.tk_view():
            self.drawn.press(e.x, e.y, time.monotonic() * 1000.0)
            self.refresh_gui()
            return
        if self.drawn:
            self.drawn_input(panel_view.EVENT_DOWN, e)
            return
        if self.panel:
            gestures.tk_press(_Routed(self.panel), e)
            self.refresh_gui()

    def pointer_away(self):
        """The pointer's press is ended when the panel's screen went away under it (a long press opened the options):
        Tk keeps sending the motion to the widget that took the press, wherever the screen now is (zynthian-ui#178)."""
        if self.touch_visible():
            return False
        if self.pointer_held:
            self.on_release(types.SimpleNamespace(x=-1e6, y=-1e6, state=0), ended=True)
        return True

    def on_motion(self, e):
        if self.pointer_is_touch() or self.pointer_away():
            return
        if self.tk_view():
            self.drawn.motion(e.x, e.y, time.monotonic() * 1000.0, fine=bool(e.state & 0x1))
            self.refresh_gui()
            return
        if self.drawn:
            self.drawn_input(panel_view.EVENT_MOVE, e, fine=bool(e.state & 0x1))
            return
        if self.panel:
            gestures.tk_motion(_Routed(self.panel), e)
            self.refresh_gui()

    def on_release(self, e, ended=False):
        if not ended and (self.pointer_is_touch() or self.pointer_away()):
            return
        self.pointer_held = False
        if self.tk_view():
            self.drawn.release(e.x, e.y, time.monotonic() * 1000.0)
            self.refresh_gui()
            return
        if self.drawn:
            self.drawn_input(panel_view.EVENT_UP, e)
            return
        if self.panel:
            gestures.tk_release(_Routed(self.panel), e)
            self.refresh_gui()

    def on_wheel(self, e):
        if self.tk_view():
            n = 1 if getattr(e, "num", 0) == 4 or getattr(e, "delta", 0) > 0 else -1
            self.drawn.step(e.x, e.y, n, time.monotonic() * 1000.0, coarse=bool(e.state & 0x1))
            self.refresh_gui()
            return
        if self.drawn:
            n = 1 if getattr(e, "num", 0) == 4 or getattr(e, "delta", 0) > 0 else -1
            self.drawn_input(panel_view.EVENT_WHEEL, e, n=n, coarse=bool(e.state & 0x1))
            return
        row = self.panel and self.panel.row_at(e.y)
        if row:
            gestures.tk_wheel(row, e)
            self.refresh_gui()

    def on_key(self, e):
        keys = {"BackSpace": panel_view.KEY_BACKSPACE, "Up": panel_view.KEY_UP, "Down": panel_view.KEY_DOWN,
                "Left": panel_view.KEY_LEFT, "Right": panel_view.KEY_RIGHT}
        if self.tk_view():
            selected = next((z for z in self.zctrls() if z is not None and z.symbol == self.selected), None)
            self.drawn.key(e.keysym, time.monotonic() * 1000.0, shift=bool(e.state & 0x1), selected=selected)
            self.refresh_gui()
            return
        if self.drawn:
            if e.keysym in keys:
                self.drawn_input(panel_view.EVENT_KEY, key=keys[e.keysym], shift=bool(e.state & 0x1))
            return
        row = self.panel and self.selected and next((g for z, g in self.panel.rows if z.symbol == self.selected), None)
        if row:
            gestures.tk_key(row, e)
            self.refresh_gui()

    def renderer_stopped(self, e):
        """The renderer stopped under this panel: the view is dropped and the panel is strips, saying so, until it is
        opened again (a renderer that faults on this panel is not started again on every refresh)."""
        if self.drawn:
            self.drawn.close()
        self.drawn = self.drawn_state = None
        self.stopped = str(e)
        self.build()

    def refresh_gui(self):
        self.build_if_due()
        if self.drawn:
            try:
                if self.refresh_drawn():
                    return
            except panel_view.RendererStopped as e:
                self.renderer_stopped(e)
        c = self.widget_canvas
        c.delete("all")
        if self.panel_image:
            self.panel_image.forget()
        if self.stopped:
            c.create_text(self.width / 2, self.height - MARGIN, anchor="s", text="omx-panel's renderer stopped",
                          fill=zynthian_gui_config.color_tx_off)
        if not self.panel:
            c.create_text(self.width / 2, self.height / 2, text=self.table_error or "", fill=zynthian_gui_config.color_tx_off)
            return
        for zctrl, g in self.panel.rows:
            x, y, w, h = g.target
            pos = g.travel.position(zctrl.value)
            top, bottom = y + h * 0.3, y + h * 0.7
            c.create_rectangle(MARGIN, top, w - MARGIN, bottom, outline=zynthian_gui_config.color_tx_off)
            c.create_rectangle(MARGIN, top, MARGIN + pos * (w - 2 * MARGIN), bottom, fill=zynthian_gui_config.color_on,
                               outline="")
            label = zctrl.short_name if zctrl.symbol != self.selected else f"> {zctrl.short_name}"
            c.create_text(MARGIN, y + h * 0.15, anchor="w", text=label, fill=zynthian_gui_config.color_tx)
            c.create_text(w - MARGIN, y + h * 0.15, anchor="e", text=zctrl.get_value2label(), fill=zynthian_gui_config.color_tx)


def layout_keys(layout):
    """{a controller's symbol: the layout's key of its control}, by the layout's `param` (#47). omx-panel's layout
    (`describe --layout`) names a CLAP control by the symbol its parameter contract states (omx-comp's thresholdDb) and
    carries the parameter's number as `param`, which is what plugin-hostd's controller of it is keyed by ("0")."""
    keys = {}
    for c in layout.get("controls") or []:
        param = c.get("param")
        if isinstance(param, int) and not isinstance(param, bool) and c.get("symbol") is not None:
            keys[str(param)] = str(c["symbol"])
    return keys


def engine_key(symbol, by_param=None):
    """The layout's own key of a plugin-hostd controller: the control whose `param` is the controller's number
    (layout_keys); else, for a layout that carries no `param`, omx-panel's keyOf: a CLAP parameter's number is
    p<number>, an LV2 port keeps its symbol."""
    if by_param and symbol in by_param:
        return by_param[symbol]
    return f"p{symbol}" if symbol.isdigit() else symbol


class _Routed:
    """The panel as the one control Tk's helpers move: a press picks the row, the rest follow it."""

    def __init__(self, panel):
        self.panel = panel

    def press(self, x, y, t, pid, ptype):
        self.panel.press(x, y, t, pid, ptype)

    def motion(self, x, y, t, pid, fine=False):
        self.panel.motion(x, y, t, pid, fine)

    def release(self, x, y, t, pid):
        self.panel.release(x, y, t, pid)


# ------------------------------------------------------------------------------
