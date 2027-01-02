# -*- coding: utf-8 -*-
"""Keep the Codex plugin and the DSH bundle on the same mathematical core."""
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CODEX_SERVER = os.path.join(ROOT, "plugins", "cryptomath", "server")
DSH = os.path.join(ROOT, "dsh-plugin")
SHARED_MODULES = (
    "cryptomath_mcp.py",
    "lean_data.py",
    "formalize_data.py",
    "decompose_data.py",
)


class DshSyncTests(unittest.TestCase):
    def test_shared_python_modules_are_byte_identical(self):
        for name in SHARED_MODULES:
            with open(os.path.join(CODEX_SERVER, name), "rb") as handle:
                codex = handle.read()
            with open(os.path.join(DSH, "server", name), "rb") as handle:
                dsh = handle.read()
            self.assertEqual(codex, dsh, name + " differs between Codex and DSH bundles")

    def test_dsh_tools_json_matches_core_specs(self):
        if CODEX_SERVER not in sys.path:
            sys.path.insert(0, CODEX_SERVER)
        import cryptomath_mcp as cm
        with open(os.path.join(DSH, "tools.json"), encoding="utf-8") as handle:
            exported = json.load(handle)
        expected = [
            {
                "name": spec["name"],
                "description": spec["description"],
                "inputSchema": spec.get("inputSchema", {"type": "object", "properties": {}}),
            }
            for spec in cm.TOOL_SPECS
        ]
        expected.sort(key=lambda spec: spec["name"])
        self.assertEqual(exported, expected)

    def test_license_copies_are_identical(self):
        with open(os.path.join(ROOT, "LICENSE.md"), "rb") as handle:
            root = handle.read()
        self.assertIn(b"NANCL 2.0", root)
        self.assertIn("CryptoMath+".encode("utf-8"), root)
        for rel in (("plugins", "cryptomath", "LICENSE.md"), ("dsh-plugin", "LICENSE.md")):
            with open(os.path.join(ROOT, *rel), "rb") as handle:
                self.assertEqual(handle.read(), root, "license copy differs: " + "/".join(rel))

    def test_dsh_bundle_manifest(self):
        with open(os.path.join(DSH, "package.json"), encoding="utf-8") as handle:
            package = json.load(handle)
        self.assertEqual(package["name"], "@local/cryptomath-dsh")
        self.assertIn("dsh", package.get("engines", {}))
        patch = os.path.join(DSH, package["dsh"]["bundle"]["patch"])
        self.assertTrue(os.path.isfile(patch), "bundle patch missing")
        with open(patch, encoding="utf-8") as handle:
            text = handle.read()
        self.assertIn("@local/cryptomath-dsh", text)
        self.assertIn("cryptomath-dsh", text)
        self.assertTrue(os.path.isfile(os.path.join(DSH, "index.js")))
        self.assertTrue(os.path.isfile(os.path.join(DSH, "server", "bridge.py")))


if __name__ == "__main__":
    unittest.main(verbosity=2)
