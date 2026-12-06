# -*- coding: utf-8 -*-
# ******************************************************************************
# ZYNTHIAN PROJECT: Zynthian Control Device Driver
#
# Motor faders of a Mackie Control surface (X-Touch, MCU) through libsurface
#
# libsurface (https://github.com/Open-Mixer/libsurface) is the motor-fader
# behaviour every motorised surface shares: never fight the hand, a touch
# release drives the cap to the host's value, a repaint (bank or page change)
# never moves a cap under a finger, the motor's own position reports are never
# taken for a gesture, and a burst of served values drives the motor once.
# Its Mackie module decodes and encodes the MIDI through libmackie
# (https://github.com/Open-Mixer/libmackie), with the note and channel numbers
# of the driver's own yaml profile.
#
# The libraries are optional: motor_faders.open() returns None when they are
# not installed (or the profile does not fit), and the driver keeps its own
# fader code.
#
# Copyright (C) 2026 Pau Aliagas <linuxnow@gmail.com>
#
# ******************************************************************************
#
# This program is free software; you can redistribute it and/or
# modify it under the terms of the GNU General Public License as
# published by the Free Software Foundation; either version 2 of
# the License, or any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
# GNU General Public License for more details.
#
# For a full copy of the GNU General Public License see the LICENSE.txt file.
#
# ******************************************************************************

import ctypes
import logging
import threading
from time import monotonic

LIBSURFACE_MACKIE = "libsurface-mackie.so.0"
LIBSURFACE = "libsurface.so.0"

STRIPS = 8                  # MACKIE_STRIPS
STRIP_BUTTONS = 5           # rec, solo, mute, select, V-Pot push
GLOBALS = 16                # MACKIE_GLOBALS
MODEL_MCU = 0x14            # MACKIE_MODEL_MCU
SURFACE_MODEL_XTOUCH = 1
EV_FADER_MOVED = 3          # SURFACE_EV_FADER_MOVED
NEVER = (1 << 64) - 1       # surface_deadline(): nothing waits

# The global keys an MCU puts on these notes (bank and channel arrows, flip, marker, cycle, the transport and the
# modifier row), in enum mackie_global's order. The driver keeps every key itself: these only make a complete map.
MCU_GLOBAL_NOTES = [46, 47, 48, 49, 50, 84, 86, 91, 92, 93, 94, 95, 70, 71, 72, 73]


class mackie_key(ctypes.Structure):
    _fields_ = [("note", ctypes.c_uint8), ("id", ctypes.c_char_p)]


class mackie_map(ctypes.Structure):
    _fields_ = [
        ("strip_note", (ctypes.c_uint8 * STRIPS) * STRIP_BUTTONS),
        ("touch_note", ctypes.c_uint8 * (STRIPS + 1)),
        ("vpot_cc", ctypes.c_uint8 * STRIPS),
        ("ring_cc", ctypes.c_uint8 * STRIPS),
        ("fader_channels", ctypes.c_uint16),
        ("global_note", ctypes.c_uint8 * GLOBALS),
        ("assignment_cc", ctypes.c_uint8),
        ("timecode_cc", ctypes.c_uint8),
        ("timecode_digits", ctypes.c_uint8),
        ("jog_cc", ctypes.c_int16),
        ("keys", ctypes.POINTER(mackie_key)),
        ("n_keys", ctypes.c_size_t),
    ]


class surface_event(ctypes.Structure):
    _fields_ = [
        ("kind", ctypes.c_int),
        ("strip", ctypes.c_uint8),
        ("on", ctypes.c_uint8),
        ("target", ctypes.c_uint32),
        ("position", ctypes.c_double),
        ("key", ctypes.c_uint16),
        ("delta", ctypes.c_int16),
        ("code", ctypes.c_int),
        ("text", ctypes.c_char_p),
    ]


WRITE_FN = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint8), ctypes.c_size_t)
EVENT_FN = ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.POINTER(surface_event))


class surface_mackie_config(ctypes.Structure):
    _fields_ = [
        ("map", ctypes.POINTER(mackie_map)),
        ("model", ctypes.c_uint8),
        ("geometry", ctypes.c_int),
        ("strips", ctypes.c_uint8),
        ("write", WRITE_FN),
        ("write_ctx", ctypes.c_void_p),
        ("event", EVENT_FN),
        ("event_ctx", ctypes.c_void_p),
        ("max_targets", ctypes.c_uint16),
        ("max_leds", ctypes.c_uint16),
    ]


_libs = None


def load():
    """The two libraries, or None when they are not installed."""
    global _libs
    if _libs is None:
        try:
            core = ctypes.CDLL(LIBSURFACE)
            mod = ctypes.CDLL(LIBSURFACE_MACKIE)
        except OSError as e:
            logging.info(f"libsurface-mackie not available ({e}): the Mackie driver drives its faders itself")
            _libs = False
            return None
        p, u64, u32, dbl = ctypes.c_void_p, ctypes.c_uint64, ctypes.c_uint32, ctypes.c_double
        mod.surface_mackie_open.argtypes = [ctypes.POINTER(p), ctypes.POINTER(surface_mackie_config), ctypes.POINTER(p)]
        mod.surface_mackie_close.argtypes = [p]
        mod.surface_mackie_close.restype = None
        mod.surface_mackie_online.argtypes = [p, u64]
        mod.surface_mackie_online.restype = None
        mod.surface_mackie_input.argtypes = [p, ctypes.c_char_p, ctypes.c_size_t, u64]
        core.surface_bank_set.argtypes = [p, ctypes.POINTER(u32), ctypes.c_size_t]
        core.surface_master_set.argtypes = [p, u32]
        core.surface_master_set.restype = None
        core.surface_fader_served.argtypes = [p, u32, dbl, u64]
        core.surface_fader_served.restype = None
        core.surface_fader_paint_strip.argtypes = [p, ctypes.c_uint, dbl, u64]
        core.surface_fader_paint_strip.restype = None
        core.surface_deadline.argtypes = [p, u64]
        core.surface_deadline.restype = u64
        core.surface_tick.argtypes = [p, u64]
        _libs = (core, mod)
    return _libs or None


