"""tools/osos_records/core.py: the record core (ticket C1). AI draft, not reviewed by a person.
Works on a temporary copy of the data files with its own Git repository; the real files are never touched.
Run: python3 -m unittest tests.test_records_core"""
import glob, os, shutil, subprocess, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from osos_records import core  # noqa: E402

PATTERNS = ["site/map/*.yml", "site/decisions.md", "site/explorations.md", "site/personas.yml", "site/people/*.yml", "site/problems/*.yml",
            "site/projects/*/deliverables.yml", "site/projects/*/videos.yml", "site/projects/osos/research/*.yml", "site/qa/qa/*.yml",
            "projects/repos.yml"]
AI = {"by": "ai", "model": "claude-test"}
NEW_IDEA = dict(kind="idea", scope="osos", title="Test idea", sentence="A short test sentence.", area="platform",
                infrastructures=["software"], links=[("serves", "way/w-1")])


def sh(root, *a):
    return subprocess.run(["git", "-C", root] + list(a), capture_output=True, text=True, check=True).stdout


class CoreTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        for pat in PATTERNS:
            for p in glob.glob(os.path.join(ROOT, pat)):
                dst = os.path.join(cls.tmp, os.path.relpath(p, ROOT))
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy(p, dst)
        sh(cls.tmp, "init", "-q")
        sh(cls.tmp, "config", "user.name", "t")
        sh(cls.tmp, "config", "user.email", "t@t")
        sh(cls.tmp, "-c", "user.name=t", "-c", "user.email=t@t", "add", "-A")
        sh(cls.tmp, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "base")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    def setUp(self):
        sh(self.tmp, "reset", "-q", "--hard")
        sh(self.tmp, "clean", "-fdq")
        os.environ.pop("OSOS_MADE_BY", None)
        os.environ["OSOS_TODAY"] = "2026-12-16"
        self.c = core.Core(self.tmp, AI)

    def read(self, rel):
        return open(os.path.join(self.tmp, rel), encoding="utf-8").read()

    def test_new_idea_dry_run_writes_nothing(self):
        plan = self.c.new(**NEW_IDEA)
        self.assertRegex(plan.rid, r"^osos/I-\d{3}$")
        self.assertEqual(sorted(plan.files), ["site/decisions.md", "site/map/graph.yml", "site/map/ideas.yml"])
        self.assertIn("+  - {id: %s, scope: osos, kind: idea" % plan.rid[5:], plan.diff())
        self.assertEqual(sh(self.tmp, "status", "--porcelain"), "")

    def test_apply_refuses_a_file_changed_after_planning(self):   # BUGHUNT-01 item 7
        plan = self.c.new(**NEW_IDEA)
        other = core.Core(self.tmp, AI).new(**{**NEW_IDEA, "title": "Other idea"})
        core.apply(other)                              # a second writer commits first
        after = self.read("site/map/graph.yml")
        with self.assertRaises(core.RecordError) as cm:
            core.apply(plan)                           # the older plan must not replace the newer file
        self.assertIn("Plan it again", str(cm.exception))
        self.assertEqual(self.read("site/map/graph.yml"), after)
        self.assertEqual(sh(self.tmp, "status", "--porcelain"), "")
        core.apply(core.Core(self.tmp, AI).new(**NEW_IDEA))   # a fresh plan goes through

    def test_new_apply_commits_with_trailers_and_only_its_files(self):
        with open(os.path.join(self.tmp, "site/other.txt"), "w") as f:
            f.write("someone else's file")
        plan = self.c.new(**NEW_IDEA)
        sha = core.apply(plan)
        self.assertTrue(sha)
        msg = sh(self.tmp, "log", "-1", "--format=%B")
        for t in ("Record: " + plan.rid, "Change: create", "Made-by: ai claude-test", "AI draft, not reviewed by a person."):
            self.assertIn(t, msg)
        self.assertEqual(sorted(sh(self.tmp, "show", "--name-only", "--format=").split()), ["site/decisions.md", "site/map/graph.yml", "site/map/ideas.yml"])
        self.assertIn("?? site/other.txt", sh(self.tmp, "status", "--porcelain"))
        # the written files load cleanly: a second record gets the next number
        self.assertEqual(core.Core(self.tmp, AI).next_id("idea", "osos"), "osos/I-%03d" % (int(plan.rid[-3:]) + 1))

    def test_comments_and_order_are_kept(self):
        old = self.read("site/map/ideas.yml")
        plan = self.c.new(**NEW_IDEA)
        new = plan.docs["site/map/ideas.yml"].text
        row = "  %s: {sentence: \"A short test sentence.\", area: platform, infrastructures: [software]}\n" % plan.rid[5:]
        self.assertEqual(new.replace(row, ""), old)

    def test_refused_when_rules_not_met(self):
        with self.assertRaises(core.RecordError) as cm:
            self.c.new(kind="idea", scope="osos", title="No infrastructure", sentence="x.", area="platform", links=[("serves", "way/w-1")])
        self.assertIn("idea-part-of-infrastructure", str(cm.exception))

    def test_refused_bad_link_type_and_missing_record(self):
        with self.assertRaises(core.RecordError):
            self.c.link("osos/I-048", "relates-to", "osos/I-999")
        with self.assertRaises(core.RecordError):
            self.c.link("osos/I-048", "no-such-type", "osos/I-049")

    def test_link_adds_a_row_and_refuses_duplicate(self):
        plan = self.c.link("osos/I-048", "relates-to", "osos/I-001")
        self.assertIn("+  - {from: osos/I-048, type: relates-to, to: osos/I-001, by: ai}", plan.diff())
        core.apply(plan)
        with self.assertRaises(core.RecordError):
            core.Core(self.tmp, AI).link("osos/I-048", "relates-to", "osos/I-001")

    def test_set_title_and_sentence(self):
        plan = self.c.set("osos/I-048", ["title=A wiki joined with Git", "sentence=Short one."], note="clearer")
        d = plan.diff()
        self.assertIn('title: "A wiki joined with Git"', d)
        self.assertIn("**A wiki joined with Git**", d)
        self.assertIn("audience: general · Short one.", d)
        with self.assertRaises(core.RecordError):
            self.c.set("osos/I-048", ["status=accepted"])
        with self.assertRaises(core.RecordError):
            self.c.set("osos/I-048", ["colour=red"])

    def test_sentence_over_140_refused(self):
        with self.assertRaises(core.RecordError):
            self.c.set("osos/I-048", ["sentence=" + "x" * 141])

    def test_status_needs_note_and_adds_history(self):
        with self.assertRaises(core.RecordError):
            self.c.status("osos/I-048", "retired", "")
        plan = self.c.status("osos/I-048", "retired", "replaced by a later idea")
        d = plan.diff()
        self.assertIn("### I-048 · Idea · retired (2023-03-30)", d)
        self.assertIn("status: retired", d)
        self.assertIn("+  - 2026-12-16 retired: replaced by a later idea (by AI)", d)

    def test_ai_cannot_accept_but_the_environment_person_can(self):
        with self.assertRaises(core.RecordError):
            self.c.status("osos/I-048", "accepted", "the author said yes")
        with self.assertRaises(core.RecordError):
            core.made_by("person")                      # a flag cannot claim a person
        p = core.made_by(None, "person")
        plan = core.Core(self.tmp, p).status("osos/I-048", "accepted", "the author: \"yes, do it\"")
        self.assertIn("Made-by: person", plan.message())
        self.assertNotIn("AI draft", plan.message())

    def test_made_by_default_is_ai(self):
        self.assertEqual(core.made_by(None, None)["by"], "ai")
        self.assertEqual(core.made_by("ai:claude-x", None)["model"], "claude-x")

    def test_dirty_file_blocks_commit(self):
        plan = self.c.new(**NEW_IDEA)
        with open(os.path.join(self.tmp, "site/map/graph.yml"), "a") as f:
            f.write("# hand edit\n")
        with self.assertRaises(core.RecordError):
            core.apply(plan)

    def test_new_decision_in_engineering_section(self):
        plan = self.c.new(kind="question", scope="osos", title="A test question", audience="technical", text="Why?")
        self.assertEqual(sorted(plan.files), ["site/decisions.md", "site/map/graph.yml"])
        d = plan.docs["site/decisions.md"].text
        eng = d.index("## OSOS engineering")
        self.assertTrue(eng < d.index("### Q-0%s" % plan.rid[-2:]) < d.index("## OSOS: Technical issues"))


if __name__ == "__main__":
    unittest.main()
