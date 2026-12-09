#!/usr/bin/env python3
"""test_env.py: what the fork's tests (tests/test_*.py) read from OUTSIDE this repository, checked before the first one runs.

  python3 -m tools.test_env

The fork's tests need the OpenMixer channel's packages (the Python readers omx_contract, plugin_hostd_protocol and
plugin_db, the contract data the `contract-packages` file declares, omx-panel's gesture table) and plugin-db's golden
answers (ZYNTHIAN_PLUGIN_DB_GOLDEN). Without them the run does not skip: it ends in hundreds of reds that name the
tests and never the one missing package (2026-12-09: 41 failed and 278 errors on every lane of an image that had
the Python readers pinned by hand and none of the data packages). So the session asks first, and a run that cannot be
believed stops once, naming each thing it lacks and the command that lays it down. Never a skip: a refusal.

The list is not typed twice: the contract data paths are the `contract-packages` file's, read the way
tools/contract_packages.py reads it (the paths under /usr/share only; the file's Python module paths are the Debian
layout, and a host that is not Debian is judged by importing the module instead).
"""
import glob
import importlib
import os
import sys

from tools import contract_packages

# the modules the fork's tests and zyngine import from the channel's Python packages, with the package that lays each down
MODULES = (
    ("omx_contract.catalog", "python3-omx-contract"),
    ("omx_contract.scale", "python3-omx-contract"),
    ("plugin_hostd_protocol", "python3-plugin-hostd-protocol"),
    ("plugin_db", "python3-plugin-db"),
)
GESTURES = "/usr/share/omx-panel/schema/gestures.json"
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def missing(declared, environ, exists, where, installed_copy):
    """The lines naming what a run of the fork's tests lacks: (what, how to lay it down). declared is the parsed
    contract-packages file, environ the environment; exists(path), where(module) (the file the module imports from, or
    None) and installed_copy(module) (the file the installed package lays down for it, or None) answer for this host.
    A module imported from anywhere but the installed package is a hand copy shadowing it (PYTHONPATH): 2026-12-09
    it was 310 of the 319 reds on every lane, clients of plugin-hostd v0.20.8 over the channel's 0.22."""
    bad = []
    for module, package in MODULES:
        here, installed = where(module), installed_copy(module)
        if here is None:
            bad.append((f"python module {module} cannot be imported", f"apt-get install {package}"))
        elif installed and os.path.realpath(here) != os.path.realpath(installed):
            bad.append((f"python module {module} is imported from {here}, a copy that shadows the installed package's {installed}",
                        "remove the copy from PYTHONPATH: the channel's package is the contract, a hand copy is a pin"))
    for pkg, paths in declared.items():
        for p in paths:
            if p.startswith("/usr/share/") and not exists(p):
                bad.append((f"{p} is missing", f"apt-get install {pkg}"))
    gestures = environ.get("ZYNTHIAN_OMX_GESTURES") or GESTURES
    if not exists(gestures):
        bad.append((f"omx-panel's gesture table {gestures} is missing", "apt-get install omx-panel"))
    golden = environ.get("ZYNTHIAN_PLUGIN_DB_GOLDEN")
    if not golden or not exists(os.path.join(golden, "qualified.json")):
        bad.append(("ZYNTHIAN_PLUGIN_DB_GOLDEN does not name plugin-db's tests/golden directory",
                    "git clone the plugin-db source at the version of the installed python3-plugin-db and export "
                    "ZYNTHIAN_PLUGIN_DB_GOLDEN=<clone>/tests/golden (the golden answers are in its source only)"))
    return bad


def _where(module):
    try:
        return importlib.import_module(module).__file__
    except ImportError:
        return None


def _installed_copy(module):
    """The file the installed package lays down for the module (Debian's dist-packages, Fedora's site-packages), or None."""
    rel = module.replace(".", "/")
    for root in ["/usr/lib/python3/dist-packages", *sorted(glob.glob("/usr/lib*/python3*/site-packages"))]:
        for cand in (os.path.join(root, rel + ".py"), os.path.join(root, rel, "__init__.py")):
            if os.path.exists(cand):
                return cand
    return None


def report(bad):
    lines = ["THE TESTS WOULD LIE HERE: the fork's tests (tests/test_*.py) need what this host lacks (tools/test_env.py):"]
    lines += [f"  - {what}\n      {fix}" for what, fix in bad]
    lines.append("Install the OpenMixer channel's packages (the openmixer-tests workflow's steps), never a copy by hand; "
                 "a run without them is hundreds of reds that name no cause.")
    return "\n".join(lines)


def check(environ=None, exists=os.path.exists, where=_where, installed_copy=_installed_copy):
    with open(os.path.join(REPO, "contract-packages")) as f:
        declared = contract_packages.parse(f.read())
    return missing(declared, os.environ if environ is None else environ, exists, where, installed_copy)


def main():
    bad = check()
    if bad:
        print(report(bad), file=sys.stderr)
        return 1
    print("test environment: ready")
    return 0


if __name__ == "__main__":
    sys.exit(main())
