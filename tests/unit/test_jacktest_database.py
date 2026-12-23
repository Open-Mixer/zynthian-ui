"""The test harness removes a JACK database left behind before it starts its server (tests/jacktest.py).

These tests work on fake /dev/shm and /proc folders, never on the real ones.
"""

import os

import pytest

jacktest = pytest.importorskip("tests.jacktest")


@pytest.fixture
def system(tmp_path):
    for folder in ("shm", "proc/42"):
        (tmp_path / folder).mkdir(parents=True)
    (tmp_path / "proc/42/comm").write_text("python3\n")
    return tmp_path


def make_database(system, uid):
    path = system / "shm" / f"jack_db-{uid}"
    path.mkdir()
    (path / "__db.001").write_text("half made")
    return path


def clear(system):
    return jacktest.clear_leftover_database(shm_dir=str(system / "shm"), proc_dir=str(system / "proc"))


def test_leftover_database_is_removed(system):
    mine = make_database(system, os.getuid())
    other = make_database(system, os.getuid() + 1)
    assert clear(system) is True
    assert not mine.exists()
    assert other.exists()


@pytest.mark.parametrize("server", ["jackd", "jackdbus"])
def test_database_of_a_running_server_is_kept(system, server):
    (system / "proc/42/comm").write_text(server + "\n")
    mine = make_database(system, os.getuid())
    assert clear(system) is False
    assert (mine / "__db.001").exists()


def test_no_database_is_not_an_error(system):
    assert clear(system) is False
