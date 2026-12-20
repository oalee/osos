"""Offline monitoring exercises. No service, files of participant data or network."""
from contextlib import redirect_stdout, redirect_stderr
import io
import json
from pathlib import Path
import sqlite3
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import pilot_status as pilot

NOW = 1735732800  # 2025-01-01 noon UTC
ARGS = ["--review-hours", "24"]
for option in ("accounts", "copies", "repo", "repo", "disk", "backup", "live-link"):
    ARGS.extend(["--" + option, "private"])


class Pilot(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.executescript("""
            CREATE TABLE accounts(id, created, test, ai);
            CREATE TABLE self_registered(uid);
            CREATE TABLE intake(kind, created, state, payload);
            CREATE TABLE attempts(key, count, until, blocked);
            INSERT INTO accounts VALUES ('private',1735732800,0,0),('bot',1735732800,0,1),
                ('test',1735732800,1,0),('invited',1735732800,0,0),('early',1735646400,0,0);
            INSERT INTO self_registered VALUES ('private'),('test'),('bot'),('early');
            INSERT INTO intake VALUES ('proposal',1735732800,'held','private'),
                ('report',1735646400,'held','private'),('proposal',1,'accepted','private');
            INSERT INTO attempts VALUES ('signup:private',10,1735732801,0),
                ('reports',200,1735732800,0),('signup:all',68,1735732810,0),
                ('save:private',999999,1735732810,0);
        """)

    def metrics(self):
        return {key: (value, red) for key, value, red in pilot.database(self.db, NOW, 24)}

    def test_windows_and_deadline(self):
        rows = self.metrics()
        self.assertEqual([v for k, (v, _) in rows.items() if k.startswith("signups")], [0]*5+[1, 1])
        self.assertEqual(rows["held_submissions"], (1, False))
        self.assertEqual(rows["held_reports"], (1, False))
        self.assertEqual(rows["moderation_backlog"], (2, False))
        self.assertEqual(rows["oldest_held_seconds"], (86400, True))
        self.assertEqual(rows["active_rate_limit_hits"], (10, True))
        with self.assertRaises(sqlite3.OperationalError):
            self.db.execute("DELETE FROM intake")

    def test_full_and_empty(self):
        self.db.execute("DELETE FROM intake")
        self.assertEqual(self.metrics()["oldest_held_seconds"], (0, False))
        self.db.execute("PRAGMA query_only=OFF")
        self.db.executemany("INSERT INTO intake VALUES ('reply',?,'held','')", [(NOW,)]*500)
        self.assertEqual(self.metrics()["moderation_backlog"], (500, True))

    def test_per_paper(self):
        path = Mock()
        path.read_text.return_value = json.dumps({str(i): dict(root="private", kind="paper")
                                                 for i in range(20)})
        self.assertEqual(pilot.copies(path)[1], ("peak_copies_per_paper", 20, True))
        path.read_text.return_value = "[]"
        with self.assertRaises(ValueError):
            pilot.copies(path)

    def test_dates(self):
        path = Mock()
        for stamp, red in [("2024-12-31T00:00:00Z", True), ("2025-01-01T12:00:01Z", True),
                           ("2025-01-01T12:00:00Z", False)]:
            path.read_text.return_value = f'last_run: "{stamp}"\n'
            self.assertEqual(pilot.backup(path, NOW)[0][-1], red)
        path.lstat.return_value.st_mtime = NOW
        with patch.object(pilot.os, "readlink", return_value="releases/20250101-130000"):
            self.assertEqual(pilot.release(path, NOW)[0][1], "2025-01-01T12:00:00Z")

    def test_disabled(self):
        with patch.object(pilot, "report") as check, redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                pilot.main(ARGS)
            check.assert_not_called()

    def test_healthy(self):
        self.db.execute("DELETE FROM intake")
        self.db.execute("DELETE FROM attempts")
        output = io.StringIO()
        with patch.object(pilot.time, "time", return_value=NOW), \
                patch.object(pilot.socket, "create_connection"), \
                patch.object(pilot.shutil, "disk_usage", return_value=(100*pilot.GIB, 0, 10*pilot.GIB)), \
                patch.object(pilot.os, "walk", return_value=[("private", [], ["file"])]), \
                patch.object(Path, "is_symlink", return_value=False), \
                patch.object(Path, "is_dir", return_value=True), \
                patch.object(Path, "resolve", return_value=Path("/fixture")), \
                patch.object(Path, "stat", return_value=Mock(st_size=123, st_mtime=NOW)), \
                patch.object(pilot.os.path, "lexists", return_value=False), \
                patch.object(sqlite3, "connect", return_value=self.db) as connect, \
                patch.object(Path, "read_text", side_effect=["{}", 'last_run: "2025-01-01T10:00:00Z"']), \
                patch.object(pilot.os, "readlink", return_value="releases/20250101-130000"), \
                redirect_stdout(output):
            self.assertEqual(pilot.main(["--check", *ARGS]), 0)
        connect.assert_called_once_with("file:///fixture?mode=ro&immutable=1", uri=True)
        for key in ("accounts_bytes", "repo_1_bytes", "repo_2_bytes"):
            self.assertIn(key + " 123", output.getvalue())

    def test_report_and_redaction(self):
        output = io.StringIO()
        with patch.object(pilot.socket, "create_connection", side_effect=OSError("private")) as dial, \
                patch.object(pilot.shutil, "disk_usage", return_value=(100*pilot.GIB, 0, 9*pilot.GIB)), \
                patch.object(pilot, "repository", side_effect=OSError("private")), \
                patch.object(pilot, "accounts", return_value=pilot.database(self.db, NOW, 24)), \
                patch.object(Path, "read_text", return_value="private"), \
                patch.object(pilot.os, "readlink", return_value="private"), redirect_stdout(output):
            self.assertEqual(pilot.main(["--check", *ARGS]), 1)
        self.assertEqual(dial.call_count, 2)
        self.assertNotIn("private", output.getvalue())
        for key in ("editor", "collab", "backup", "release", "repo_2", "copies", "disk_free_bytes"):
            self.assertIn("RED " + key, output.getvalue())


if __name__ == "__main__":
    unittest.main()
