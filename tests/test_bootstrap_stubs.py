#!/usr/bin/python3
# -*- coding: utf-8 -*-
# The test bootstrap stubs an optional binding that cannot be used, not only one that is absent. Debian's python3-lilv
# is installed beside liblilv-0-0 but loads "liblilv-0.so", the development name only liblilv-dev provides: its import
# raises OSError, not ImportError, and the whole suite died in conftest (arm64 CI, 2026-11-28).
import sys
import types
import unittest

from tests import bootstrap


class StubsAnUnloadableBinding(unittest.TestCase):

    def setUp(self):
        self.saved = {n: sys.modules.get(n) for n in ("lilv",)}
        self.addCleanup(self.restore)

    def restore(self):
        for n, m in self.saved.items():
            if m is None:
                sys.modules.pop(n, None)
            else:
                sys.modules[n] = m

    def test_a_binding_whose_library_cannot_be_loaded_is_stubbed(self):
        finder = types.SimpleNamespace()

        def find_spec(name, path=None, target=None):
            if name != "lilv":
                return None
            import importlib.machinery

            class Loader:
                def create_module(self, spec):
                    return None

                def exec_module(self, module):
                    raise OSError("liblilv-0.so: cannot open shared object file: No such file or directory")
            return importlib.machinery.ModuleSpec("lilv", Loader())
        finder.find_spec = find_spec
        sys.modules.pop("lilv", None)
        sys.meta_path.insert(0, finder)
        self.addCleanup(sys.meta_path.remove, finder)
        stubbed = bootstrap.stub_missing_modules()
        self.assertIn("lilv", stubbed)
        self.assertTrue(repr(sys.modules["lilv"]).find("stub:lilv") >= 0)


if __name__ == "__main__":
    unittest.main()
