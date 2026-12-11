"""Project deliverables on the workbench server: approve, send back with note, undo, refusals. Temp copy of the demo data; no real deliverable is touched."""
import json, sys, unittest, urllib.request
from pathlib import Path
import yaml
sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_workbench_save import ServerCase, ROOT

ITEM = {"id": "F1", "title": "A thing", "criterion": "It works", "meets": [], "status": "ready", "tickets": ["t1"],
        "delivered_by": ["agent"], "test": {"open": "https://example.org/", "steps": ["Open it"], "minutes": 5}, "evidence": [{"commit": "abc1234"}]}


class DelivTests(ServerCase):
    @classmethod
    def prepare(cls, d, cfg):
        p = d / "site" / "projects" / "demo"; p.mkdir(parents=True)
        (p / "demo.md").write_text("# Demo\n\n<!-- deliverables:table -->\n<!-- /deliverables -->\n")
        items = [dict(ITEM), dict(ITEM, id="F2", status="building", tickets=[]), dict(ITEM, id="F3", tickets=[])]
        (p / "deliverables.yml").write_text(yaml.safe_dump(items))
        cfg["project_deliverables"] = {"verifiers": [cfg["user"]["id"]], "origins": ["http://127.0.0.1:8094"]}

    def items(self):
        return {i["id"]: i for i in yaml.safe_load((self.dir / "site/projects/demo/deliverables.yml").read_text())}

    def test_flow(self):
        self.assertEqual(self.get("/api/project_deliverables?project=demo")["can_verify"], True)
        c, r = self.post("/api/deliverable", {"project": "demo", "id": "F2", "verdict": "approve"})
        self.assertEqual(c, 400, "a non-ready item cannot be approved")
        c, r = self.post("/api/deliverable", {"project": "demo", "id": "F1", "verdict": "sendback"})
        self.assertEqual(c, 400, "send back needs a note")
        c, r = self.post("/api/deliverable", {"project": "demo", "id": "F1", "verdict": "approve"})
        self.assertEqual(c, 200, r)
        it = self.items()["F1"]
        self.assertEqual(it["status"], "approved")
        ev = [e for e in self.get("/api/status")["events"] if e["kind"] == "deliverable.approve"]
        self.assertEqual(ev[-1]["at"], it["approved"]["at"])
        self.assertIn("Approved by the author", (self.dir / "site/projects/demo/demo.md").read_text())
        c, r = self.post("/api/deliverable/undo", {"project": "demo", "id": "F1"})
        self.assertEqual(c, 200, r)
        self.assertEqual(self.items()["F1"]["status"], "ready")
        # send back with a linked ticket, then undo
        c, r = self.post("/api/deliverable", {"project": "demo", "id": "F1", "verdict": "sendback", "note": "step 2 fails"})
        self.assertEqual(c, 200, r)
        plan = (self.dir / "plan.csv").read_text()
        self.assertIn("Sent back by", plan)
        self.assertEqual(self.items()["F1"]["status"], "sent_back")
        self.post("/api/deliverable/undo", {"project": "demo", "id": "F1"})
        self.assertEqual(self.items()["F1"]["status"], "ready")
        # no linked ticket: one is created, undo removes it
        before = (self.dir / "plan.csv").read_text()
        c, r = self.post("/api/deliverable", {"project": "demo", "id": "F3", "verdict": "sendback", "note": "again"})
        self.assertEqual(c, 200, r)
        self.assertIn("Rework demo/F3", (self.dir / "plan.csv").read_text())
        self.post("/api/deliverable/undo", {"project": "demo", "id": "F3"})
        self.assertNotIn("Rework demo/F3", (self.dir / "plan.csv").read_text())
        self.assertEqual(self.items()["F3"]["tickets"], [])

    def test_cors_only_for_the_preview(self):
        def opt(origin):
            req = urllib.request.Request(f"http://127.0.0.1:{self.port}/api/deliverable", method="OPTIONS", headers={"Origin": origin})
            try:
                with urllib.request.urlopen(req) as r: return r.status, r.headers.get("Access-Control-Allow-Origin")
            except urllib.error.HTTPError as e: return e.code, None
        self.assertEqual(opt("http://127.0.0.1:8094"), (204, "http://127.0.0.1:8094"))
        self.assertEqual(opt("https://evil.example")[0], 403)


if __name__ == "__main__":
    unittest.main()
