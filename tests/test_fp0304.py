"""Offline proposals with in-memory Git, review files, privacy gate and HTTP."""
from copy import deepcopy
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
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

    def send(self, text=FIRST, title="", **fields):
        self.text = text
        view = self.store.copy_status(SENDER, "Mine")
        return self.store.send_change(SENDER, dict(copy="Mine", title=title, summary="Colour correction",
            wording_only=True, affects=["wording"], fingerprint=view["fingerprint"], **fields))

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

    def link_issue(self, kind="question"):
        self.flags.update(issue_lists=True, proposal_links=True)
        self.store.review_papers["One"].update(main=self.store.roots["One"], docs=["text.md"])
        self.store.thread_action(FID, OWNER, dict(action="new", type=kind, tid="c12345",
                                 quote="bird", text="Check <colour> & source."))
        key = server.paper_tasks.item_key(FID, "c12345")
        cid = self.send()["id"]
        data = dict(id=FID, action="link", proposal=cid, item=key)
        server.paper_tasks.update(self.store, SENDER, "/api/proposal-link", data, server.Api, server.require_decider)
        return data

    def test_suggestions_use_paper_words_and_current_list_access(self):
        self.flags.update(issue_lists=True, proposal_links=True)
        self.store.review_papers["One"].update(main=self.store.roots["One"], docs=["text.md"])
        self.paper = "A [bird](https://example.org)."
        path = "/api/paper-work?paper=sample&list=1"
        self.assertNotIn("plain", json.loads(self.call(path=path))["paragraphs"][0])
        path += "&suggest=1"
        self.assertEqual(json.loads(self.call(path=path))["paragraphs"][0]["plain"], "A bird.")
        self.call(dict(SENDER, revoked=True), path, code=404)
        self.flags["proposal_links"] = False
        self.assertNotIn("plain", json.loads(self.call(path=path))["paragraphs"][0])

    def test_new_number_after_decision_can_fix_a_different_report(self):
        data = self.link_issue()
        tids = self.store.threads.rows[data["proposal"]]["suggestions"]
        self.store.change_decide(FID, OWNER, dict(tids=tids, status="rejected", reason="Needs evidence."))
        self.store.thread_action(FID, OWNER, dict(action="new", type="error", tid="c23456",
                                 quote="bird", text="Correct the second colour."))
        other = server.paper_tasks.item_key(FID, "c23456")
        next_change = self.send(SECOND, fixes=other)
        self.assertEqual(next_change["number"], 2)
        self.assertEqual(self.store.threads.rows[next_change["id"]]["fixes"], other)
        self.assertEqual(self.store.threads.rows[data["proposal"]]["fixes"], data["item"])

    def test_link_stays_for_revision_but_does_not_follow_withdrawal(self):
        data = self.link_issue()
        revision = self.send(SECOND)
        self.assertEqual(revision["id"], data["proposal"])
        self.assertEqual(self.store.threads.rows[revision["id"]]["fixes"], data["item"])
        self.call(data=self.form(SENDER, "withdraw"), code=303)
        new = self.send(FIRST)
        self.assertEqual(new["number"], 2)
        self.assertNotIn("fixes", self.store.threads.rows[new["id"]])

    def test_linked_question_both_directions_and_owner_confirmation(self):
        data = self.link_issue()
        for user in (SENDER, OWNER):
            page = self.call(user)
            self.assertIn("Question · Open", page)
            self.assertIn("Check &lt;colour&gt; &amp; source.", page)
            self.assertIn('href="/edit/?lang=en#paper=sample&amp;fixes=1"', page)
            for value in (data["item"], data["proposal"], "c12345", FID):
                self.assertNotIn(value, page)
            rows = json.loads(self.call(user, "/api/paper-work?paper=sample&list=1"))["threads"]
            issue, = [r for r in rows if r.get("item") == data["item"]]
            self.assertEqual(issue["changes"][0]["number"], 1)
            self.assertFalse(issue["changes"][0]["can_close"])
        tids = self.store.threads.rows[data["proposal"]]["suggestions"]
        self.store.change_decide(FID, OWNER, dict(tids=tids, status="accepted"))
        self.assertIn("Question · Open", self.call())
        server.paper_tasks.update(self.store, OWNER, "/api/proposal-link", dict(data, action="close"),
                                  server.Api, server.require_decider)
        self.assertIn("Question · Resolved", self.call(OWNER))
        with self.assertRaises(server.Api) as closed:
            server.paper_tasks.lookup(self.store, OWNER, FID, data["item"], server.Api)
        self.assertEqual(closed.exception.code, 409)

    def test_linked_error_access_and_stale_target(self):
        data = self.link_issue("error")
        self.assertIn("Error · Open", self.call())
        for flag in ("issue_lists", "proposal_links"):
            self.flags[flag] = False
            self.assertNotIn("Check &lt;colour", self.call())
            self.flags[flag] = True
        self.call(dict(SENDER, revoked=True), code=404)
        self.flags["public_copies"] = True
        self.copy.update(visibility="public", public_head=self.copy["head"])
        for user in (None, dict(SENDER, revoked=True), dict(OWNER, roots=[])):
            body = self.call(user)
            self.assertNotIn("Check &lt;colour", body)
            self.assertNotIn("fixes=", body)
        change = self.store.threads.rows[data["proposal"]]
        change["fixes"] = server.paper_tasks.item_key("Other/text.md", "c12345")
        self.assertNotIn("<h2>Fixes", self.call())
        change["fixes"] = data["item"]
        self.call(data=self.form(SENDER, "withdraw"), code=303)
        self.assertNotIn("Check &lt;colour", self.call(OWNER))

    def test_partial_decision_keeps_the_error_open(self):
        data = self.link_issue("error")
        first, second = self.store.threads.rows[data["proposal"]]["suggestions"]
        self.store.change_decide(FID, OWNER, dict(tids=[first], status="accepted"))
        self.store.change_decide(FID, OWNER, dict(tids=[second], status="rejected", reason="Needs evidence."))
        with self.assertRaises(server.Api) as partial:
            server.paper_tasks.update(self.store, OWNER, "/api/proposal-link", dict(data, action="close"),
                                      server.Api, server.require_decider)
        self.assertEqual(partial.exception.code, 409)
        self.assertIn("Error · Open", self.call())

    def test_declined_proposal_keeps_the_error_open(self):
        data = self.link_issue("error")
        tids = self.store.threads.rows[data["proposal"]]["suggestions"]
        self.store.change_decide(FID, OWNER, dict(tids=tids, status="rejected", reason="Needs evidence."))
        self.assertIn("Error · Open", self.call())
        rows = json.loads(self.call(OWNER, "/api/paper-work?paper=sample&list=1"))["threads"]
        issue, = [r for r in rows if r.get("item") == data["item"]]
        self.assertFalse(issue["changes"][0]["can_close"])

    @unittest.skipUnless(shutil.which("node"), "Node required for paper list navigation")
    def test_linked_issue_navigation(self):
        subprocess.run(["node", str(ROOT / "tests/proposal_links.mjs")], check=True)

    @unittest.skipUnless(shutil.which("node"), "Node required for the proposal form")
    def test_paragraph_explanation_form(self):
        subprocess.run(["node", str(ROOT / "tests/proposal_reasons.mjs")], check=True)

    def test_paragraph_explanations_follow_the_submitted_edit(self):
        a, b = [u["key"] for u in proposals.units(BASE, FIRST, str, "text.md")]
        self.send(paragraph_reasons={b: "Match the chart.", a: "Check <blue> & grey."})
        for who in (OWNER, SENDER):
            page = self.call(who)
            first, second = re.findall(r"<article>(.*?)</article>", page, re.S)
            self.assertIn("Check &lt;blue&gt; &amp; grey.", first)
            self.assertNotIn("Match the chart.", first)
            self.assertIn("Match the chart.", second)
            self.assertNotIn(a, page)
        red = proposals.units(BASE, SECOND, str, "text.md")[0]["key"]
        self.send(SECOND, paragraph_reasons={red: "Use the corrected legend."})
        page = self.call(OWNER)
        self.assertIn("Match the chart.", page)
        self.assertIn("Use the corrected legend.", page)
        self.assertNotIn("Check &lt;blue", page)
        rounds = self.call(OWNER, PAGE + "?tab=rounds")
        self.assertEqual(rounds.count("Match the chart."), 2)
        self.assertEqual(rounds.count("Check &lt;blue"), 1)
        self.assertEqual(rounds.count("Use the corrected legend."), 1)
        self.assertNotIn("Match the chart.", self.paper)

    def test_paragraph_explanations_stay_private_and_disappear_on_withdrawal(self):
        key = proposals.units(BASE, FIRST, str, "text.md")[0]["key"]
        self.send(paragraph_reasons={key: "Private explanation."})
        self.flags["public_copies"] = True
        self.copy.update(visibility="public", public_head=self.copy["head"])
        self.assertIn("A blue bird.", self.call(None))
        for page in (self.call(None), self.call(None, PAGE + "?tab=rounds"),
                     str(self.store.thread_list(FID)), str(self.view(OWNER))):
            self.assertNotIn("Private explanation.", page)
        self.call(data=self.form(SENDER, "withdraw"), code=303)
        self.assertNotIn("Private explanation.", str(self.store.threads.rows))
        self.assertNotIn("Private explanation.", self.call())

    def test_reject_bad_paragraph_explanations_before_any_write(self):
        key = proposals.units(BASE, FIRST, str, "text.md")[0]["key"]
        for reasons, status in [([], 400), ({key: 1}, 400), ({key: "x" * 301}, 400),
                                ({"unknown": "Wrong paragraph."}, 409), ({key: "privateword"}, 422)]:
            with self.subTest(status=status), self.assertRaises(server.Api) as error:
                self.send(paragraph_reasons=reasons)
            self.assertEqual(error.exception.code, status)
        self.flags["proposal_pages"] = False
        with self.assertRaises(server.Api) as error:
            self.send(paragraph_reasons={key: "Off."})
        self.assertEqual(error.exception.code, 403)
        self.assertEqual(self.sequence, 0)
        self.assertEqual(self.paper, BASE)
        self.assertFalse(self.store.threads.rows)

    def test_switches_access_and_public_revision(self):
        flags = json.loads((ROOT / "editor/config.json").read_text())["features"]
        for key in ("proposal_pages", "proposal_rounds"):
            self.assertIs(flags[key], True)
        for key in ("proposal_inbox", "public_copies"):
            self.assertIs(flags[key], False)
        result = self.send()
        self.assertEqual(result["number"], 1)
        self.assertIn("<h1 dir=\"auto\">A blue bird.</h1>", self.call())
        self.assertIn("Proposal 1", self.call())
        self.assertNotIn("pull request", self.call())
        self.assertIn("درخواست تغییر", self.call(OWNER, PAGE.replace("/en/", "/fa/")))
        for language, direction in (("en", "ltr"), ("fa", "rtl")):
            html = self.call(OWNER, PAGE.replace("/en/", f"/{language}/"))
            self.assertIn(f'lang="{language}" dir="{direction}"', html)
            self.assertIn("width=device-width", html)
            self.assertIn("overflow-wrap:anywhere", html)
            self.assertIn("max-width:700px", html)
            self.assertEqual(html.count('href="?tab='), 3 if language == "en" else 4)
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

    def test_copy_base_belongs_to_the_round_and_stays_private(self):
        cid = self.send()["id"]
        self.store.review_papers["One"]["released_version"] = 4
        self.copy["base_version"] = 4
        self.send(SECOND)
        path = PAGE + "?tab=rounds"
        for person in (SENDER, OWNER):
            latest, first = self.call(person, path).split("<summary>Round 1 ·")
            self.assertIn("Copy based on version 4.", latest)
            self.assertNotIn("based on version 3", latest)
            self.assertIn("Copy based on version 3.", first.split("<aside>")[0])
            self.assertIn("Round 2 was based on version 4.", first.split("<aside>")[1])
        self.flags["public_copies"] = True
        self.copy.update(visibility="public", public_head=self.copy["head"])
        public = self.call(None)
        self.assertNotIn("based on version", public)
        self.assertNotIn("copies/make", public)
        change = self.store.threads.rows[cid]
        with patch.dict(change, submissions=deepcopy(change["submissions"])):
            for sub in change["submissions"]:
                sub.pop("base_version")  # Never infer a legacy base from today's copy.
            self.assertNotIn("based on version", self.call(SENDER, path))
        self.call(data=self.form(SENDER, "withdraw"), code=303)
        self.assertNotIn("The copy", self.call())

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
                                buttons = page.locator("button:visible").all()
                                self.assertTrue(buttons)
                                for button in buttons:
                                    self.assertGreaterEqual(button.bounding_box()["height"], 40)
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

    def test_discussion_links_replies_to_the_current_edits_across_rounds(self):
        cid = self.send()["id"]
        first, kept = self.store.threads.rows[cid]["suggestions"]
        for tid, text in [(cid, "General reply."), (first, "Old wording."), (kept, "Keep <green>.")]:
            self.store.thread_action(FID, OWNER, dict(action="reply", tid=tid, text=text))
        self.send(SECOND)
        revised = self.store.threads.rows[cid]["suggestions"][-1]
        self.store.thread_action(FID, OWNER, dict(action="reply", tid=revised, text="Check red."))
        path = PAGE + "?tab=discussion"
        timeline = self.call(path=path).split("<aside>")[0]
        changes = self.call()
        for text, fragment in [("Keep &lt;green&gt;.", "round-1-paragraph-2"),
                               ("Check red.", "round-2-paragraph-1")]:
            article, = [a for a in re.findall(r"<article>(.*?)</article>", timeline, re.S) if text in a]
            self.assertIn(f'href="?tab=changes#{fragment}"', article)
            self.assertEqual(changes.count(f'id="{fragment}"'), 1)
        self.assertIn("General reply.", timeline)
        self.assertEqual(timeline.count("?tab=changes#"), 2)
        for value in (cid, first, kept, revised, "Old wording.", "Keep <green>"):
            self.assertNotIn(value, timeline)
        self.call(data=self.form(SENDER, "withdraw"), code=303)
        withdrawn = self.call(OWNER, path)
        self.assertNotIn("Check red.", withdrawn)
        self.assertNotIn("General reply.", withdrawn)

    def test_discussion_decisions_during_review_and_after_undo(self):
        cid = self.send()["id"]
        a, b = self.store.threads.rows[cid]["suggestions"]
        path = PAGE + "?tab=discussion"
        at = self.store.threads.rows[cid]["sent_at"]
        with patch.object(review, "now", return_value=at):
            decision = self.store.change_decide(FID, OWNER, dict(tids=[a], status="accepted",
                                                                 reason="Matches <chart>."))
            for user in (SENDER, OWNER, dict(SENDER, id="peer")):
                body = self.call(user, path).split("<aside>")[0]
                self.assertIn("Sent, waiting", body)
                self.assertIn("Elm</bdi>", body)
                self.assertIn("Round 1 · Paragraph 1", body)
                self.assertIn("<b>Accepted</b>", body)
                self.assertIn("Matches &lt;chart&gt;.", body)
                self.assertNotIn("Matches <chart>", body)
            self.store.change_undo(FID, OWNER, decision["undo"])
            self.assertNotIn("Matches", self.call(path=path))
            self.assertNotIn("<b>Accepted</b>", self.call(path=path))
            self.store.change_decide(FID, OWNER, dict(tids=[a], status="accepted"))
            self.store.change_decide(FID, OWNER, dict(tids=[b], status="rejected", reason="No source."))
        body = self.call(path=path).split("<section><div>")[1].split("<aside>")[0]
        words = ["Round 1 · Sent", "Paragraph 1", "<b>Accepted</b>", "Paragraph 2",
                 "<b>Not accepted</b>", "No source.", "Accepted in part · 1 of 2"]
        positions = [body.index(word) for word in words]
        self.assertEqual(positions, sorted(positions))

    def test_discussion_decision_privacy_and_switch(self):
        cid = self.send()["id"]
        tid = self.store.threads.rows[cid]["suggestions"][0]
        self.store.thread_action(FID, OWNER, dict(action="reply", tid=tid, text="Private reply."))
        self.store.change_decide(FID, OWNER, dict(tids=[tid], status="rejected", reason="Private decision."))
        path = PAGE + "?tab=discussion"
        self.call(dict(SENDER, revoked=True), path, code=404)
        self.flags["public_copies"] = True
        self.copy.update(visibility="public", public_head=self.copy["head"])
        for page in (self.call(None, path), self.call(None), self.call(dict(OWNER, revoked=True), path)):
            for word in ("Private decision.", "Private reply.", "round-1-paragraph", tid):
                self.assertNotIn(word, page)
        self.flags["proposal_rounds"] = False
        self.assertNotIn("?tab=discussion", self.call())
        self.assertNotIn("Private reply.", self.call(path=path))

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
        rounds = self.call(OWNER, PAGE + "?tab=rounds")
        delta = rounds.split("What changed since round 1</summary>", 1)[1].split("</details>", 1)[0]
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
