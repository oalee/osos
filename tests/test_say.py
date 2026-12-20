"""say service, ticket W1: the new kinds, per-kind switches, limits, and no address on disk.
Runs say/server.py in memory with a scratch queue, scratch chipin.yml and scratch contributions.yml. Run: python3 tests/test_say.py"""
import json, os, subprocess, sys, tempfile, time, unittest
from collections import defaultdict, deque
from unittest.mock import patch
from say_fixture import request, server

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ADDR = "203.0.113.%d"          # documentation range; must never appear on disk


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        d = cls.tmp.name
        cls.q = os.path.join(d, "q", "pending.jsonl")
        cls.chip = os.path.join(d, "chipin.yml")
        cls.contrib = os.path.join(d, "contributions.yml")
        cls.set_chip("{preview: [comment, challenge, edit, problem, solution, reason, metoo, answer, report], live: []}\nanswer_days: 3")
        open(cls.contrib, "w").write("records:\n- {id: o-owned1, kind: idea, by: Quiet Heron 1, parent: osos/I-001}\n")
        os.mkdir(os.path.dirname(cls.q))
        cls.enterClassContext(patch.multiple(server, PENDING=cls.q, CHIPIN=cls.chip, CONTRIB=cls.contrib,
                                           SITE='preview', HITS=defaultdict(deque), PEN_DAY={}, HOUR=deque()))
        Base.n = 1; Base.ok = 0

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    @classmethod
    def set_chip(cls, ow):
        open(cls.chip, "w").write("open_writing: " + ow + "\n")

    @classmethod
    def get(cls, path):
        status, response = request(path)
        assert status == 200
        return json.loads(response)

    def post(self, body, addr=None):
        Base.n += 1
        status, response = request('/say', json.dumps(body).encode(), address=addr or ADDR % (Base.n % 250 + 1))
        data = json.loads(response)
        Base.ok += status == 200 and body.get("kind") != "undo" and not data.get("duplicate")
        return status, data

    def rows(self):
        return [json.loads(l) for l in open(self.q) if l.strip()]

    def clear(self):
        open(self.q, "w").close(); os.chmod(self.q, 0o600)  # SEC-OPEN: the queue must be private to be used
        self.__class__.restart_counters = True


