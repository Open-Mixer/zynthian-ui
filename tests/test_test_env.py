"""tools/test_env.py: a run of the fork's tests on a host that lacks what they read from the channel stops once, naming it
(2026-12-09: 41 failed and 278 errors on every lane, none naming the cause)."""
import os
import subprocess
import sys

from tests.conftest import selects_fork_tests
from tools import test_env

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DECLARED = {"omx-dsp-contract": ["/usr/share/omx-contract/contract.d/omx-dsp/MANIFEST.json"],
            "python3-omx-contract": ["/usr/lib/python3/dist-packages/omx_contract/scale.py"]}
ENV = {"ZYNTHIAN_PLUGIN_DB_GOLDEN": "/g", "ZYNTHIAN_OMX_GESTURES": "/gestures.json"}


INSTALLED = "/usr/lib/python3/dist-packages/"


def lacks(environ=ENV, files=("/g/qualified.json", "/gestures.json", *DECLARED["omx-dsp-contract"]), importable=True,
          where=None):
    """what the host lacks; every module imports from its installed package's file unless where(module) says otherwise"""
    return test_env.missing(DECLARED, environ, lambda p: p in files,
                            where or (lambda m: INSTALLED + m + ".py" if importable else None),
                            lambda m: INSTALLED + m + ".py")


def test_a_hand_copy_shadowing_the_installed_package_is_named_and_refused():
    bad = dict(lacks(where=lambda m: "/dev/shm/l5deps/omx-py/" + m + ".py"))
    assert len(bad) == len(test_env.MODULES) and all("shadows the installed package" in w for w in bad)
    assert all("remove the copy from PYTHONPATH" in fix for fix in bad.values())


def test_a_host_with_everything_lacks_nothing():
    assert lacks() == []


def test_each_missing_thing_is_named_with_the_package_that_lays_it_down():
    bad = dict(lacks(files=(), importable=False))
    assert "apt-get install python3-omx-contract" in bad.values()
    assert "apt-get install python3-plugin-hostd-protocol" in bad.values()
    assert "apt-get install python3-plugin-db" in bad.values()
    assert "apt-get install omx-dsp-contract" in bad.values()
    assert "apt-get install omx-panel" in bad.values()
    assert any("ZYNTHIAN_PLUGIN_DB_GOLDEN" in what for what in bad)
    # the Debian layout of a Python module is not asked of the file system: a host that is not Debian imports it
    assert not any("dist-packages" in what for what in bad)


def test_the_golden_answers_are_asked_for_by_name_not_by_a_default():
    assert [w for w, _ in lacks(environ={})] == ["omx-panel's gesture table /usr/share/omx-panel/schema/gestures.json is missing",
                                                  "ZYNTHIAN_PLUGIN_DB_GOLDEN does not name plugin-db's tests/golden directory"]


def test_the_report_is_one_block_that_says_the_tests_would_lie():
    text = test_env.report(lacks(files=(), importable=False))
    assert text.startswith("THE TESTS WOULD LIE HERE") and text.count("\n") >= 8


def test_only_a_selection_of_the_fork_tests_is_asked():
    assert selects_fork_tests([], ROOT) is True
    assert selects_fork_tests(["tests"], ROOT) is True
    assert selects_fork_tests([os.path.join(ROOT, "tests", "test_engine_menu.py::T::t")], ROOT) is True
    for upstream in ("tests/unit", "tests/architecture", "tests/integration", "tests/gui", "tests/native"):
        assert selects_fork_tests([upstream], ROOT) is False, upstream


def _pytest(*args, drop=()):
    env = {k: v for k, v in os.environ.items() if k not in drop}
    return subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--collect-only", *args],
                          cwd=ROOT, capture_output=True, text=True, env=env, timeout=300)


def test_a_run_of_the_fork_tests_without_the_golden_answers_stops_once_naming_it():
    r = _pytest("tests/test_test_env.py", drop=("ZYNTHIAN_PLUGIN_DB_GOLDEN",))
    assert r.returncode == 3, r.stdout[-1500:] + r.stderr[-500:]
    assert "ZYNTHIAN_PLUGIN_DB_GOLDEN" in r.stdout + r.stderr and "THE TESTS WOULD LIE HERE" in r.stdout + r.stderr


def test_upstreams_suites_are_not_asked_for_what_only_the_fork_reads():
    r = _pytest("tests/architecture", drop=("ZYNTHIAN_PLUGIN_DB_GOLDEN",))
    assert r.returncode == 0, r.stdout[-1500:] + r.stderr[-500:]
