# -*- coding: utf-8 -*-
"""The bank folders an engine lists are read from the one table in zyngine/zynthian_portable_path.py; an engine does not
write a soundfonts/presets path of its own.

* The golden: every engine shows the labels and folders it showed before the engines read the table (the UI is
  unchanged), in the same order.
* The accessors (`bank_dirs`, `type_dir`) follow the roots when they move.
* No engine source holds a string that is a folder of the table. The check has a sabotage arm: the same scan, given a
  source that builds such a path, must name it.
"""

import ast
import glob
import os
import re

import pytest

import zyngine
from zyngine import zynthian_portable_path as pp
from zyngine.zynthian_engine import zynthian_basic_engine
from zyngine.zynthian_engine_audioplayer import zynthian_engine_audioplayer
from zyngine.zynthian_engine_sfizz import zynthian_engine_sfizz
from zyngine.zynthian_engine_puredata import zynthian_engine_puredata
from zyngine.zynthian_engine_linuxsampler import zynthian_engine_linuxsampler
from zyngine.zynthian_engine_zynaddsubfx import zynthian_engine_zynaddsubfx
from zyngine.zynthian_engine_sysex import zynthian_engine_sysex
from zyngine.zynthian_engine_fluidsynth import zynthian_engine_fluidsynth

# engine -> [(label, folder)], the folder as "<User>" / "<System>" and what is under it, as the engines listed them
GOLDEN = {
    zynthian_engine_audioplayer: [
        ("User Audio", "<User>/files/Audio"),
        ("User Samples", "<User>/files/Samples"),
        ("System Audio", "<System>/files/Audio"),
        ("System Samples", "<System>/files/Samples"),
    ],
    zynthian_engine_sfizz: [("User", "<User>/soundfonts/sfz"), ("System", "<System>/soundfonts/sfz")],
    zynthian_engine_puredata: [("User", "<User>/presets/puredata"), ("System", "<System>/presets/puredata")],
    zynthian_engine_linuxsampler: [("User GIG", "<User>/soundfonts/gig"), ("System GIG", "<System>/soundfonts/gig")],
    zynthian_engine_zynaddsubfx: [("User", "<User>/presets/zynaddsubfx/banks"), ("System", "<System>/zynbanks")],
    zynthian_engine_sysex: [("User", "<User>/presets/sysex")],
    zynthian_engine_fluidsynth: [("User", "<User>/soundfonts/sf2"), ("System", "<System>/soundfonts/sf2")],
}


def named(rows):
    """The rows with the data roots written as <User> and <System>."""
    out = []
    for label, folder in rows:
        for name, base in (("User", zynthian_basic_engine.my_data_dir), ("System", zynthian_basic_engine.data_dir)):
            if folder == base or folder.startswith(base + "/"):
                folder = f"<{name}>" + folder[len(base):]
                break
        out.append((label, folder))
    return out


@pytest.mark.parametrize("cls", list(GOLDEN), ids=lambda c: c.__name__)
def test_an_engine_lists_the_banks_folders_and_labels_it_always_listed(cls):
    assert named(cls.root_bank_dirs) == GOLDEN[cls]


def test_bank_dirs_follow_the_roots_and_keep_order_and_labels(tmp_path, monkeypatch):
    monkeypatch.setattr(zynthian_basic_engine, "my_data_dir", str(tmp_path / "u"))
    monkeypatch.setattr(zynthian_basic_engine, "data_dir", str(tmp_path / "s"))
    u, s = str(tmp_path / "u"), str(tmp_path / "s")
    assert pp.bank_dirs("sf2") == [("User", f"{u}/soundfonts/sf2"), ("System", f"{s}/soundfonts/sf2")]
    assert pp.bank_dirs("gig", label="{root} GIG") == [("User GIG", f"{u}/soundfonts/gig"),
                                                       ("System GIG", f"{s}/soundfonts/gig")]
    assert pp.bank_dirs("sysex", roots=("User",)) == [("User", f"{u}/presets/sysex")]
    assert pp.bank_dirs("files", subs=("Audio", "Samples"), label="{root} {sub}") == [
        ("User Audio", f"{u}/files/Audio"), ("User Samples", f"{u}/files/Samples"),
        ("System Audio", f"{s}/files/Audio"), ("System Samples", f"{s}/files/Samples")]


def test_type_dir_is_the_folder_of_a_type_under_a_root_and_none_for_no_type(tmp_path, monkeypatch):
    monkeypatch.setattr(zynthian_basic_engine, "my_data_dir", str(tmp_path / "u"))
    monkeypatch.setattr(zynthian_basic_engine, "data_dir", str(tmp_path / "s"))
    assert pp.type_dir("sfz") == f"{tmp_path}/u/soundfonts/sfz"
    assert pp.type_dir("zynbanks", "System") == f"{tmp_path}/s/zynbanks"
    assert pp.type_dir("zynaddsubfx", "User", "banks/Mine") == f"{tmp_path}/u/presets/zynaddsubfx/banks/Mine"
    # a name that starts with a slash is a name, never a new root
    assert pp.type_dir("sysex", "User", "/x") == f"{tmp_path}/u/presets/sysex//x"
    assert pp.type_dir("no-such-type") is None


# --- no engine builds a table folder itself ---------------------------------------------------------------------

# 'soundfonts' alone is a folder of the table too (os.path.join(base, "soundfonts", type))
BARE = ("soundfonts",)


def table_literals(source):
    """The string literals of a source (f-string parts included) that name a folder of the table, as a path segment."""
    # a folder is named as a path: with a slash on one side at least (a bare 'files' is a group name, not a path)
    patterns = [re.compile(r"(/" + re.escape(folder) + r"(/|$)|^" + re.escape(folder) + "/)")
                for folder in pp.TYPE_FOLDERS.values()]
    found = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            s = node.value
            if any(p.search(s) for p in patterns) or any(b in s.split("/") for b in BARE):
                found.append((node.lineno, s))
    return found


def engine_sources():
    pattern = os.path.join(os.path.dirname(zyngine.__file__), "zynthian_engine*.py")
    return sorted(glob.glob(pattern))


def test_the_scan_names_a_path_literal_an_engine_would_build():
    """Sabotage arm: break what the check protects and it must go red."""
    assert len(engine_sources()) > 20
    for bad in ('root = my_data_dir + "/soundfonts/sfz"',
                'root = f"{my_data_dir}/presets/sysex/{name}"',
                'p = os.path.join(base, "soundfonts", t)',
                'root = data_dir + "/zynbanks"',
                'p = my_data_dir + "/files/Audio"'):
        assert table_literals(bad), bad
    for fine in ('x = os.path.join(base, "presets", "plugin-hostd")', 'x = "/presets/mod-ui/pedalboards"',
                 'x = "my files"'):
        assert not table_literals(fine), fine
    # and an engine that gets the literal back is named
    with open(engine_sources()[0], encoding="utf-8-sig") as f:
        assert table_literals(f.read() + '\nroot = my_data_dir + "/soundfonts/sf2"\n')


def test_no_engine_builds_a_soundfonts_or_presets_path_the_table_declares():
    hits = []
    for path in engine_sources():
        with open(path, encoding="utf-8-sig") as f:
            hits += [f"{os.path.basename(path)}:{line}: {s!r}" for line, s in table_literals(f.read())]
    assert not hits, "\n".join(hits)
