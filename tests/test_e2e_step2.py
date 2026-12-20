"""Private queue walkthrough with real account handlers and memory-only storage."""
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from urllib.parse import urlencode

import test_e2e_journey
import e2e_journey as walk
import e2e_step2 as queue
import test_open_step1
from test_journey_fix import Browser, soup
from test_open_signup import server, proposals, marks


class Queue(unittest.TestCase):
    fixture = test_e2e_journey.Journey.fixture

    def setUp(self):
        f = self.f = self.fixture("step2")
        store = f.store
        self.assertEqual({k for k, v in store.cfg["features"].items() if v},
                         {*test_open_step1.FLAGS, "inbox", "review_session", "proposal_checks",
                          "proposal_inbox", "release_status"})
        self.assertEqual(set(store.review_papers), {walk.LABEL, queue.LABEL})
        self.assertFalse(store.cfg["proposals"]["wlf_text"])
        store.paragraph_comments = False
        store.report_author = lambda user: False
        store.secret = "fixture"
        store.flush = lambda *a, **k: "saved"
        self.enterContext(patch.object(server.inbox, "record"))
        self.enterContext(patch.object(server.auth, "load", return_value={"users": {}}))
        self.enterContext(patch.object(server, "git", return_value=SimpleNamespace(stdout="saved")))
        self.enterContext(patch.object(server.release_status, "released", return_value=server.release_status.digest(queue.TEXT)))
        self.enterContext(patch.object(Path, "is_file", return_value=True))
        self.enterContext(patch.object(Path, "is_dir", return_value=True))
        for label in store.review_papers:
            f.text[label + "/" + walk.DOC] = queue.TEXT
        self.owner = Browser(f.handler)
        self.writer = f.b
        self.assertEqual(self.owner.post("login", handle="river-editor", password=walk.PASSWORD)[0], 303)
        self.assertEqual(f.b.post("signup", name="Brook", handle="", password=walk.PASSWORD)[0], 200)
        user = server.auth.user_for_cookie(f.b.session)
        copy = "Copy by Brook"
        store.roots[copy] = store.proposals["dir"] / "abc123"
        store.copies[copy] = dict(uid=user["id"], kind="paper", root=walk.LABEL, doc=walk.DOC,
            slug=walk.SLUG, id="abc123", dir=str(store.roots[copy]), base_version=2, base="start",
            branch="copy/private", root_path=str(store.proposals["dir"] / "_mirror/released" / walk.SLUG))
        draft = queue.TEXT.replace("Water flows", "Today water flows").replace("Several observers", "Local observers")
        edits = proposals.units(queue.TEXT, draft, store.plain, walk.DOC)
        store._copy_units = lambda *a: (edits, [(walk.DOC, queue.TEXT, draft, 0)])
        data = dict(copy=copy, title=queue.SUMMARY, summary=queue.SUMMARY, wording_only=True,
                    fingerprint=proposals.fingerprint("start", [u["key"] for u in edits]))
        checks = f.request(f.b, "copy", dict(data, action="check"))["checks"]
        self.assertEqual(len(checks), 7)
        self.assertTrue(all(c["passed"] for c in checks), checks)
        self.assertTrue(f.request(f.b, "copy", dict(data, action="send"))["held"])
        queue.seed(store)
        self.assertFalse(f.request(self.owner, "inbox")["waiting"])
        self.assertEqual(self.owner.send(walk.FIRST.removeprefix("/edit"))[0], 404)
        held = soup(self.owner.send("/account/inbox/")[2]).select("article")
        self.assertEqual(len(held), 10)
        for i, item in enumerate(held):
            self.assertIn(queue.TITLES[i], item.text)
            fields = {e["name"]: e["value"] for e in item.select('input[type="hidden"]') if e["name"] != "csrf"}
            with patch.object(server.review, "now", return_value=queue.sent_at(i)):
                result = self.owner.post("inbox", **fields, operation="accept", reason="")
            self.assertEqual(result[0], 303, result[2][-300:])
        self.view = f.request(self.owner, "inbox")
        self.assertFalse(self.view["errors"])
        self.assertEqual([x["summary"] for x in self.view["waiting"]], queue.TITLES)
        self.assertEqual(len(self.view["review_order"]), 10)
        self.assertEqual(f.request(self.owner, "inbox?count=1"), {"waiting": 10})

    def path(self, i):
        row = self.view["review_order"][i]
        return "inbox?" + urlencode(dict(id=row["fid"], review=row["tid"]))

    def packet(self, i, status, reason=""):
        item = self.f.request(self.owner, self.path(i))
        self.assertEqual(item["summary"], queue.TITLES[i])
        self.assertEqual(item["previous"], 0)
        data = dict(id=self.view["review_order"][i]["fid"], proposal=item["id"],
                    review_revision=item["revision"], status=status, reason=reason)
        if status != "returned":
            part = next(p for p in item["paragraphs"] if p["state"] == "open")
            data.update(tids=[part["id"]], shown={part["id"]:part["after"]})
        return data

    def test_revocation_removes_one_paper_and_blocks_the_open_tab(self):
        f, owner = self.f, self.owner
        packet = self.packet(0, "accepted")
        uid = server.auth.user_for_cookie(owner.session)["id"]
        f.db.execute("DELETE FROM roles WHERE uid=? AND project=?", (uid, walk.LABEL))
        self.assertEqual(f.request(owner, "inbox?count=1"), {"waiting": 5})
        view = f.request(owner, "inbox")
        self.assertEqual([x["summary"] for x in view["waiting"]], queue.TITLES[5:])
        self.assertNotIn(walk.LABEL, str(view))
        f.request(owner, self.path(0), status=404)
        f.request(owner, "changedecide", packet, 403)
        self.assertEqual(marks.clean(f.text[walk.FID]).strip(), queue.TEXT.strip())

    def test_queue(self):
        f, owner = self.f, self.owner
        self.assertEqual(owner.send("/inbox/", prefix="/edit")[0], 302)
        self.assertFalse(f.request(self.writer, "inbox")["waiting"])
        f.request(self.writer, self.path(0), status=404)
        self.assertEqual(self.writer.send(walk.SECOND.removeprefix("/edit"))[0], 404)
        self.assertTrue(f.request(owner, self.path(0))["target"]["late"])
        self.assertIn("Checks 6/7", owner.send(walk.SECOND.removeprefix("/edit") + "?tab=checks")[2])
        first = self.packet(0, "accepted")
        f.request(owner, "changedecide", first)
        f.request(owner, "changedecide", first, 409)
        self.assertFalse(f.request(owner, self.path(0))["can_return"])
        f.request(owner, "changedecide", self.packet(0, "rejected", walk.DECLINE))
        f.request(owner, "changedecide", self.packet(2, "returned", walk.REVISE))
        for i in range(3, 10):
            f.request(owner, "changedecide", self.packet(i, "rejected", "Keep this wording."))
        self.assertEqual(f.request(owner, "inbox")["review_order"], self.view["review_order"][1:2])
        self.assertEqual(f.request(owner, "inbox?count=1"), {"waiting": 1})
        self.assertEqual(f.request(owner, self.path(1))["claims"][0]["statement"], queue.CLAIM)
        self.assertEqual(marks.clean(f.text[walk.FID]).strip(),
                         queue.TEXT.replace("Water flows", "Today water flows").strip())
        self.assertEqual(marks.clean(f.text[queue.LABEL + "/" + walk.DOC]).strip(), queue.TEXT.strip())
        self.assertIn("Accepted in part", self.writer.send("/account/")[2])
        receipt = self.writer.send(walk.FIRST.removeprefix("/edit"))[2]
        self.assertIn(walk.DECLINE, receipt)
        self.assertNotIn(walk.REVISE, receipt)
        ledger = "release-status?" + urlencode(dict(id=walk.FID))
        entry, = f.request(owner, ledger)["accepted"]
        self.assertEqual((entry["number"], entry["version"]), (1, None))
        f.request(self.writer, ledger, status=404)


if __name__ == "__main__":
    unittest.main()
