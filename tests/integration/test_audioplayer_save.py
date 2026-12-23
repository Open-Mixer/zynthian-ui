"""Saving a sound file (e.g. a trimmed recording) from the audio player's preset menu: in which folder it is written."""

import types

import pytest

from zyngui.zynthian_gui_save_preset import zynthian_gui_save_preset


@pytest.fixture
def audio(state_manager, tmp_path, monkeypatch):
    """The user's audio folder, with a folder "capture" and a file "take.wav". The bank list shows both as banks."""
    engine = state_manager.audio_player.engine
    monkeypatch.setattr(engine, "root_bank_dirs", [("User Audio", str(tmp_path / "Audio"))])
    monkeypatch.setattr(engine, "preset_fexts", ["wav"])
    (tmp_path / "Audio" / "capture").mkdir(parents=True)
    (tmp_path / "Audio" / "capture" / "old.wav").touch()
    (tmp_path / "Audio" / "take.wav").touch()
    return tmp_path / "Audio"


@pytest.fixture
def save(state_manager, native_libs, audio):
    """save(bank, name): what the save dialogue does once the bank is chosen. Returns the path given to the library."""
    processor = state_manager.audio_player
    engine = processor.engine
    engine.handle = processor.handle
    lib = native_libs["libzynaudioplayer.so"]
    lib.set_return("save", 1)
    lib.log.clear()
    gui = zynthian_gui_save_preset()
    gui.processor = processor
    gui.save_preset_create_bank_name = None
    gui.zyngui = types.SimpleNamespace(state_manager=state_manager, close_screen=lambda: None)

    def _save(bank, name):
        gui.save_preset_bank_info = next(row for row in engine.get_bank_list() if row[0] == str(bank)) if bank else None
        gui.do_save_preset(name)
        (args,) = lib.calls_to("save")
        return args[1].value.decode()

    return _save


def test_in_a_folder(save, audio):
    assert save(audio / "capture", "my take") == f"{audio}/capture/my take.wav"


def test_beside_a_file_of_the_root_folder(save, audio):
    assert save(audio / "take.wav", "my take") == f"{audio}/my take.wav"


def test_without_a_bank(save, audio):
    assert save(None, "my take") == f"{audio}/capture/my take.wav"


@pytest.mark.parametrize("bank, name", [("capture", "old"), ("take.wav", "take")])
def test_the_dialogue_asks_before_it_overwrites(state_manager, audio, bank, name):
    engine = state_manager.audio_player.engine
    assert engine.preset_exists([str(audio / bank)], name)
    assert not engine.preset_exists([str(audio / bank)], "my take")
