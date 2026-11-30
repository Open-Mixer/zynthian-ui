# -*- coding: utf-8 -*-
#
# The Mackie Control driver's motor faders through libsurface (libsurface-mackie over libmackie), when it is
# installed: never fight the hand. The driver, the chain, the mixer controllers and the real libraries; zyncore's
# MIDI output is recorded and the libraries' clock is the test's.
#
# Needs libsurface-mackie.so.0 (Debian: libsurface-mackie0); skipped, saying so, without it. From built trees:
#   LD_LIBRARY_PATH=<libsurface>:<libmackie> ./run_tests.sh -k libsurface
#
# Copyright (C) 2026 Pau Aliagas <linuxnow@gmail.com>
# SPDX-License-Identifier: GPL-2.0-or-later

import os
import sys
import types
import tempfile
import unittest
from unittest import mock

import yaml

from zyngine.zynthian_controller import zynthian_controller

# The driver reads its yaml from the config dir, copied there from the UI's default on first use
_config = tempfile.TemporaryDirectory()
os.environ.setdefault("ZYNTHIAN_CONFIG_DIR", _config.name)
sys.modules.setdefault("oyaml", yaml)
if "zynlibs.zynseq" not in sys.modules:
    _zynseq = types.ModuleType("zynlibs.zynseq")
    _zynseq.zynseq = mock.MagicMock()
    sys.modules.setdefault("zynlibs", types.ModuleType("zynlibs"))
    sys.modules["zynlibs.zynseq"] = _zynseq
from zyngine.ctrldev import zynthian_ctrldev_mackiecontrol as mkc  # noqa: E402
from zyngine.ctrldev import zynthian_ctrldev_base_libsurface as libsurface  # noqa: E402

NOTE_ON, PITCHBEND, FADER_TOUCH_0 = 0x90, 0xE0, 104
HAVE_LIBS = bool(libsurface.load())
if not HAVE_LIBS:
    sys.stderr.write("skipping: libsurface-mackie.so.0 not installed\n")


class clock:
    def __init__(self):
        self.us = 1_000_000

    def __call__(self):
        return self.us

    def advance(self, ms):
        self.us += ms * 1000


class surface_out:
    """The device's motor positions, from the pitch-bend messages written to it: raw (libsurface) or through
    zyncore's pitch-bend call (the driver's own code)."""

    def __init__(self):
        self.faders = {}
        self.writes = []

    def dev_send_midi_event(self, idev, msg, n):
        msg = bytes(msg[:n])
        if len(msg) == 3 and msg[0] & 0xF0 == PITCHBEND:
            self.dev_send_pitchbend_change(idev, msg[0] & 0x0F, msg[1] | msg[2] << 7)

    def dev_send_pitchbend_change(self, idev, chan, value):
        self.faders[chan] = value
        self.writes.append((chan, value))


@unittest.skipUnless(HAVE_LIBS, "libsurface-mackie.so.0 not installed")
class test_mackiecontrol_libsurface(unittest.TestCase):

    def setUp(self):
        self.clock = clock()
        for patch in (mock.patch.object(libsurface, "monotonic", lambda: self.clock() / 1e6),
                      mock.patch.object(libsurface.threading, "Timer")):
            patch.start()
            self.addCleanup(patch.stop)
        self.level = zynthian_controller(None, "level", {"value_min": 0.0, "value_max": 1.0, "value": 0.8})
        chain = mock.MagicMock(chain_id=1, zynmixer_proc=mock.MagicMock(controllers_dict={"level": self.level}))
        main_level = zynthian_controller(None, "level", {"value_min": 0.0, "value_max": 1.0, "value": 0.8})
        main = mock.MagicMock(chain_id=0, zynmixer_proc=mock.MagicMock(controllers_dict={"level": main_level}))
        sm = mock.MagicMock()
        cm = sm.chain_manager
        cm.chains = {0: main, 1: chain}
        for c in (main, chain):
            c.get_title.return_value = "Chain"
            c.get_name.return_value = "Chain"
        cm.get_active_chain.return_value = chain
        cm.get_chain_ids_filtered.return_value = [1]
        cm.get_chain_id_by_mixer_chan.return_value = 1
        self.out = surface_out()
        lib = mock.MagicMock()
        lib.dev_send_midi_event.side_effect = self.out.dev_send_midi_event
        lib.dev_send_pitchbend_change.side_effect = self.out.dev_send_pitchbend_change
        patcher = mock.patch.object(mkc, "lib_zyncore", lib)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.dev = mkc.zynthian_ctrldev_mackiecontrol(sm, 1, 2)
        self.dev.chain_ids_filtered = [1]
        self.dev.refresh()
        if getattr(self.dev, "motor", None):
            self.addCleanup(self.dev.motor.close)

    def later(self, ms):
        self.clock.advance(ms)
        motor = getattr(self.dev, "motor", None)
        if motor:
            motor.tick()

    def touch(self, on):
        self.dev.midi_event(bytes([NOTE_ON, FADER_TOUCH_0, 127 if on else 0]))

    def test_the_driver_drives_its_faders_through_libsurface(self):
        self.assertIsNotNone(getattr(self.dev, "motor", None), "libsurface-mackie is installed: the driver uses it")

    def test_a_repaint_under_a_hand_never_moves_the_cap(self):
        self.later(1000)
        self.touch(True)
        self.dev.midi_event(bytes([PITCHBEND, 0x7F, 0x3F]))  # the hand at 8191
        self.dev.update_mixer_strip(0, "level", self.level.value)  # the mixer's echo, as zynsigman sends it
        self.assertAlmostEqual(self.level.value, 8191 / 16383, places=4)
        self.later(50)
        self.out.writes.clear()
        self.level.value = 0.25  # another client moves the level while the finger is on the cap
        self.dev.update_mixer_strip(0, "level", 0.25)
        self.dev.refresh()  # a page or bank change repaints every strip
        self.later(100)
        self.assertNotIn(0, [chan for chan, _ in self.out.writes], "no motor write to the held cap")
        self.touch(False)
        self.later(1000)
        self.assertEqual(self.out.faders[0], round(0.25 * 16383), "on release the cap goes to the host's value")

    def test_a_burst_of_served_values_drives_the_motor_to_the_latest(self):
        self.later(1000)
        self.out.writes.clear()
        for v in (0.1, 0.2, 0.3, 0.4):
            self.dev.update_mixer_strip(0, "level", v)
            self.later(10)
        self.later(200)
        ch0 = [value for chan, value in self.out.writes if chan == 0]
        self.assertEqual(ch0[-1], round(0.4 * 16383), "the motor ends at the latest value")
        self.assertLess(len(ch0), 4, "and never walks the cap through every value of the burst")

    def test_the_motors_own_report_is_not_a_gesture(self):
        self.later(1000)
        self.dev.update_mixer_strip(0, "level", 0.25)
        self.later(200)
        raw = self.out.faders[0]
        self.level.value = 0.25
        # The X-Touch reports where its motor put the cap, a few quanta off, with no finger on it
        self.dev.midi_event(bytes([PITCHBEND, (raw + 2) & 0x7F, (raw + 2) >> 7]))
        self.assertEqual(self.level.value, 0.25, "the level stays the host's")


if __name__ == "__main__":
    unittest.main()
