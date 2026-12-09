# -*- coding: utf-8 -*-
#
# The panels' documentation against the tree: every picture docs/openmixer-panels-on-zynthian.md and docs/ph/ link is
# in the tree, and the spectrum's Draw choices the doc names are the ones the panel offers (RTA_DRAWS of
# zyngine/zynthian_omx_panel_data.py), so the doc cannot fall behind a new drawing.
#
# Copyright (C) 2026 Pau Aliagas <linuxnow@gmail.com>
# SPDX-License-Identifier: GPL-2.0-or-later

import ast
import glob
import os
import re
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
PANELS_DOC = os.path.join(ROOT, "docs", "openmixer-panels-on-zynthian.md")


def rta_draws():
    """RTA_DRAWS as zyngine/zynthian_omx_panel_data.py declares it, read from its source (the module needs the UI's
    native layer to import)."""
    with open(os.path.join(ROOT, "zyngine", "zynthian_omx_panel_data.py"), encoding="utf-8") as f:
        tree = ast.parse(f.read())
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "RTA_DRAWS" for t in node.targets):
            return ast.literal_eval(node.value)
    raise AssertionError("zynthian_omx_panel_data.py declares no RTA_DRAWS")


def pictures(doc):
    """The local pictures <doc> links: ![..](path), without a URL or an anchor."""
    with open(doc, encoding="utf-8") as f:
        text = f.read()
    return [p for p in re.findall(r"!\[[^\]]*\]\(([^)\s#]+)\)", text) if "://" not in p]


class PanelsDoc(unittest.TestCase):

    def test_every_linked_picture_is_in_the_tree(self):
        docs = [PANELS_DOC] + sorted(glob.glob(os.path.join(ROOT, "docs", "ph", "*.md")))
        missing = [f"{os.path.relpath(d, ROOT)}: {p}" for d in docs for p in pictures(d)
                   if not os.path.isfile(os.path.join(os.path.dirname(d), p))]
        self.assertTrue(pictures(PANELS_DOC), "the panels doc links no picture")
        self.assertEqual(missing, [], "pictures linked but not in the tree")

    def test_the_doc_names_every_spectrum_drawing(self):
        with open(PANELS_DOC, encoding="utf-8") as f:
            text = f.read()
        self.assertIn("**Draw**", text, "the doc does not say how the spectrum is drawn")
        for word in rta_draws():
            self.assertIn(f"Draw {word}", text, f"the doc names no Draw row {word!r}")


if __name__ == "__main__":
    unittest.main()
