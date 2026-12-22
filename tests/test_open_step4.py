"""Step 4. In-memory HTTP, released HTML, private queues and SQLite only.

Run python3 -B tests/test_open_step4.py. The inherited Pilot cases exercise
the original sign-in, scope, redaction, limits, CSRF and paper-bar checks.
"""
from contextlib import contextmanager, nullcontext
import json
import os
from pathlib import Path
import sqlite3
import time
from types import SimpleNamespace
import unittest
from unittest.mock import mock_open, patch
from urllib.parse import urlencode

import test_err_pilot as pilot
from test_err_pilot import ANCHOR, ANSWER, FORM, ROOT, SECRET, URL, doc
import test_cjp1 as inbox
import decisions
import test_e2e_journey as e2e
from say import journeys, notes, reader_reports, receipts, status_page
from say_fixture import request, server as say

STATUS = "/say?status"
NOTE = "/say?note"
PLACE = notes.PAPER + "#" + ANCHOR
TARGET = dict(lang="en", do="error", on=PLACE)
NOTE_FORM = NOTE + "&" + urlencode(TARGET)
FORM_TYPE = "application/x-www-form-urlencoded"


class Signup(unittest.TestCase):
    fixture = e2e.Journey.fixture
    test_full_paper_and_signup = e2e.Journey.test_step4_released_paragraph_and_private_decision


