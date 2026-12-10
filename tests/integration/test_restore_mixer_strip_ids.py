"""Restoring a snapshot whose chains carry no mixer-strip slots (the real chain manager; engines stubbed).

restore_mixer_strip gives a restored chain that makes sound its strip, and took the lowest FREE processor id: but the
chains still to come in the same snapshot had not been added yet, so that id was one they name. The next chain's
processor then met "Processor '2' already exists!" and was dropped (found on the Pi, 2026-12-10: four processors lost).
"""

import pytest

pytestmark = pytest.mark.integration


class StubEngine:
    """Takes the processors it is given; nothing is started."""

    def __init__(self):
        self.processors = []

    def add_processor(self, processor):
        self.processors.append(processor)
        processor.mixer_chan = len(self.processors)  # as the mixer engine numbers its strips

    def get_name(self, processor=None):
        return "stub"


@pytest.fixture
def cm(state_manager):
    cm = state_manager.chain_manager
    for chain_id in [c for c in list(cm.chains) if c != 0]:
        cm.remove_chain(chain_id)
    stub = StubEngine()
    for code, typ in (("STUBSYNTH", "MIDI Synth"), ("MI", "Audio Effect")):
        cm.engine_info[code] = dict(cm.engine_info.get(code) or {}, NAME=code, TYPE=typ, CAT=None, ENGINE=StubEngine)
        cm.engine_info[code].pop("NOT_WORKING", None)
    cm.start_engine = lambda processor, eng_code, eng_config=None: (processor.set_engine(stub) or stub)
    return cm


def snapshot_without_strips(n_chains):
    """Chains 1..n, each with one synth whose processor id is the chain's number, and no strip slot written."""
    return {str(c): {"midi_chan": c - 1, "slots": [{str(c): "STUBSYNTH"}]} for c in range(1, n_chains + 1)}


def test_every_processor_of_a_snapshot_without_strips_is_restored(cm):
    state = snapshot_without_strips(4)
    cm.set_state({int(k): v for k, v in state.items()}, {})
    named = {1, 2, 3, 4}
    assert named <= set(cm.processors), f"lost: {sorted(named - set(cm.processors))}"
    for c in range(1, 5):
        assert [p.id for p in cm.chains[c].synth_slots[0]] == [c]


def test_the_strips_added_take_ids_the_snapshot_does_not_name(cm):
    state = snapshot_without_strips(4)
    cm.set_state({int(k): v for k, v in state.items()}, {})
    strips = {c: cm.chains[c].zynmixer_proc for c in range(1, 5)}
    assert all(strips.values()), strips
    ids = [p.id for p in strips.values()]
    assert len(set(ids)) == 4 and not set(ids) & {1, 2, 3, 4}
