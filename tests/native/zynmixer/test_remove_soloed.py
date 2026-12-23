"""Removing a soloed strip: what is left must still be heard.

The mixer counts the strips in solo and in PFL, and while the solo count is above zero the main bus plays only its
solo inputs. A strip that goes away must be taken out of both counts.
"""

import time
from types import SimpleNamespace

import pytest

from tests.jacktest import FreewheelRunner
from tests.native.support import missing_lib_reason
from tests.native.zynmixer.conftest import CLIENT, AudioProbe, AudioSource, load
from zyngine.zynthian_engine_audio_mixer import zynthian_engine_audio_mixer
from zynlibs.zynmixer.zynmixer import ZynMixer

pytestmark = [pytest.mark.native, pytest.mark.jack]
BUS = "zynmixer_bus"


def test_a_removed_strip_leaves_the_solo_count(mix):
    chan = mix.strip()
    mix.lib.setSolo(chan, 1)
    assert mix.lib.getGlobalSolo() == 1
    mix.lib.removeStrip(chan)
    mix.strips.remove(chan)
    assert mix.lib.getGlobalSolo() == 0


def test_a_removed_strip_leaves_the_pfl_count(mix):
    chan = mix.strip()
    mix.lib.setPfl(chan, 1)
    assert mix.lib.getGlobalPfl() == 1
    mix.lib.removeStrip(chan)
    mix.strips.remove(chan)
    assert mix.lib.getGlobalPfl() == 0


@pytest.fixture
def two_mixers(jack_server, zynmixer):
    """The two real mixers, wired as autoconnect does it: strips -> main bus -> probe, with 0.5 on every strip."""
    reason = missing_lib_reason("zynmixer_mixbus")
    if reason:
        pytest.skip(reason)
    bus = load("zynmixer_mixbus")
    bus.reset(0)
    src = AudioSource(jack_server, ("a", "b"), "zyntest_two_src")
    probe = AudioProbe(jack_server, ("a", "b"), "zyntest_two_probe")
    runner = FreewheelRunner(jack_server, "zyntest_two_runner")
    for c in (src, probe, runner):
        c.activate()
    for leg in "ab":
        src.levels[leg] = 0.5
        src.client.connect(f"{CLIENT}:solo_{leg}", f"{BUS}:solo_{leg}")
        probe.client.connect(f"{BUS}:output_00{leg}", probe.ports[leg])
    strips = []

    def add_strip():
        chan = zynmixer.addStrip()
        zynmixer.reset(chan)
        strips.append(chan)
        for leg in "ab":
            src.client.connect(src.ports[leg], f"{CLIENT}:input_{chan:02d}{leg}")
            src.client.connect(f"{CLIENT}:output_{chan:02d}{leg}", f"{BUS}:input_00{leg}")
        return chan

    def main_level():
        time.sleep(0.2)                              # let the mixers see the connections (asynchronous callback)
        runner.run(6 * 256)
        return probe.level("a")

    yield SimpleNamespace(chan=zynmixer, bus=bus, strips=strips, add_strip=add_strip, main_level=main_level)
    for chan in strips:
        zynmixer.removeStrip(chan)
    zynmixer.clearSolo()
    bus.clearSolo()
    for c in (runner, probe, src):
        c.close()


def test_the_other_chains_play_after_a_soloed_chain_is_removed(two_mixers):
    mixers = two_mixers
    first = mixers.add_strip()
    mixers.add_strip()
    assert mixers.main_level() == pytest.approx(1.0, abs=1e-3)       # both chains reach the main output

    # The engine's own code, on the real libraries
    chan, bus = ZynMixer.__new__(ZynMixer), ZynMixer.__new__(ZynMixer)
    chan.lib_zynmixer, chan.mixbus = mixers.chan, False
    bus.lib_zynmixer, bus.mixbus = mixers.bus, True
    engine = zynthian_engine_audio_mixer.__new__(zynthian_engine_audio_mixer)
    engine.state_manager = SimpleNamespace(zynmixer_chan=chan, zynmixer_bus=bus)
    processor = SimpleNamespace(zynmixer=chan, mixer_chan=first, chain_id=1, jackname="zynmixer_chan")
    engine.processors = [processor]
    engine.send_controller_value(SimpleNamespace(symbol="solo", processor=processor, value=1))
    assert mixers.main_level() == pytest.approx(0.5, abs=1e-3)       # only the soloed chain

    engine.remove_processor(processor)
    mixers.strips.remove(first)
    assert mixers.main_level() == pytest.approx(0.5, abs=1e-3), "the chain that is left is silent"