class Member(pilot.Pilot):
    def lookup(self, code, status=200):
        return self.visit(self.reader, data=dict(self.fields(self.reader, "lookup"), code=code), status=status)

    def test_opening_scope(self):
        actual = json.loads((ROOT / "editor/config.json").read_text())["features"]
        self.assertIs(actual["error_pilot"], True)   # live since 2026-12-22 (decision STEP4)
        for flag in ("reader_reports", "journeys", "paper_reports", "public_discussion"):
            self.assertIs(actual[flag], False)
        cfg = notes.settings(None)
        for key in ("receipt_lookup", "receipt_withdraw", "journeys", "paper_reports"):
            self.assertIs(cfg[key], False)
        for key in ("preview", "live"):
            self.assertEqual(cfg["note_kinds"][key], [])
        self.assertFalse(say.open_kinds())
        self.assertNotIn(URL, pilot.papers.paragraph_actions(self.article, notes.PAPER.replace("/en/", "/fa/")))
        self.request(self.b, "reader-reports", status=404)
        self.send()
        before = self.queue
        self.flags["error_pilot"] = False
        self.visit(self.reader, status=404)
        self.fixes(404)
        self.assertNotIn(URL, self.reader.send("/account/")[2])
        self.assertEqual(self.queue, before)

    def test_missing_tree_and_scanner_stop_publication(self):
        self.send()
        self.fix()
        accept = dict(self.fields(self.author_browser, "accept"), answer=ANSWER)
        with patch.dict(os.environ, OSOS_NOTE_PUBLIC=""):
            self.visit(self.reader, FORM, status=503)
            self.visit(self.author_browser, data=accept, status=503)
            self.fixes(503)
        with patch.object(pilot.privacy_scan, "words", return_value=[]):
            self.visit(self.author_browser, data=accept, status=503)
        self.assertEqual(json.loads(self.queue)["status"], "sent")
        self.assertEqual(self.fixes()["fixes"], [])

    def test_paused_receipt_and_private_erasure(self):
        self.flags["profile_credits"] = True
        sent = self.send(ai="yes", model="Private model", byline="profile", source="Notebook")
        code = sent.select_one("[role=status] strong").text
        submit = dict(self.fields(self.reader, "submit", FORM), text=SECRET)
        for pause in (dict(paused_until="2099-01-01"),
                      dict(contribution_meter=True, kind_pauses={"error": "2099-01-01"})):
            with patch.object(notes, "settings", return_value=dict(answer_days=7, **pause)):
                self.visit(self.reader, FORM, status=503)
                self.visit(self.reader, data=submit, status=503)
                self.assertIn(SECRET, self.lookup(code).text)
        with patch.object(notes, "settings", return_value=dict(answer_days=7, **pause)):
            self.visit(self.reader, data=self.fields(self.reader, "withdraw"))
            self.assertIn("Withdrawn", self.lookup(code).text)
        row = json.loads(self.queue)
        self.assertFalse(set(row) & {"text", "quote", "source", "ai_model", "credit", "profile_credit"})
        self.assertEqual(row["receipt_hash"], receipts.digest(code))
        self.assertEqual(self.db.execute("SELECT kind,state,payload FROM intake").fetchall(),
                         [("error", "recorded", "{}")])

    def test_maintainer_cannot_review_own_or_blocked_paper(self):
        self.db.execute("UPDATE roles SET role='maintainer' WHERE uid=?", (self.author_id,))
        self.send()
        form = self.fields(self.author_browser, "spam")
        self.db.execute("INSERT INTO roles VALUES(?, 'First', 'author')", (self.uid,))
        self.assertNotIn("Dismiss as spam", self.visit(self.reader).text)
        self.visit(self.reader, data=dict(form, csrf=self.fields(self.reader, "lookup")["csrf"]), status=404)
        self.db.execute("INSERT INTO paper_blocks VALUES(?, 'First')", (self.author_id,))
        self.visit(self.author_browser, data=form, status=403)
        self.db.execute("DELETE FROM paper_blocks")
        self.visit(self.author_browser, data=form)
        self.assertTrue(json.loads(self.queue)["spam"])

    def test_moved_and_ambiguous_passages(self):
        self.send()
        self.fix()
        good = self.article
        form = dict(self.fields(self.author_browser, "accept"), answer=ANSWER)
        for change in (good.replace(ANCHOR, "p-other-1"),
                       good + '<span id="p-intro-1"></span>',
                       good + '<p id="p-intro-3">First year.</p>',
                       good + '<p id="p-intro-3">Corrected year.</p>'):
            with self.subTest(change=change):
                self.article = change
                self.assertNotIn("Confirm fix", self.visit(self.author_browser).text)
                self.visit(self.author_browser, data=form, status=409)
        self.article = good
        self.visit(self.author_browser, data=form)
        self.assertEqual(self.fixes()["fixes"][0]["credit"], "")
        self.article += '<p id="p-intro-3">First year.</p>'
        self.assertEqual(self.fixes()["fixes"], [])
        self.assertIn(ANSWER, self.visit(self.reader).text)

    def test_release_changes_during_review(self):
        self.send()
        self.fix()
        form = dict(self.fields(self.author_browser, "accept"), answer=ANSWER)
        self.sp["released_version"] = 4
        self.visit(self.author_browser, data=form, status=503)
        self.fixes(503)
        self.sp["released_version"] = 3

        @contextmanager
        def delayed_lock(path, write=False):
            with self.locked(path, write) as rows:
                if write:
                    self.version = self.sp["released_version"] = 4
                yield rows

        with patch.object(notes, "locked", delayed_lock):
            self.visit(self.author_browser, data=form, status=409)
        self.assertEqual(json.loads(self.queue)["status"], "sent")

    def test_interrupted_write_reconcile_both_stores(self):
        with patch.object(notes, "append_line", side_effect=OSError):
            self.send(status=503)
        self.assertFalse(self.queue)
        self.assertFalse(self.db.execute("SELECT * FROM intake").fetchall())

        def interrupted(path, line):
            self.append(path, line)
            raise OSError  # File visible, account transaction has not committed.

        with patch.object(notes, "append_line", interrupted):
            self.send(status=503)
        self.assertFalse(self.db.execute("SELECT * FROM intake").fetchall())
        self.assertEqual(json.loads(self.queue)["submitted_by"], self.uid)
        self.assertIn(SECRET, self.visit(self.reader).text)
        self.send(status=400)  # A retry cannot duplicate the orphaned report.
        self.assertEqual(len(self.queue.splitlines()), 1)
        self.visit(self.reader, data=self.fields(self.reader, "withdraw"))
        self.assertNotIn(SECRET, self.queue)

    def test_capacity_includes_terminal_rows_and_encoded_bytes(self):
        self.assertEqual(notes.QUEUE_BYTES, 32 << 20)
        self.send()
        self.visit(self.reader, data=self.fields(self.reader, "withdraw"))
        self.queue *= 499
        self.send()
        self.send(path=FORM[:-1]+"2", status=429)
        self.assertEqual(len(self.queue.splitlines()), 500)

    def test_shared_daily_quota_and_expiry(self):
        self.send()
        self.visit(self.reader, data=self.fields(self.reader, "withdraw"))
        for _ in range(4):
            self.comment(self.reader)
        self.assertIn("24 hours", self.send(status=429).text)
        self.db.execute("UPDATE accounts SET created=created-7*86400 WHERE id=?", (self.uid,))
        # Fill the older account's remaining quota across papers, including declines.
        self.db.executemany("""INSERT INTO intake(ticket,uid,project,kind,created,first,state,payload)
            VALUES(?,?,'Second','proposal',?,1,'declined','{}')""",
            [(str(i), self.uid, time.time()) for i in range(44)])
        self.send()
        self.assertIn("24 hours", self.send(path=FORM[:-1]+"2", status=429).text)
        self.db.execute("UPDATE intake SET created=created-86401 WHERE ticket='0'")
        self.send(path=FORM[:-1]+"2")


