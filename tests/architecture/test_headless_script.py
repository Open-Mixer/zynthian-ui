"""``zynthian_headless.py``, the entry point for a box without a display, imports only modules that exist.

Read from the source, never run: starting it would start the whole system.
"""

import ast
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "zynthian_headless.py"


def top_level_imports(path):
    """The first component of every absolute import at the top of the script."""
    names = []
    for node in ast.parse(path.read_text()).body:
        if isinstance(node, ast.Import):
            names += [alias.name.split(".")[0] for alias in node.names]
        elif isinstance(node, ast.ImportFrom) and node.level == 0:
            names.append(node.module.split(".")[0])
    return names


def test_headless_script_imports_modules_that_exist():
    names = top_level_imports(SCRIPT)
    assert "zyngine" in names                     # the script still is what this test thinks it is
    # A module already loaded exists; the suite's stand-in for zyncoder is one, and find_spec() raises on it
    missing = [name for name in names if name not in sys.modules and importlib.util.find_spec(name) is None]
    assert missing == []
