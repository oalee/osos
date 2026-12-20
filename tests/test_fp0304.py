"""Offline proposals with in-memory Git, review files, privacy gate and HTTP."""
from copy import deepcopy
import io
import json
import os
from pathlib import Path
import re
import sys
import sqlite3
import unittest
from unittest.mock import patch
from urllib.parse import urlencode

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "editor"))
import server
import features
import inbox
import proposals
import review


BASE = "A bird.\n\nAnother bird."
FIRST = "A blue bird.\n\nAnother green bird."
SECOND = "A red bird.\n\nAnother green bird."
SENDER = dict(id="sender", name="Meadow", role="reviewer", roots=["One"])
OWNER = dict(id="owner", name="Elm", role="author", roots=["One"])
PAGE = "/en/papers/sample/changes/1/"
FID = "One/text.md"


class Threads:
    def __init__(self):
        self.rows = {}

    def load(self, fid):
        assert fid == FID
        return deepcopy(self.rows)

    def update(self, fid, fn, *args):
        data = self.load(fid)
        result = fn(data)
        self.rows = {k: yaml.safe_load(yaml.safe_dump(review.thread_record(t, "sample", "text.md")))["extra"]["thread"]
                     for k, t in data.items()}
        return result


class Registry:
    def __init__(self, copies):
        self.copies = copies

    def exists(self):
        return True

    def read_text(self):
        return json.dumps(self.copies)


