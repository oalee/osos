"""Offline fixtures only. AI draft by Codex (GPT-6), not reviewed by a person."""
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import infra_check


class Checks(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def cli(self, mode, path, expected):
        result = subprocess.run([sys.executable, infra_check.__file__, mode, path],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, expected, result.stderr)
        self.assertFalse(result.stderr)
        self.assertNotIn("fixture-private", result.stdout)
        return result.stdout

    def test_backup(self):
        path = self.root / "status.yml"
        now = datetime(2026, 12, 18, tzinfo=timezone.utc)
        data = dict(last_run="2026-12-17T00:00:00Z", encrypted=True, offmachine=True,
                    size_mb=2, repositories=1,
                    restore_test=dict(ok=True, at="2026-12-17T00:01:00Z", repositories_checked=1))
        for key, value in [(None, None), ("encrypted", "true"), ("offmachine", False),
                           ("repositories", True), ("size_mb", 0), ("ok", False),
                           ("repositories_checked", 2), ("last_run", "2026-12-15T00:00:00Z"),
                           ("at", "2026-12-16T00:00:00Z"), ("at", "2026-12-19T00:00:00Z")]:
            with self.subTest(key=key, value=value):
                row = dict(data, restore_test=data["restore_test"].copy())
                if key:
                    (row if key in data else row["restore_test"])[key] = value
                path.write_text(json.dumps(row))
                self.assertEqual(bool(infra_check.backup(path, now)), bool(key))

    def test_missing_and_malformed(self):
        path = self.root / "missing"
        self.cli("backup", path, 1)
        path.write_text("fixture-private: [")
        self.cli("backup", path, 1)
        self.cli("release", self.root, 1)

    def test_release(self):
        for lang in ("en", "fa", "api"):
            (self.root / lang).mkdir()
        fa = self.root / "fa/index.html"
        fa.write_text('<html lang="fa" dir="rtl"><body>سلام</body></html>')
        (self.root / "en/index.html").write_text('<html lang="en"><body>Hi</body></html>')
        for name, field in zip(("graph", "records", "projects", "qa"),
                               ("nodes", "records", "projects", "questions")):
            feed = self.root / "api" / (name + ".json")
            feed.write_text(json.dumps({"commit": "abc1234", field: [{}]}))
        self.cli("release", self.root, 0)
        feed.write_text('{"questions":[{}],"commit":"def1234"}')
        self.assertIn("mixed", self.cli("release", self.root, 1))
        fa.write_text('<html lang="fa"><body>سلام</body></html>')
        for broken in ("fixture-private", '{"commit":"abc1234","questions":[]}'):
            feed.write_text(broken)
            result = self.cli("release", self.root, 1)
            self.assertIn("fa landing", result)
            self.assertIn("qa feed", result)


if __name__ == "__main__":
    unittest.main()
