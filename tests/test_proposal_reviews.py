"""Private proposal reviews through synthetic HTTP, inbox and thread fixtures."""
import unittest
from unittest.mock import patch

from bs4 import BeautifulSoup
import test_collab_p1b as collab
from test_fp0304 import FIRST, SECOND, FID, OWNER, SENDER, PAGE
from test_fp05c8 import mentions
import advice
import proposal_list
import proposal_page
import proposals
import reviewers

LOOK = collab.LOOK


class Reviews(collab.ReviewFixture):
    @property
    def change(self):
        return self.store.threads.rows[self.cid]

    def page(self, user=OWNER):
        return BeautifulSoup(self.call(user), "html.parser")

    def ask(self):
        self.call(OWNER, PAGE, self.form(OWNER, "ask", pen=LOOK["name"]), 303)

    def review(self, user, action, summary):
        form = self.page(user).aside.select_one('form:has([name="summary"])')
        self.assertEqual(form["method"], "post")
        self.assertTrue(form.textarea.has_attr("required"))
        self.assertTrue(form.find("select").has_attr("required"))
        self.assertEqual([opt.text for opt in form.select("option")[1:]],
                         ["Looks right", "Needs changes", "Comment only"])
        payload = {"revision": form.input["value"], form.find("select")["name"]: action,
                   form.textarea["name"]: summary}
        self.call(user, PAGE, payload, 303)
        return payload

    def test_request_review_and_separate_author_decision(self):
        before = self.paper
        self.ask()
        self.assertIn("Blue Elm · Waiting", self.page().aside.text)
        self.assertIsNone(self.page(SENDER).aside.find("textarea"))
        payload = self.review(LOOK, "needs", "Check <data>\n & cite a source.")
        self.call(LOOK, PAGE, payload, 403)
        self.call(LOOK, PAGE, dict(payload, action="accept-all"), 403)
        self.review(OWNER, "right", "I checked the table.")
        self.assertEqual(self.paper, before)
        self.assertEqual(self.change["status"], "open")
        for user in (LOOK, OWNER, SENDER):
            page = self.page(user)
            self.assertEqual(page.aside.h2.text, "Reviewers")
            self.assertIsNone(page.aside.find("textarea"))
            verdicts = page.select(".timeline .verdict")
            self.assertEqual([v.text for v in verdicts], ["Round 1 · Needs changes", "Round 1 · Looks right"])
            block = verdicts[0].find_parent("article")
            self.assertEqual(block.bdi.text, LOOK["name"])
            self.assertEqual(block.p.text, "Check <data> & cite a source.")
            self.assertIsNone(block.find("data"))
            self.assertNotIn(LOOK["id"], str(page))
            box = page.select_one(".decision")
            self.assertIn("1 review says Looks right", box.text)
            self.assertIn("1 says Needs changes", box.text)
            self.assertEqual(bool(box.find("button")), user == OWNER)
        self.call(OWNER, PAGE, self.form(OWNER, "accept-all"), 303)
        self.assertEqual(self.paper, FIRST)
        self.assertIn("I checked the table.", self.page().select_one(".timeline").text)

    def test_comment_only_and_ai_are_neutral(self):
        with patch.object(mentions, "agents", return_value=[("Finch", "draft-uid")]):
            self.call(OWNER, PAGE, self.form(OWNER, "ask", pen="Finch"), 303)
            event, = advice.agent_requests(self.store, FID, "draft-uid")
            self.assertTrue(advice.agent_requests(self.store, FID, "draft-uid", answer="needs", event=event["event"]))
        self.ask()
        self.review(LOOK, "comment-only", "What time was this measured?")
        page = self.page()
        self.assertIn("Comment only", page.select_one(".timeline .verdict").text)
        self.assertNotIn("Finch", page.select_one(".timeline").text)
        self.assertNotIn("Finch", page.aside.ul.text)
        self.assertIn("Finch", page.aside.find("h2", string="AI advice").find_next("ul").text)
        self.assertIn("0 reviews say Looks right · ✗ 0 say Needs changes", page.select_one(".decision").text)
        names, counts = proposal_list.reviews(self.change, "author")
        self.assertEqual(names, {LOOK["name"]})
        self.assertIn("✓0 ✗0", counts)
        history = reviewers.dashboard(self.store, LOOK, "One", self.store.review_papers["One"], str)
        self.assertIn("Comment only", history)
        self.assertNotIn("Needs changes", history)
        self.assertFalse(self.view(LOOK)["waiting"])

    def test_old_verdict_reask_and_latest_per_person(self):
        self.ask()
        payload = self.review(LOOK, "needs", "The first bird should be red.")
        self.send(SECOND)
        self.call(LOOK, PAGE, payload, 409)
        page = self.page()
        self.assertIn("Needs changes on round 1", page.aside.select_one(".earlier").text)
        self.assertIn("The first bird should be red.", page.select_one(".timeline").text)
        self.assertIn("0 say Needs changes", page.select_one(".decision").text)
        self.assertNotIn("Ask again", self.page(SENDER).aside.text)
        form = page.aside.find("button", string="Ask again").find_parent("form")
        again = {field["name"]: field["value"] for field in form.select("[name]")}
        self.assertNotIn(LOOK["id"], str(again))
        with patch.object(advice, "choices", return_value={LOOK["name"]: ("different", False)}):
            self.call(OWNER, PAGE, again, 409)
            self.assertNotIn("Ask again", self.page().aside.text)
        self.call(OWNER, PAGE, again, 303)
        self.call(OWNER, PAGE, again, 409)
        self.assertEqual(len(self.view(LOOK)["waiting"]), 1)
        self.assertIn("Needs changes on round 1 · Waiting", self.page().aside.text)
        self.review(LOOK, "right", "The colour matches now.")
        page = self.page()
        self.assertEqual(page.aside.ul.text, "Blue Elm · Looks right on round 2")
        self.assertEqual(len(page.select(".timeline .earlier .verdict")), 1)
        self.assertEqual(len(page.select(".timeline .verdict")), 2)
        self.assertIn("1 review says Looks right", page.select_one(".decision").text)
        self.assertNotIn("The first bird", str(self.store.thread_list(FID)))

    def test_legacy_snapshot_without_summary_or_recipient(self):
        self.send(SECOND)
        first = self.change["submissions"][0]
        first["advice"] = [dict(name=LOOK["name"], answer="right", answered=first["at"])]
        page = self.page()
        self.assertIn("Looks right on round 1", page.aside.text)
        self.assertIn("Ask again", page.aside.text)
        self.assertIn("0 reviews say Looks right", page.select_one(".decision").text)
        self.flags["proposal_rounds"] = False
        self.assertNotIn("Ask again", self.page().aside.text)
        self.assertNotIn("Looks right on round 1", self.page().aside.text)

    def test_paused_language_keeps_its_existing_advice_form(self):
        self.ask()
        path = PAGE.replace("/en/", "/fa/")
        page = BeautifulSoup(self.call(LOOK, path), "html.parser")
        self.assertIsNone(page.aside.find("textarea"))
        self.assertEqual([b["value"] for b in page.aside.find_all("button")], ["right", "needs"])
        revision = page.aside.form.input["value"]
        self.call(LOOK, path, dict(action="comment-only", revision=revision, summary="Evidence."), 404)
        self.call(LOOK, path, dict(action="right", revision=revision), 303)
        self.assertIn("Looks right on round 1", self.page().aside.text)

    def test_summary_validation_and_permission_recheck(self):
        payload = self.form(OWNER, "right")
        for text, code in [("", 400), ("... ", 400), ("a" * 301, 400), ("privateword", 422)]:
            self.call(OWNER, PAGE, dict(payload, summary=text), code)
        self.call(SENDER, PAGE, self.form(SENDER, "comment-only", summary="My draft."), 403)
        self.assertIsNone(self.page(LOOK).aside.find("textarea"))
        self.call(LOOK, PAGE, dict(payload, summary="No invitation."), 409)
        parts = proposals.parts(self.store.threads.rows, self.change)
        revision = proposal_page.stamp(self.store, LOOK, FID, self.change, parts)
        self.call(LOOK, PAGE, dict(payload, revision=revision, summary="No invitation."), 403)
        self.assertFalse(self.change.get("requests"))
        self.ask()
        valid = self.form(LOOK, "needs", summary="Please cite a source.")
        self.call(dict(LOOK, revoked=True), PAGE, valid, 404)
        with patch.object(self.store, "privacy_ready", return_value=False):
            self.call(LOOK, PAGE, valid, 422)
        self.flags["inbox_invited"] = False
        self.call(LOOK, PAGE, valid, 404)
        self.assertTrue(advice.pending(self.change, LOOK["id"]))

    def test_private_summary_and_switches(self):
        self.review(OWNER, "comment-only", "Private review sentence.")
        self.flags["public_copies"] = True
        self.copy.update(visibility="public", public_head=self.copy["head"])
        self.assertNotIn("Private review sentence", self.call(None))
        self.flags.update(proposal_checks=False, review_requests=False)
        page = self.page()
        self.assertNotIn("Private review sentence", page.text)
        self.assertNotIn("Reviewers", page.aside.text)
        self.assertNotIn("Reviews", page.select_one(".decision").text)
        self.assertNotIn("Checks", page.select_one(".decision").text)
        self.assertEqual(len(page.select(".proposal-kind")), 1)
        self.assertNotIn("Kind ·", page.select_one(".opening").text)


if __name__ == "__main__":
    unittest.main()
