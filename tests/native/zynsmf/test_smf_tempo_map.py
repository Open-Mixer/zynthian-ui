"""The tempo map of a Standard MIDI File, on the REAL library, over random tempo maps.

Properties with Hypothesis (``python3-hypothesis``); without it this module is skipped and ``test_smf.py`` keeps
its examples. The expected values come from a tick-by-tick reading of the file's tempo events, not from the
library's own arithmetic.
"""

import pytest

pytest.importorskip("hypothesis")
from hypothesis import HealthCheck, given, settings, strategies as st

from tests.native.zynsmf import midifile as mf

pytestmark = [pytest.mark.native, pytest.mark.jack]

PPQN = 480
END = 2000                                   # tick of the last event of every generated file

tempo_maps = st.dictionaries(st.integers(0, 2400), st.integers(30, 300), max_size=5)     # tick -> BPM


def uspqn_in_effect(changes, tick):
    """Microseconds per quarter note at `tick`: the change with the highest tick at or before it, 120 BPM before the first."""
    before = [at for at in changes if at <= tick]
    return int(60_000_000 / changes[max(before)]) if before else 500_000


def song(changes):
    events = [(at, mf.tempo(bpm)) for at, bpm in sorted(changes.items())] + [(END, mf.note_off(0, 60))]
    return mf.smf([mf.track(sorted(events, key=lambda e: e[0]))], ppqn=PPQN)


@settings(database=None, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(changes=tempo_maps, tick=st.integers(0, 2400))
def test_the_tempo_at_a_tick_is_the_last_change_at_or_before_it(smf, tmp_path, changes, tick):
    assert smf.load_bytes(tmp_path, song(changes))
    assert smf.getTempo(tick) == pytest.approx(60_000_000 / uspqn_in_effect(changes, tick))


@settings(database=None, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(changes=tempo_maps)
def test_the_duration_adds_up_every_tick_at_its_own_tempo(smf, tmp_path, changes):
    assert smf.load_bytes(tmp_path, song(changes))
    end = max([END, *changes])                           # a tempo change after the last note ends the track later
    expected = sum(uspqn_in_effect(changes, tick) for tick in range(end)) / PPQN / 1_000_000
    assert smf.getDuration() == pytest.approx(expected, rel=1e-9)
