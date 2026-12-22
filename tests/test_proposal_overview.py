"""English proposal Overview on synthetic HTTP, manuscript and account fixtures."""
import os
import unittest
from unittest.mock import patch

from bs4 import BeautifulSoup
import test_fp0304 as fp
import test_fp05c8 as checks
import test_journey_fix as members
from test_fp0304 import BASE, FIRST, SECOND, FID, OWNER, SENDER, PAGE
import decisions
import proposal_checks
import release_status

PEER = dict(SENDER, name="Ash", id="private-peer")


class Overview(checks.Fixture):
    link_issue = fp.Loop.link_issue

    def page(self, user=OWNER, suffix=""):
        return BeautifulSoup(self.call(user, PAGE + suffix), "html.parser")

    def action(self, value, **extra):
        box = self.page().select_one(".decision")
        button = box.select_one(f'button[value="{value}"]')
        form = button.find_parent("form")
        return {"action": value, "revision": form.select_one("[name=revision]")["value"], **extra}

    def test_opening_navigation_and_sidebar(self):
        cid = self.link_issue()["proposal"]
        self.flags["review_requests"] = True
        change = self.store.threads.rows[cid]
        change["requests"] = [
            dict(name=who, recipient=who, ai=ai, answer=answer, answered=change["sent_at"])
            for who, ai, answer in [("Ash", False, "right"), ("Finch", True, "needs")]]
        page = self.page()
        self.assertEqual(page, self.page(suffix="?tab=overview"))
        self.assertEqual(page, self.page(suffix="?tab=discussion"))
        self.assertEqual(page.nav.select_one("[aria-current]")["href"], "?tab=overview")
        self.assertEqual([a.text for a in page.nav.find_all("a")],
                         ["Overview", "What changed 2", "Rounds 1", "Checks 7/7"])
        opening = page.select_one(".opening")
        self.assertEqual(page.select_one(".proposal-kind").text, "wording")
        self.assertNotIn("Kind ·", opening.text)
        for text in ("What changed and why does it help?", "Colour correction",
                     "Only wording, no new claim", "Addresses", "Check <colour> & source."):
            self.assertIn(text, opening.text)
        self.assertFalse(opening.find("colour"))
        self.assertEqual([h.text for h in page.aside.find_all("h2")],
                         ["Reviewers", "AI advice", "Addresses", "Checks", "Where it stands",
                          "Who decides", "The copy"])
        self.assertIn("Round 1 · Looks right", page.select_one(".timeline").text)
        self.assertNotIn("Finch", page.select_one("section > div").text)
        box = page.select_one("section > div > .decision:last-child")
        for text in ("Ready to decide?", "1 review says Looks right", "0 say Needs changes",
                     "Checks: 7 of 7", "Up to date with version 3"):
            self.assertIn(text, box.text)
        self.assertFalse(box.select("select"))
        self.assertEqual([b.text for b in box.find_all("button")],
                         ["Accept all 2 paragraphs", "Accept some…", "Ask for changes", "Decline with a reason"])
        self.assertTrue(box.textarea.has_attr("required"))
        some = box.select_one('button[name="tab"]')
        self.assertEqual(page.find(id=some["form"])["method"], "get")
        changes = self.page(suffix="?tab=" + some["value"])
        self.assertEqual(len(changes.select('article select[name="action"]')), 2)
        self.assertIsNone(changes.select_one(".decision"))

    def test_latest_claims_are_escaped_and_older_advice_does_not_count(self):
        self.flags.update(review_requests=True)
        cid = self.send()["id"]
        change = self.store.threads.rows[cid]
        change["requests"] = [dict(name="Ash", recipient="private-peer", ai=False,
                                   answer="needs", answered=change["sent_at"])]
        self.call(OWNER, data=self.action("return", reason="Please check the source."), code=303)
        self.send(SECOND, reply="Checked the source.")
        change = self.store.threads.rows[cid]
        change["claims"] = [dict(statement="Superseded claim.")]
        change.update(affects=["method", "unknown"], wording_only=False)
        change["submissions"][-1].update(affects=change["affects"], wording_only=False,
                                        claims=["x < y & <script>"])
        page = self.page()
        post = page.select_one(".opening")
        self.assertEqual(page.select_one(".proposal-kind").text, "method")
        self.assertNotIn("Kind ·", post.text)
        self.assertIn("x < y & <script>", post.text)
        self.assertIsNone(post.script)
        for hidden in ("unknown", "Superseded claim", "Only wording"):
            self.assertNotIn(hidden, post.text)
        events = page.select_one(".timeline").text
        labels = ["Round 1 · Needs changes", "Asked for changes", "Please check the source.",
                  "Round 2 · Sent", "Checked the source."]
        self.assertEqual(sorted(labels, key=events.index), labels)
        self.assertIn("0 say Needs changes", page.select_one(".decision").text)

    def test_version_is_pinned_and_checks_are_advisory(self):
        cid = self.send()["id"]
        self.copy["base_version"] = self.store.review_papers["One"]["released_version"] = 4
        box = self.page().select_one(".decision")
        self.assertIn("The paper changed since version 3", box.text)
        self.assertIn("Checks: 6 of 7", box.text)
        self.assertIn("Accept all 2", box.text)
        del self.store.threads.rows[cid]["submissions"][0]["base_version"]
        with patch.object(proposal_checks, "submitted", return_value={}):
            page = self.page()
            self.assertNotIn("Checks", page.nav.text)
            self.assertIn("Version comparison unavailable", page.select_one(".decision").text)
        self.flags["proposal_checks"] = False
        self.assertNotIn("Checks", self.page().nav.text)

    def test_accept_all_one_operation_and_release_last(self):
        cid = self.send()["id"]
        payload = self.action("accept-all")
        with patch.object(self.store, "change_decide", wraps=self.store.change_decide) as apply:
            self.call(OWNER, data=payload, code=303)
            apply.assert_called_once()
            self.assertEqual(apply.call_args.args[2]["tids"], self.store.threads.rows[cid]["suggestions"])
        self.assertEqual(self.paper, FIRST)
        self.call(OWNER, data=payload, code=409)
        self.flags["release_status"] = True
        entry = dict(number=1, paragraph=1, version=4)
        with patch.object(release_status, "listing", return_value=[entry]):
            page = self.page()
        self.assertIsNone(page.select_one(".decision"))
        last = page.select_one(".timeline li:last-child")
        self.assertEqual(last.a["href"], "/en/papers/sample/versions/#v4")
        self.assertIn("Released in version 4", last.text)

    def test_return_and_decline_need_reasons(self):
        self.send()
        before = self.paper
        for action in ("return", "decline-all"):
            payload = self.action(action)
            for reason, code in [("", 400), ("...", 400), ("privateword", 422)]:
                self.call(OWNER, data=dict(payload, reason=reason), code=code)
                self.assertEqual(self.paper, before)
        self.call(OWNER, data=self.action("decline-all", reason="No evidence."), code=303)
        self.assertEqual(self.paper, BASE)
        timeline = self.page(SENDER).select_one(".timeline")
        self.assertEqual(timeline.text.count("No evidence."), 2)
        self.assertIsNone(self.page().select_one(".decision"))

    def test_no_bulk_on_conflict_partial_schedule_or_stale_round(self):
        cid = self.send()["id"]
        stale = self.action("accept-all")
        self.send(SECOND)
        self.call(OWNER, data=stale, code=409)
        first, last = fp.proposals.parts(self.store.threads.rows, self.store.threads.rows[cid])
        payload = self.action("accept-all")
        before = self.paper
        with patch.object(decisions, "proposal_scheduled", return_value=True):
            self.assertIsNone(self.page().select_one(".decision button"))
            self.call(OWNER, data=payload, code=409)
            self.call(OWNER, data=dict(payload, action="return", reason="Please clarify."), code=409)
        for field in ("unplaced", "conflict", "beside", "solo", "restore", "ai_location"):
            with patch.dict(last, {field: True}):
                self.assertIsNone(self.page().select_one('button[value="accept-all"]'))
                self.call(OWNER, data=payload, code=409)
        self.assertEqual(self.paper, before)
        self.store.change_decide(FID, OWNER, dict(tids=[first["id"]], status="accepted"))
        self.call(OWNER, data=payload, code=409)
        box = self.page().select_one(".decision")
        self.assertEqual([b["value"] for b in box.find_all("button")], ["changes"])

    def test_bulk_rechecks_both_paragraphs_before_any_write(self):
        cid = self.send()["id"]
        rows = self.store.threads.rows
        first, last = fp.proposals.parts(rows, rows[cid])
        payload = self.action("accept-all")
        for field in ({"change": "unrelated"}, {"mark": "stale"}):
            with patch.dict(last, field):
                self.call(OWNER, data=payload, code=409)
                self.assertEqual(self.store.threads.rows[first["id"]]["status"], "open")
        self.call(OWNER, data=payload, origin="https://else.invalid", code=403)
        self.assertNotEqual(self.paper, FIRST)

    def test_public_and_revoked_grants_and_paused_language(self):
        cid = self.link_issue()["proposal"]
        self.store.thread_action(FID, OWNER, dict(action="reply", tid=cid, text="Private message."))
        payload = self.action("accept-all")
        for viewer in (SENDER, PEER):
            box = self.page(viewer).select_one(".decision")
            self.assertIn("The paper’s author decides", box.text)
            self.assertFalse(box.find("button"))
            self.call(viewer, data=payload, code=403)
        self.call(dict(OWNER, revoked=True), data=payload, code=404)
        with patch.dict(os.environ, OSOS_MADE_BY="ai"):
            self.call(OWNER, data=payload, code=403)
        fa = PAGE.replace("/en/", "/fa/")
        self.assertNotIn("Overview", self.call(OWNER, fa))
        self.call(OWNER, fa + "?tab=overview", code=404)
        self.call(OWNER, fa, payload, 404)
        self.flags["proposal_rounds"] = False
        self.assertNotIn("Private message", self.call(OWNER))
        self.call(OWNER, data=payload, code=404)
        self.flags.update(proposal_rounds=True, public_copies=True)
        self.copy.update(visibility="public", public_head=self.copy["head"])
        for viewer in (None, dict(OWNER, revoked=True)):
            page = str(self.page(viewer))
            for text in ("Colour correction", "Private message", "Addresses", "Kind ·", "version 3",
                         "Checks:", "name=\"revision\"", cid, "private-peer"):
                self.assertNotIn(text, page)
        self.call(SENDER, data=fp.Loop.form(self, SENDER, "withdraw"), code=303)
        self.assertNotIn("Ready to decide?", self.call(OWNER))
        self.assertNotIn("Colour correction", self.call(OWNER))


