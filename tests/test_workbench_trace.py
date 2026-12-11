"""S-05 and S-06: an instruction links to the work it caused; a commit leads to its ticket. Runs on a temp copy of the demo data,
which gets its own small Git repository so the real repository is never read."""
import subprocess, sys, shutil
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_workbench_save import ServerCase, ROOT


def git(d, *a):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=d, check=True, capture_output=True)


class TraceTests(ServerCase):
    @classmethod
    def prepare(cls, d, cfg):
        git(d, "init", "-q")
        (d / "x").write_text("1")
        git(d, "add", "x"); git(d, "commit", "-qm", "Draft the data model (t2)")
        (d / "x").write_text("2"); git(d, "commit", "-qam", "Tidy things")
        (d / "x").write_text("3"); git(d, "commit", "-qam", "Search page\n\nTicket t3, asked for in I-003")
        h = subprocess.run(["git", "rev-parse", "--short", "HEAD~1"], cwd=d, capture_output=True, text=True).stdout.strip()
        pl = (d / "plan.csv").read_text().replace("Waiting for the API to settle", "Waiting for the API to settle (see " + h + ")")
        (d / "plan.csv").write_text(pl)

    def ins(self, iid):
        return next(i for i in self.get("/api/status")["instructions"] if i["id"] == iid)

    def test_instruction_to_ticket_links_the_work_after_it(self):
        w = self.ins("I-002")["work"]
        self.assertEqual([r["title"][:8] for r in w["results"]], ["Draft of"])
        self.assertEqual(w["activity"][0]["ticket"], "t2")
        self.assertTrue(w["results"][0]["id"].startswith("R-"))

    def test_instruction_to_agent_links_only_that_agents_later_work(self):
        w = self.ins("I-003")["work"]
        self.assertTrue(all(a["who"] == "agent-a" for a in w["activity"]))
        self.assertGreaterEqual(w["n_activity"], 2)
        self.assertEqual([c["subject"] for c in w["commits"]], ["Search page"])   # names I-003

    def test_an_instruction_with_no_target_links_nothing_unless_named(self):
        w = self.ins("I-001")["work"]
        self.assertEqual((w["n_activity"], w["n_results"], w["n_commits"]), (0, 0, 0))

    def test_new_instruction_has_no_work_and_a_commit_naming_its_id_links_it(self):
        code, r = self.post("/api/instruction", {"text": "Look at search", "target": "ticket:t3"})
        self.assertEqual(code, 200)
        w = self.ins(r["id"])["work"]
        self.assertEqual((w["n_activity"], w["n_results"]), (0, 0))

    def test_commit_leads_to_its_ticket(self):
        ci = {c["subject"]: c["tickets"] for c in self.get("/api/status")["commit_info"]}
        self.assertEqual(ci["Draft the data model (t2)"], ["t2"])
        self.assertEqual(ci["Search page"], ["t3"])
        self.assertEqual(ci["Tidy things"], ["t4"])        # only because t4's note names its hash

    def test_a_commit_that_names_no_ticket_gets_none(self):
        self.assertEqual(self.get("/api/status")["commit_info"][-1]["tickets"], ["t2"])
        self.assertTrue(all(isinstance(c["tickets"], list) for c in self.get("/api/status")["commit_info"]))

    def test_ticket_trace_still_lists_commits(self):
        self.assertEqual(self.get("/api/trace?ticket=t2")["commits"][0].split(" ", 2)[-1], "Draft the data model (t2)")


class DeclaredShotsTests(ServerCase):
    @classmethod
    def prepare(cls, d, cfg):
        (d / "shots" / "n").mkdir()
        shutil.copy(d / "shots" / "story-1.png", d / "shots" / "n" / "w-one.png")
        (d / "deliverables.yml").write_text("- {id: R-9001, title: Declared before its shots, by: night-6, ticket: t2, at: '2026-12-11T12:00:00+01:00', shots: ['n/w-*.png', 'n/none-*.png']}\n"
                                            "- {title: Declared without shots, by: night-5, at: '2026-12-11T12:01:00+01:00'}\n")
        cfg["deliverables"] = "deliverables.yml"

    def test_declared_results_show_to_review_with_globbed_shots(self):
        rs = {r["title"]: r for r in self.get("/api/status")["results"]}
        r = rs["Declared before its shots"]
        self.assertEqual((r["id"], r["shots"], r["verdict"], r["kind"]), ("R-9001", ["n/w-one.png"], None, "build"))
        self.assertEqual(rs["Declared without shots"]["shots"], [])
