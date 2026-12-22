"""CJ-14 developer task reservations through the offline account handler."""
import os
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from bs4 import BeautifulSoup
from test_fp1011 import AccountFixture, Browser
import code_tasks as claims
from tools import tasks

SLUG = "test-an-alert-when-a-backup-is-missing"
URL = claims.ROUTE + "?task=" + SLUG


class Reservations(AccountFixture):
    def setUp(self):
        super().setUp()
        self.other = self.browser("birch")
        self.enterContext(patch.dict(os.environ, OSOS_MADE_BY="person"))

    def page(self, browser):
        status, headers, body = browser.send(URL)
        self.assertEqual(status, 200, body[:200])
        self.assertEqual(headers["Cache-Control"], "no-store")
        return BeautifulSoup(body, "html.parser")

    def fields(self, browser, op="take"):
        page = self.page(browser)
        form = page.select_one(f'input[name=op][value={op}]').parent
        self.assertEqual(form["action"], claims.ROUTE)
        return {x["name"]: x["value"] for x in form.select("input")}

    def post(self, browser, op="take"):
        status, headers, _ = browser.send(claims.ROUTE, self.fields(browser, op))
        self.assertEqual(status, 303)
        self.assertEqual(headers["Location"], URL)

    def test_two_people_take_the_same_task_only_one_wins(self):
        stale = self.fields(self.other)
        self.post(self.b)
        self.assertEqual(self.other.send(claims.ROUTE, stale)[0], 409)
        for op in ("renew", "release"):
            self.assertEqual(self.other.send(claims.ROUTE, dict(stale, op=op))[0], 409)
        busy = self.page(self.other)
        self.assertFalse(busy.select("form"))
        self.assertIn("Someone is working", busy.text)
        self.assertNotIn("sky", str(busy).lower())
        self.assertIn("Prepare a patch", self.page(self.b).text)
        self.post(self.b, "release")
        self.post(self.other)

    def test_fourteen_quiet_days_reads_do_not_extend(self):
        # Keep browser sessions current while advancing only the reservation clock.
        self.db.execute("UPDATE sessions SET expires=expires+60*86400")
        self.db.commit()
        start = int(claims.time.time())
        with patch.object(claims.time, "time", return_value=start) as clock:
            self.post(self.b)
            stale = self.fields(self.b, "renew")
            clock.return_value += 14 * 86400 - 1
            self.assertIn("You reserved", self.page(self.b).text)
            self.assertFalse(self.page(self.other).select("form"))
            clock.return_value += 1
            self.assertEqual(self.b.send(claims.ROUTE, stale)[0], 409)
            self.post(self.other)
            self.assertFalse(self.page(self.b).select("form"))

    def test_renewal_starts_a_new_period(self):
        self.db.execute("UPDATE sessions SET expires=expires+60*86400")
        self.db.commit()
        start = int(claims.time.time())
        with patch.object(claims.time, "time", return_value=start) as clock:
            self.post(self.b)
            clock.return_value += 86400
            self.post(self.b, "renew")
            clock.return_value = start + 14 * 86400
            self.assertFalse(self.page(self.other).select("form"))
            clock.return_value += 86400
            self.post(self.other)

    def test_disabled_account_loses_claim(self):
        self.post(self.b)
        self.db.execute("UPDATE accounts SET disabled=1 WHERE handle='sky'")
        self.db.commit()
        self.post(self.other)

    def test_test_account_and_revoked_session_cannot_claim(self):
        form = self.fields(self.b)
        self.db.execute("UPDATE accounts SET test=1 WHERE handle='sky'")
        self.db.commit()
        self.assertEqual(self.b.send(claims.ROUTE, form)[0], 403)
        self.db.execute("UPDATE accounts SET test=0 WHERE handle='sky'")
        self.db.execute("DELETE FROM sessions")
        self.db.commit()
        self.assertEqual(self.b.send(claims.ROUTE, form)[0], 403)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM code_task_claims").fetchone()[0], 0)

    def test_signin_gates_and_form_validation(self):
        guest = Browser(self.handler)
        status, headers, _ = guest.send(URL)
        self.assertEqual(status, 303)
        self.assertEqual(parse_qs(urlparse(headers["Location"]).query)["next"], [URL])
        form = self.fields(self.b)
        for bad in ("wlf", "../local", SLUG + "&task=x", "missing"):
            self.assertEqual(self.b.send(claims.ROUTE + "?task=" + bad)[0], 404)
            self.assertEqual(self.b.send(claims.ROUTE, dict(form, task=bad))[0], 404)
        self.assertEqual(self.b.send(claims.ROUTE, dict(form, csrf="wrong"))[0], 403)
        self.assertEqual(self.b.send(claims.ROUTE, form, origin="https://elsewhere.invalid")[0], 403)
        self.assertEqual(self.b.send(claims.ROUTE, dict(form, uid="other"))[0], 400)
        with patch.dict(os.environ, OSOS_MADE_BY="agent"):
            self.assertEqual(self.b.send(claims.ROUTE, form)[0], 403)
        self.cfg["features"]["platform_proposals"] = False
        for path, data in ((URL, None), (claims.ROUTE, form)):
            self.assertEqual(self.b.send(path, data)[0], 404)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM code_task_claims").fetchone()[0], 0)

    def test_public_links_only_when_open_and_never_personalized(self):
        groups = tasks.groups_for(tasks.ROOT)
        addresses = {v: k for k, v in tasks.reservable(groups).items()}
        pages = {}
        def capture(dist, lang, skill, title, body):
            pages[lang] = body
        with patch.object(tasks, "write_page", capture):
            tasks.render(None, "", groups, False, addresses=addresses)
            self.assertNotIn(claims.ROUTE, pages["en"])
            tasks.render(None, "", groups, True, addresses=addresses)
            self.assertNotIn(claims.ROUTE, pages["fa"])
            self.assertIn(URL, pages["en"])
            self.assertNotRegex(pages["en"], r"/home/|/tmp/|\b[A-Z]-[0-9]+|\bWLF\b")
            before = dict(pages)
            self.post(self.b)
            tasks.render(None, "", groups, True, addresses=addresses)
            self.assertEqual(pages, before)

    def test_no_ambiguous_or_unsafe_addresses(self):
        rows = [(title, "", "S", "Git", "") for title in
                ("Add a test", "Add-a-test", "WLF", "Check A-123", "/home/private")]
        self.assertEqual(tasks.reservable([("", "", rows)]), {})


if __name__ == "__main__":
    unittest.main()
