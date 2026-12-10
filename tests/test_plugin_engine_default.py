# -*- coding: utf-8 -*-
#
# plugin-hostd as the engine the menus offer LV2 plugins through, and ZYNTHIAN_PLUGIN_ENGINE=jalv
# to switch back. Runs with plain `python3 -m unittest`; zynthian_lv2 is a stand-in.
#
# Copyright (C) 2026 Pau Aliagas <linuxnow@gmail.com>
# SPDX-License-Identifier: GPL-2.0-or-later

import os
import sys
import types
import logging
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [HERE, ROOT]

if "zyngine" not in sys.modules:
    _pkg = types.ModuleType("zyngine")
    _pkg.__path__ = [os.path.join(ROOT, "zyngine")]
    sys.modules["zyngine"] = _pkg
from zyngine import zynthian_plugin_hostd_catalogue as cat  # noqa: E402


def lv2_info(name, uri, etype="Audio Effect", enabled=True):
    return {"ID": name, "NAME": name, "TITLE": name, "TYPE": etype, "CAT": "Other", "ENABLED": enabled, "INDEX": 0,
            "URL": uri, "UI": "", "DESCR": "", "QUALITY": 0, "COMPLEX": 0, "EDIT": 0}


class plugin_engine_case(unittest.TestCase):

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        # An executable that stands for plugin-hostd
        self.binary = os.path.join(tmp.name, "plugin-hostd")
        with open(self.binary, "w") as f:
            f.write("#!/bin/sh\n")
        os.chmod(self.binary, 0o755)
        self.engines = {"JV/ZamComp": lv2_info("ZamComp", "urn:zamaudio:ZamComp"),
                        "JV/Surge": lv2_info("Surge", "urn:surge", "MIDI Synth", enabled=False),
                        "JV/Arp": lv2_info("Arp", "urn:test:arp", "MIDI Tool"),
                        "JV/Tone": lv2_info("Tone", "urn:test:tone", "Audio Generator"),
                        "ZY": lv2_info("ZynAddSubFX", "", "MIDI Synth")}
        self.by_type = {"Audio Effect": {}, "MIDI Synth": {}, "MIDI Tool": {}, "Audio Generator": {}}
        for key, info in self.engines.items():
            self.by_type[info["TYPE"]][key] = info
        # zynthian_lv2 needs lilv: a stand-in holding the menus' lists by type
        lv2 = types.ModuleType("zyngine.zynthian_lv2")
        lv2.engines_by_type = self.by_type
        for patcher in (mock.patch.dict(sys.modules, {"zyngine.zynthian_lv2": lv2}),
                        mock.patch.object(sys.modules["zyngine"], "zynthian_lv2", lv2, create=True)):
            patcher.start()
            self.addCleanup(patcher.stop)

    def catalogue(self, setting=None, binary=None):
        env = {} if setting is None else {"ZYNTHIAN_PLUGIN_ENGINE": setting}
        with mock.patch.dict(os.environ, env):
            if setting is None:
                os.environ.pop("ZYNTHIAN_PLUGIN_ENGINE", None)
            return cat.add_catalogue(self.engines, clap=[], binary=binary or self.binary)

    def menu(self, etype):
        return sorted(self.by_type[etype])

    def test_by_default_the_menus_offer_lv2_plugins_through_plugin_hostd(self):
        self.catalogue()
        self.assertEqual(self.menu("Audio Effect"), ["PH/ZamComp"])
        self.assertEqual(self.menu("MIDI Synth"), ["PH/Surge", "ZY"])
        # The jalv entries stay known, so a chain saved with one still loads
        self.assertIn("JV/ZamComp", self.engines)
        self.assertIn("JV/Surge", self.engines)

    def test_jalv_switches_back(self):
        self.catalogue("jalv")
        self.assertEqual(self.menu("Audio Effect"), ["JV/ZamComp", "PH/ZamComp"])
        self.assertEqual(self.menu("MIDI Synth"), ["JV/Surge", "PH/Surge", "ZY"])

    def test_the_setting_reads_without_case_or_spaces(self):
        self.catalogue(" JALV ")
        self.assertIn("JV/ZamComp", self.by_type["Audio Effect"])

    def test_an_unknown_setting_is_reported_and_plugin_hostd_used(self):
        with self.assertLogs(level=logging.WARNING) as logs:
            self.catalogue("carla")
        self.assertEqual(self.menu("Audio Effect"), ["PH/ZamComp"])
        self.assertIn("ZYNTHIAN_PLUGIN_ENGINE=carla", logs.output[0])

    def test_without_plugin_hostd_installed_the_menu_says_so_and_offers_no_jalv_in_its_place(self):
        with self.assertLogs(level=logging.WARNING) as logs:
            self.catalogue(binary=os.path.join(os.path.dirname(self.binary), "absent"))
        self.assertEqual(self.menu("Audio Effect"), ["PH/ZamComp"], "jalv is never chosen for the user")
        self.assertEqual(self.engines["PH/ZamComp"]["NOT_WORKING"], "not installed")
        self.assertIn("plugin-hostd is not installed", self.engines["PH/ZamComp"]["NOT_WORKING_WHY"])
        self.assertTrue(self.engines["PH/ZamComp"]["ENABLED"], "listed, so the menu can say why it does not work")
        self.assertIn("not installed", logs.output[0])
        self.assertNotIn("jalv", logs.output[0])

    def test_the_catalogue_asks_nothing_about_a_plugin_and_puts_up_no_wall_of_its_own(self):
        # what plugin-db says of a plugin is a mark of the menu: the catalogue lists it once, under plugin-hostd
        from zyngine import zynthian_plugin_qualification as qual
        with mock.patch.object(qual.qualification, "answer", side_effect=AssertionError("the catalogue asked")), \
                mock.patch.object(qual, "here_facts", side_effect=AssertionError("the catalogue asked")):
            self.catalogue()
        self.assertEqual(self.menu("Audio Effect"), ["PH/ZamComp"], "listed once, through plugin-hostd")
        self.assertEqual(self.menu("MIDI Synth"), ["PH/Surge", "ZY"])
        self.assertNotIn("NOT_WORKING", self.engines["PH/ZamComp"])

    def test_under_jalv_the_user_chose_both_rows_stay(self):
        self.catalogue("jalv")
        self.assertEqual(self.menu("Audio Effect"), ["JV/ZamComp", "PH/ZamComp"])

    def test_midi_tools_are_offered_through_plugin_hostd(self):
        # omx-clap-host runs a note tool (notes in, notes out, no audio port) and gives it effect_<N>:midi_out
        # (omx-clap-core#277): an LV2 MIDI tool is listed under plugin-hostd like an instrument or an effect
        self.catalogue()
        self.assertEqual(self.menu("MIDI Tool"), ["PH/Arp"])
        self.assertEqual(self.engines["PH/Arp"]["TYPE"], "MIDI Tool")
        self.assertEqual(self.engines["PH/Arp"]["URL"], "urn:test:arp")
        self.assertIn("JV/Arp", self.engines, "a chain saved with the jalv entry still loads")

    def test_audio_generators_are_offered_through_plugin_hostd(self):
        # a generator is an instrument with no note input: the same topology, one instance in the chain's synth slot
        self.catalogue()
        self.assertEqual(self.menu("Audio Generator"), ["PH/Tone"])
        self.assertEqual(self.engines["PH/Tone"]["TYPE"], "Audio Generator")
        self.assertEqual(self.engines["PH/Tone"]["URL"], "urn:test:tone")
        self.assertIn("JV/Tone", self.engines, "a chain saved with the jalv entry still loads")

    def test_under_jalv_both_audio_generator_rows_stay(self):
        self.catalogue("jalv")
        self.assertEqual(self.menu("Audio Generator"), ["JV/Tone", "PH/Tone"])

    def test_a_clap_plugin_that_declares_no_note_input_is_an_audio_generator(self):
        # the class comes from what the scan says the plugin declares (note ports), not from its name
        def scanned(ident, features, notes):
            return {"path": "/usr/lib/clap/gen.clap", "id": ident, "name": ident, "vendor": "Test", "version": "1",
                    "features": features, "params": [], "note_inputs": notes}
        with mock.patch.dict(os.environ, {}):
            os.environ.pop("ZYNTHIAN_PLUGIN_ENGINE", None)
            cat.add_catalogue(self.engines, binary=self.binary, clap=[
                scanned("org.test.noise", ["instrument", "stereo"], 0),
                scanned("org.test.keys", ["instrument", "stereo"], 1),
                scanned("org.test.old", ["instrument"], None)])
        types = {k.rsplit("#", 1)[1]: v["TYPE"] for k, v in self.engines.items() if k.startswith("PH/clap:")}
        self.assertEqual(types, {"org.test.noise": "Audio Generator", "org.test.keys": "MIDI Synth",
                                 "org.test.old": "MIDI Synth"}, "an old scan without ports keeps the feature's type")

    def test_under_jalv_both_midi_tool_rows_stay(self):
        self.catalogue("jalv")
        self.assertEqual(self.menu("MIDI Tool"), ["JV/Arp", "PH/Arp"])

    def test_a_clap_note_effect_is_a_midi_tool(self):
        with mock.patch.dict(os.environ, {}):
            os.environ.pop("ZYNTHIAN_PLUGIN_ENGINE", None)
            cat.add_catalogue(self.engines, binary=self.binary, clap=[
                {"path": "/usr/lib/clap/arp.clap", "id": "org.test.arp", "name": "Arp", "vendor": "Test",
                 "version": "1", "features": ["note-effect"], "params": []}])
        key = "PH/clap:/usr/lib/clap/arp.clap#org.test.arp"
        self.assertEqual(self.engines[key]["TYPE"], "MIDI Tool")
        self.assertIn(key, self.by_type["MIDI Tool"])

    def test_enabling_a_plugin_hostd_entry_carries_to_its_jalv_one(self):
        self.catalogue()
        self.assertFalse(self.engines["PH/Surge"]["ENABLED"])
        cat.set_enabled(self.engines, "PH/Surge", True)
        self.assertTrue(self.engines["JV/Surge"]["ENABLED"])
        # The next load makes the PH entry again from the jalv one, enabled
        self.catalogue()
        self.assertTrue(self.engines["PH/Surge"]["ENABLED"])

    def test_enabling_other_entries_touches_nothing_else(self):
        self.catalogue()
        cat.set_enabled(self.engines, "ZY", False)
        cat.set_enabled(self.engines, "JV/Arp", False)
        self.assertFalse(self.engines["ZY"]["ENABLED"])
        self.assertTrue(self.engines["JV/ZamComp"]["ENABLED"])


if __name__ == "__main__":
    unittest.main()
