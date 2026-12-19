"""Supervised draft acceptance tests. HTTP, accounts, ledger and queue stay in memory."""
from contextlib import contextmanager, nullcontext
from html import unescape
from io import BytesIO
import json
import os
import re
import sqlite3
import unittest
from unittest.mock import patch

from test_open_signup import SignupFixture, ROOT, auth, server
from say_fixture import request
import account_ui
import assistant_drafts as drafts
import contributions
import decisions
import report_panel
from say import journeys, notes, receipts, server as say
from tools import privacy_scan

TARGET = "/en/papers/first/#p-example"
API = "/api/agent/draft"
ACCOUNT = "/account/assistant/"
DRAFT = dict(kind="unclear", text="What is the sample size?")
AUTHOR = auth.PersonSession(id="editor", account="elm", name="Elm", role="author", roots=["*"],
                            roles={"*":"author"})


def fields(html):
    return {k:unescape(v) for k,v in re.findall(r'<input type="hidden" name="([^"]+)" value="([^"]*)"', html)}


class Assistant(SignupFixture):
    def setUp(self):
        super().setUp()
        self.rows = []
        self.book = sqlite3.connect(":memory:")
        self.addCleanup(self.book.close)
        journeys.initialize(self.book)
        self.store.secret = "fixture"
        self.store.cfg.update(assistant_kinds=list(drafts.FIELDS), journey_targets={TARGET:{}})
        self.flags = self.store.cfg["features"]
        self.flags.update(inbox=True, inbox_decisions=True, journeys=True, reader_reports=True, assistant_drafts=True)
        self.parts = {"p-example":"The estimate is twelve."}
        for mock in (
            patch.dict(os.environ, OSOS_NOTE_PUBLIC="/fixture"),
            patch.object(say, "limited", return_value=False),
            patch.object(journeys, "ledger", self.ledger),
            patch.object(notes, "locked", side_effect=lambda *a:nullcontext(self.rows)),
            patch.object(notes, "persist", side_effect=lambda path,rows,row,prior:rows.append(row)),
            patch.object(receipts, "queue_row", side_effect=self.receipt),
            patch.object(privacy_scan, "words", return_value=["privateword"]),
            patch.object(notes, "settings", return_value=dict(journeys=True, answer_days=7)),
            patch.object(notes, "enabled", return_value=set(drafts.FIELDS)),
            patch.object(drafts.note_form, "Reading", return_value=self),
            patch.object(decisions, "journal", return_value=nullcontext(None)),
            patch.object(decisions, "queue", side_effect=lambda:nullcontext((self.rows, None))),
            patch.object(decisions.inbox, "project", side_effect=lambda *a, **k:dict(waiting=[], yours=[], errors=[])),
        ):
            self.enterContext(mock)
        self.owner = self.join()

    @contextmanager
    def ledger(self, pending):
        with self.book:
            self.book.execute("BEGIN IMMEDIATE")
            yield self.book

    def receipt(self, path, key, undo):
        if any(row["receipt_hash"] == key for row in self.rows):
            return dict(state="sent", kind="unclear", sent="2026-12-19")

    def agent(self, token, data=DRAFT, path=API, cookie="", handler=None):
        body = json.dumps(data).encode()
        h = handler or self.handler
        req = h.__new__(h)
        headers = (f"POST {path} HTTP/1.0\r\nHost: test.invalid\r\nAuthorization: Bearer {token}\r\n"
                   f"Content-Type: application/json\r\nContent-Length: {len(body)}\r\n")
        if cookie:
            headers += f"Cookie: {account_ui.SESSION}={cookie}\r\n"
        req.rfile, req.wfile = BytesIO((headers + "\r\n").encode() + body), BytesIO()
        req.client_address = ("127.0.0.1", 1)
        req.handle_one_request()
        return int(req.wfile.getvalue().split()[1])

    def page(self, browser=None):
        status, _, page = (browser or self.b).send("/account/")
        self.assertEqual(status, 200)
        return page

    def post(self, browser=None, **data):
        browser = browser or self.b
        if not browser.jar.get(account_ui.CSRF):
            self.page(browser)
        data.setdefault("csrf", account_ui.csrf(browser.jar[account_ui.CSRF], browser.session, "assistant"))
        return browser.send(ACCOUNT, data)

    def issue(self, browser=None, model="Example model"):
        status, headers, page = self.post(browser, op="issue", model=model, target=TARGET)
        self.assertEqual(status, 200, page)
        self.assertEqual(headers["Cache-Control"], "no-store")
        return re.search(r'<code dir="ltr">(assistant\.[^<]+)</code>', page)[1]

    def review(self, text="Please explain this estimate."):
        page = self.page()
        form = next(f for f in page.split("<form") if 'value="review"' in f)
        values = fields(form.partition("</form>")[0])
        status, _, html = self.post(**values, text=text)
        self.assertEqual(status, 200, html)
        self.assertIn("I have read this and I stand behind it", html)
        self.assertIn("Paper Reader", html)
        return dict(fields(html), confirm="yes")

    def inbox(self):
        return decisions.present(self.store, AUTHOR)["waiting"]

    def test_only_confirmed_edit_enters_inbox_and_is_claimed(self):
        token = self.issue()
        self.assertIsNone(auth.user_for_cookie(token))
        self.assertNotIn(token, str(list(self.book.iterdump())))
        self.assertEqual(self.agent(token), 201)
        page = self.page()
        self.assertIn(DRAFT["text"], page)
        self.assertNotIn(token, page)
        self.assertEqual(self.inbox(), [])
        reviewed = self.review()
        self.assertEqual(self.inbox(), [])
        for change in (dict(confirm=""), dict(text="Changed text"), dict(ref="different"),
                       dict(csrf="bad"), dict(ai="no"), dict(proof="")):
            self.assertIn(self.post(**(reviewed | change))[0], (400,403))
        with patch.dict(self.parts, {"p-example":"changed"}):
            self.assertEqual(self.post(**reviewed)[0], 400)
        self.assertEqual(self.rows, [])
        self.assertEqual(self.post(**reviewed)[0], 303)
        self.assertEqual(self.post(**reviewed)[0], 400)
        self.assertNotIn(DRAFT["text"], self.page())
        row, = self.rows
        self.assertTrue(row["ai"])
        self.assertEqual(row["uid"], self.owner["id"])
        self.assertEqual(row["text"], reviewed["text"])
        self.assertEqual(self.book.execute("SELECT uid FROM claims WHERE key=?",
                                         (row["receipt_hash"],)).fetchone()[0], self.owner["id"])
        group, = self.inbox()
        self.assertEqual(group["ai"], 1)
        detail, = decisions.present(self.store, AUTHOR, group["group"])["items"]
        self.assertEqual((detail["ai_model"], detail["credit"]), ("Example model", "Paper Reader"))
        self.assertNotIn(self.owner["id"], json.dumps(detail))

    def test_no_authority_even_if_mixed_with_person_cookie(self):
        token = self.issue()
        for path in (ACCOUNT, "/account/reports/", "/account/inbox/", "/api/decide", "/api/changedecide",
                     "/api/inbox/decide", "/api/join/inbox", "/account/propose/", API):
            self.assertEqual(self.agent(token, path=path, cookie=self.b.session), 403)
        for action in ("reason", "review", "moderate", "metoo", "send", "check"):
            self.assertEqual(self.agent(token, dict(DRAFT, kind=action)), 403)
            self.assertEqual(self.agent(token, dict(kind=action), "/say", handler=say.H), 403)
        for key in ("op", "uid", "model", "confirm", "author", "target", "role", "ai", "project"):
            self.assertEqual(self.agent(token, dict(DRAFT, **{key:"fake"})), 403)
        self.assertEqual(self.rows, [])

    def test_limits_across_tokens_even_after_discard_and_revocation(self):
        first, second = self.issue(), self.issue(model="Second model")
        self.assertEqual(self.agent(first), 201)
        ref = self.book.execute("SELECT ref FROM assistant_drafts").fetchone()[0]
        self.assertEqual(self.post(op="discard", ref=ref)[0], 303)
        for _ in range(drafts.DAILY-1):
            self.assertEqual(self.agent(second), 201)
        for token in (first, second, self.issue()):
            self.assertEqual(self.agent(token), 429)
        other = self.author()
        self.assertEqual(self.agent(self.issue(other)), 201)
        self.assertEqual(self.rows, [])

    def test_isolation_pause_expiry_and_revoke(self):
        first, second = self.issue(), self.issue()
        self.assertEqual(self.agent(first), 201)
        other = self.author()
        self.assertNotIn(DRAFT["text"], self.page(other))
        reviewed = self.review()
        reviewed.pop("csrf")
        self.assertEqual(self.post(other, **reviewed)[0], 400)
        ref = self.book.execute("SELECT ref FROM assistant_keys WHERE digest=?", (auth.h(first),)).fetchone()[0]
        self.assertEqual(self.post(other, op="revoke", ref=ref)[0], 400)
        self.assertEqual(self.post(op="revoke", ref=ref)[0], 303)
        self.assertEqual(self.agent(first), 403)
        with patch.dict(self.store.cfg, assistant_kinds=["error"]):
            self.assertEqual(self.agent(second), 403)
            self.assertEqual(self.post(**reviewed)[0], 400)
        self.book.execute("UPDATE assistant_keys SET created=0")
        self.book.commit()
        self.assertEqual(self.agent(second), 403)
        self.db.execute("UPDATE accounts SET ai=1 WHERE id=?", (self.owner["id"],))
        self.assertEqual(self.post(**reviewed)[0], 400)
        self.assertFalse(self.rows)

    def test_ai_cannot_review_give_reason_or_moderate(self):
        self.flags.update(paper_reports=True, inbox_invited=True)
        for mark in (dict(ai=True), dict(flags={"ai":True}), dict(role="agent"), dict(role="ai"), dict(made_by="ai")):
            actor = auth.PersonSession(AUTHOR, **mark)
            self.assertFalse(report_panel.grants(self.store, actor))
            with self.assertRaises(PermissionError):
                report_panel.handle(self.store, actor, dict(slug="first", op="send"))
            with self.assertRaises(PermissionError):
                decisions.submit(self.store, actor, dict(action="decline", reason="No"), self.b.session)
            with self.assertRaises(server.Api):
                contributions.decision(self.store, actor, dict(operation="block", project="*", reason="No"),
                                       server.Api, self.b.session)
            self.assertFalse(drafts.eligible(actor))
            for kind in ("reason", "metoo", "answer"):
                body = dict(project="open", kind=kind, part="example", text="Some reason", **mark)
                self.assertEqual(request("/say", json.dumps(body).encode())[0], 403)

    def test_profile_mark_cannot_be_overwritten_by_grants(self):
        token = self.issue()
        self.db.execute("""UPDATE grants SET profile=json_set(profile,'$.role','agent') WHERE uid=?""",
                        (self.owner["id"],))
        self.assertIsNone(auth.user_for_cookie(self.b.session))
        self.assertEqual(self.agent(token), 403)

    def test_send_limit_survives_rotation_and_next_day_drafts(self):
        first, second = self.issue(), self.issue(model="Second model")
        with patch.object(drafts, "DAILY", 1):
            self.assertEqual(self.agent(first), 201)
            self.book.execute("UPDATE assistant_drafts SET created=created-90000")
            self.book.commit()
            self.assertEqual(self.agent(second), 201)
            self.assertEqual(self.post(**self.review())[0], 303)
            self.assertEqual(self.post(**self.review())[0], 429)
            self.assertEqual(len(self.rows), 1)
            self.assertEqual(self.rows[0]["ai_model"], "Example model")

    def test_interrupted_receipt_claim_does_not_duplicate_on_retry(self):
        self.assertEqual(self.agent(self.issue()), 201)
        reviewed = self.review()
        with patch.object(journeys, "claim", side_effect=sqlite3.OperationalError):
            self.assertEqual(self.post(**reviewed)[0], 400)
        self.assertEqual(len(self.rows), 1)
        self.assertEqual(self.post(**reviewed)[0], 303)
        self.assertEqual(len(self.rows), 1)
        self.assertEqual(self.book.execute("SELECT count(*) FROM claims").fetchone()[0], 1)

    def test_supported_notes_and_stale_review(self):
        token = self.issue()
        for data in (dict(kind="error", text="Please double check."),
                     dict(kind="source", text="A sentence", source="Book", location="p5", relation="detail"),
                     dict(kind="wording", old="twelve", text="eleven"), dict(kind="fault", text="No link")):
            self.assertEqual(self.agent(token, data), 201)
        self.assertEqual(self.agent(token, dict(kind="wording", old="stale text", text="new text")), 403)
        form = self.review()
        with patch.object(drafts.time, "time", return_value=int(form["until"])+1):
            self.assertEqual(self.post(**form)[0], 400)
        self.assertEqual(self.rows, [])
        self.assertEqual(self.agent(token, dict(kind="source", text="Missing source")), 403)


    def test_off_and_no_private_or_isolated_targets(self):
        cfg = json.loads((ROOT / "editor/config.json").read_text())
        self.assertFalse(cfg["features"]["assistant_drafts"])
        self.assertEqual(cfg["assistant_kinds"], [])
        token = self.issue()
        with patch.dict(self.flags, assistant_drafts=False):
            self.assertNotIn("Drafts from my assistant", self.page())
            self.assertEqual(self.agent(token), 404)
            self.assertEqual(self.post(op="issue", model="model", target=TARGET)[0], 404)
        for target in ("/en/papers/wlf/#p-example", "/en/papers/blind/#p-example",
                       "/en/papers/private/#p-example", "/account/", "https://example.org/"):
            with patch.dict(self.store.cfg["journey_targets"], {target:{}}):
                self.assertEqual(self.post(op="issue", model="model", target=target)[0], 400)
        self.assertEqual(self.post(op="issue", model=" ", target=TARGET)[0], 400)
        self.assertEqual(self.agent(token, dict(DRAFT, text="privateword")), 403)


if __name__ == "__main__":
    unittest.main()
