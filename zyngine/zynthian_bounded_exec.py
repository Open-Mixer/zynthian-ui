# -*- coding: utf-8 -*-
"""Run an external tool with a time and a memory bound.

An engine that shells out to a tool reading user files (gigdump on a .gig) must never let a bad file take the board:
libgig's gigdump allocates without bound on a file whose RIFF size is a lie, and a 4 GB Pi swaps until the hardware
watchdog resets it. `run_bounded` is the one door: a wall-clock timeout (the child is killed, ToolBounded raised) and
an address-space limit (RLIMIT_AS, set in the child before exec, so the tool fails its allocation instead of the
board swapping).
"""

import resource
import subprocess

DEFAULT_TIMEOUT_S = 30
DEFAULT_MEMORY_BYTES = 512 * 1024 * 1024


class ToolBounded(subprocess.SubprocessError):
    """The tool ran past its time bound."""


def run_bounded(cmd, timeout=DEFAULT_TIMEOUT_S, memory=DEFAULT_MEMORY_BYTES):
    """Like check_output(cmd): the tool's stdout (bytes); CalledProcessError on a non-zero exit, ToolBounded on timeout."""
    def limit():
        resource.setrlimit(resource.RLIMIT_AS, (memory, memory))
    try:
        return subprocess.run(cmd, stdout=subprocess.PIPE, check=True, timeout=timeout,
                              preexec_fn=limit).stdout
    except subprocess.TimeoutExpired as e:
        raise ToolBounded(f"{cmd[0]} ran past {timeout} s and was killed") from e
