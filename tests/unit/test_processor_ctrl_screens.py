"""zyngine.zynthian_processor.build_ctrl_screen(): from controller symbols to controllers, with empty slots."""

import logging
import types

from zyngine.zynthian_processor import zynthian_processor


def build(keys, **engine_attrs):
    """Build a screen of a processor that has the controllers a, b, c and d"""
    proc = object.__new__(zynthian_processor)            # only what build_ctrl_screen() uses
    proc.engine = types.SimpleNamespace(**engine_attrs)
    proc.controllers_dict = {k: f"zctrl_{k}" for k in "abcd"}
    return proc.build_ctrl_screen(keys)


def test_controllers_are_in_the_order_of_the_keys():
    assert build(["c", "a", "b"]) == ["zctrl_c", "zctrl_a", "zctrl_b"]


def test_empty_slot_is_skipped_by_default():
    assert build(["a", None, "c", "d"]) == ["zctrl_a", "zctrl_c", "zctrl_d"]
    assert build(["a", None, "c", "d"], blank_slots=False) == ["zctrl_a", "zctrl_c", "zctrl_d"]


def test_empty_slot_is_kept_when_the_engine_asks_for_it():
    assert build(["a", None, "c", "d"], blank_slots=True) == ["zctrl_a", None, "zctrl_c", "zctrl_d"]


def test_unknown_controller_is_logged_and_skipped(caplog):
    with caplog.at_level(logging.ERROR):
        assert build(["a", "nope", "c"], blank_slots=True) == ["zctrl_a", "zctrl_c"]
    assert "nope" in caplog.text
