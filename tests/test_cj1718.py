"""Offline release boundaries for J9 and J16. No private files, DB or listener."""
from contextlib import contextmanager
from email.message import Message
from io import BytesIO
import json
import os
from pathlib import Path
import re
import sqlite3
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from urllib.parse import urlencode, urlparse

from test_fp0304 import ROOT, server
import account_ui
import auth
import report_panel
import paper_results
import paper_versions
import report_pages
from say import journeys, notes, paper_reports as reports, receipts, server as say
from say_fixture import request
from tools import privacy_scan

SLUG = "sample"
PLACE = "/en/papers/sample/results/#p-estimate"
CHANGE = "/en/papers/sample/versions/v3/"
RECIPE = dict(statement="The estimate is twelve.", tier="public aggregate",
              code="/en/projects/sample/", command="run estimate", expected="12", duration="2 min")
SHEET = dict(slug=SLUG, version="2", revision="0", op="send", credit="named",
             summary="A comparison of two estimates", mark0="partly", note0="Small study",
             comments="3 Give the sample size\n7 Explain the method", mind="Larger replication")
RUN = dict(verdict="different", environment="Python 3.11", difference="Private deviation",
           output="10.02", pen="Red Maple")


def person(uid, role):
    return auth.PersonSession(id=uid, role=role, roles={"Paper":role}, name="Silver Ash", account="ash")


