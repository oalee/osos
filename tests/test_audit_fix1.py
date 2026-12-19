"""Offline contributor returns. Only memory databases and synthetic HTTP."""
from datetime import date
import json
import shutil
import subprocess
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlencode, urlsplit

from test_contribution_audit import ROOT, contribute_page as guide, doc, door, signup
import test_cj1216 as journeys
from say import notes, receipts, report_form, status_page
from say_fixture import request, server as say

FORM = "application/x-www-form-urlencoded"


class Receipts(signup.SignupFixture):
    def test_same_site_and_service(self):
        self.assertIs(guide.read("chipin.yml")["receipt_lookup"], False)
        for reports in (False, True):
            for lookup in (False, True):
                html = status_page.entry("en", 7, lookup=lookup, reports=reports)
                page = doc(html)
                if not reports and not lookup:
                    self.assertIn("unavailable here", page.text)
                    self.assertIsNone(page.form)
                    continue
                self.assertEqual(page.form["method"], "post")
                targets = [button.get("formaction", page.form["action"]) for button in page.form.select("button")]
                self.assertEqual(targets, ["/say?status"] * lookup + ["/edit/api/reader-reports/status"] * reports)
                for target in targets:
                    report = target.startswith("/edit/")
                    code = receipts.issue()
                    issue = doc(status_page.page("en", 7, code=code, issued=True, report=report))
                    self.assertIn("only on that preview", issue.text)
                    self.assertIn("Paper report" if report else "Notes and requests", issue.text)
                    self.assertEqual(issue.form["action"], target)
                    self.assertTrue(issue.select_one('a[href="/en/contribute/status/"]'))
                    self.assertFalse(any(code in a["href"] for a in issue.select("a")))
                    fields = dict(lang="en", code=code)
                    row = dict(state="sent", sent=date.today().isoformat())
                    if report:
                        self.store.reports = object()
                        with patch.object(report_form, "status", return_value=row) as find, \
                                patch.object(notes.meter, "pauses", return_value={"error": "2099-01-01"}):
                            result, _, body = self.b.send(target.removeprefix("/edit"), fields, prefix="/edit")
                            find.assert_called_once_with(self.store.reports, code)
                    else:
                        with patch.object(receipts, "lookup", return_value=row) as find, \
                                patch.object(say, "limited", return_value=False):
                            result, data = request(target, urlencode(fields).encode(), content_type=FORM)
                            body = data.decode()
                            self.assertEqual(find.call_args.args[1], code)
                    self.assertEqual(result, 200)
                    self.assertIn("Sent, waiting", body)

    def test_live_notes_need_lookup(self):
        cfg = dict(receipt_withdraw=True, answer_days=7, note_kinds=dict(live=["error"]))
        with patch.object(notes, "EDITOR", SimpleNamespace(read_text=lambda:'{"features":{"reader_reports":true}}')):
            self.assertFalse(notes.enabled(cfg))
            self.assertEqual(notes.enabled(dict(cfg, receipt_lookup=True)), {"error"})


if __name__ == "__main__":
    unittest.main()
