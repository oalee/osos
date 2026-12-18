"""Offline guest CLI integration checks against disposable stores."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

EDITOR = Path(__file__).resolve().parents[1] / "editor"
sys.path.insert(0, str(EDITOR))
import accounts
import auth


class GuestTests(unittest.TestCase):
    def test_json(self):
        self.exercise(False)

    def test_sqlite(self):
        self.exercise(True)

    def exercise(self, sqlite):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            users = base / "users.json"
            users.write_text('{"users": {}, "sessions": {}}')
            db = str(base / "accounts.db") if sqlite else ""
            if db:
                accounts.migrate(users, db)
            with patch.object(accounts, "DB", db), patch.object(auth, "USERS", users):
                self.check_commands(base, dict(os.environ, OSOS_EDITOR_USERS=str(users), OSOS_EDITOR_DB=db))

    def check_commands(self, base, env):
        def run(*args, ok=True):
            result = subprocess.run([sys.executable, "-B", EDITOR / "guest.py", *args],
                                    env=env, capture_output=True, text=True, cwd=base)
            self.assertEqual(result.returncode == 0, ok, result.stderr)
            return result.stdout + result.stderr

        config = base / "config.json"
        alias = base / "alias"
        alias.symlink_to(base / "wLf-study")
        config.write_text(json.dumps({"public_host": "example.invalid", "roots": [
            {"label": "Paper", "path": str(base / "paper")},
            {"label": "wLF paper", "path": "paper"},
            {"label": "Other", "path": "WLF/data"},
            {"label": "Alias", "path": str(alias)}]}))
        out = base / "link"

        def create(root="Paper", days="2", ok=True):
            return run("create", "--config", config, "--root", root, "--days", days,
                       "--note", "Check comments", "--out", out, ok=ok)

        author, _ = auth.create("Owner", "author", expires=1)
        for root in ("wLF paper", "Other", "Alias", "*", "unknown"):
            create(root, ok=False)
        create(days="0", ok=False)
        self.assertFalse(out.exists())
        before = time.time()
        uid = create().strip()
        self.assertEqual(out.stat().st_mode & 0o777, 0o600)
        link = out.read_text().strip()
        self.assertTrue(link.startswith("https://example.invalid/edit/i/"))
        token = link.split("/")[-1]
        create(ok=False)
        self.assertEqual(out.read_text().strip(), link)
        listing = run("list")
        self.assertTrue(token not in uid + listing and auth.h(token) not in listing)
        row = json.loads(listing)
        self.assertEqual(set(row), set("id root created expires note revoked".split()))
        self.assertEqual((row["id"], row["root"], row["note"], row["revoked"]),
                         (uid, "Paper", "Check comments", False))
        self.assertTrue(before <= row["expires"] - 172800 <= time.time())
        user, cookie = auth.redeem(token)
        self.assertEqual((user["role"], user["roots"]), ("reviewer", ["Paper"]))
        self.assertTrue(auth.user_for_cookie(cookie))
        expired, _ = auth.create_guest(roots=["Paper"], expires=1)
        run("revoke", author, ok=False)
        run("revoke-expired")
        state = auth.load()["users"]
        self.assertTrue(state[expired]["revoked"])
        self.assertFalse(state[author]["revoked"] or state[uid]["revoked"])
        run("revoke", uid)
        self.assertFalse(auth.user_for_cookie(cookie))
        self.assertTrue(auth.load()["users"][uid]["revoked"])
        self.assertFalse(auth.load()["sessions"])


if __name__ == "__main__":
    unittest.main()
