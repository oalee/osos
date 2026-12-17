"""tools/idea_links.py: idea existence from parsed records, and a failed accept never loses edits (BUGHUNT-01 items 8 and 13).
AI draft, not reviewed by a person. Run: python3 -m unittest tests.test_idea_links"""
import os, shutil, subprocess, sys, tempfile, unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import idea_links  # noqa: E402

ROW = '  - {idea: %s, problem: p1, why: "A plain sentence of enough length.", state: proposed, made_by: "ai:x"}'


class Fake:
    records = {"osos/I-001": {"kind": "idea", "scope": "osos"}, "osos/I-002": {"kind": "idea", "scope": "osos"}, "feature/I-009": {"kind": "idea", "scope": "feature"}}


class Existence(unittest.TestCase):
    def test_mention_alone_is_not_an_idea(self):
        links = [dict(idea="I-999", problem="p1", why="A plain sentence of enough length.", state="proposed", made_by="ai:x"),
                 dict(idea="I-001", problem="p1", why="A plain sentence of enough length.", state="proposed", made_by="ai:x")]
        from osos_records import loader
        with mock.patch.object(loader, "load_all", return_value=Fake()):
            errs = idea_links.check(problem_ids={"p1"}, links=links)
        self.assertEqual(len(errs), 1)
        self.assertIn("I-999", errs[0])
        self.assertIn("no such idea", errs[0])


class SetState(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.d, "site/map")); os.makedirs(os.path.join(self.d, "site/problems"))
        open(os.path.join(self.d, "site/problems/p1.yml"), "w").close()
        self.p = os.path.join(self.d, idea_links.FILE)
        self.write("links:\n" + ROW % "I-001" + "\n" + ROW % "I-002" + "\n")
        for c in (["init", "-q"], ["config", "user.name", "t"], ["config", "user.email", "t@t"], ["add", "-A"], ["commit", "-q", "-m", "b"]):
            subprocess.run(["git", "-C", self.d] + c, check=True, capture_output=True)
        os.environ["OSOS_MADE_BY"] = "person"
        self.patches = [mock.patch.object(idea_links, "ROOT", self.d), mock.patch.object(idea_links, "declared_idea_ids", return_value={"I-001", "I-002"})]
        for q in self.patches:
            q.start()

    def tearDown(self):
        for q in self.patches:
            q.stop()
        os.environ.pop("OSOS_MADE_BY", None)
        shutil.rmtree(self.d)

    def write(self, t):
        with open(self.p, "w", encoding="utf-8") as f:
            f.write(t)

    def read(self):
        with open(self.p, encoding="utf-8") as f:
            return f.read()

    def test_failed_check_keeps_every_unsaved_edit(self):
        # an unrelated, unsaved edit (a second row now names an idea that does not exist) makes the whole file fail its check
        edited = "links:\n" + ROW % "I-001" + "\n" + ROW % "I-404" + "\n"
        self.write(edited)
        with self.assertRaises(SystemExit) as cm:
            idea_links.set_state("I-001", "p1", "rejected", commit=False)
        self.assertIn("not written", str(cm.exception))
        self.assertEqual(self.read(), edited)   # byte for byte, no git checkout

    def test_commit_of_a_dirty_file_is_refused(self):
        edited = "links:\n" + ROW % "I-001" + "\n" + ROW % "I-002" + "\n# unrelated unsaved note\n"
        self.write(edited)
        with self.assertRaises(SystemExit) as cm:
            idea_links.set_state("I-001", "p1", "rejected", commit=True)
        self.assertIn("not committed", str(cm.exception))
        self.assertEqual(self.read(), edited)
        self.assertEqual(subprocess.run(["git", "-C", self.d, "log", "--oneline"], capture_output=True, text=True).stdout.count("\n"), 1)


if __name__ == "__main__":
    unittest.main()