class Contributor(unittest.TestCase):
    def test_copy_only_receipt_excludes_private_conversation(self):
        fixture = members.Member()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        ticket = fixture.submit("green")["id"]
        fixture.moderate(ticket)
        threads = fixture.f.threads[members.FID]
        change = threads[ticket]
        part = threads[change["suggestions"][0]]
        for row in (change, part):
            row["messages"] = [dict(who="Peer", t=change["sent_at"], text="Private note.")]
        review = members.soup(fixture.owner.send(members.PAGE)[2])
        self.assertIn("Private note.", review.text)
        receipt = members.soup(fixture.writer.send(members.PAGE)[2])
        self.assertIn("Colour correction", receipt.select_one(".opening").text)
        self.assertNotIn("Private note.", receipt.text)
        self.assertIsNone(receipt.select_one(".decision button"))
        revision = review.select_one('.decision input[name="revision"]')["value"]
        payload = dict(action="accept-all", revision=revision)
        self.assertEqual(fixture.writer.send(members.PAGE, payload)[0], 403)
        self.assertEqual(fixture.owner.send(members.PAGE, payload)[0], 303)
        receipt = fixture.writer.send(members.PAGE)[2]
        self.assertIn("Accepted edits credited to Brook.", receipt)
        self.assertNotIn("Private note.", receipt)


if __name__ == "__main__":
    unittest.main()
