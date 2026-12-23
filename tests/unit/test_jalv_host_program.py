"""The program the jalv engine starts (zyngine/zynthian_engine_jalv.py): jalv, unless ZYNTHIAN_LV2_HOST names another
one, and always jalv for a plugin that shows its native GUI."""

import os
import subprocess
import sys
from types import SimpleNamespace

import pytest

from zyngine.zynthian_engine_jalv import zynthian_engine_jalv

pytestmark = pytest.mark.unit

URL = "urn:test:plugin"
UI_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def engine_command(monkeypatch, native_gui=False, remote_display=False, url=URL):
    """The command of an engine made for a plugin, with nothing started."""
    info = {"TYPE": "Audio Effect", "NAME": "Test", "URL": url, "UI": native_gui}
    chain_manager = SimpleNamespace(engine_info={"JV/Test": info}, get_next_jackname=lambda name: "Test-01")
    state_manager = SimpleNamespace(chain_manager=chain_manager)
    monkeypatch.setattr(zynthian_engine_jalv, "config_remote_display", lambda self: remote_display)
    monkeypatch.setattr(zynthian_engine_jalv, "start", lambda self: None)
    seen = {}

    class Stop(Exception):
        pass

    def stop_here(self, name, value):
        object.__setattr__(self, name, value)
        if name == "command_prompt" and value == ">":  # set right after the command is complete
            seen["command"] = self.command
            raise Stop

    monkeypatch.setattr(zynthian_engine_jalv, "__setattr__", stop_here, raising=False)
    with pytest.raises(Stop):
        zynthian_engine_jalv("JV/Test", state_manager)
    return seen["command"]


def program_with(value):
    """The class's program in a new interpreter where ZYNTHIAN_LV2_HOST is value (None: not set)."""
    # Set after the bootstrap, which drops every inherited ZYNTHIAN_* variable
    setting = "" if value is None else f"os.environ['ZYNTHIAN_LV2_HOST'] = {value!r}\n"
    code = ("import os\nimport tests.bootstrap\n" + setting +
            "from zyngine.zynthian_engine_jalv import zynthian_engine_jalv as e\n"
            "print('program=' + e.host_program)")
    out = subprocess.run([sys.executable, "-c", code], cwd=UI_DIR, text=True, capture_output=True, timeout=60)
    assert out.returncode == 0, out.stderr
    return out.stdout.rsplit("program=", 1)[1].strip()


@pytest.mark.parametrize("value, program", [(None, "jalv"), ("", "jalv"), ("plugin-hostd-jalv", "plugin-hostd-jalv")])
def test_the_setting_names_the_program_and_jalv_is_the_default(value, program):
    assert program_with(value) == program


def test_the_command_is_the_one_jalv_always_had(monkeypatch):
    monkeypatch.setattr(zynthian_engine_jalv, "host_program", "jalv")
    assert engine_command(monkeypatch) == ["jalv", "-n", "Test-01", URL]


def test_another_program_gets_the_same_arguments(monkeypatch):
    monkeypatch.setattr(zynthian_engine_jalv, "host_program", "other-host")
    assert engine_command(monkeypatch) == ["other-host", "-n", "Test-01", URL]


def test_the_plugins_own_arguments_follow_the_program(monkeypatch):
    monkeypatch.setattr(zynthian_engine_jalv, "host_program", "other-host")
    url, args = next(iter(zynthian_engine_jalv.plugins_custom_jalv_args.items()))
    assert engine_command(monkeypatch, url=url) == ["other-host", *args, "-n", "Test-01", url]


@pytest.mark.parametrize("native_gui, program", [("UI", "jalv"), ("Qt5UI", "jalv.qt5"), ("X11UI", "jalv.gtk3")])
def test_a_native_gui_stays_with_jalv(monkeypatch, native_gui, program):
    monkeypatch.setattr(zynthian_engine_jalv, "host_program", "other-host")
    assert engine_command(monkeypatch, native_gui=native_gui, remote_display=True)[0] == program