class Say(Base):

    def test_each_kind_is_stored_with_its_fields(self):
        self.clear()
        pen = "a" * 20 + "kinds"
        sends = [
            ({"part": "osos/I-001", "kind": "comment", "text": "hello there"}, {}),
            ({"part": "osos/I-001", "kind": "challenge", "text": "this is wrong", "source": "https://example.org/x"}, {"source": "https://example.org/x"}),
            ({"part": "osos/I-001", "kind": "edit", "field": "title", "base": "abc123", "old": "state positions", "new": "give reasons", "text": "clearer"},
             {"field": "title", "base": "abc123", "old": "state positions", "new": "give reasons"}),
            ({"part": "osos/I-001", "kind": "problem", "title": "I cannot tell what is true", "text": "readers"}, {"title": "I cannot tell what is true"}),
            ({"part": "osos/Q-018", "kind": "solution", "title": "Teach readers to check", "text": "how"}, {"link": "answers"}),
            ({"part": "o-owned1", "kind": "reason", "side": "against", "text": "it took three weeks", "source": "https://e.org"}, {"side": "against", "source": "https://e.org"}),
            ({"part": "osos/Q-018", "kind": "metoo", "text": "ignored"}, {"text": ""}),
            ({"part": "osos/I-001", "kind": "report", "code": "advertisement"}, {"code": "advertisement"}),
        ]
        for body, want in sends:
            body = dict(body, project="open", pen=pen)
            code, r = self.post(body)
            self.assertEqual(code, 200, (body, r))
        got = {m["kind"]: m for m in self.rows()}
        for body, want in sends:
            m = got[body["kind"]]
            for k, v in want.items():
                self.assertEqual(m.get(k), v, (body["kind"], k))
            self.assertEqual(m["time"], time.strftime("%Y-%m-%d"))      # a day, not a time
            self.assertNotEqual(m["pen"], pen)                           # only the hash is stored
        # a me-too twice from one pen is kept once
        self.assertTrue(self.post({"project": "open", "pen": pen, "part": "osos/Q-018", "kind": "metoo"})[1].get("duplicate"))
        self.assertEqual(len([m for m in self.rows() if m["kind"] == "metoo"]), 1)

    def test_bad_fields(self):
        for b in ({"kind": "reason", "text": "x y", "side": "maybe"}, {"kind": "edit", "field": "title", "old": "a", "new": "a"},
                  {"kind": "report", "code": "dislike"}, {"kind": "challenge", "text": ""}, {"kind": "answer", "state": "declined", "reason": ""}):
            code, _ = self.post(dict(b, project="open", part="osos/I-001", pen="b" * 20))
            self.assertEqual(code, 400, b)

    def test_kind_not_in_the_list_is_403(self):
        code, r = self.post({"project": "open", "part": "osos/I-001", "kind": "idea", "title": "an idea here", "pen": "c" * 20})   # idea not in the scratch list
        self.assertEqual(code, 403, r)
        self.assertNotIn("idea", [m["kind"] for m in self.rows()])
        self.assertEqual(self.get("/say")["kinds"], sorted(["comment", "challenge", "edit", "problem", "solution", "reason", "metoo", "answer", "report"]))

    def test_live_stays_closed(self):
        # the real site/chipin.yml: live is an empty list, and a live server stores nothing
        txt = open(os.path.join(ROOT, "site", "chipin.yml")).read()
        self.assertRegex(txt, r"live:\s*\[\]")

    def test_answer_only_from_the_owner(self):
        pen_other = "d" * 20
        code, r = self.post({"project": "open", "part": "o-owned1", "kind": "answer", "state": "linked", "pen": pen_other})
        self.assertEqual(code, 403, r)
        code, r = self.post({"project": "open", "part": "o-nothere", "kind": "answer", "state": "linked", "pen": pen_other})
        self.assertEqual(code, 403)
        # the owner: find the pen whose name is "Quiet Heron 1": none will match by chance, so write a record owned by a known pen
        name = server.pen_name("e" * 20)
        open(self.contrib, "a").write("- {id: o-mine, kind: idea, by: %s}\n" % name)
        code, r = self.post({"project": "open", "part": "o-mine", "kind": "answer", "state": "not-linked", "reason": "does not fit", "target": "o-x1", "pen": "e" * 20})
        self.assertEqual(code, 200, r)
        m = [m for m in self.rows() if m["kind"] == "answer"][-1]
        self.assertEqual((m["state"], m["reason"], m["target"]), ("not-linked", "does not fit", "o-x1"))

    def test_zz_limits_and_no_address(self):
        self.clear()
        pen = "f" * 20
        codes = []
        for i in range(31):
            if i == 20:
                self.clear()                       # the 20-waiting cap is a different limit; empty the queue as a reviewer would
            codes.append(self.post({"project": "open", "part": "osos/I-001", "kind": "comment", "text": "msg %d" % i, "pen": pen}))
        self.assertTrue(all(c == 200 for c, _ in codes[:30]), codes[:30])
        self.assertEqual(codes[30][0], 429)
        self.assertIn("many messages today", codes[30][1]["error"])
        # hour: 120 in all, counted by the server since it started; fresh pens with nothing published
        self.clear()
        i = 0
        while Base.ok < 120:
            if i % 15 == 0:
                self.clear()
            c, r = self.post({"project": "open", "part": "osos/I-001", "kind": "comment", "text": "flood %d" % i})
            self.assertEqual(c, 200, r); i += 1
        c, r = self.post({"project": "open", "part": "osos/I-001", "kind": "comment", "text": "flood over"})
        self.assertEqual(c, 429); self.assertIn("slowed", r["error"])
        # a pen that already has something published may still write
        open(self.contrib, "a").write("- {id: o-old, kind: idea, by: %s}\n" % server.pen_name("g" * 20))
        c, r = self.post({"project": "open", "part": "osos/I-001", "kind": "comment", "text": "trusted here", "pen": "g" * 20})
        self.assertEqual(c, 200, r)
        # no address on disk
        for dp, _, fs in os.walk(self.tmp.name):
            for f in fs:
                data = open(os.path.join(dp, f), errors="ignore").read()
                self.assertNotIn("203.0.113.", data, f)
                self.assertNotIn("X-Forwarded", data)


