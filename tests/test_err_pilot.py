"""Offline rehearsal. Synthetic accounts, temporary configuration and release files in memory."""
from contextlib import contextmanager
import json
import os
import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

os.environ["OSOS_PRIVACY_LISTS"] = os.devnull
from test_contribution_audit import contribute_page, doc, papers, signup, ROOT
from test_platform import Browser, PERSON, PASSWORD, auth
import test_public_copies
import decisions
import error_pilot as pilot
from say import join_requests, notes, receipts
from tools import privacy_scan

URL = pilot.ROUTE
ANCHOR = "p-intro-1"
FORM = URL + "?paragraph=" + ANCHOR
SECRET = "The figure caption has the wrong year"
ANSWER = "We corrected the year in the caption."
PENDING = Path("/fixtures/reader/pending.jsonl")


class Pilot(signup.SignupFixture):
    account = test_public_copies.Copies.account

    def setUp(self):
        super().setUp()
        self.uid, self.reader = self.account("brook")
        self.author_id, self.author_browser = self.account("birch", "author")
        _, self.other = self.account("raven")
        self.sp = self.store.proposals["spaces"]["First"]
        self.sp.update(slug=pilot.SLUG)
        self.flags = self.store.cfg["features"] = {"error_pilot": True}
        config = SimpleNamespace(read_text=lambda: json.dumps(self.store.cfg))
        self.enterContext(patch.object(notes, "EDITOR", config))
        self.enterContext(patch.object(join_requests, "DEFAULT_PENDING", PENDING))
        self.enterContext(patch.object(privacy_scan, "words", return_value=["blockedword"]))
        self.enterContext(patch.dict(os.environ, OSOS_NOTE_PUBLIC=str(ROOT)))
        self.article = '<p id="p-intro-1">First <em>year</em>.</p><p id="p-intro-2">Second year.</p>'
        self.version = 2
        read, stat = Path.read_text, Path.stat

        def content(path, *args, **kw):
            if path == ROOT / notes.PAPER.strip("/") / "index.html":
                return self.article
            if path == ROOT / "api/papers" / pilot.SLUG / "activity.json":
                return json.dumps(dict(slug=pilot.SLUG, version=dict(number=self.version),
                                       tab_urls=dict(read=notes.PAPER)))
            return read(path, *args, **kw)

        def metadata(path, *args, **kw):
            if path in (ROOT / notes.PAPER.strip("/") / "index.html", ROOT / "api/papers" / pilot.SLUG / "activity.json"):
                return SimpleNamespace(st_size=len(content(path)))
            if path == PENDING:
                return SimpleNamespace(st_size=len(self.queue))
            return stat(path, *args, **kw)

        self.enterContext(patch.object(Path, "read_text", content))
        self.enterContext(patch.object(Path, "stat", metadata))
        self.queue = ""
        self.enterContext(patch.object(notes, "locked", self.locked))
        self.enterContext(patch.object(notes, "append_line", self.append))
        self.enterContext(patch.object(notes, "replace_rows", self.replace))

    @contextmanager
    def locked(self, path, write=False):
        self.assertEqual(path, PENDING)
        yield [json.loads(line) for line in self.queue.splitlines()]

    def append(self, path, line):
        self.assertEqual(path, PENDING)
        self.queue += line

    def replace(self, path, rows):
        self.assertEqual(path, PENDING)
        self.queue = "".join(json.dumps(r) + "\n" for r in rows)

    def visit(self, browser, path=URL, data=None, status=200, **kw):
        result, headers, body = browser.send(path, data, **kw)
        self.assertEqual(result, status, body[:300])
        self.assertEqual(headers["Cache-Control"], "no-store")
        return doc(body)

    def fields(self, browser, op, path=URL):
        page = self.visit(browser, path)
        form = page.select_one(f'input[name=op][value="{op}"]').parent
        return {f["name"]: f["value"] for f in form.select('input[type="hidden"]')}

    def send(self, path=FORM, status=200, **changes):
        fields = self.fields(self.reader, "submit", path)
        return self.visit(self.reader, data={**fields, "text": SECRET, **changes}, status=status)

    def fixes(self, status=200):
        return self.request(self.b, "error-fixes", status=status)

    def fix(self):
        self.sp["released_version"] = self.version = 3
        self.article = self.article.replace("First", "Corrected")

    def test_rehearsal(self):
        links = doc(papers.paragraph_actions(self.article, notes.PAPER))
        self.assertEqual(links.select_one(".rp-note a")["href"], FORM)
        self.assertIn("Report an error", links.text)
        self.assertNotIn("/say?", str(links))
        self.assertEqual(papers.paragraph_actions(self.article, "/en/papers/wlf/"), self.article)
        status, headers, _ = self.b.send(FORM)
        self.assertEqual(status, 303)
        self.assertEqual(parse_qs(urlsplit(headers["Location"]).query)["next"], [FORM])
        self.assertEqual(self.visit(self.reader, FORM).blockquote.text, "First year.")
        self.assertIn(URL, self.reader.send("/account/")[2])
        sent = self.send(source="Book page seven", byline="yes", ai="yes", model="Model One")
        code = sent.select_one('[role="status"] strong').text
        self.assertIn("Waiting for review", sent.text)
        self.assertNotIn(code, self.queue)
        row = json.loads(self.queue)
        self.assertEqual(row["receipt_hash"], receipts.digest(code))
        self.assertEqual(row["target"], notes.PAPER + "#" + ANCHOR)
        self.assertEqual(row["submitted_by"], self.uid)
        self.assertEqual(self.fixes()["fixes"], [])
        self.assertNotIn(SECRET, self.visit(self.other).text)
        self.assertIn("Model One", self.visit(self.author_browser).text)
        self.assertNotIn("Confirm fix", self.visit(self.author_browser).text)
        lookup = dict(self.fields(self.other, "lookup"), code=code)
        self.visit(self.other, data=lookup, status=404)
        self.fix()
        accept = dict(self.fields(self.author_browser, "accept"), answer=ANSWER)
        self.visit(self.reader, data=dict(accept, csrf=self.fields(self.reader, "lookup")["csrf"]), status=404)
        self.assertEqual(self.fixes()["fixes"], [])
        self.visit(self.author_browser, data=accept)
        outcome = self.visit(self.reader, data=dict(self.fields(self.reader, "lookup"), code=code))
        self.assertIn("Accepted", outcome.text)
        self.assertIn(ANSWER, outcome.text)
        self.assertNotIn("Withdraw report", outcome.text)
        self.assertEqual(self.fixes(), dict(version=3, fixes=[dict(anchor=ANCHOR, reported=2, version=3, answer=ANSWER, credit="Brook")]))
        self.visit(self.author_browser, data=accept, status=409)
        self.article = self.article.replace("Corrected", "Moved")
        self.assertEqual(self.fixes()["fixes"], [])

    def test_sign_in_keeps_paragraph_and_revocation_stops_submission(self):
        self.join()
        visitor = Browser(self.handler)
        status, headers, _ = visitor.send(FORM)
        self.assertEqual(status, 303)
        login = self.visit(visitor, headers["Location"]).form
        data = {field["name"]: field["value"] for field in login.select('input[type="hidden"]')}
        status, headers, _ = visitor.send(login["action"], dict(data, handle=PERSON["handle"], password=PASSWORD))
        self.assertEqual(status, 303)
        self.assertEqual(headers["Location"], FORM)
        data = dict(self.fields(visitor, "submit", FORM), text=SECRET)
        self.db.execute("DELETE FROM sessions")
        self.visit(visitor, data=data, status=403)
        self.assertFalse(self.queue)

    def test_closed_and_ineligible(self):
        # live since 2026-12-22 (decision STEP4 in docs/board/decisions-2026-12-22.md); the rest checks the off states
        self.assertIs(json.loads((ROOT / "editor/config.json").read_text())["features"]["error_pilot"], True)
        for flag in (False, 1, "true", None):
            self.flags["error_pilot"] = flag
            self.visit(self.reader, FORM, status=404)
            self.fixes(404)
            self.assertNotIn(URL, papers.paragraph_actions(self.article, notes.PAPER))
        self.flags["error_pilot"] = True
        for changes in (dict(slug="wlf-propaganda"), dict(wlf_text=True), dict(released_version=None)):
            with patch.dict(self.sp, changes):
                self.visit(self.reader, FORM, status=404)
        for labels in (self.store.blind, self.store.private):
            labels.add("First")
            self.visit(self.reader, FORM, status=404)
            labels.remove("First")
        self.db.execute("INSERT INTO paper_blocks VALUES(?, 'First')", (self.uid,))
        self.visit(self.reader, FORM, status=403)
        self.db.execute("DELETE FROM paper_blocks")
        self.db.execute("UPDATE accounts SET ai=1 WHERE id=?", (self.uid,))
        self.visit(self.reader, FORM, status=303)
        self.assertFalse(self.queue)

    def test_withdraw_during_pause_and_stale_decision(self):
        self.send()
        withdraw = self.fields(self.reader, "withdraw")
        self.visit(self.other, data=dict(withdraw, csrf=self.fields(self.other, "lookup")["csrf"]), status=404)
        self.fix()
        accept = dict(self.fields(self.author_browser, "accept"), answer=ANSWER)
        with patch.object(notes, "settings", return_value=dict(answer_days=7, paused_until="2099-01-01")):
            self.visit(self.reader, FORM, status=503)
            self.assertIn("Withdrawn", self.visit(self.reader, data=withdraw).text)
        self.assertNotIn(SECRET, self.queue)
        self.visit(self.author_browser, data=accept, status=409)
        self.assertFalse(self.fixes()["fixes"])

    def test_scope_and_private_outcomes(self):
        self.send()
        _, wrong = self.account("owl", "author")
        self.db.execute("UPDATE roles SET project='Second' WHERE uid=?", (auth.user_for_cookie(wrong.session)["id"],))
        self.assertNotIn(SECRET, self.visit(wrong).text)
        decline = dict(self.fields(self.author_browser, "decline"), answer="The original year is correct.")
        self.visit(wrong, data=dict(decline, csrf=self.fields(wrong, "lookup")["csrf"]), status=404)
        self.visit(self.author_browser, data=decline)
        self.assertIn(decline["answer"], self.visit(self.reader).text)
        self.send()
        self.visit(self.author_browser, data=self.fields(self.author_browser, "spam"))
        self.assertFalse(self.fixes()["fixes"])

    def test_stale_author_and_unsafe_answers(self):
        self.send()
        self.fix()
        fields = self.fields(self.author_browser, "accept")
        for value in (SECRET, "blockedword", "I-123", "/home/fixture", "AAAA-BBBB-CCCC", "<em>Unsafe</em>"):
            self.visit(self.author_browser, data=dict(fields, answer=value), status=400)
        with patch.dict(os.environ, OSOS_MADE_BY="ai"):
            self.visit(self.author_browser, data=dict(fields, answer=ANSWER), status=403)
        self.article += self.article
        self.visit(self.author_browser, data=dict(fields, answer=ANSWER), status=409)
        self.db.execute("DELETE FROM roles WHERE uid=?", (self.author_id,))
        self.visit(self.author_browser, data=dict(fields, answer=ANSWER), status=404)
        self.assertFalse(self.fixes()["fixes"])

    def test_intake_boundaries(self):
        form = dict(self.fields(self.reader, "submit", FORM), text=SECRET)
        self.visit(self.reader, data=form, origin="https://else.invalid", status=403)
        self.visit(self.reader, data=dict(form, csrf="bad"), status=403)
        self.send(status=400, submitted_by=self.uid)
        self.send(status=400, ai="yes")
        self.send(status=400, text="blockedword")
        self.send(status=400, website="bot")
        self.send(status=400, source="/home/example")
        self.send(status=429)
        self.assertFalse(self.queue)

    def test_shared_daily_limit_and_duplicate(self):
        self.send()
        self.send(status=400)
        for i in range(4):
            self.comment(self.reader)
        self.send(path=FORM[:-1]+"2", status=429)
        self.assertEqual(len(self.queue.splitlines()), 1)

    def test_capacity_and_release_drift(self):
        form = dict(self.fields(self.reader, "submit", FORM), text=SECRET)
        self.fix()
        self.visit(self.reader, data=form, status=409)
        self.visit(self.reader, URL+"?paragraph=p-missing-1", status=404)
        self.visit(self.reader, FORM+"&lang=fa", status=400)
        with patch.object(notes, "QUEUE_BYTES", 100):
            self.send(status=429)
        self.queue = '{"project":"open"}\n' * 500
        self.send(status=429)
        self.assertEqual(self.db.execute("SELECT count(*) FROM intake").fetchone()[0], 0)

    def test_guide_and_public_credit(self):
        guide = doc(contribute_page.page(papers.CONTRIBUTE, "en", 7, True, True))
        self.assertEqual(guide.select_one('[data-action="error"] a')["href"], notes.PAPER + "#reading")
        self.assertIn("Sign in with your account", guide.text)
        self.assertIn(URL, [a.get("href") for a in guide.select("a")])
        self.assertNotIn("/edit/api/reader-reports/form", str(guide))
        self.send()
        self.fix()
        self.visit(self.author_browser, data=dict(self.fields(self.author_browser, "accept"), answer=ANSWER))
        self.assertEqual(self.fixes()["fixes"][0]["credit"], "")
        self.assertNotIn("Brook", json.dumps(self.fixes()))
        with patch.object(privacy_scan, "words", return_value=[]):
            self.fixes(503)
            self.send(status=503)

    @unittest.skipUnless(shutil.which("node"), "Node required for paper bar")
    def test_reader_rendering(self):
        links = doc(papers.paragraph_actions(self.article, notes.PAPER)).select_one(".rp-note")
        self.assertEqual(links["id"], "report-" + ANCHOR)
        labels = {key: links["data-" + key] for key in ("fix", "thanks", "reader")}
        self.send(byline="yes")
        self.fix()
        self.visit(self.author_browser, data=dict(self.fields(self.author_browser, "accept"), answer=ANSWER))
        subprocess.run(["node", ROOT / "tests/err_pilot.mjs"], check=True,
                       input=json.dumps(dict(feed=self.fixes(), labels=labels)), text=True)

    def test_unavailable_scanner_and_test_account(self):
        with patch.object(privacy_scan, "words", return_value=[]):
            self.send(status=503)
        self.db.execute("UPDATE accounts SET test=1 WHERE id=?", (self.uid,))
        self.send(byline="yes")
        self.assertIn("Test account", self.visit(self.author_browser).text)
        self.fix()
        self.visit(self.author_browser, data=dict(self.fields(self.author_browser, "accept"), answer=ANSWER))
        self.assertFalse(self.fixes()["fixes"])

    def test_site_rate_limit(self):
        fields = dict(self.fields(self.reader, "submit", FORM), text=SECRET, website="bot")
        for i in range(61):
            with patch.object(self.handler, "client", return_value=f"192.0.2.{i}"):
                self.visit(self.reader, data=fields, status=400 if i < 60 else 429)
        self.assertFalse(self.queue)

    def test_generic_queue_cannot_claim_group_or_review(self):
        self.send()
        row = json.loads(self.queue)
        self.assertFalse(notes.matches([row], "error", row["target"]))
        with patch.object(decisions, "queue", return_value=self.fake_queue(row)):
            self.assertEqual(list(decisions.queue_rows()), [])
        from unittest.mock import mock_open
        with (patch.object(Path, "read_bytes", return_value=self.queue.encode()),
              patch("builtins.open", mock_open()), patch.object(receipts.fcntl, "flock"),
              patch.object(Path, "exists", side_effect=[True, False, True])):
            self.assertIsNone(receipts.queue_row(PENDING, row["receipt_hash"], True))

    @contextmanager
    def fake_queue(self, row):
        yield [row], None


if __name__ == "__main__":
    unittest.main()
