# -*- coding: utf-8 -*-
"""run_bounded: an external tool a bad file sends wild is stopped, not left to take the board (gigdump froze a Pi)."""

import subprocess
import sys

import pytest

from zyngine.zynthian_bounded_exec import run_bounded, ToolBounded

HOG = [sys.executable, "-c", "b = bytearray(); [b.extend(bytes(1 << 20)) for _ in range(1024)]"]  # 1 GB, never more
SPIN = [sys.executable, "-c", "import time; time.sleep(60)"]


def test_a_tool_allocating_without_bound_fails_at_the_memory_limit():
    with pytest.raises(subprocess.CalledProcessError):
        run_bounded(HOG, memory=300 * 1024 * 1024)


def test_a_tool_that_never_ends_is_killed_at_the_timeout():
    with pytest.raises(ToolBounded):
        run_bounded(SPIN, timeout=1)


def test_a_well_behaved_tool_returns_its_output():
    assert run_bounded([sys.executable, "-c", "print('ok')"]).strip() == b"ok"


def test_the_engine_lists_gig_instruments_only_through_the_bounded_door():
    import inspect
    from zyngine.zynthian_engine_linuxsampler import zynthian_engine_linuxsampler as eng
    src = inspect.getsource(sys.modules[eng.__module__])
    gig = src[src.index('"gigdump"'):][:200]
    assert "run_bounded(cmd)" in gig and "check_output" not in gig
