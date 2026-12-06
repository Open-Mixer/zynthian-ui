# -*- coding: utf-8 -*-
#
# The mixer strip's fader text (zyngui/zynthian_gui_mixer.py, draw_fader_text) reads three parts of the chain's description:
# title, bank, preset. A chain a snapshot left without its processor (the fork keeps the chain until it is removed) has a
# title and no more: the strip must still draw, with the title and no second line, else the mixer cannot be built and the
# UI stays on its loading screen (#206). A processor with no preset gives the title alone too. The strip's real method (taken
# from the source, as tkinter and the GUI's native libraries are not here) on a real chain.
#
# Copyright (C) 2026 Pau Aliagas <linuxnow@gmail.com>
# SPDX-License-Identifier: GPL-2.0-or-later

import ast
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_refused_add as base  # noqa: E402

MIXER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "zyngui", "zynthian_gui_mixer.py")


def strip_method(name):
    """The method of zynthian_gui_mixer_strip as the source has it."""
    with open(MIXER) as f:
        tree = ast.parse(f.read())
    for cls in tree.body:
        if isinstance(cls, ast.ClassDef) and cls.name == "zynthian_gui_mixer_strip":
            for fn in cls.body:
                if isinstance(fn, ast.FunctionDef) and fn.name == name:
                    scope = {}
                    exec(compile(ast.Module([fn], []), MIXER, "exec"), scope)
                    return scope[name]
    raise AssertionError(f"zynthian_gui_mixer_strip.{name} is not in {MIXER}")


class font:
    def measure(self, text):
        return len(text)


class canvas:
    def __init__(self):
        self.texts = []

    def itemconfig(self, item, text=None, **kw):
        self.texts.append(text)


class strip:
    fader_text = 1
    fader_text_limit = 1000

    def __init__(self, chain):
        self.chain = chain
        self.canvas = canvas()
        self.gui_mixer = type("mixer", (), {"font_fader": font()})()


class processor:
    """The parts of a processor a description reads."""

    def __init__(self, name="Piano", preset=""):
        self.name, self.preset, self.bank_list = name, preset, []

    def get_name(self):
        return self.name

    def get_basepath(self):
        return self.name

    def get_bank_name(self):
        return ""

    def get_preset_name(self):
        return self.preset


class the_fader_text(unittest.TestCase):

    def text_of(self, chain):
        s = strip(chain)
        strip_method("draw_fader_text")(s)
        return s.canvas.texts[-1]

    def chain(self, title="", proc=None):
        chain = base.zynthian_chain(1)
        chain.title = title
        if proc:
            chain.synth_slots = [[proc]]
        return chain

    def test_a_chain_with_a_title_and_no_processor_shows_its_title(self):
        self.assertEqual(self.text_of(self.chain("Lead")), "Lead")

    def test_a_chain_with_neither_title_nor_processor_shows_its_default_name(self):
        # the default name is the chain's own to choose (it differs with the chain's type); the strip shows it whole
        chain = self.chain()
        name = chain.get_description_parts(basepath=False, preset=True)
        self.assertEqual(len(name), 1)
        self.assertTrue(name[0].endswith("Chain 1"), name)
        self.assertEqual(self.text_of(chain), name[0])

    def test_a_processor_with_no_preset_shows_its_name_alone(self):
        self.assertEqual(self.text_of(self.chain("Lead", processor())), "Lead")

    def test_a_processor_with_a_preset_shows_it_on_a_second_line(self):
        self.assertEqual(self.text_of(self.chain("Lead", processor(preset="Warm"))), "Lead\nWarm")


if __name__ == "__main__":
    unittest.main()
