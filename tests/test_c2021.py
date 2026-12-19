"""Offline editor acceptance using only in-memory documents and synthetic accounts."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import unittest

from test_fp05c8 import ROOT


class Rich(unittest.TestCase):
    def test_defaults(self):
        config = json.loads((ROOT / "editor/config.json").read_text())
        self.assertEqual(config["signup"], "open")
        self.assertIs(config["features"]["rich_carets"], False)

    def test_two_carets(self):
        modules = Path(os.environ.get("NODE_PATH", ROOT / "editor/node_modules"))
        node = os.environ.get("NODE") or shutil.which("node")
        if not node or not (modules / ".bin/esbuild").exists():
            self.skipTest("Requires Node and existing editor dependencies")
        bundle = subprocess.check_output([modules / ".bin/esbuild", "tests/c20.mjs", "--bundle",
            "--platform=node", "--loader:.css=empty"], cwd=ROOT, env=dict(os.environ, NODE_PATH=str(modules)))
        subprocess.run([node], input=bundle, check=True, timeout=15)


if __name__ == "__main__":
    unittest.main()