class Reports(unittest.TestCase):
    def setUp(self):
        self.store = SimpleNamespace(
            cfg=dict(features=dict(inbox=True, inbox_invited=True, journeys=True, paper_reports=True)),
            review_papers={"Paper":dict(slug=SLUG, doc="paper.md")}, projects={}, private=set(), blind=set(),
            roots={"Paper":Path("/fixture")}, can_open=lambda *_: True, hidden_for=lambda *_: False)
        self.reviewer, self.author = person("private-reviewer", "reviewer"), person("private-author", "author")
        self.catalog = {SLUG:dict(public=True, versions={"2":["The estimate is reliable"]},
                                  results={"estimate":dict(RECIPE)})}
        self.snapshot = {}
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        journeys.initialize(self.db)
        reports.schema(self.db)

        @contextmanager
        def ledger(_):
            with self.db:
                yield self.db

        for mock in (patch.object(journeys, "ledger", ledger),
                     patch.object(privacy_scan, "words", return_value=["fixturesecret"]),
                     patch.object(reports, "load", side_effect=lambda name:
                                  self.catalog if name == "OSOS_REPORT_CATALOG" else self.snapshot),
                     patch.object(say, "limited", return_value=False),
                     patch.object(say, "chipin_value", return_value="true"),
                     patch.object(say, "answer_days", return_value=7),
                     patch.object(notes, "settings", return_value=dict(answer_days=7, journeys=True)),
                     patch.object(notes, "enabled", return_value={"reproduce"}),
                     patch.object(receipts, "lookup", return_value=receipts.UNKNOWN),
                     patch.object(report_pages, "live_kinds", return_value={"reproduce"}),
                     patch.dict(os.environ, OSOS_NOTE_PUBLIC="/fixture")):
            mock.start()
            self.addCleanup(mock.stop)

    def act(self, user, **args):
        report_panel.handle(self.store, user, args)

    def panel(self, user):
        return report_panel.panel(self.store, user, lambda _, fields, button, extra="": fields+button+extra)

    def respond(self, op="approve", **updates):
        row = self.db.execute("SELECT * FROM sheets").fetchone()
        fields = dict(slug=SLUG, version="2", owner=self.reviewer["id"], revision=row["revision"], op=op)
        self.act(self.author, **(fields | updates))

    def resolve(self):
        for i in range(5):
            self.respond("answer", index=i, action="changed" if i == 1 else "unchanged",
                         value=CHANGE if i == 1 else "The estimate holds")

    def test_no_partial_or_stale_approval(self):
        self.act(self.reviewer, **dict(SHEET, op="save", mind=""))
        self.assertIn("Small study", self.panel(self.reviewer))
        self.assertNotIn("Small study", self.panel(self.author))
        self.assertNotIn("Small study", self.panel(person("other", "reviewer")))
        with self.assertRaises(ValueError):
            self.respond()
        self.act(self.reviewer, **dict(SHEET, revision=1))
        self.assertEqual(report_panel.waiting(self.store, self.author)["reviews"], 1)
        for value in ("", "https://example.org", "/en/papers/other/changes/1/", "/home/name/file"):
            with self.assertRaises(ValueError):
                self.respond("answer", index=0, action="changed", value=value)
        with self.assertRaises(ValueError):
            self.respond("answer", index=0, action="unchanged", value=" ")
        self.respond("answer", index=0, action="unchanged", value="Good evidence")
        with self.assertRaises(ValueError):
            self.respond()
        self.assertEqual(reports.projection(self.db), {})
        self.resolve()
        self.assertIn("Approve this report", self.panel(self.author))
        self.assertIn("Changed · 1", self.panel(self.reviewer))
        self.act(self.reviewer, slug=SLUG, version=2, revision=8, op="credit", credit="unnamed")
        with self.assertRaises(ValueError):
            self.respond(revision=8)
        self.respond()
        with self.assertRaises(ValueError):
            self.act(self.reviewer, slug=SLUG, version=2, revision=10, op="credit", credit="named")
        self.assertNotIn("Silver Ash", json.dumps(reports.projection(self.db)))

    def test_credit_variants_on_exact_version(self):
        for mode in ("named", "unnamed", "count"):
            with self.subTest(mode=mode):
                self.db.execute("DELETE FROM sheets")
                self.act(self.reviewer, **dict(SHEET, credit=mode))
                self.resolve()
                self.respond()
                self.snapshot = reports.projection(self.db)
                published = json.dumps(self.snapshot)
                self.assertNotIn("private-", published)
                self.assertNotIn("/fixture", published)
                self.assertEqual("Silver Ash" in published, mode == "named")
                self.assertEqual("Small study" in published, mode != "count")
                self.assertEqual(report_pages.reviews(SLUG, 1), "")
                version = dict(number=2, day="2026-12-19", title="Example", author="Writer")
                html = paper_versions.versions_page(SLUG, "Example", [version], "")
                self.assertIn(dict(named="Silver Ash", unnamed="unnamed reviewer",
                                   count="Reviewed by one person")[mode], html)
                for detail in ("Small study", "The estimate holds", CHANGE, "Explain the method"):
                    self.assertEqual(detail in html, mode != "count")

    def test_wlf_and_blind_even_with_stale_approval(self):
        self.act(self.reviewer, **SHEET)
        self.resolve()
        self.respond()
        wlf = "wlf-propaganda"
        self.catalog[wlf] = self.catalog[SLUG]
        self.snapshot = {wlf:reports.projection(self.db)[SLUG]}
        self.db.execute("UPDATE sheets SET slug=?", (wlf,))
        self.assertEqual(reports.projection(self.db), {})
        self.assertEqual(report_pages.reviews(wlf, 2), "")
        self.assertEqual(report_pages.result(wlf, RECIPE["statement"]), "")
        self.store.blind.add("Paper")
        self.assertEqual(self.panel(self.reviewer), "")
        self.store.blind.clear()
        self.store.review_papers["Paper"]["slug"] = wlf
        self.assertEqual(self.panel(self.author), "")
        with self.assertRaises(PermissionError):
            self.act(self.reviewer, **dict(SHEET, slug=wlf))

    def test_human_grants_and_disabled(self):
        for flag in ("paper_reports", "journeys", "inbox"):
            with patch.dict(self.store.cfg["features"], {flag:False}):
                self.assertEqual(self.panel(self.reviewer), "")
        for user in (dict(self.reviewer), auth.PersonSession(self.reviewer, ai=True),
                     auth.PersonSession(self.reviewer, blocked_papers=["Paper"]),
                     person("other", "maintainer"), person("guest", "reader")):
            with self.assertRaises(PermissionError):
                self.act(user, **SHEET)
        with self.assertRaises(ValueError):
            self.act(self.reviewer, **dict(SHEET, summary="I-123"))

    def test_csrf_account_submission(self):
        def post(csrf):
            nonce, session = "n"*43, "fixture"
            headers = Message()
            data = urlencode(dict(SHEET, csrf=csrf)).encode()
            headers["Host"], headers["Origin"] = "fixture.test", "https://fixture.test"
            headers["Content-Type"] = "application/x-www-form-urlencoded"
            headers["Content-Length"] = str(len(data))
            headers["Cookie"] = f"{account_ui.CSRF}={nonce}; {account_ui.SESSION}={session}"
            req = SimpleNamespace(command="POST", headers=headers, rfile=BytesIO(data), send=lambda code,*_: code,
                              member_budget=lambda *_: None)
            with (patch.object(account_ui.accounts, "enabled", return_value=True),
                  patch.object(auth, "user_for_cookie", return_value=self.reviewer)):
                return account_ui.page(req, urlparse("/account/reports/"), self.store, server.Api)
        self.assertEqual(post("invalid"), 403)
        self.assertEqual(post(account_ui.csrf("n"*43, "fixture", "reports")), 303)
        self.assertIn("Small study", self.panel(self.author))

    def post(self, **changes):
        return request("/say?note", urlencode(dict(RUN, do="reproduce", on=PLACE) | changes).encode(),
                       content_type="application/x-www-form-urlencoded")

    def submit(self, **fields):
        code, body = self.post(**fields)
        self.assertEqual(code, 201, body[-600:])
        receipt = re.search(rb'<strong dir="ltr">([^<]+)</strong>', body)[1].decode()
        return receipt, body.decode()

    def status(self, code, action="show"):
        status, body = request("/say?status", urlencode(dict(code=code, action=action)).encode(),
                               content_type="application/x-www-form-urlencoded")
        self.assertEqual(status, 200)
        return body.decode()

    def decide(self, code, **fields):
        self.act(self.author, op="result", receipt=receipts.digest(code), slug=SLUG, **fields)

    def test_different_to_author_error(self):
        code, form = request("/say?note&" + urlencode(dict(do="reproduce", on=PLACE)))
        self.assertEqual(code, 200)
        for label in ("run estimate", "2 min", "12", "Public aggregate", "Different result"):
            self.assertIn(label.encode(), form)
        code, body = self.submit()
        self.assertLess(body.index("Thank you for reporting"), body.index(code))
        self.assertNotIn(code, str(tuple(self.db.execute("SELECT * FROM reproductions").fetchone())))
        self.assertIn("Private deviation", self.panel(self.author))
        self.assertNotIn("Private deviation", self.panel(self.reviewer))
        self.assertEqual(reports.projection(self.db), {})
        for summary in ("", RUN["difference"], "See /home/operator/data", "I-123"):
            with self.assertRaises(ValueError):
                self.decide(code, summary=summary)
        public = "The estimate differs after rounding."
        self.decide(code, summary=public)
        self.assertIn(public, self.status(code))
        self.snapshot = reports.projection(self.db)
        data = dict(slug=SLUG, findings=[], claims=[dict(statement=RECIPE["statement"], source="Study")])
        _, html = paper_results.render(data, dict(url="/en/papers/sample/", title="Sample"), False)
        self.assertIn("Open error", html)
        self.assertIn(public, html)
        self.assertIn("Reproduce this", html)
        for private in [code, receipts.digest(code), "private-author", *list(RUN.values())[1:]]:
            self.assertNotIn(private, html + json.dumps(self.snapshot))
        with self.assertRaises(ValueError):
            self.decide(code, summary="Replace by mistake")

    def test_account_rows_refused_before_storage(self):
        for field in ("environment", "output", "difference", "pen"):
            for row in ("account_id,score\n123,7", "user: A", "Alice\t12", "123456789",
                        "screen_name=Elm", "Alice|3", "Alice 42", "Alice 1 Bob 2", "@Elm", '{"id":7}', "fixturesecret"):
                with self.subTest(field=field, row=row):
                    self.assertEqual(self.post(**{field:row})[0], 400)
        for data in (dict(rows="sample"), dict(verdict="decline"), dict(output=""),
                     dict(on="/en/papers/wlf-propaganda/results/#p-estimate")):
            self.assertEqual(self.post(**data)[0], 400)
        self.catalog[SLUG]["results"]["estimate"]["tier"] = "private"
        self.assertEqual(self.post()[0], 400)
        self.assertEqual(self.db.execute("SELECT count(*) FROM reproductions").fetchone()[0], 0)

    def test_stale_snapshot_and_missing_answers(self):
        code, _ = self.submit()
        self.decide(code, summary="The estimate differs after rounding.")
        self.act(self.reviewer, **SHEET)
        self.resolve()
        self.respond()
        self.snapshot = reports.projection(self.db)
        self.catalog[SLUG]["results"]["estimate"]["statement"] = "New estimate."
        with self.assertRaises(ValueError):
            report_pages.result(SLUG, "New estimate.")
        del self.snapshot[SLUG]["versions"]["2"][0]["points"][1]["answer"]
        with self.assertRaises(KeyError):
            report_pages.reviews(SLUG, 2)

    def test_same_cannot_run_and_withdraw(self):
        code, _ = self.submit(verdict="same", environment="Python 3", output="a"*64, difference="")
        self.decide(code)
        failed, _ = self.submit(verdict="failed", output="")
        self.decide(failed)
        self.assertIn("Task to fix", self.panel(self.author))
        self.assertIn("Task to fix", self.status(failed))
        self.snapshot = reports.projection(self.db)
        html = report_pages.result(SLUG, RECIPE["statement"])
        self.assertIn("Reproduced by <bdi>Red Maple", html)
        self.assertIn("Confirmed reproductions · 1", html)
        self.assertNotIn("Private deviation", html)
        waiting, _ = self.submit()
        self.status(waiting, "withdraw")
        self.assertIsNone(reports.status(self.db, receipts.digest(waiting)))


class Defaults(unittest.TestCase):
    def test_opt_in_only(self):
        self.assertIs(json.loads(notes.EDITOR.read_text())["features"]["paper_reports"], False)
        self.assertIs(notes.settings(None)["paper_reports"], False)
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(reports.catalog(), {})
            self.assertFalse(reports.review_open())
            self.assertEqual(report_pages.reviews(SLUG, 2), "")
            self.assertEqual(report_pages.result(SLUG, RECIPE["statement"]), "")
        settings = dict(answer_days=7, journeys=True, paper_reports=True,
                        receipt_withdraw=True, receipt_lookup=True, note_kinds={"live":["reproduce"]})
        flags = dict(reader_reports=True, journeys=True, paper_reports=True)
        for key in ("reader_reports", "journeys", "paper_reports", None):
            with patch.object(Path, "read_text", return_value=json.dumps(
                    dict(features=flags if not key else flags | {key:False}))):
                self.assertEqual(notes.enabled(settings), set() if key else {"reproduce"})


if __name__ == "__main__":
    unittest.main()