class Ordinary(unittest.TestCase):
    """Later rehearsal only. Never enable /say intake for the member pilot."""

    def setUp(self):
        queue_row = receipts.queue_row
        box = self.box = inbox.Inbox()
        self.addCleanup(box.doCleanups)
        box.setUp()
        box.flags.update(reader_reports=True)
        box.grant.update(scopes=["paper:" + reader_reports.PAPER], kinds=["error"])
        box.db.executemany("INSERT INTO recommendations VALUES('keeper',?,'Oak','accept','','')",
                           [(str(i),) for i in range(20)])
        self.settings = dict(answer_days=7, journeys=True, receipt_lookup=True, receipt_withdraw=True,
                             note_kinds=dict(live=["error"]))
        self.enterContext(patch.dict(os.environ, OSOS_NOTE_PUBLIC=str(ROOT)))
        self.enterContext(patch.dict(say.HITS, clear=True))
        self.enterContext(patch.multiple(say, SITE="live", PENDING=str(pilot.PENDING)))
        self.enterContext(patch.object(say, "chipin_value", lambda k: str(self.settings.get(k)).lower()))
        self.enterContext(patch.object(notes, "settings", return_value=self.settings))
        self.enterContext(patch.object(notes, "EDITOR", SimpleNamespace(read_text=lambda: json.dumps(box.store.cfg))))
        self.enterContext(patch.object(notes, "locked", lambda *a: nullcontext(box.rows)))
        self.enterContext(patch.object(notes, "persist", lambda p, rows, row, prior: rows.append(row)))
        self.enterContext(patch.object(receipts, "join_row", return_value=None))
        self.enterContext(patch.object(decisions.join_requests, "DEFAULT_PENDING", pilot.PENDING))
        self.article = '<p id="p-intro-1">First year.</p>'
        read, stat = Path.read_text, Path.stat
        paper = ROOT / notes.PAPER.strip("/") / "index.html"
        self.enterContext(patch.object(Path, "read_text", lambda p: self.article if p == paper else read(p)))
        self.enterContext(patch.object(Path, "stat", lambda p, **kw: SimpleNamespace(st_size=len(self.article))
                                       if p == paper else stat(p, **kw)))

        def pending(path, key, undo):
            self.assertEqual(path, pilot.PENDING)
            if key in box.answers:
                return dict(box.answers[key])
            # Use the real selection, hash and withdrawal logic. Replace only file I/O.
            raw = b"".join((json.dumps(row) + "\n").encode() for row in box.rows)
            with (patch.object(Path, "exists", lambda p: p == path),
                  patch.object(Path, "read_bytes", return_value=raw),
                  patch("builtins.open", mock_open()), patch.object(receipts.fcntl, "flock"),
                  patch.object(receipts.tempfile, "NamedTemporaryFile") as tmp,
                  patch.object(receipts.os, "replace") as replace, patch.object(Path, "unlink")):
                out = tmp.return_value.__enter__.return_value
                out.name = "/fixture/replacement"
                result = queue_row(path, key, undo)
                if replace.called:
                    box.rows[:] = list(map(json.loads, out.writelines.call_args.args[0]))
                return result

        self.enterContext(patch.object(receipts, "queue_row", pending))

    def post(self, url, fields, status=200):
        actual, body = request(url, urlencode(fields).encode(), content_type=FORM_TYPE)
        self.assertEqual(actual, status, body[:300])
        return doc(body.decode())

    def send(self, **fields):
        page = self.post(NOTE, dict(TARGET, text=SECRET, **fields), 201)
        code = page.select_one("#code")["value"]
        self.assertNotIn(code, str(self.box.rows))
        self.assertNotIn(SECRET, page.text)
        return code

    def lookup(self, code, **fields):
        page = self.post(STATUS, dict(code=code, **fields))
        self.assertNotIn(SECRET, page.text)
        return page

    def decide(self, action, actor=inbox.AUTHOR, **fields):
        self.box.at(7)
        self.box.send(action, actor, **fields)
        self.box.flush()

    def test_only_one_kind_with_all_gates(self):
        self.assertEqual(notes.enabled(self.settings), {"error"})
        for key in ("receipt_lookup", "receipt_withdraw", "answer_days"):
            with patch.dict(self.settings, {key: False}):
                self.post(NOTE, dict(TARGET, text=SECRET), 403)
        for key in ("reader_reports", "journeys"):
            with patch.dict(self.box.flags, {key: False}):
                self.assertEqual(request(NOTE_FORM)[0], 403 if key == "reader_reports" else 200)
                self.assertNotIn("ask", notes.enabled(dict(self.settings, note_kinds=dict(live=["ask"]))))
        for kind in ("wording", "ask", "check", "source", "reproduce"):
            self.post(NOTE, dict(TARGET, do=kind, text=SECRET), 403)
        for change in (dict(on="/en/papers/wlf/"), dict(on=PLACE+"9"), dict(text="privateword"),
                       dict(text="x"*2001), dict(source="/home/example")):
            self.post(NOTE, dict(dict(TARGET, text=SECRET), **change), 400)
        with patch.object(pilot.privacy_scan, "words", return_value=[]):
            self.post(NOTE, dict(TARGET, text=SECRET), 400)
        self.assertFalse(self.box.rows)

    def test_live_error_scope_and_extended_form(self):
        with patch.object(say.note_form, "Reading") as read:
            for url in ("/en/other/#p-intro-1", "/en/papers/another/#p-intro-1"):
                self.post(NOTE, dict(TARGET, on=url, text=SECRET), 400)
            read.assert_not_called()
        self.article += '<span id="p-intro-1"></span>'
        self.post(NOTE, dict(TARGET, text=SECRET), 400)
        self.assertFalse(self.box.rows)
        # A stale site-side journeys setting must not select the extended form.
        self.article = '<p id="p-intro-1">First year.</p>'
        for enabled in (False, True):
            with patch.dict(self.box.flags, journeys=enabled):
                status, page = request(NOTE_FORM)
                self.assertEqual(status, 200)
                self.assertEqual(bool(doc(page.decode()).select_one("input[type=hidden][name=do]")), enabled)

    def test_group_and_withdraw_only_one_during_pause(self):
        self.settings["journeys"] = self.box.flags["journeys"] = False
        code = self.send()
        form = doc(request(NOTE_FORM)[1].decode()).select_one("button[name=metoo]").parent
        also = self.post(NOTE, {i["name"]: i["value"] for i in form.select("[name]")}, 201)
        second = also.select_one("#code")["value"]
        self.assertNotEqual(second, code)
        first, other = self.box.rows
        self.assertEqual(first["group"], other["group"])
        self.settings.update(paused_until="2099-01-01")
        self.post(NOTE, dict(TARGET, text=SECRET), 403)
        self.assertIn(status_page.words()["en"]["status"]["unknown"],
                      self.lookup(receipts.issue(), action="withdraw").text)
        self.assertEqual(len(self.box.rows), 2)
        self.assertTrue(self.lookup(code, action="confirm").select_one("button[value=withdraw]"))
        self.assertIn(status_page.words()["en"]["status"]["withdrawn"], self.lookup(code, action="withdraw").text)
        self.assertEqual(self.box.rows, [other])
        self.assertNotIn(SECRET, str(self.box.rows))
        self.assertTrue(self.lookup(second).select_one("button[value=confirm]"))

    def test_appeal_once_with_independent_paper_reviewer(self):
        code = self.send()
        self.decide("decline", reason="off-record", note="First decision")
        page = self.lookup(code)
        self.assertIn("First decision", page.text)
        self.assertTrue(page.select_one("[value=appeal]"))
        data = dict(code=code, action="appeal", text="Please check the year")
        for flags in (self.settings, self.box.flags):
            with patch.dict(flags, journeys=False):
                self.assertFalse(self.lookup(code).select_one("[value=appeal]"))
                self.post(STATUS, data, 400)
        self.post(STATUS, data)
        self.post(STATUS, data, 400)
        self.assertEqual(decisions.present(self.box.store, inbox.AUTHOR)["total"], 0)
        with patch.dict(self.box.grant, scopes=["paper:other"]):
            self.assertEqual(decisions.present(self.box.store, inbox.MAINT)["total"], 0)
        self.decide("opinion", inbox.MAINT, note="Second decision")
        result = self.lookup(code)
        for text in ("First decision", "Second decision"):
            self.assertIn(text, result.text)
        self.assertFalse(result.select_one("[value=appeal]"))

    def test_claim_and_remove_credit(self):
        code = self.send()
        self.decide("accept", note="Year corrected")
        key = receipts.digest(code)
        claim = dict(code=code, confirm="yes")
        inbox.journey_account.handle(self.box.store, inbox.MAINT, claim)
        with self.assertRaises(PermissionError):
            inbox.journey_account.handle(self.box.store, inbox.AUTHOR, claim)
        self.assertIn("Oak", self.lookup(code).text)
        self.post(STATUS, dict(code=code, action="remove-name", text="Elm"), 400)
        self.lookup(code, action="remove-name", text="Oak")
        self.decide("remove", note=notes.PAPER)
        page = self.lookup(code)
        self.assertIn("Name removed", page.text)
        self.assertNotIn("Oak", page.text)
        self.assertNotIn(key, str(page))
        self.assertEqual(list(journeys.accepted_credits(self.box.book))[0][1], "a reader")


