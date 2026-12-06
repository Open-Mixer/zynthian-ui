#!/usr/bin/python3
# -*- coding: utf-8 -*-
# ******************************************************************************
# ZYNTHIAN PROJECT: the meter view law of omx-dsp, through ctypes
#
# How a meter's reading is drawn is omx-dsp's view law (include/omxdsp/mix/omx_meter_view.h): the peak marker that takes
# a louder fill at once and falls by elapsed time, the clip word that stays lit until it is cleared. Zynthian draws
# the meter in Tk (zynthian_omx_panel_tk) and asks the law for the marker; it never computes one itself (owner ruling
# Q6, docs/ui-look-tk-widgets.md section 6). The law is reached through omx-dsp's shared door (Open-Mixer/omx-dsp#200),
# loaded by LIBRARY or ZYNTHIAN_OMX_METER_VIEW; the fall is the one omx-dsp declares (METER_VIEW fallDbPerSecond of the
# primitives/meter.json its contract package installs). Without the door, or the declaration, Door() raises Absent,
# saying which, and the panel draws no meter: no raw reading is shown as a meter.
#
# Copyright (C) 2026 Pau Aliagas <linuxnow@gmail.com>
#
# This program is free software; you can redistribute it and/or modify it under the terms
# of the GNU General Public License as published by the Free Software Foundation; either
# version 2 of the License, or any later version. See the LICENSE.txt file.
# ******************************************************************************

import ctypes
import json
import math
import os
import re

from zyngine import zynthian_contract_dir

LIBRARY = "libomxdsp-view.so.0"  # the name asked of omx-dsp (#200); ZYNTHIAN_OMX_METER_VIEW names another build
DECLARATION = ("omx-dsp", "primitives", "meter.json")


class Absent(Exception):
    """The door or its declaration cannot be had: the meter is not drawn."""


class _State(ctypes.Structure):
    """struct omx_meter_view of the header, as the door's caller owns it (zero-initialised: an empty marker, no clip)."""
    _fields_ = [("peak", ctypes.c_double), ("elapsed_s", ctypes.c_double), ("live", ctypes.c_double),
                ("marker", ctypes.c_double), ("clip", ctypes.c_bool)]


_door = {}  # (library path, contract root) -> (lib, fall) | Absent


def fall_db_per_second(root=None):
    """omx-dsp's declared fall of the marker, dB per second; Absent when no contract directory declares it."""
    path = zynthian_contract_dir.find(*DECLARATION, dirs=None if root is None else [root])
    if path is None:
        raise Absent(f"no contract directory holds {os.path.join(*DECLARATION)}")
    try:
        with open(path) as f:
            v = json.load(f)["METER_VIEW"]["value"]["fallDbPerSecond"]
    except (OSError, ValueError, KeyError, TypeError) as e:
        raise Absent(f"{path} declares no METER_VIEW fallDbPerSecond ({e})")
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v <= 0:
        raise Absent(f"{path}: METER_VIEW fallDbPerSecond {v!r} is no fall")
    return float(v)


_decimation = {}  # (the declaration's path, its mtime) -> {kind id: the reading it keeps}


def keeps_deepest(kind, root=None):
    """Whether a meter of <kind> (the panel description's wire word, `gain-reduction`) keeps its deepest value, the
    smallest dB: the kind whose METER_DECIMATION is `deepest`, in METER_KINDS order (omx-dsp's meter.json). The one reader
    of a meter's direction: such a meter grows down from the top (Meter.down), and of its channels the deepest leg is
    its reading (zynthian_omx_panel_data.meter_reading); every other kind, a kind the declaration does not name, or any
    kind without the declaration is a level: up from the bottom, the louder leg."""
    path = zynthian_contract_dir.find(*DECLARATION, dirs=None if root is None else [root])
    if path is None or not isinstance(kind, str):
        return False
    try:
        key = (path, os.stat(path).st_mtime_ns)
    except OSError:
        return False
    if key not in _decimation:
        try:
            with open(path) as f:
                doc = json.load(f)
            _decimation[key] = dict(zip(doc["METER_KINDS"]["ids"], doc["METER_DECIMATION"]["ids"]))
        except (OSError, ValueError, KeyError, TypeError):
            _decimation[key] = {}
    word = re.sub(r"-(\w)", lambda m: m.group(1).upper(), kind)  # the wire's gain-reduction is the id gainReduction
    return _decimation[key].get(word) == "deepest"


def door(library=None, root=None):
    """(the loaded door, the declared fall), once per library and contract root; Absent, the same each time, when
    either cannot be had."""
    name = library or os.environ.get("ZYNTHIAN_OMX_METER_VIEW") or LIBRARY
    key = (name, root)
    if key not in _door:
        try:
            lib = ctypes.CDLL(name)
            lib.omxdsp_meter_view_size.restype = ctypes.c_size_t
            lib.omxdsp_meter_view_size.argtypes = []
            lib.omxdsp_meter_view_step.restype = ctypes.c_double
            lib.omxdsp_meter_view_step.argtypes = [ctypes.c_void_p] + [ctypes.c_double] * 4
            lib.omxdsp_meter_view_clip.restype = ctypes.c_bool
            lib.omxdsp_meter_view_clip.argtypes = [ctypes.c_void_p, ctypes.c_bool]
            lib.omxdsp_meter_view_clip_clear.restype = None
            lib.omxdsp_meter_view_clip_clear.argtypes = [ctypes.c_void_p]
            if lib.omxdsp_meter_view_size() < ctypes.sizeof(_State):
                raise Absent(f"{name}: its state is smaller than struct omx_meter_view")
            _door[key] = (lib, fall_db_per_second(root))
        except (OSError, AttributeError) as e:
            _door[key] = Absent(f"omx-dsp's meter view door {name} cannot be loaded ({e})")
        except Absent as e:
            _door[key] = e
    if isinstance(_door[key], Absent):
        raise _door[key]
    return _door[key]


class Meter:
    """One drawn meter's view: its own state, the meter's range (min, max: a dB scale whose span is the law's floor),
    its kind and the door. tick(value, elapsed) gives (fill, marker), both 0..1, measured from the top for a meter that
    hangs (a gain reduction: the fill is the depth below max), else from the bottom; clip(seen) the clip word."""

    def __init__(self, lo, hi, library=None, root=None, kind=None):
        self.lib, self.fall = door(library, root)
        self.down = keeps_deepest(kind, root)
        self.lo, self.hi = float(lo), float(hi)
        if not self.hi > self.lo:
            raise Absent(f"a meter's range {lo}..{hi} is empty")
        self.state = ctypes.create_string_buffer(max(ctypes.sizeof(_State), self.lib.omxdsp_meter_view_size()))

    def tick(self, value, elapsed):
        if not math.isfinite(value):
            fill = 0.0
        elif self.down:
            fill = (self.hi - value) / (self.hi - self.lo)
        else:
            fill = (value - self.lo) / (self.hi - self.lo)
        fill = min(1.0, max(0.0, fill))
        marker = self.lib.omxdsp_meter_view_step(self.state, fill, max(0.0, elapsed), self.fall, -(self.hi - self.lo))
        return fill, marker

    def clip(self, seen):
        return bool(self.lib.omxdsp_meter_view_clip(self.state, bool(seen)))

    def clip_clear(self):
        self.lib.omxdsp_meter_view_clip_clear(self.state)
