"""J18, socket-free HTTP and scheduled human decisions with SQLite in memory."""
import json
import os
import re
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from urllib.parse import urlencode

import test_cjp1 as base
from say import support, notes, receipts, journeys
from say_fixture import request, server
from tools import contribution_door as door, contribute_page

URL = "/say?note&lang=en&do=support"


class Support(unittest.TestCase):
    def setUp(self):
        self.box = base.Inbox()
        self.addCleanup(self.box.doCleanups)
        self.box.setUp()
        self.db = self.box.book
        self.settings = dict(journeys=True, receipt_lookup=True, receipt_withdraw=True,
                             answer_days=7, note_kinds=dict(live=["support"]))
        self.box.flags.update(reader_reports=True)
        for mock in (
            patch.dict(os.environ, OSOS_NOTE_PUBLIC="/fixture"),
            patch.object(notes, "settings", return_value=self.settings),
            patch.object(notes, "EDITOR", SimpleNamespace(read_text=lambda: json.dumps(self.box.store.cfg))),
            patch.object(receipts, "join_row", return_value=None),
            patch.object(server, "PENDING", "/fixture/pending"),
            patch.object(server, "chipin_value", side_effect=lambda k:str(self.settings.get(k)).lower()),
            patch.object(server, "limited", return_value=False),
        ):
            self.enterContext(mock)

    def post(self, path="/say?note", **kw):
        if path == "/say?note":
            kw = dict(dict(do="support", resource="equipment", text="A spare laptop"), **kw)
        status, page = request(path, urlencode(kw).encode(), content_type="application/x-www-form-urlencoded")
        return status, page.decode()

    def offer(self, **kw):
        status, page = self.post(**kw)
        self.assertEqual(status, 201, page)
        self.assertNotIn("A spare laptop", page)
        self.assertNotIn("private@example.org", page)
        return re.search(r'<strong dir="ltr">([A-Z2-9-]+)</strong>', page)[1]

    def test_closed_and_paused(self):
        self.assertNotIn("support", notes.enabled(contribute_page.read("chipin.yml")))
        self.assertNotIn("support", server.OPEN_KINDS)
        self.assertIn("offer", server.OPEN_KINDS)
        self.assertNotIn("support", notes.enabled(dict(self.settings, note_kinds={"live":[]})))
        for key in ("journeys", "receipt_lookup", "receipt_withdraw"):
            with patch.dict(self.settings, {key:False}):
                self.assertEqual(self.post()[0], 403)
        with patch.dict(self.settings, contribution_meter=True, kind_pauses={"support":"2099-01-01"}):
            self.assertEqual(request(URL)[0], 403)
        self.box.flags["inbox_decisions"] = False
        self.assertEqual(self.post()[0], 403)

    def test_entries(self):
        kinds = notes.enabled(self.settings)
        self.assertEqual(door.route("en", "support", kinds, set(), False)[:2], ("open","reader"))
        page = door.render(base.status_page.words()["en"], "en", 7, kinds, set(), False, None, "support")
        self.assertIn(URL.replace("&", "&amp;"), page)
        self.assertNotIn("money", page.lower())
        raw = "<h1>Costs</h1>"
        linked = contribute_page.support_entry(raw, kinds, "Support OSOS")
        self.assertIn(URL.replace("&", "&amp;"), linked)
        self.assertEqual(contribute_page.support_entry(linked, set(), "Support OSOS"), raw)
        status, page = request(URL)
        self.assertEqual(status, 200)
        self.assertLess(page.index(b"A gift buys no decision"), page.index(b"<form"))
        self.assertNotRegex(page.lower(), b"money|payment|donate")
        for key in support.RESOURCES:
            self.assertIn(f'value="{key}"'.encode(), page)
            self.offer(resource=key)
        self.assertEqual(len(self.waiting()), len(support.RESOURCES))

    def test_reject(self):
        for kw in (dict(resource="money"), dict(website="spam"), dict(text=" "),
                   dict(text="privateword"), dict(text="private@example.org"), dict(name="Pine"),
                   dict(credit="named"), dict(credit="public"), dict(private="false"),
                   dict(on="/en/wlf/"), dict(contact="x"*161), dict(metoo="yes")):
            self.assertEqual(self.post(**kw)[0], 400, kw)
        self.assertFalse(self.waiting())

    def waiting(self, actor=base.AUTHOR):
        return base.review.present(self.box.store, actor)["waiting"]

    def test_private(self):
        code = self.offer(contact="private@example.org", credit="named", name="Pine")
        row, = self.waiting()
        self.assertEqual(row["lane"], "Private")
        self.assertFalse(row["batch"])
        detail = base.review.present(self.box.store, base.AUTHOR, row["group"])
        self.assertEqual(detail["items"][0]["contact"], "private@example.org")
        self.assertEqual(detail["actions"], list(support.ACTIONS))
        self.box.grant.update(scopes=["language:en"], kinds=["support"])
        self.assertFalse(self.waiting(base.MAINT))
        with self.assertRaises(LookupError):
            base.review.present(self.box.store, base.MAINT, row["group"])
        for action in ("assign", "publish", "merge", "answer"):
            with self.assertRaises(ValueError):
                self.box.send(action, note="Pine")
        with self.assertRaises(ValueError):
            self.box.send("accept", batch=True, note="Thanks")
        with self.assertRaises(ValueError):
            journeys.claim(self.db, server.PENDING, receipts.digest(code), "oak", "Oak")
        self.assertNotIn(code, str(list(self.db.iterdump())))

    def test_withdraw_before_delivery(self):
        code = self.offer()
        self.box.send("accept", note="Thanks")
        self.assertIn("Take it back", self.post("/say?status", code=code)[1])
        self.assertEqual(self.post("/say?status", code=code, action="withdraw")[0], 200)
        self.box.flush()
        self.assertFalse(self.db.execute("SELECT * FROM support").fetchall())
        self.assertFalse(self.box.answers)

    def test_answered_only(self):
        for action in support.ACTIONS:
            self.box.at(7)
            code = self.offer(contact="private@example.org", credit="anonymous")
            self.box.send(action, note="Reply for you")
            self.box.flush()
            status, page = self.post("/say?status", code=code)
            self.assertEqual(status, 200)
            self.assertIn("Answered", page)
            self.assertIn("Reply for you", page)
            self.assertNotIn("private@example.org", page)
            self.assertNotIn("A spare laptop", page)
            self.assertNotIn("Reply for you", self.post("/say?status", code=receipts.issue())[1])
            self.assertFalse(self.waiting())
        self.assertFalse(self.box.rows or self.box.answers or self.box.draft.commits)
        self.assertFalse(self.db.execute("SELECT * FROM decisions").fetchall())


if __name__ == "__main__":
    unittest.main()
