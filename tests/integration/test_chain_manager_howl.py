"""The howl-round check over random routings, on the real chain manager (engines and the native layer faked).

A property with Hypothesis (``python3-hypothesis``); without it this module is skipped and ``test_chain_manager.py``
keeps its examples. Every routing is built so that a connection only ever goes to a higher chain number: there
is no loop in it, so a connection closes one exactly when its destination already reaches its source.
"""

import pytest

pytest.importorskip("hypothesis")
from hypothesis import HealthCheck, given, settings, strategies as st

pytestmark = pytest.mark.integration

CHAINS = [1, 2, 3, 4, 5]


@pytest.fixture
def cm(state_manager):
    cm = state_manager.chain_manager
    for chain_id in [c for c in list(cm.chains) if c != 0]:
        cm.remove_chain(chain_id)
    for chain_id in CHAINS:
        assert cm.add_chain(chain_id, midi_chan=chain_id) == chain_id
    return cm


def reaches(edges, start, goal):
    """Whether `goal` can be reached from `start` along `edges`, by a plain walk (the oracle of the test)."""
    seen, todo = set(), [start]
    while todo:
        node = todo.pop()
        if node == goal:
            return True
        if node not in seen:
            seen.add(node)
            todo += [dst for src, dst in edges if src == node]
    return False


connections = st.tuples(st.sampled_from(CHAINS), st.sampled_from(CHAINS)).filter(lambda e: e[0] < e[1])
routings = st.frozensets(connections, max_size=10)


@settings(database=None, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(edges=routings, src=st.sampled_from(CHAINS), dst=st.sampled_from(CHAINS), kind=st.sampled_from(["midi", "audio"]))
def test_a_connection_is_a_loop_exactly_when_its_destination_already_reaches_its_source(cm, edges, src, dst, kind):
    for chain_id in CHAINS:
        outs = [d for s, d in edges if s == chain_id]
        cm.chains[chain_id].midi_out = list(outs)
        cm.chains[chain_id].audio_out = list(outs)
    assert getattr(cm, f"will_{kind}_howl")(src, dst) == reaches(edges, dst, src)
