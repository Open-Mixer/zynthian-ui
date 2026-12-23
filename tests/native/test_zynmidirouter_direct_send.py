"""A direct send to a plain device input: the router must refuse it, not bring the process down.

Only the inputs created with FLAG_ZMIP_DIRECTIN have a ring buffer. In a child process, so that the crash of the
old library is a failed test and not the end of the suite.
"""

import subprocess
import sys
import textwrap

import pytest

from tests.native.support import lib_path

pytestmark = [pytest.mark.native, pytest.mark.jack]

SCRIPT = textwrap.dedent("""
    import ctypes, sys
    lib = ctypes.CDLL(sys.argv[1])
    assert lib.init_zyncore() == 0
    event = (ctypes.c_uint8 * 3)(0x90, 60, 100)
    print("result", lib.zmip_send_midi_event(0, event, 3))       # input 0 is a device input: no ring buffer
    lib.end_zyncore()
""")


@pytest.mark.xfail(strict=True, reason="zyncoder: zmip_send_midi_event() writes into a NULL ring buffer on a device "
                                       "input (segfault). Fixed in zyncoder, branch step/17-zmip-send-no-direct-input; "
                                       "remove this mark once that is in")
def test_direct_send_to_a_device_input_is_refused_without_crashing(real_zyncore, jack_server):
    result = subprocess.run([sys.executable, "-c", SCRIPT, str(lib_path("zyncore"))],
                            env={"JACK_DEFAULT_SERVER": jack_server.name, "PATH": "/usr/bin:/bin"},
                            capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, f"exit {result.returncode}: {result.stderr[-300:]}"
    assert "result 0" in result.stdout
    assert "takes no direct send" in result.stderr