def profile_map(touch_notes, strip_notes, master, vpot_cc, ring_cc):
    """A complete mackie_map from the driver's profile: its per-strip notes and fader-touch notes, the MCU's
    global notes. Faders on pitch-bend channels 0..7, and 8 for a master fader."""
    m = mackie_map()
    for b, notes in enumerate(strip_notes):
        for i, note in enumerate(notes[:STRIPS]):
            m.strip_note[b][i] = note
    for i, note in enumerate(touch_notes[:STRIPS + 1]):
        m.touch_note[i] = note
    for i in range(STRIPS):
        m.vpot_cc[i] = vpot_cc[i]
        m.ring_cc[i] = ring_cc[i]
    m.fader_channels = (1 << STRIPS) - 1 | ((1 << STRIPS) if master else 0)
    for i, note in enumerate(MCU_GLOBAL_NOTES):
        m.global_note[i] = note
    m.assignment_cc = 74
    m.timecode_cc = 64
    m.timecode_digits = 10
    m.jog_cc = 60
    return m


class motor_faders:
    """The surface's faders through libsurface. write(bytes) sends one MIDI message to the device; moved(strip,
    position) is a hand's move of a cap (strip STRIPS is the master), position 0..1. Not thread-safe by itself:
    every call holds the instance's lock, the tick timer's included."""

    @classmethod
    def open(cls, strips, master, fader_map, write, moved, clock=None, timer=True):
        libs = load()
        if not libs:
            return None
        try:
            return cls(libs, strips, master, fader_map, write, moved, clock, timer)
        except RuntimeError as e:
            logging.warning(f"libsurface-mackie refused the profile ({e}): the Mackie driver drives its faders itself")
            return None

    def __init__(self, libs, strips, master, fader_map, write, moved, clock, timer):
        self.core, self.mod = libs
        self.strips = strips
        self.master = master
        self.clock = clock or (lambda: int(monotonic() * 1e6))
        self.lock = threading.RLock()
        self.timer = None
        self.use_timer = timer
        self.moves = []
        self.map = fader_map
        self._write = write
        self._moved = moved
        self.write_cb = WRITE_FN(self._on_write)
        self.event_cb = EVENT_FN(self._on_event)
        cfg = surface_mackie_config(map=ctypes.pointer(self.map), model=MODEL_MCU, geometry=SURFACE_MODEL_XTOUCH,
                                    strips=strips, write=self.write_cb, event=self.event_cb)
        self.m = ctypes.c_void_p()
        self.s = ctypes.c_void_p()
        rc = self.mod.surface_mackie_open(ctypes.byref(self.m), ctypes.byref(cfg), ctypes.byref(self.s))
        if rc != 0 or not self.m.value:
            raise RuntimeError(f"surface_mackie_open: {rc}")
        # One target per strip, the master after them: the driver says what each strip shows by repainting it
        targets = (ctypes.c_uint32 * strips)(*range(1, strips + 1))
        self.core.surface_bank_set(self.s, targets, strips)
        if master:
            self.core.surface_master_set(self.s, STRIPS + 1)
        # An MCU in Zynthian never handshakes: the device is ready now
        self.mod.surface_mackie_online(self.m, self.clock())

    def close(self):
        with self.lock:
            if self.timer:
                self.timer.cancel()
                self.timer = None
            if self.m.value:
                self.mod.surface_mackie_close(self.m)
                self.m = ctypes.c_void_p()

    def _target(self, strip):
        return STRIPS + 1 if strip == STRIPS else strip + 1

    def _on_write(self, ctx, msg, n):
        self._write(bytes(msg[:n]))
        return n

    def _on_event(self, ctx, ev):
        if ev.contents.kind == EV_FADER_MOVED:
            self.moves.append((ev.contents.strip, ev.contents.position))
        return None

    def input(self, msg):
        """A fader (pitch bend) or fader-touch message from the device: True when it was the module's."""
        with self.lock:
            rc = self.mod.surface_mackie_input(self.m, bytes(msg), len(msg), self.clock())
            self._flush()
        return rc == 1

    def served(self, strip, position):
        """The host's value of what the strip shows, 0..1: the motor follows it unless a hand holds the cap."""
        with self.lock:
            self.core.surface_fader_served(self.s, self._target(strip), float(position), self.clock())
            self._flush()

    def paint(self, strip, position):
        """The strip shows something else now (bank or page change): its cap goes there, never under a hand."""
        with self.lock:
            self.core.surface_fader_paint_strip(self.s, strip, float(position), self.clock())
            self._flush()

    def tick(self):
        with self.lock:
            self._flush()

    def _flush(self):
        now = self.clock()
        self.core.surface_tick(self.s, now)
        moves, self.moves = self.moves, []
        for strip, position in moves:
            self._moved(strip, position)
        if self.use_timer:
            deadline = self.core.surface_deadline(self.s, now)
            if self.timer:
                self.timer.cancel()
                self.timer = None
            if deadline != NEVER:
                self.timer = threading.Timer(max(deadline - now, 1000) / 1e6, self.tick)
                self.timer.daemon = True
                self.timer.start()