class PaperQueue(unittest.TestCase):
    """The same reader_reports switch also mounts the legacy editor queue."""
    def setUp(self):
        f = self.f = pilot.Pilot()
        self.addCleanup(f.doCleanups)
        f.setUp()
        f.flags.update(error_pilot=False, reader_reports=True)
        f.store.osos_root = Path("/fixture/unreleased")
        f.store.report_label = "First"
        f.article = "".join(f'<p id="p-intro-{i}">Text {i}</p>' for i in range(1, 8))
        read = Path.read_text

        def released(path, *args, **kw):
            data = read(path, *args, **kw)
            if path.name == "activity.json":
                return json.dumps(dict(json.loads(data), propose_url="/edit/"))
            return data

        self.enterContext(patch.object(Path, "read_text", released))
        connect = sqlite3.connect
        memory = "file:step4reports?mode=memory&cache=shared"
        self.db = connect(memory, uri=True)
        self.addCleanup(self.db.close)
        self.enterContext(patch.object(sqlite3, "connect", lambda _: connect(memory, uri=True)))
        with patch.object(reader_reports, "Path") as path:
            folder = path.return_value.resolve.return_value
            folder.stat.return_value.st_mode = 0o700
            folder.__truediv__.return_value.is_symlink.return_value = False
            f.store.reports = reader_reports.Queue("/fixture", "x"*32, lambda s: "blockedword" in s, enabled=True)
        self.data = dict(slug=reader_reports.PAPER, lang="en", version=2, anchor=ANCHOR,
                         problem=SECRET, evidence="Notebook", pen="Ash")

    def api(self, data=None, status=200, browser=None, suffix=""):
        return self.f.request(browser or self.f.b, "reader-reports"+suffix, data, status)

    def test_paper_report(self):
        f = self.f
        self.api(self.data, 201)
        self.api(self.data, 400)
        self.api(suffix="/inbox", browser=f.other, status=403)
        (receipt, row), = self.api(suffix="/inbox", browser=f.author_browser)
        self.assertEqual(row["problem"], SECRET)
        self.assertEqual(self.api(), {"errors": []})
        decision = dict(receipt=receipt, action="accept", text=ANSWER)
        self.api(decision, 403, f.other, "/inbox")
        self.api(dict(decision, text="blockedword"), 400, f.author_browser, "/inbox")
        self.api(decision, 200, f.author_browser, "/inbox")
        self.assertEqual(self.api(), dict(errors=[dict(summary=ANSWER, anchor=ANCHOR, version=2, pen="Ash")]))
        with patch.object(f.store, "privacy_ready", return_value=False):
            self.api(status=503)
            self.api(self.data, 503)

    def test_plain_receipt(self):
        url = "/api/reader-reports/form"
        fields = dict(lang="en", version="2", paragraph="1", problem=SECRET, evidence="", pen="")
        page = self.f.visit(self.f.b, url, fields, 201, prefix="/edit")
        code = page.select_one("#code")["value"]
        self.assertEqual(self.db.execute("SELECT id,visitor FROM reports").fetchone(), (receipts.digest(code), None))
        self.f.store.reports.moderate(receipts.digest(code), "decline", "No change needed")
        for value in (receipts.issue(), code):
            page = self.f.visit(self.f.b, "/api/reader-reports/status", dict(lang="en", code=value), prefix="/edit")
            self.assertEqual("No change needed" in page.text, value == code)
            self.assertNotIn(SECRET, page.text)
        self.assertEqual(self.api(), {"errors": []})

    def test_pause_and_pin_apply_to_both_paper_intakes(self):
        f = self.f
        url = "/api/reader-reports/form"
        with patch.object(notes, "settings", return_value=dict(answer_days=7, paused_until="2099-01-01")):
            self.api(self.data, 503)
            f.visit(f.b, url, status=503, prefix="/edit")
        for change in ("pin", "duplicate"):
            with self.subTest(change=change):
                f.sp["released_version"] = 3 if change == "pin" else 2
                if change == "duplicate":
                    f.article += '<p id="p-intro-1">Another passage.</p>'
                self.api(self.data, 503)
                f.visit(f.b, url, status=400, prefix="/edit")
        self.assertFalse(f.store.reports.waiting())

    def test_public_tree_and_limits(self):
        with patch.dict(os.environ, OSOS_NOTE_PUBLIC="/fixture/missing"):
            self.api(self.data, 503)
        self.api(dict(self.data, version=1), 400)
        self.api(dict(self.data, slug="wlf-propaganda"), 400)
        self.api(dict(self.data, anchor="p-intro-8"), 400)
        self.api(dict(self.data, problem="blockedword"), 400)
        for i in range(1, 7):
            self.api(dict(self.data, anchor=f"p-intro-{i}"), 201 if i <= 5 else 429)
        for i in range(56):
            with patch.object(self.f.handler, "client", return_value=f"192.0.2.{i}"):
                self.api(self.data, 201 if i < 55 else 429)
        self.assertEqual(len(self.f.store.reports.waiting()), 60)
        self.db.execute("UPDATE reports SET created=0")
        self.db.executemany("INSERT INTO reports(id,created) VALUES(?,0)", [(str(i),) for i in range(440)])
        self.db.commit()
        with patch.object(self.f.handler, "client", return_value="192.0.2.90"):
            self.api(self.data, 429)


if __name__ == "__main__":
    unittest.main()
