"""B1: identity from config and the event log. Every write endpoint adds exactly one event that carries `prev`."""
import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_workbench_save import ServerCase, ROOT


class EventTests(ServerCase):
    def events(self): return self.get("/api/status")["events"]

    def writes(self):
        st = self.get("/api/status")
        build = next(r for r in st["results"] if r["kind"] == "build" and not r["verdict"])
        act = st["activity"][0]
        item = st["options"][0]
        return [
            ("/api/answer", {"id": "Q-001", "choice": ["Static index"], "note": ""}),
            ("/api/answer/undo", {"id": "Q-001"}),
            ("/api/answer", {"id": "Q-001", "choice": [], "note": "own words"}),
            ("/api/answer/undo", {"id": "Q-001", "all": True}),
            ("/api/option", {"item": item["id"], "option": item["options"][1]["id"], "action": "use"}),
            ("/api/option/save", {"item": item["id"], "use": item["options"][0]["id"], "marks": {item["options"][1]["id"]: "drop"}, "note": ""}),
            ("/api/option/takeback", {"item": item["id"]}),
            ("/api/review", {"result": build["id"], "verdict": "sendback", "comment": "fix it"}),
            ("/api/review/undo", {"result": build["id"]}),
            ("/api/instruction", {"text": "be careful", "target": "agent:agent-a"}),
            ("/api/instruction/status", {"index": 1, "time": None, "status": "done"}),
            ("/api/ticket", {"id": "t3", "status": "In progress"}),
            ("/api/ticket/new", {"phase": "1 Build", "step": "New thing", "note": ""}),
            ("/api/activity/clear", {"who": act["who"], "time": act["time"]}),
            ("/api/activity/clear", {"who": act["who"], "time": act["time"], "undo": True}),
        ]

    def test_every_write_adds_one_event_with_prev_by_and_at(self):
        for path, body in self.writes():
            if path == "/api/instruction/status":
                ins = self.get("/api/status")["instructions"]
                body = {"index": len(ins) - 1, "time": ins[-1]["time"], "status": "done"}
            before = len(self.events())
            code, res = self.post(path, body)
            self.assertEqual(code, 200, (path, res))
            ev = self.events()
            self.assertEqual(len(ev) - before, 1, path)
            e = ev[-1]
            self.assertIn("prev", e, path)
            self.assertEqual(e["by"], "sam")
            self.assertRegex(e["at"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d[+-]\d\d:\d\d$")
            self.assertRegex(e["id"], r"^E-\d{6}$")
        ids = [e["id"] for e in self.events()]
        self.assertEqual(ids, sorted(set(ids)))

    def test_refused_write_adds_no_event(self):
        before = len(self.events())
        self.assertEqual(self.post("/api/answer", {"id": "Q-001", "choice": [], "note": ""})[0], 400)
        self.assertEqual(len(self.events()), before)

    def test_ids_on_results_and_instructions(self):
        st = self.get("/api/status")
        self.assertTrue(all(re.fullmatch(r"R-\d{4}", r["id"]) for r in st["results"]))
        self.assertEqual(len({r["id"] for r in st["results"]}), len(st["results"]))
        self.assertTrue(all(re.fullmatch(r"I-\d{3}", i["id"]) for i in st["instructions"]))

    def test_no_literal_author_in_code(self):
        for f in ("dashboard/server.py", "dashboard/index.html"):
            self.assertNotIn('"author"', (ROOT / f).read_text(), f)

    def test_seen_is_kept_on_the_server_per_user(self):
        self.assertEqual(self.get("/api/status")["seen"], {})
        self.assertEqual(self.post("/api/seen", {})[0], 200)
        self.assertIn("last_visit", self.get("/api/status")["seen"])
        self.assertEqual(json.loads((self.dir / "seen.json").read_text())["sam"]["last_visit"], self.get("/api/status")["seen"]["last_visit"])


if __name__ == "__main__":
    import unittest; unittest.main()
