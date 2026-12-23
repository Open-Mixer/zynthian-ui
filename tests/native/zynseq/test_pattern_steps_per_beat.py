"""Changing the steps per beat of a pattern keeps every note at the same musical time, on the REAL library.

A property over all pairs of grids and random notes, with Hypothesis (``python3-hypothesis``); without it this
module is skipped and ``test_pattern.py`` keeps its single example.
"""

import pytest

pytest.importorskip("hypothesis")
from hypothesis import HealthCheck, given, settings, strategies as st

pytestmark = [pytest.mark.native, pytest.mark.jack]

PERMITTED = [1, 2, 3, 4, 6, 8, 12, 24]      # the steps per beat the pattern editor offers
BEATS = 4
PATTERN = 998


@settings(database=None, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(data=st.data(), old=st.sampled_from(PERMITTED), new=st.sampled_from(PERMITTED), duration=st.integers(1, 8))
def test_a_note_keeps_its_musical_time_when_the_grid_changes(seq, data, old, new, duration):
    """A note on step s of `old` steps per beat is on step s * new / old of `new`, scaled in length too.

    A start that lands between two new steps moves to the earlier one (the position is a whole step).
    """
    step = data.draw(st.integers(0, BEATS * old - 1), label="step")
    seq.selectPattern(PATTERN)
    seq.clearNotes()
    seq.setBeatsInPattern(PATTERN, BEATS)
    seq.setStepsPerBeat(old)
    assert seq.addNote(step, 60, 100, float(duration), 0.0)

    seq.setStepsPerBeat(new)

    assert seq.getStepsPerBeat() == new
    new_step = step * new // old
    assert seq.getNoteVelocity(new_step, 60) == 100
    assert seq.getNoteDuration(new_step, 60) == pytest.approx(duration * new / old, rel=1e-6)
    assert [s for s in range(BEATS * new) if s != new_step and seq.getNoteVelocity(s, 60)] == []
