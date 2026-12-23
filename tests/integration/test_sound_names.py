"""Sounds: files and folders with square brackets in the name, for example a sample library "Grand Piano [v2]".

When files are searched, brackets have a meaning of their own: "[v2]" stands for one character, v or 2.
"""

import types
from unittest.mock import MagicMock

import pytest

from zyngine.zynthian_engine_audioplayer import zynthian_engine_audioplayer
from zyngine.zynthian_engine_fluidsynth import zynthian_engine_fluidsynth
from zyngine.zynthian_engine_linuxsampler import zynthian_engine_linuxsampler
from zyngine.zynthian_engine_sfizz import zynthian_engine_sfizz
from zyngine.zynthian_engine_sooperlooper import zynthian_engine_sooperlooper


def write(folder, *names):
    """New files in a new folder. (The text matters only in a .ins file: the instruments of a .gig file.)"""
    folder.mkdir(parents=True)
    for name in names:
        (folder / name).write_text('0) "Piano"')
    return folder


def titles(engine, bank):
    return [preset[2] for preset in engine._get_preset_list([str(bank), None, bank.name])]


@pytest.mark.parametrize("bank, library", [("Pianos", "Grand [v2]"), ("Pianos [mine]", "Grand")])
def test_a_sample_library_is_listed(tmp_path, bank, library):
    write(tmp_path / bank / library, "grand.sfz", "c4.wav")
    assert titles(zynthian_engine_sfizz, tmp_path / bank) == [library]


def test_a_gigasampler_file_is_listed(tmp_path):
    write(tmp_path / "Pianos [mine]", "Piano.gig", "Piano.gig.ins")
    assert titles(zynthian_engine_linuxsampler, tmp_path / "Pianos [mine]") == ["Piano"]


def test_a_folder_of_soundfonts_is_a_bank(tmp_path):
    write(tmp_path / "Strings [HQ]", "violins.sf2")
    banks = zynthian_engine_fluidsynth.get_dir_file_list(["sf2"], [("User", str(tmp_path))], recursion=1)
    assert [bank[4] for bank in banks if bank[0]] == ["Strings [HQ]"]


def test_a_library_installed_from_the_web_page_keeps_its_samples(tmp_path):
    """The web page unpacks an archive, here with one folder in it, and gives the result to the engine."""
    write(tmp_path / "upload" / "Grand [v2]", "grand.sfz", "c4.wav")
    bank = write(tmp_path / "sfz" / "User")
    zynthian_engine_sfizz.zynapi_install(str(tmp_path / "upload"), str(bank))
    assert sorted(path.name for path in bank.glob("*/*")) == ["c4.wav", "grand.sfz"]


def test_saving_over_a_recording_asks_first(tmp_path):
    folder = write(tmp_path / "Takes", "Take 1 [good].wav")
    player = zynthian_engine_audioplayer.__new__(zynthian_engine_audioplayer)
    assert player.preset_exists([str(folder)], "Take 1 [good]")
    assert not player.preset_exists([str(folder)], "Take 2 [good]")


def test_the_last_recording_on_a_stick_is_loaded(tmp_path, monkeypatch):
    """The folder of a USB stick has the name of the stick."""
    stick = write(tmp_path / "STICK [1]", "take.wav")
    monkeypatch.setattr("zynconf.get_external_storage_dirs", lambda path: [str(stick)])
    monkeypatch.setattr(zynthian_engine_audioplayer, "root_bank_dirs", [("User Audio", str(tmp_path))])
    processor = MagicMock()
    zynthian_engine_audioplayer.__new__(zynthian_engine_audioplayer).load_latest(processor)
    processor.set_preset_by_id.assert_called_once_with(str(stick / "take.wav"))


def test_a_deleted_looper_session_takes_its_loops_along(tmp_path):
    folder = write(tmp_path / "sooperlooper", "Jam [A].slsess", "Jam [A].slsess_loop00.wav", "Jam A.slsess")
    looper = types.SimpleNamespace()
    zynthian_engine_sooperlooper.delete_preset(looper, None, [str(folder / "Jam [A].slsess")])
    assert [path.name for path in folder.iterdir()] == ["Jam A.slsess"]
