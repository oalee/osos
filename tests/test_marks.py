"""Offline A-017 regression. AI draft, not reviewed by a person."""
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "editor"))
scratch = tempfile.TemporaryDirectory()
base = Path(scratch.name)
os.environ.update(OSOS_EDITOR_USERS=str(base / "users.json"), OSOS_PRIVACY_LISTS=str(base / "words"))
(base / "words").write_text("fixtureword\n")
import server

FID = "Paper/a.md"
CLEAN = "Alpha and beta.\n"
MARKED = "{==Alpha==}{>>c12345<<} and {~~beta~>private draft~~}{>>s12345<<}.\n"
READER = dict(role="reviewer", name="Dana", id="reader", roots=["Paper"])
OWNER = dict(role="author", name="Robin", id="owner", roots=["*"], revoked=False)


class Marks(unittest.TestCase):
    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.repo), *args], text=True)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home = Path(tmp.name)
        self.repo = home / "repo"
        self.path = self.repo / "paper/a.md"
        self.path.parent.mkdir(parents=True)
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "Fixture")
        self.git("config", "user.email", "fixture@localhost")
        self.git("config", "commit.gpgsign", "false")
        self.path.write_text(CLEAN)
        self.git("add", ".")
        self.git("commit", "-qm", "Start")
        self.cfg = dict(roots=[dict(label="Paper", path=str(self.path.parent)),
                               dict(label="Site", path=str(self.repo))],
                        review_dir=str(home / "review"),
                        proposals=dict(allow=["Paper"], papers=dict(Paper=dict(slug="paper", doc="a.md"))))
        self.store = server.Store(self.cfg)

    def gate(self, expected):
        self.assertEqual(self.path.read_text(), expected)
        self.assertEqual(self.git("show", "main:paper/a.md"), expected)
        line = next(x for x in (ROOT / "publish.sh").read_text().splitlines()
                    if x.startswith("gg git grep") and "{>>" in x)
        command = shlex.split(line.split(";")[0])[1:]
        self.assertEqual(subprocess.run(command, cwd=self.repo).returncode, 1)

    def save(self, text, user=READER):
        self.store.save(FID, text, self.store.read(FID, user=user)["version"], None, user)
        self.store.flush(FID)

    def test_review(self):
        head = self.git("rev-parse", "HEAD")
        self.store.thread_action(FID, READER, dict(action="new", tid="c12345", quote="Alpha", text="Check"))
        self.save(MARKED)
        self.gate(CLEAN)
        self.assertEqual(head, self.git("rev-parse", "HEAD"))
        self.store = server.Store(self.cfg)
        self.assertEqual(self.store.pending_reviews(READER), {"paper": 2})
        self.assertEqual(self.store.pending_reviews(dict(READER, guest=True)), {})
        self.assertEqual(self.store.read(FID, user=OWNER)["text"], MARKED)
        self.assertTrue(all(t["anchored"] for t in self.store.poll(READER, FID)["threads"]))
        with self.assertRaises(server.Api):
            self.store.read("Site/paper/a.md", user=OWNER)
        with self.assertRaises(server.Api):
            self.save("Rewrite\n")
        self.store.decide_many(FID, OWNER, [("s12345", "accepted", "")])
        self.save("{==Alpha==}{>>c12345<<} and private draft.\n", OWNER)
        self.gate("Alpha and private draft.\n")
        self.assertIn("Suggested-by: Dana", self.git("log", "-1", "--format=%B"))
        self.assertNotIn("s12345", self.git("log", "-1", "--format=%B"))
        self.assertEqual(self.store.pending_reviews(READER), {"paper": 1})

    def test_new_paragraph_and_rejection(self):
        text = CLEAN.rstrip() + "\n\n{++Pending paragraph++}{>>s12345<<}\n"
        self.save(text)
        self.gate(CLEAN)
        self.store.decide_many(FID, OWNER, [("s12345", "rejected", "")])
        self.save(CLEAN, OWNER)
        self.gate(CLEAN)
        self.assertEqual(self.git("rev-list", "--count", "HEAD").strip(), "1")
        with self.assertRaises(server.Api):
            self.save("Alpha {++unfinished", OWNER)
        self.gate(CLEAN)

    def test_live_and_conflict(self):
        current = self.store.collab_load(FID)
        with patch.object(server.auth, "load", return_value={"users": {"owner": OWNER}}):
            self.store.collab_write(FID, MARKED, current["version"], CLEAN, ["owner"])
            self.store.flush()
        self.gate(CLEAN)
        self.assertEqual(self.store.collab_load(FID)["text"], MARKED)
        self.path.write_text("External edit\n")
        with self.assertRaises(server.Api):
            self.store.collab_load(FID)
        self.assertEqual(self.path.read_text(), "External edit\n")

    def test_writer_suggestions_stay_private(self):
        """WRITER-02 suggesting mode sends marks through the live relay with per-point owners: they go to the private store, never the paper on main."""
        current = self.store.collab_load(FID)
        text = "Alpha{++ new++}{>>sabcd<<} and {~~beta~>gamma~~}{>>sefgh<<}.\n"
        with patch.object(server.auth, "load", return_value={"users": {"owner": OWNER}}):
            self.store.collab_write(FID, text, current["version"], CLEAN, ["owner"], {"sabcd": "owner", "sefgh": "owner"})
            self.store.flush()
        self.gate(CLEAN)
        self.assertEqual(self.store.collab_load(FID)["text"], text)
        self.assertEqual(sorted(t["id"] for t in self.store.threads.load(FID).values() if t.get("kind") == "suggestion"), ["sabcd", "sefgh"])

    def test_migration(self):
        self.store.thread_action(FID, READER, dict(action="new", tid="c12345", text="Check"))
        self.store.note_threads(FID, CLEAN, MARKED, READER)
        before = self.store.threads.load(FID)
        self.path.write_text(MARKED)
        self.git("commit", "-qam", "Legacy")
        cfg = self.repo.parent / "config.json"
        cfg.write_text(json.dumps(self.cfg))
        cmd = [sys.executable, "-B", str(ROOT / "editor/marks.py"), "--config", str(cfg)]
        subprocess.check_call(cmd)
        self.assertEqual(self.path.read_text(), MARKED)
        with self.assertRaises(server.Api):
            self.store.read(FID, user=OWNER)
        for _ in range(2):
            subprocess.check_call(cmd + ["--apply"])
            self.gate(CLEAN)
            self.assertEqual(self.store.read(FID, user=READER)["text"], MARKED)
            self.assertEqual(before, self.store.threads.load(FID))
        self.assertEqual(self.git("rev-list", "--count", "HEAD").strip(), "3")


if __name__ == "__main__":
    unittest.main()