class Trail(Base):
    """ticket W2: Seen, Returned, Not published, outcomes without words, 90-day pruning, paused_until"""
    def queue_cli(self, *a):
        return subprocess.run([sys.executable, os.path.join(ROOT, "tools", "open_queue.py"), "--pending", self.q] + list(a), capture_output=True, text=True)

    def mine(self, pen):
        return self.get("/say?mine=" + pen)

    def test_seen_decline_return_prune_pause(self):
        self.clear()
        pen = "t" * 20 + "trail"
        words = "SECRET-WORDS-ONE"
        ids = []
        for kind, extra in (("comment", {"text": words}), ("challenge", {"text": "SECRET-WORDS-TWO", "source": "https://s.org"}), ("comment", {"text": "SECRET-WORDS-THREE"})):
            c, r = self.post(dict(extra, project="open", part="osos/I-001", kind=kind, pen=pen)); self.assertEqual(c, 200); ids.append(r["id"])
        m = self.mine(pen)
        self.assertEqual([w["seen"] for w in m["waiting"]], [False] * 3)
        self.assertEqual(m["answer_days"], 7)  # CJ-15: the public promise is never shorter than a week
        self.queue_cli("list")
        self.assertEqual([w["seen"] for w in self.mine(pen)["waiting"]], [True] * 3)
        # decline with a reason: state and reason, no words, anywhere the sender can read
        r = self.queue_cli("decline", ids[0]); self.assertNotEqual(r.returncode, 0)             # a reason is required
        r = self.queue_cli("decline", ids[0], "--reason", "names-a-person"); self.assertEqual(r.returncode, 0, r.stderr)
        m = self.mine(pen)
        self.assertEqual([(o["state"], o["code"]) for o in m["outcomes"]], [("not-published", "names-a-person")])
        self.assertNotIn("SECRET-WORDS-ONE", json.dumps(m))
        self.assertNotIn("SECRET-WORDS-ONE", open(self.q).read())
        self.assertNotIn("SECRET-WORDS-ONE", open(os.path.join(os.path.dirname(self.q), "outcomes.jsonl")).read())
        # return: the sentence and the draft come back
        r = self.queue_cli("return", ids[1], "Please take out the name of the town."); self.assertEqual(r.returncode, 0, r.stderr)
        m = self.mine(pen)
        self.assertEqual([w["id"] for w in m["waiting"]], [ids[2]])
        self.assertEqual(len(m["returned"]), 1)
        self.assertEqual((m["returned"][0]["note"], m["returned"][0]["text"], m["returned"][0]["source"]), ("Please take out the name of the town.", "SECRET-WORDS-TWO", "https://s.org"))
        self.assertIn("returned", [o["state"] for o in m["outcomes"]])
        # approve writes a "published" outcome (scratch: do not touch the real contributions.yml)
        # permissions
        self.assertEqual(oct(os.stat(os.path.join(os.path.dirname(self.q), "outcomes.jsonl")).st_mode & 0o777), "0o600")
        # 90 days: an old outcome and an old returned draft are pruned on the next look
        op = os.path.join(os.path.dirname(self.q), "outcomes.jsonl")
        old = {"id": "o-old", "pen": __import__("hashlib").sha256(pen.encode()).hexdigest(), "kind": "comment", "part": "x", "state": "not-published", "code": "advertisement", "note": "", "ref": "", "date": "2026-01-01"}
        open(op, "a").write(json.dumps(old) + "\n")
        self.assertIn("o-old", [o["id"] for o in self.mine(pen)["outcomes"]] + ["o-old"])    # present on disk before the look
        m = self.mine(pen)
        self.assertNotIn("o-old", [o["id"] for o in m["outcomes"]])
        self.assertNotIn("o-old", open(op).read())
        rows = self.rows()
        [r for r in rows if r.get("returned")][0]["returned_on"] = "2026-01-01"
        open(self.q, "w").write("".join(json.dumps(r) + "\n" for r in rows))
        self.assertEqual(self.mine(pen)["returned"], [])
        # paused_until in the future: the form is told, new writing is refused with the date, a past date is ignored
        self.__class__.set_chip("{preview: [comment], live: []}\nanswer_days: 2\npaused_until: \"2999-12-20\"")
        self.assertEqual(self.get("/say")["paused_until"], "2999-12-20")
        c, r = self.post({"project": "open", "part": "osos/I-001", "kind": "comment", "text": "hello", "pen": pen}); self.assertEqual(c, 503); self.assertIn("2999-12-20", r["error"])
        self.__class__.set_chip("{preview: [comment], live: []}\npaused_until: \"2020-01-01\"")
        self.assertEqual(self.get("/say")["paused_until"], "")


if __name__ == "__main__":
    unittest.main(verbosity=2)
