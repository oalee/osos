"""Private queue acceptance. Only synthetic grants, manuscripts and in-memory stores."""
from contextlib import nullcontext
import json
import os
import shutil
import sqlite3
import subprocess
import unittest
from unittest.mock import patch

from test_fp05c8 import Fixture, FID, OWNER, SENDER, ROOT, server
import test_fp0304 as fp
import review_session


class Queue(Fixture):
    def setUp(self):
        super().setUp()
        self.flags["review_session"] = True
        self.enterContext(patch.object(review_session.say, "answer_days", return_value=7))
        self.cid = self.send()["id"]
        self.path = "/api/inbox?id=" + FID + "&review=" + self.cid

    def preview(self):
        return json.loads(self.call(OWNER, self.path))

    def request(self):
        return dict(id=FID, proposal=self.cid, status="returned", reason="Please cite a source.",
                    review_revision=self.preview()["revision"])

    def test_return_and_next_round(self):
        request = self.request()
        self.assertTrue(self.preview()["can_return"])
        self.assertEqual(self.post("changedecide", OWNER, request), {"ok": True})
        self.assertEqual(self.paper, fp.BASE)
        self.post("changedecide", OWNER, request, 409)
        self.assertNotIn("review_order", json.loads(self.call(OWNER, "/api/inbox")))
        yours = json.loads(self.call(SENDER, "/api/inbox"))["yours"]
        self.assertEqual(yours[0]["reason"], request["reason"])
        self.send(fp.SECOND)
        view = self.preview()
        self.assertEqual((view["sent"], view["previous"], view["can_return"]), (2, 0, True))
        self.post("changedecide", OWNER, request, 409)

    def test_history_is_paper_local_and_uses_identity(self):
        rows = self.store.threads.rows
        change = rows[self.cid]
        change.update(created="2026-03-01T10:00:00+0000", sent_at="2026-04-01T00:30:00+0200")
        for i, status in enumerate(("held", "withdrawn", "open", "returned", "decided", "open")):
            key = "older" + str(i)
            rows[key] = dict(change, id=key, created="2026-02-01T00:00:00+0000",
                             uid="other" if i == 2 else SENDER["id"], status=status,
                             author="Earlier pen" if i != 2 else change["author"])
        rows["older5"]["created"] = "2026-03-02T00:00:00+0000"
        view = self.preview()
        self.assertEqual(view["previous"], 2)
        self.assertEqual(view["target"], dict(days=7, due="2026-04-07", late=True))
        for hidden in ("Earlier pen", "older", "sender", "/fixture"):
            self.assertNotIn(hidden, str(view))
        review_session.say.answer_days.return_value = 0
        self.assertIsNone(self.preview()["target"])

    def test_partial_decision_closes_return_path(self):
        request = self.request()
        edit = self.preview()["paragraphs"][0]
        self.post("changedecide", OWNER, dict(request, status="accepted", reason="",
                                               tids=[edit["id"]], shown={edit["id"]:edit["after"]}))
        self.assertFalse(self.preview()["can_return"])
        self.post("changedecide", OWNER, self.request(), 409)
        self.assertIn("A blue bird.", self.paper)

    def test_return_checks_exact_text_and_reason(self):
        packet = self.request()
        for value in ("", " ?", ["why"], "a" * 301):
            self.post("changedecide", OWNER, dict(packet, reason=value), 400)
        self.post("changedecide", OWNER, dict(packet, tids=["other"]), 400)
        self.post("changedecide", OWNER, dict(packet, reason="privateword"), 422)
        edit = self.preview()["paragraphs"][0]
        self.post("changedecide", OWNER, dict(packet, status="rejected", reason="privateword",
                                              tids=[edit["id"]]), 422)
        self.paper += "\n\nAnother edit."
        self.post("changedecide", OWNER, packet, 409)
        self.assertTrue(self.preview()["can_return"])

    def test_maintainer_scoped_and_human(self):
        user = server.auth.PersonSession(OWNER, account="elm", roles={"One": "maintainer"})
        packet = self.request()
        with patch.object(server.accounts, "DB", "/fixture/unused"):
            self.assertTrue(json.loads(self.call(user, self.path))["can_return"])
            self.post("changedecide", dict(user), packet, 403)
            user["roles"]["One"] = "reviewer"
            self.post("changedecide", user, packet, 403)
            user["roles"]["One"] = "maintainer"
            self.post("changedecide", user, packet)

    def test_scheduled_group_is_not_offered_or_overwritten(self):
        packet = self.request()
        self.flags["inbox_decisions"] = True
        decisions = server.decisions
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.row_factory = sqlite3.Row
        db.executescript("""CREATE TABLE scheduled(operation PRIMARY KEY, actor, session, day, slot,
            members, action, reason, note);
            CREATE TABLE delivered(operation PRIMARY KEY, actor, day, action, members);""")
        with patch.object(decisions, "journal", return_value=nullcontext(db)):
            view = decisions.present(self.store, OWNER)
            self.assertEqual(len(view["review_order"]), 1)
            row, = view["waiting"]
            detail = decisions.present(self.store, OWNER, row["group"])
            decisions.submit(self.store, OWNER, dict(group=row["group"], opened=detail["opened"],
                             action="return", reason="", note="Please clarify."), "fixture")
            view = decisions.present(self.store, OWNER)
            self.assertFalse(view.get("review_order"))
            self.assertEqual(len(view["undo"]), 1)
            self.post("changedecide", OWNER, packet, 409)
            decisions.submit(self.store, OWNER, dict(undo=view["undo"][0]["operation"]), "fixture")
            self.post("changedecide", OWNER, packet)

    def test_switches_and_boundary(self):
        flags = json.loads((ROOT / "editor/config.json").read_text())["features"]
        packet = self.request()
        for flag in ("proposal_pages", "proposal_rounds", "inbox", "review_session"):
            if flag not in {"proposal_pages", "proposal_rounds"}:
                self.assertIs(flags[flag], False)
            with patch.dict(self.flags, {flag:False}):
                if flag.startswith("proposal"):
                    self.assertFalse(self.preview()["can_return"])
                    self.post("changedecide", OWNER, packet, 409)
                else:
                    self.call(OWNER, self.path, code=404)
                    self.post("changedecide", OWNER, packet, 404)
        self.post("changedecide", dict(OWNER, ai=True), packet, 403)
        self.post("changedecide", dict(OWNER, id=SENDER["id"]), packet, 409)
        self.post("changedecide", dict(OWNER, revoked=True), packet, 404)
        self.store.review_papers["One"]["wlf_text"] = True
        self.call(OWNER, self.path, code=404)
        self.post("changedecide", OWNER, packet, 404)


class Controls(unittest.TestCase):
    def test_controls(self):
        node = os.environ.get("NODE") or shutil.which("node")
        if not node:
            self.skipTest("Node required for editor controls")
        for script in ("review_session", "c21", "review_queue"):
            subprocess.run([node, ROOT / "tests" / (script + ".mjs")], check=True, cwd=ROOT)


if __name__ == "__main__":
    unittest.main()
