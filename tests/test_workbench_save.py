"""B0: the save path of the workbench, tested against a temp copy of the demo data (never the real dev/ data).
Starts dashboard/server.py on a free port. Run:  python3 -m unittest discover -s tests"""
import json, shutil, socket, subprocess, sys, tempfile, time, unittest, urllib.request, urllib.error
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parent.parent
DEMO = ROOT / "dashboard" / "demo"


def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p


class ServerCase(unittest.TestCase):
    """one server per test class on a temp copy of dashboard/demo; self.post / self.get talk to it"""
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.dir = Path(cls.tmp.name) / "demo"
        shutil.copytree(DEMO, cls.dir)
        cfg = json.loads((cls.dir / "config.json").read_text())
        cls.port = free_port(); cfg["port"] = cls.port
        cls.prepare(cls.dir, cfg)
        (cls.dir / "config.json").write_text(json.dumps(cfg))
        cls.proc = subprocess.Popen([sys.executable, str(ROOT / "dashboard/server.py"), str(cls.dir / "config.json")],
                                    stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        for _ in range(100):
            try: cls.get("/api/status"); break
            except Exception: time.sleep(0.1)
        else:
            cls.proc.kill(); raise RuntimeError("server did not start: " + cls.proc.stderr.read().decode())

    @classmethod
    def prepare(cls, d, cfg):
        """hook: change the temp copy of the demo data or its config before the server starts"""

    @classmethod
    def tearDownClass(cls):
        cls.proc.terminate(); cls.proc.wait(5); cls.proc.stderr.close(); cls.tmp.cleanup()

    @classmethod
    def get(cls, path):
        with urllib.request.urlopen(f"http://127.0.0.1:{cls.port}{path}", timeout=5) as r:
            return json.loads(r.read())

    @classmethod
    def post(cls, path, body, origin=None, ctype="application/json"):
        h = {"Content-Type": ctype}
        if origin: h["Origin"] = origin
        req = urllib.request.Request(f"http://127.0.0.1:{cls.port}{path}", json.dumps(body).encode(), h, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=5) as r: return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"{}")

    def qfile(self): return yaml.safe_load((self.dir / "questions.yml").read_text())
    def q(self, qid): return next(x for x in self.qfile() if x["id"] == qid)


class SaveTests(ServerCase):
    def test_note_only_is_a_full_answer_and_is_read_back_from_the_file(self):
        code, res = self.post("/api/answer", {"id": "Q-001", "choice": [], "note": "Use neither; a plain list of links is enough."})
        self.assertEqual(code, 200, res)
        a = self.q("Q-001")["answer"]
        self.assertEqual(a["choice"], [])
        self.assertEqual(a["note"], "Use neither; a plain list of links is enough.")
        self.assertEqual(self.q("Q-001")["status"], "answered")
        self.assertTrue(a.get("by") and a.get("at"), "answer must record who and when")

    def test_empty_save_is_refused_and_writes_nothing(self):
        before = (self.dir / "questions.yml").read_text()
        code, _ = self.post("/api/answer", {"id": "Q-001", "choice": [], "note": "   "})
        self.assertEqual(code, 400)
        self.assertEqual((self.dir / "questions.yml").read_text(), before)

    def test_other_answers_survive_a_save(self):
        self.post("/api/answer", {"id": "Q-002", "choice": ["CC0"], "note": ""})
        self.post("/api/answer", {"id": "Q-001", "choice": ["Static index"], "note": "x"})
        self.assertEqual(self.q("Q-002")["answer"]["choice"], ["CC0"])
        self.assertEqual(self.q("Q-002")["decision"]["by"], "agent")   # the AI decision is kept as history of the card

    def test_foreign_origin_and_wrong_type_are_refused(self):
        self.assertEqual(self.post("/api/answer", {"id": "Q-001", "note": "x"}, origin="http://evil.example")[0], 403)
        self.assertEqual(self.post("/api/answer", {"id": "Q-001", "note": "x"}, ctype="text/plain")[0], 415)


class TakeBackTests(ServerCase):
    def test_take_back_restores_the_ai_decision_and_keeps_it_after_reload(self):
        before = self.q("Q-002")
        self.post("/api/answer", {"id": "Q-002", "choice": ["CC0"], "note": "x"})
        self.post("/api/answer", {"id": "Q-002", "choice": ["CC BY 4.0"], "note": "y"})   # changed twice
        code, res = self.post("/api/answer/undo", {"id": "Q-002", "all": True})
        self.assertEqual(code, 200, res)
        q = self.q("Q-002")
        self.assertEqual(q["status"], "decided")
        self.assertNotIn("answer", q)
        self.assertEqual(q["decision"], before["decision"])
        self.assertNotIn("history", q)

    def test_take_back_of_an_answer_on_an_open_question_reopens_it(self):
        self.post("/api/answer", {"id": "Q-003", "choice": ["English", "German"], "note": ""})
        self.post("/api/answer/undo", {"id": "Q-003", "all": True})
        self.assertEqual(self.q("Q-003")["status"], "open")

    def test_nothing_to_take_back_is_refused(self):
        self.assertEqual(self.post("/api/answer/undo", {"id": "Q-004", "all": True})[0], 400)

    def test_compare_save_and_take_back(self):
        code, res = self.post("/api/option/save", {"item": "O-002", "use": "theme-b", "marks": {"theme-a": "drop"}, "note": "darker please"})
        self.assertEqual(code, 200, res)
        it = res["item"]
        self.assertEqual(it["current"]["option"], "theme-b")
        self.assertEqual(it["current"]["by"], "sam")
        code, res = self.post("/api/option/takeback", {"item": "O-002"})
        self.assertEqual(code, 200, res)
        self.assertNotIn("current", res["item"])
        self.assertEqual(self.post("/api/option/save", {"item": "O-002"})[0], 400)   # nothing changed: refused

    def test_compare_undo_of_one_save(self):
        code, res = self.post("/api/option/save", {"item": "O-001", "use": "cards", "marks": {}, "note": ""})
        self.assertEqual(code, 200, res)
        self.assertEqual(res["item"]["current"]["option"], "cards")
        code, res2 = self.post("/api/option", {"item": "O-001", "action": "undo", "save": res["save"]})
        self.assertEqual(res2["item"]["current"]["option"], "simple")
        self.assertEqual(res2["item"]["current"]["by"], "agent")


if __name__ == "__main__":
    unittest.main()
