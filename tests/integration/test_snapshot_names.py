"""Snapshots: banks and snapshots with square brackets in the name, which the on-screen keyboard offers.

When files are searched, brackets have a meaning of their own: "[26]" stands for one character, 2 or 6.
"""

from unittest.mock import MagicMock

import pytest

from zyngui import zynthian_gui_config
from zyngui.zynthian_gui_option import zynthian_gui_option
from zyngui.zynthian_gui_snapshot import zynthian_gui_snapshot

BANK = "001-Live [2026]"


@pytest.fixture
def screen(state_manager, tmp_path):
    """The snapshot screen without its window, in a bank with two snapshots."""
    (tmp_path / BANK).mkdir()
    for name in ("001-Intro", "007-Outro [slow]"):
        (tmp_path / BANK / f"{name}.zss").write_text("{}")
    state_manager.snapshot_dir, state_manager.snapshot_bank = str(tmp_path), BANK
    screen = zynthian_gui_snapshot.__new__(zynthian_gui_snapshot)
    screen.sm, screen.cm, screen.zyngui = state_manager, state_manager.chain_manager, MagicMock()
    screen.bankless_mode, screen.index, screen.index_offset = False, 0, 0
    return screen


def test_the_list_shows_the_snapshots_of_the_bank(screen):
    screen.load_snapshot_list()
    assert [row[2] for row in screen.list_data[-2:]] == ["001-Intro", "007-Outro [slow]"]


def test_a_program_change_finds_the_snapshot(screen):
    screen.sm.load_snapshot = MagicMock()
    assert screen.sm.load_snapshot_by_prog(1)


def test_the_question_before_a_bank_is_deleted_counts_its_snapshots(screen):
    screen.bank_options_cb("Delete Bank", BANK)
    assert screen.zyngui.show_confirm.call_args.args[0].endswith("with 2 snapshots")


def test_the_backups_of_a_snapshot_are_offered(screen, tmp_path):
    (tmp_path / BANK / ".backup").mkdir()
    (tmp_path / BANK / ".backup" / "007-Outro [slow].20261223120000.zss").write_text("{}")
    options = zynthian_gui_option.__new__(zynthian_gui_option)
    screen.zyngui.screens = {"option": options}
    screen.options_cb("Restore Backup", (str(tmp_path / BANK / "007-Outro [slow].zss"), 0, "007-Outro [slow]"))
    assert list(options.options) == ["007-Outro [slow].20261223120000"]


def test_the_last_midi_recording_on_a_stick_is_played(state_manager, monkeypatch, tmp_path):
    """The folder of a USB stick has the name of the stick."""
    recording = tmp_path / "STICK [1]" / "001.mid"
    recording.parent.mkdir()
    recording.write_text("")
    loaded = []
    monkeypatch.setattr(zynthian_gui_config, "get_external_storage_dirs", lambda path: [str(recording.parent)])
    monkeypatch.setattr("zyngine.zynthian_state_manager.capture_dir_sdc", str(tmp_path))
    monkeypatch.setattr("zyngine.zynthian_state_manager.zynsmf.load", lambda smf, fpath: loaded.append(fpath))
    state_manager.start_midi_playback(None)
    assert [fpath.replace("//", "/") for fpath in loaded] == [str(recording)]
