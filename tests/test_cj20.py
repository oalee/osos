"""J17. Real HTTP forms and SQLite in memory, no service, files or external accounts."""
from html import unescape
import json
import os
import re
import time
import unittest
from unittest.mock import patch

import test_open_signup as signup
import test_public_copies as copies
from test_platform import Browser, ROOT, auth, identity
import safety
from say import server as say

REPORT = "/account/report/"
QUEUE = "/account/safety/"
SUMMARY = "/account/moderation/"
NAMES = "names-a-person"
SPAM = "advertisement"


def fields(html, contains=""):
    form = next(f for f in re.findall(r"<form .*?</form>", html, re.S) if contains in f)
    return {key: unescape(value) for key, value in re.findall('type="hidden" name="([^"]+)" value="([^"]*)"', form)}


class Safety(signup.SignupFixture):
    account = copies.Copies.account
    call = copies.Copies.call
    share = copies.Copies.share
    stamp = copies.Copies.stamp
    approve = copies.Copies.approve

    def setUp(self):
        copies.Copies.setUp(self)
        self.flags["moderation"] = True
        self.reader_id, self.reader = self.account("willow")
        self.other_id, self.other = self.account("pine")
        self.admin_id, self.admin = self.account("oak", "author")
        self.db.execute("UPDATE roles SET project='*' WHERE uid=?", (self.admin_id,))
        for uid in (self.mod, self.other_id):
            self.db.execute("INSERT INTO safety_roles VALUES(?,?,1)", (uid, self.admin_id))

    def get(self, browser, path=QUEUE, status=200):
        code, headers, body = browser.send(path)
        self.assertEqual(code, status, body[:300])
        self.assertEqual(headers["Cache-Control"], "no-store")
        return body

    def send(self, browser, path, data, status=200):
        code, headers, body = browser.send(path, data)
        self.assertEqual(code, status, body[:400])
        return body

    def post(self, uid=None, text="This conclusion is wrong.", state="accepted",
             kind="comment", parent=None, **extra):
        ticket = identity.secret()[:32]
        payload = dict(text=text, time="2026-12-19", quote="Original words.", kind="comment",
                       paragraph="p-start-1-sample", **extra)
        self.db.execute("""INSERT INTO intake(ticket,uid,project,kind,created,first,state,payload,parent)
                        VALUES(?,?,'First',?,?,1,?,?,?)""",
                        (ticket, uid or self.uid, kind, time.time(), state, json.dumps(payload), parent))
        return ticket

    def report(self, url, code=NAMES, browser=None, note="", status=200):
        browser = browser or self.reader
        data = fields(self.get(browser, url))
        if "?handle=" in url:
            data["handle"] = url.split("?handle=")[1]
        html = self.send(browser, REPORT, dict(data, code=code, note=note), status)
        if status == 200:
            return re.search('<strong dir="ltr">([^<]+)', html)[1]

    def decide_case(self, browser, op, reason=SPAM, status=303, data=None):
        data = data or fields(self.get(browser))
        self.send(browser, QUEUE, dict(data, op=op, reason=reason), status)

    def test_default_off_existing_account_route_and_codes(self):
        self.assertFalse(json.loads((ROOT/"editor/config.json").read_text())["features"]["moderation"])
        self.assertEqual(set(safety.REASONS), say.REPORT_CODES)
        self.flags["moderation"] = False
        for path in (SUMMARY, QUEUE):
            self.get(self.editor, path, 404)
        self.assertIn("What happened?", self.get(self.reader, REPORT))
        self.post()
        self.assertNotIn("report", self.read(self.reader)[0])
        identity.upgrade(self.db)
        self.assertEqual(safety.role(self.db, self.mod), "active")

    def test_offer_accept_only_after_work_revoke_and_no_content_power(self):
        self.get(self.reader, QUEUE, 403)
        self.get(self.b, QUEUE, 403)
        self.get(self.admin, QUEUE)
        data = dict(fields(self.get(self.admin)), op="offer", handle="willow")
        self.send(self.admin, QUEUE, data, 400)
        self.post(self.reader_id)
        self.send(self.admin, QUEUE, data, 303)
        self.assertIn("Accept moderator role", self.get(self.reader))
        self.send(self.reader, QUEUE, fields(self.get(self.reader)), 303)
        self.assertIn("Safety", self.get(self.reader, "/account/"))
        self.post(state="held", text="Ordinary waiting note")
        self.post(kind="support", state="held", text="Never disclose this", flagged=True)
        self.assertNotIn("Ordinary waiting", self.get(self.reader))
        self.assertNotIn("Never disclose", self.get(self.reader))
        self.assertNotIn("Ordinary waiting", self.get(self.reader, "/account/inbox/"))
        self.assertNotIn("Never disclose", self.get(self.reader, "/account/inbox/"))
        self.send(self.admin, QUEUE, dict(data, op="revoke"), 303)
        self.get(self.reader, QUEUE, 403)

    def test_names_hold_exact_revision_restore_and_public_counts(self):
        ticket = self.post(state="resolved")
        before = self.read(self.reader)[0]
        self.assertEqual(before["state"], "resolved")
        receipt = self.report(before["report"], note="<b>Private report</b>")
        self.assertFalse(self.read(self.reader))
        page = self.get(self.other)
        self.assertIn("Hidden pending review", page)
        self.assertIn("&lt;b&gt;Private report", page)
        self.assertNotIn("willow", page)
        self.assertNotIn(receipt, page)
        self.decide_case(self.other, "restore", "", 400)
        self.assertFalse(self.read(self.reader))
        self.decide_case(self.other, "restore", NAMES)
        self.assertEqual(self.read(self.reader)[0], before)
        self.assertIn("Restored", self.get(self.reader, REPORT))
        self.report(before["report"], "could-identify-you")
        self.assertFalse(self.read(self.reader))
        self.decide_case(self.other, "hide", NAMES)
        summary = self.get(self.b, SUMMARY)
        self.assertIn("Names a person · 1", summary)
        for word in (ticket, "willow", self.uid, "Pine", "Private report", "conclusion", "/fixtures"):
            self.assertNotIn(word, summary)
        self.decide_case(self.other, "restore")
        self.assertEqual(self.read(self.reader)[0], before)

    def test_crowd_never_hides_flood_and_stale_decision(self):
        self.post()
        url = self.read(self.reader)[0]["report"]
        self.report(url, SPAM)
        stale = fields(self.get(self.other))
        for i in range(1, 40):
            _, browser = self.account("reader-" + str(i))
            self.report(url, [SPAM, "already-said", "off-record", "insult-or-threat"][i % 4], browser)
        self.report(url, SPAM, status=429)
        self.assertEqual(len(self.read(self.reader)), 1)
        self.assertEqual(self.db.execute("SELECT count(*) FROM safety_cases").fetchone()[0], 1)
        self.decide_case(self.other, "hide", status=409, data=stale)
        self.decide_case(self.other, "keep")
        self.assertEqual(len(self.read(self.reader)), 1)

    def test_second_decider_conflict_and_no_bulk_bypass(self):
        self.post()
        self.report(self.read(self.reader)[0]["report"], "off-record")
        self.assertIn("Request a second review", self.get(self.editor))
        self.decide_case(self.editor, "hide", "off-record")
        self.assertTrue(self.read(self.reader))
        self.assertNotIn("conclusion", self.get(self.editor))
        data = fields(self.get(self.other))
        self.decide_case(self.editor, "hide", status=403, data=dict(data, csrf=self.csrf(self.editor)))
        self.send(self.editor, "/account/inbox/", dict(csrf=self.csrf(self.editor, "inbox"),
                  project="First", operation="remove", reason="No", handle="brook"), 403)
        self.assertTrue(self.read(self.reader))
        self.decide_case(self.other, "hide", "off-record")
        self.assertFalse(self.read(self.reader))

    def csrf(self, browser, action="safety"):
        import account_ui
        return account_ui.csrf(browser.jar[account_ui.CSRF], browser.session, action)

    def test_reply_owner_conflict_and_independent_appeal(self):
        root = self.post(self.other_id)
        self.post(kind="reply", parent=root)
        url = self.read(self.reader)[0]["replies"][0]["report"]
        self.report(url, SPAM)
        self.assertIn("Request a second review", self.get(self.other))
        self.decide_case(self.other, "keep")
        appeal = fields(self.get(self.reader, REPORT), "Appeal to another person")
        self.get(self.writer, REPORT)
        self.send(self.b, REPORT, appeal, 403)
        self.send(self.reader, REPORT, appeal)
        self.assertNotIn("conclusion", self.get(self.other))
        self.assertIn("Appeal", self.get(self.editor))
        self.decide_case(self.other, "restore", status=403,
                         data=dict(fields(self.get(self.editor)), csrf=self.csrf(self.other)))
        self.decide_case(self.editor, "keep")
        self.send(self.reader, REPORT, appeal, 409)
        self.assertNotIn("Appeal to another person", self.get(self.reader, REPORT))

    def test_ai_cannot_read_or_decide_or_forge_any_role(self):
        self.post()
        self.report(self.read(self.reader)[0]["report"], SPAM)
        data = fields(self.get(self.other))
        self.get(self.reader, REPORT)
        self.send(self.reader, QUEUE, dict(data, op="hide", reason=SPAM, role="moderator",
                                          csrf=self.csrf(self.reader)), 403)
        with patch.dict(os.environ, OSOS_MADE_BY="ai"):
            self.get(self.other, QUEUE, 403)
            self.decide_case(self.other, "hide", status=403, data=data)
        self.db.execute("UPDATE accounts SET ai=1 WHERE id=?", (self.other_id,))
        self.get(self.other, QUEUE, 403)
        self.decide_case(self.other, "hide", status=403, data=data)
        self.assertTrue(self.read(self.reader))

    def test_public_copy_anonymous_report_status_and_owner_appeal(self):
        self.share()
        self.approve()
        page = self.call("copy/brook/")
        url = unescape(re.search('href="([^"]+)">Report this contribution', page)[1])
        self.assertNotIn(self.uid, url)
        receipt = self.report(url, browser=self.b)
        self.assertNotIn("Brook", self.call())
        self.call("copy/brook/", code=404)
        self.call("copy/brook/compare/", code=404)
        self.flags["moderation"] = False
        self.call("copy/brook/", code=404)
        self.flags["moderation"] = True
        self.assertIn("My edit.", self.get(self.other))
        self.decide_case(self.other, "hide", NAMES)
        status = fields(self.get(self.b, REPORT), "Check decision")
        answer = self.send(self.b, REPORT, dict(status, receipt=receipt))
        self.assertIn("Removed · Names a person", answer)
        self.assertNotIn("My edit.", answer)
        appeal = fields(self.get(self.writer, REPORT), "Appeal to another person")
        self.send(self.writer, REPORT, appeal)
        self.decide_case(self.editor, "restore")
        self.assertIn("My edit.", self.call("copy/brook/"))

    def test_account_report_and_private_referral(self):
        self.report(REPORT+"?handle=brook", browser=self.b, note="Please check")
        self.assertNotIn("Please check", self.get(self.admin))
        self.assertIn("Please check", self.get(self.other))
        self.decide_case(self.other, "refer")
        self.assertIn("Please check", self.get(self.admin))
        self.assertNotIn("Please check", self.get(self.writer, REPORT))
        self.assertNotIn("Please check", self.get(self.b, SUMMARY))
        self.assertTrue(auth.user_for_cookie(self.writer.session))

    def test_proposal_and_member_discussion_do_not_expose_private_advice(self):
        import test_journey_fix as journey
        member = journey.Member()
        self.addCleanup(member.doCleanups)
        member.setUp()
        f = member.f
        f.flags.update(moderation=True, proposal_comments=True)
        ticket = member.submit("green")["id"]
        member.moderate(ticket)
        f.threads[journey.FID][ticket]["messages"] = [dict(t="2026-12-19", who="Author", text="Private advice")]
        f.share()
        f.approve()
        uid, moderator = f.account("oak")
        f.db.execute("INSERT INTO safety_roles VALUES(?,?,1)", (uid, f.mod))
        _, commenter = f.account("fern")
        _, reader = f.account("pine")
        page = journey.PAGE + "?tab=discussion"
        revision = journey.soup(self.get(commenter, page)).select_one('input[name="revision"]')["value"]
        self.send(commenter, page, dict(action="comment", revision=revision, text="I disagree."), 303)
        item = f.db.execute("SELECT ticket FROM intake WHERE kind='proposal-comment'").fetchone()[0]
        member.moderate(item, handle="fern")
        link = journey.soup(self.get(reader, page)).select_one('a[href*="?post="]')["href"]
        self.report(link, browser=reader)
        self.assertNotIn("I disagree.", self.get(reader, page))
        self.assertNotIn("Private advice", self.get(moderator))
        self.decide_case(moderator, "restore")
        self.assertIn("I disagree.", self.get(reader, page))
        link = journey.soup(self.get(f.b, journey.PAGE)).select_one('a[href*="?copy="]')["href"]
        self.report(link, browser=f.b)
        self.get(f.b, journey.PAGE, 404)
        self.decide_case(moderator, "restore")
        self.assertIn("Bird colours", self.get(f.b, journey.PAGE))

    def test_credit_requires_released_profile_and_does_not_name_a_case(self):
        import profile_credits
        self.flags["profile_credits"] = True
        self.post()
        self.report(self.read(self.reader)[0]["report"], SPAM, note="Evidence stays private")
        self.decide_case(self.other, "keep")
        def credits():
            return profile_credits.current(self.store, None, "pine", lambda label: label, ValueError)
        with patch.object(profile_credits, "released_profile", return_value=False):
            self.assertEqual(credits(), [])
        with patch.object(profile_credits, "released_profile", return_value=True):
            self.assertEqual(credits(), [dict(text="Moderation", url=SUMMARY, private=False)])
        self.assertIn("row.url === '/account/moderation/'", (ROOT/"shell/topbar.js").read_text())

    def test_edition_change_and_withdrawal_cannot_be_undone_by_moderator(self):
        self.share()
        self.approve()
        url = REPORT + "?copy=first&type=copy&handle=brook"
        data = fields(self.get(self.b, url))
        self.share("private")
        self.head = "later"
        self.share()
        self.approve()
        self.send(self.b, REPORT, dict(data, code=NAMES), 409)
        self.report(url, browser=self.b)
        review = fields(self.get(self.other))
        self.share("private")
        self.decide_case(self.other, "restore", status=409, data=review)
        self.call("copy/brook/", code=404)

    def test_only_flagged_notes_privacy_gate_and_wlf(self):
        self.post(state="held", text="Checked text", privacy_hit=True)
        self.post(state="held", text="Do not expose @private")
        self.post(state="held", text="Keep out", kind="offer", privacy_hit=True)
        self.assertNotIn("Keep out", self.get(self.other))
        self.decide_case(self.other, "publish")
        self.assertIn("Checked text", str(self.read(self.reader)))
        self.decide_case(self.other, "publish", status=403)
        self.decide_case(self.other, "return")
        self.assertNotIn("@private", str(self.read(self.reader)))
        self.get(self.b, REPORT+"?copy=wlf&type=copy&handle=brook", 409)
        ticket = self.post()
        self.db.execute("UPDATE intake SET project='WLF' WHERE ticket=?", (ticket,))
        self.get(self.reader, REPORT+"?post="+ticket, 409)


if __name__ == "__main__":
    unittest.main()
