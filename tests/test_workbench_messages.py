"""The Messages plugin (queue approve / discard, stream C's problem kinds) and the startup check, on temp copies of the demo data."""
import json, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path
import yaml
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_workbench_save as base
from test_workbench_save import ServerCase, ROOT, DEMO, free_port

MSGS = [
    {"id": "m1", "time": "2026-12-11 08:00", "project": "problems", "kind": "metoo", "part": "p-one", "text": "me too"},
    {"id": "m2", "time": "2026-12-11 08:01", "project": "problems", "kind": "metoo", "part": "p-one", "text": "me too", "simulated": True},
    {"id": "m3", "time": "2026-12-11 08:02", "project": "problems", "kind": "view", "part": "p-one", "text": "A view", "name": "Ada"},
    {"id": "m4", "time": "2026-12-11 08:03", "project": "problems", "kind": "newproblem", "part": "", "title": "A new one", "text": "Describe it"},
    {"id": "m5", "time": "2026-12-11 08:04", "project": "demo", "kind": "remark", "part": "intro", "text": "A remark"},
    {"id": "m6", "time": "2026-12-11 08:05", "project": "problems", "kind": "buildon", "part": "p-one", "target": "prop", "text": "I can build on it", "simulated": True},
]


class MessageTests(ServerCase):
    @classmethod
    def prepare(cls, d, cfg):
        cfg.update({"say_pending": "say/pending.jsonl", "messages_dir": "site/messages", "problems_dir": "site/problems", "projects_dir": "site/projects"})
        (d / "say").mkdir(); (d / "site/problems").mkdir(parents=True); (d / "site/projects/demo").mkdir(parents=True)
        (d / "site/problems/p-one.yml").write_text("title: One\n")
        (d / "say/pending.jsonl").write_text("".join(json.dumps(m) + "\n" for m in MSGS))

    def queue(self): return [m["id"] for m in self.get("/api/status")["messages"]]

    def test_01_plugin_on_and_listed(self):
        self.assertTrue(self.get("/api/status")["plugins"]["messages"])
        self.assertEqual(self.queue(), ["m1", "m2", "m3", "m4", "m5", "m6"])

    def test_02_approve_metoo_splits_simulated_guests(self):
        code, res = self.post("/api/message/approve-metoo", {"part": "p-one"})
        self.assertEqual((code, res.get("n")), (200, 2))
        self.assertTrue((self.dir / "site/messages/problems/p-one.yml").exists())
        self.assertTrue((self.dir / "site/messages/problems/p-one.sim.yml").exists())   # simulated never mixes with real
        self.assertNotIn("m1", self.queue())

    def test_03_approve_view_newproblem_and_project_remark(self):
        for mid in ("m3", "m4", "m5"):
            self.assertEqual(self.post("/api/message/approve", {"id": mid})[0], 200, mid)
        self.assertTrue((self.dir / "site/messages/problems/_raised.yml").exists())
        rows = yaml.safe_load((self.dir / "site/messages/demo.yml").read_text())
        self.assertEqual(rows[0]["text"], "A remark")
        ev = [e for e in self.get("/api/status")["events"] if e["kind"] == "message.approve"]
        self.assertTrue(ev and all("prev" in e for e in ev))

    def test_04_discard(self):
        self.assertEqual(self.post("/api/message/discard", {"id": "m6"})[0], 200)
        self.assertNotIn("m6", self.queue())
        self.assertEqual(self.post("/api/message/discard", {"id": "m6"})[0], 400)


class PluginOffAndStartup(unittest.TestCase):
    def run_server(self, mutate):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t) / "demo"; shutil.copytree(DEMO, d)
            cfg = json.loads((d / "config.json").read_text()); cfg["port"] = free_port(); mutate(d, cfg)
            (d / "config.json").write_text(json.dumps(cfg))
            p = subprocess.run([sys.executable, str(ROOT / "dashboard/server.py"), str(d / "config.json")], capture_output=True, text=True, timeout=5) if cfg.get("_expect_exit") else None
            return p

    def test_bad_data_file_stops_the_start_with_file_and_line(self):
        def m(d, cfg):
            (d / "questions.yml").write_text("- id: Q-1\n  question: [unclosed\n"); cfg["_expect_exit"] = True
        p = self.run_server(m)
        self.assertNotEqual(p.returncode, 0)
        self.assertRegex(p.stderr, r"questions\.yml:\d+")

    def test_missing_required_file_stops_the_start(self):
        def m(d, cfg):
            (d / "plan.csv").unlink(); cfg["_expect_exit"] = True
        p = self.run_server(m)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("plan.csv", p.stderr)

    def test_bad_activity_json_is_named(self):
        def m(d, cfg):
            (d / "activity.json").write_text("[\n {\"a\": }\n]"); cfg["_expect_exit"] = True
        p = self.run_server(m)
        self.assertRegex(p.stderr, r"activity\.json:\d+")


class MessagesOff(ServerCase):
    def test_off_without_config(self):
        st = self.get("/api/status")
        self.assertFalse(st["plugins"]["messages"])
        self.assertEqual(st["messages"], [])
        self.assertEqual(self.post("/api/message/approve", {"id": "x"})[0], 400)


if __name__ == "__main__":
    unittest.main()