class Loop(unittest.TestCase):
    def setUp(self):
        self.flags = dict(inbox=True, inbox_invited=True, proposal_pages=True,
                          proposal_rounds=True, proposal_inbox=True)
        s = self.store = server.Store.__new__(server.Store)
        s.cfg = dict(features=self.flags)
        s.lock = server.SAVE_LOCK
        s.private, s.blind, s.paper_labels = set(), set(), {"One"}
        s.projects, s.pending, s.known, s.undo = {}, {}, {}, {}
        s.secret = "fixture"
        s.review_dir = Path("/fixture/review")
        s.roots = {"One": Path("/fixture/one")}
        s.review_papers = {"One": dict(label="One", doc="text.md", slug="sample",
                                      released_version=3, kind="paper")}
        s.proposals = dict(spaces=s.review_papers)
        self.copy = dict(root="One", slug="sample", doc="text.md", kind="paper", branch="copy/private",
                         uid="sender", base="original", base_version=3, dir=str(ROOT),
                         created="2026-01-01T10:00:00+0000", change=None)
        s.copies = {"Mine": self.copy}
        s.threads = Threads()
        s.report_author = lambda u: False
        s.paragraph_comments = False
        s.resolve = lambda fid, u: ("One", s.roots["One"], s.roots["One"] / "text.md")
        s.my_copy = lambda u, label: ("Mine", self.copy.copy())
        s.privacy_ready = lambda: True
        s.privacy_warn = lambda text: "privateword" in text
        s.flush = lambda *a, **k: "saved"
        s.top = lambda label: None
        self.paper = BASE
        s.document = lambda fid, path: self.paper
        s.write_document = self.write
        s._copy_units = self.units
        self.enterContext(patch.object(server.accounts, "DB", None))
        self.enterContext(patch.object(server.auth, "load", return_value={"users": {}}))
        self.enterContext(patch.object(server.join_requests, "enabled", return_value=False))
        self.enterContext(patch.object(server, "git", side_effect=self.git))
        self.enterContext(patch.object(proposals, "_file", return_value=Registry({"Mine": self.copy})))
        self.enterContext(patch.object(proposals, "update_entry", side_effect=self.update))
        # A shared memory connection exercises outcomes and read receipts without files.
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.enterContext(patch.object(inbox, "database", return_value=self.db))
        from contextlib import nullcontext
        self.enterContext(patch.object(inbox, "closing", nullcontext))
        self.enterContext(patch.dict(os.environ, OSOS_MADE_BY="person"))
        self.handler = server.make_handler(s, 1000, "test.invalid")
        self.sequence = 0

    def git(self, *args, **kwargs):
        self.sequence += 1
        return type("Commit", (), {"stdout": f"head-{self.sequence}"})

    def update(self, rd, label, **fields):
        self.copy.update(fields)
        return self.copy

    def write(self, fid, path, old, new):
        self.assertEqual(self.paper, old)
        self.paper = new

    def units(self, copy, head=None):
        return (proposals.units(BASE, self.text, str, "text.md"), [("text.md", BASE, self.text, 0)])

    def send(self, text=FIRST, title=""):
        self.text = text
        view = self.store.copy_status(SENDER, "Mine")
        return self.store.send_change(SENDER, dict(copy="Mine", title=title, summary="Colour correction",
            wording_only=True, affects=["wording"], fingerprint=view["fingerprint"]))

    def call(self, user=SENDER, path=PAGE, data=None, code=200, origin="https://test.invalid"):
        body = urlencode(data).encode() if data is not None else b""
        method = "POST" if data is not None else "GET"
        request = (f"{method} {path} HTTP/1.0\r\nHost: test.invalid\r\nOrigin: {origin}\r\n"
                   f"Content-Type: application/x-www-form-urlencoded\r\nContent-Length: {len(body)}\r\n\r\n")
        h = self.handler.__new__(self.handler)
        h.rfile, h.wfile = io.BytesIO(request.encode() + body), io.BytesIO()
        h.client_address = ("fixture", 0)
        h.user = lambda: user
        h.handle_one_request()
        header, payload = h.wfile.getvalue().split(b"\r\n\r\n", 1)
        self.assertIn(b"Cache-Control: no-store", header)
        self.assertEqual(int(header.split()[1]), code, payload[:200])
        return payload.decode()

    def form(self, user, action, **data):
        revision = re.search('name="revision" value="([^"]+)"', self.call(user))[1]
        return dict(action=action, revision=revision, **data)

    def view(self, user=SENDER):
        view = json.loads(self.call(user, "/api/inbox"))
        self.assertEqual(view["errors"], [])
        self.assertEqual(len(view["waiting"]), json.loads(self.call(user, "/api/inbox?count=1"))["waiting"])
        return view

    def test_switches_access_and_public_revision(self):
        flags = json.loads((ROOT / "editor/config.json").read_text())["features"]
        for key in ("proposal_pages", "proposal_rounds", "proposal_inbox", "public_copies"):
            if key not in {"proposal_pages", "proposal_rounds"}:
                self.assertIs(flags[key], False)
        result = self.send()
        self.assertEqual(result["number"], 1)
        self.assertIn("<h1 dir=\"auto\">A blue bird.</h1>", self.call())
        self.assertIn("pull request #1", self.call())
        self.assertIn("درخواست تغییر", self.call(OWNER, PAGE.replace("/en/", "/fa/")))
        for language, direction in (("en", "ltr"), ("fa", "rtl")):
            html = self.call(OWNER, PAGE.replace("/en/", f"/{language}/"))
            self.assertIn(f'lang="{language}" dir="{direction}"', html)
            self.assertIn("width=device-width", html)
            self.assertIn("overflow-wrap:anywhere", html)
            self.assertIn("max-width:700px", html)
            self.assertEqual(html.count('href="?tab='), 4)
        self.assertIn("What changed", self.call(dict(SENDER, id="peer")))
        self.flags["proposal_pages"] = "true"
        self.call(code=404)
        self.flags.update(proposal_pages=True, proposal_rounds=False)
        self.assertNotIn("<form", self.call(OWNER))
        self.call(OWNER, data={"action": "return"}, code=404)
        self.flags.update(proposal_rounds=True, public_copies=True)
        for stranger in (None, dict(SENDER, roots=[]), dict(OWNER, roles={"One": "reader"}),
                         dict(SENDER, revoked=True), dict(OWNER, ai=True)):
            self.call(stranger, code=404)
        self.copy.update(visibility="public", public_head="prior")
        self.call(None, code=404)
        self.copy.update(public_head=self.copy["head"])
        public = self.call(None)
        self.assertIn("A blue bird.", public)
        for field in (result["id"], "head-", "Colour correction", "/fixture", "copy/private", "<form"):
            self.assertNotIn(field, public)
        self.send(SECOND)
        self.call(None, code=404)
        self.copy.update(public_head=self.copy["head"], visibility="private")
        self.call(None, code=404)

    def test_other_paper_starts_at_one(self):
        cid = self.send()["id"]
        th = self.store.threads.rows
        sibling = dict(th[cid], id="second", submissions=[{}])
        sibling.pop("number")
        proposals.numbered(th, sibling, None, "Second")
        self.assertEqual(sibling["number"], 2)
        revised = dict(th[cid], submissions=[{}])
        proposals.numbered(th, revised, th[cid], "New title")
        self.assertEqual(revised["number"], 1)
        independent = dict(submissions=[{}], suggestions=[])
        proposals.numbered({}, independent, None, "Another paper")
        self.assertEqual(independent["number"], 1)

    def test_grouped_decision_links_and_private_count(self):
        self.flags.update(inbox_decisions=True, issue_lists=True, public_waiting_count=True)
        self.store.review_papers["One"].update(main=self.store.roots["One"], docs=["text.md"])
        self.send(title="My proposed edit")
        self.assertEqual(server.paper_work.waiting(self.store, "sample", server.Api), {"waiting": 0})
        with patch.object(server.decisions.say, "answer_days", return_value=7):
            view = self.view(OWNER)
            self.assertEqual(view["total"], 1)
            row, = view["waiting"]
            self.assertEqual((row["lane"], row["title"]), ("Changes", "My proposed edit"))
            group = json.loads(self.call(OWNER, "/api/inbox?group=" + row["group"]))
            self.assertEqual(group["link"]["number"], 1)
        self.flags.update(public_copies=True)
        self.copy.update(visibility="public", public_head=self.copy["head"])
        self.assertEqual(server.paper_work.waiting(self.store, "sample", server.Api), {"waiting": 1})
        self.copy["visibility"] = "private"
        self.assertEqual(server.paper_work.waiting(self.store, "sample", server.Api), {"waiting": 0})

    def test_legacy_and_off(self):
        self.flags["proposal_pages"] = False
        result = self.send()
        self.assertNotIn("number", result)
        self.call(code=404)
        self.assertEqual(len(self.view(OWNER)["waiting"]), 1)
        self.flags["proposal_pages"] = True
        self.assertEqual(self.send(SECOND)["number"], 1)
        self.assertIn("Round 2", self.call(path=PAGE + "?tab=rounds"))

    def test_withdraw_returned_and_stale_editor_actions(self):
        cid = self.send()["id"]
        sid = self.store.threads.rows[cid]["suggestions"][0]
        for tid in (sid, cid):
            with self.assertRaises(server.Api):
                self.store.thread_action(FID, SENDER, dict(action="withdraw", tid=tid))
        self.call(OWNER, data=self.form(OWNER, "return", reason="Please clarify."), code=303)
        with self.assertRaises(server.Api):
            self.store.change_decide(FID, OWNER, dict(tids=[sid], status="accepted"))
        event, = self.view()["yours"]
        self.assertFalse(event["read"])
        with patch.object(Path, "exists", return_value=True):
            view = inbox.project(self.store, SENDER, event["event"])
            self.assertTrue(view["yours"][0]["read"])
            self.assertNotIn("clarify", self.db.execute("SELECT details FROM outcomes").fetchone()[0])
        self.call(data=self.form(SENDER, "withdraw"), code=303)
        self.assertEqual(self.view()["yours"], [])
        self.assertNotIn("clarify", self.call())
        self.assertNotIn("bird", json.dumps(self.store.thread_list(FID)))

    @unittest.skipUnless(os.getenv("FP_BROWSER"), "Set FP_BROWSER=1 on the offline browser host")
    def test_phone(self):
        from playwright.sync_api import sync_playwright
        self.send(title="A" * 140)
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            try:
                page = browser.new_page(viewport={"width": 375, "height": 812}, offline=True)
                for language in ("en", "fa"):
                    for user in (SENDER, OWNER):
                        for tab in ("changes", "discussion", "checks", "rounds"):
                            with self.subTest(lang=language, user=user["role"], tab=tab):
                                path = PAGE.replace("/en/", f"/{language}/") + "?tab=" + tab
                                page.set_content(self.call(user, path))
                                self.assertEqual(page.evaluate("document.documentElement.scrollWidth"), 375)
                                self.assertGreaterEqual(page.locator("button").bounding_box()["height"], 40)
            finally:
                browser.close()

    def test_wlf_and_ai(self):
        self.send()
        form = self.form(OWNER, "return", reason="Please fix the source.")
        self.flags.update(dict.fromkeys(features.NAMES, True))
        self.call(dict(OWNER, flags=dict(ai=True)), data=form, code=404)
        self.call(dict(SENDER, ai=True), data={"action": "withdraw"}, code=404)
        self.call(SENDER, data=form, code=403)
        self.call(OWNER, data=form, origin="https://other.invalid", code=403)
        self.store.projects["One"] = "wlf-propaganda"
        self.call(code=404)
        self.call(OWNER, data=form, code=404)
        self.call(path=PAGE.replace("sample", "wlf"), code=404)
        self.assertEqual(inbox.project(self.store, SENDER)["yours"], [])

    def test_take_back_and_number(self):
        self.send(title='Title <script>bad()</script>')
        self.assertIn("Title &lt;script&gt;", self.call())
        data = self.form(SENDER, "withdraw")
        self.call(dict(SENDER, id="other"), data=data, code=403)
        self.call(data=data, code=303)
        self.assertEqual(self.paper, BASE)
        for tab in ("changes", "rounds", "discussion"):
            body = self.call(OWNER, PAGE + "?tab=" + tab)
            self.assertIn("Taken back", body)
            for word in ("Title", "Meadow", "bird", "Colour"):
                self.assertNotIn(word, body)
        self.assertEqual(self.send(SECOND, title="Try again")["number"], 2)
        self.assertIn("Try again", self.call(path=PAGE.replace("/1/", "/2/")))
        self.assertIn("Taken back", self.call())
        self.assertEqual(len(self.view()["yours"]), 1)

    def test_rounds_and_decision(self):
        first = self.send()
        self.assertEqual(len(self.view(OWNER)["waiting"]), 1)
        self.assertEqual(self.view()["waiting"], [])
        action = self.form(OWNER, "return")
        for reason in ("", "  ", "...", "privateword"):
            self.call(OWNER, data=dict(action, reason=reason), code=422 if reason == "privateword" else 400)
        action.update(reason="Please check the first colour.")
        self.call(OWNER, data=action, code=303)
        self.assertEqual(self.paper, BASE)
        self.assertIn("Returned to you", self.call())
        self.assertEqual(self.view(OWNER)["waiting"], [])
        returned, = self.view()["yours"]
        self.assertEqual((returned["state"], returned["reason"]), ("returned", action["reason"]))
        second = self.send(SECOND)
        self.assertEqual((second["id"], second["number"], second["sent"]), (first["id"], 1, 2))
        self.call(OWNER, data=action, code=409)
        delta = self.call(OWNER, PAGE + "?tab=rounds").split("Round 2", 1)[1].split("Round 1")[0]
        self.assertIn("<del>blue</del>", delta)
        self.assertIn("<ins>red</ins>", delta)
        self.assertNotIn("green", delta)
        self.assertIn(action["reason"], self.call(path=PAGE + "?tab=discussion"))
        withdraw = self.form(SENDER, "withdraw")
        th = self.store.threads.rows
        a, b = [r["id"] for r in proposals.parts(th, th[first["id"]])]
        self.store.change_decide(FID, OWNER, dict(tids=[a], status="accepted"))
        self.call(data=withdraw, code=409)
        self.store.change_decide(FID, OWNER, dict(tids=[b], status="rejected", reason="No evidence."))
        self.call(data=withdraw, code=409)
        self.assertIn("Accepted in part · 1 of 2", self.call())
        decided, = self.view()["yours"]
        self.assertEqual((decided["state"], decided["accepted"], decided["count"], decided["reason"]),
                         ("partial", 1, 2, "No evidence."))
        self.assertEqual(self.view(OWNER)["waiting"], [])
        self.assertEqual(self.paper, "A red bird.\n\nAnother bird.")

    def test_held_behind_and_update(self):
        result = self.send()
        change = self.store.threads.rows[result["id"]]
        change["status"] = "held"
        self.assertIn("Held for a first look", self.call())
        self.call(OWNER, code=404)
        self.assertEqual(self.view(OWNER)["waiting"], [])
        held, = self.view()["yours"]
        self.assertEqual(held["state"], "held")
        self.copy.update(base_version=2)
        view = self.view()
        self.assertCountEqual([row["state"] for row in view["yours"]], ["held", "behind"])
        self.assertEqual(view["waiting"], [])
        self.copy.update(base_version=3)
        self.assertEqual([row["state"] for row in self.view()["yours"]], ["held"])


if __name__ == "__main__":
    unittest.main()
