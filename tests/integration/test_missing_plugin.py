"""A snapshot with a plugin that is not installed any more.

The engine of such a plugin raises an error while it is built. The other chains must load all the same, the state
manager must not stay busy (the loading screen would stay up for ever) and autoconnect must run again.
"""

import json

import pytest


class MissingPluginEngine:
    """The LV2 engines raise a KeyError when the plugin is gone from the disk but still in the list of engines."""

    def __init__(self, *args, **kwargs):
        raise KeyError("http://example.org/plugins/gone")


@pytest.fixture
def save(state_manager, monkeypatch, zynthian_dirs):
    """Write a snapshot with chain 3 as given and an audio chain 5 after it. Returns its path."""
    chain_manager = state_manager.chain_manager
    monkeypatch.setitem(chain_manager.engine_info, "JV/Gone", dict(
        chain_manager.engine_info["MI"], NAME="Gone", TITLE="Gone", TYPE="Audio Effect", ENGINE=MissingPluginEngine))

    def _save(change_chain):
        chain_manager.add_chain(3, midi_chan=3)
        chain_manager.add_chain(5, midi_chan=5)
        chain_manager.add_processor(5, "MI")
        state = state_manager.get_state()
        state["chains"][3] = change_chain(state["chains"][3])
        path = zynthian_dirs["ZYNTHIAN_MY_DATA_DIR"] / "snapshots" / "missing.zss"
        path.write_text(json.dumps(state))
        chain_manager.remove_chain(3)
        chain_manager.remove_chain(5)
        return str(path)

    return _save


@pytest.fixture
def missing_plugin(save):
    """A snapshot whose chain 3 holds the missing plugin, as processor 77."""
    return save(lambda chain: dict(chain, slots=[{"77": "JV/Gone"}]))


def test_the_other_chains_load(state_manager, missing_plugin):
    assert state_manager.load_snapshot(missing_plugin) is not None
    engines = {i: [p.eng_code for p in c.get_processors()] for i, c in state_manager.chain_manager.chains.items()}
    assert engines[3] == [] and engines[5] == ["MI"]
    assert 77 not in state_manager.chain_manager.processors


def test_the_loading_screen_goes_away(state_manager, missing_plugin):
    state_manager.load_snapshot(missing_plugin)
    assert not state_manager.is_busy(), f"still busy with {sorted(state_manager.busy)}"


def test_adding_the_missing_plugin_by_hand(state_manager, missing_plugin):
    chain_manager = state_manager.chain_manager
    chain_manager.add_chain(3, midi_chan=3)
    assert chain_manager.add_processor(3, "JV/Gone") is None
    assert chain_manager.chains[3].get_processors() == []
    assert not state_manager.is_busy(), f"still busy with {sorted(state_manager.busy)}"


def test_a_damaged_chain(state_manager, fake_autoconnect, save):
    """Any other error while the chains are built: the load fails, but Zynthian stays usable."""
    assert state_manager.load_snapshot(save(lambda chain: None)) is None
    assert fake_autoconnect.resume.call_count == fake_autoconnect.pause.call_count, "autoconnect stays paused"
    assert not state_manager.is_busy(), f"still busy with {sorted(state_manager.busy)}"
