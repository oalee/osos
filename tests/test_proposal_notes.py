"""Private round comments through the proposal forms and the ordinary copy save."""
from copy import deepcopy
import unittest
from unittest.mock import patch

import test_collab_p1b as collab
import test_journey_fix as journey
from test_journey_fix import BASE, FID, PAGE, REASON, server, soup
from test_fp0304 import OWNER, SENDER, SECOND, PAGE as REVIEW_PAGE
import proposal_page
import proposals

CHANGES = PAGE + "?tab=changes"
COPY = "Copy by Brook/paper.md"
NOTE = "Check <data> & use the field guide."
WORDING = "A red bird."


def fields(button):
    form = button.find_parent("form")
    return dict(revision=form.select_one("[name=revision]")["value"], action=button["value"])


class MemberNotes(unittest.TestCase):
    def setUp(self):
        case = self.case = journey.Member()
        self.addCleanup(case.doCleanups)
        case.setUp()
        self.store, self.f = case.store, case.f
        self.f.flags.update(paragraph_comments=True, public_copies=False)
        self.store.paragraph_comments = True
        self.owner, self.writer = case.owner, case.writer
        self.ticket = case.submit("green")["id"]
        self.assertEqual(self.owner.send(CHANGES)[0], 404)
        case.moderate(self.ticket)
        self.f.text[COPY] = self.f.drafts["green"]
        self.f.drafts["start"] = BASE
        self.enterContext(patch.object(server.copy_update, "read_revision",
                                      side_effect=lambda c, rev: self.f.drafts[rev]))

    def page(self, browser, path=CHANGES):
        status, headers, body = browser.send(path)
        self.assertEqual(status, 200)
        self.assertEqual(headers["Cache-Control"], "no-store")
        return soup(body)

    def form(self, browser, label, index=0):
        return fields(self.page(browser).find_all("button", string=label)[index])

    def add(self, wording=WORDING, index=0):
        form = dict(self.form(self.owner, "Post note", index), text=NOTE, wording=wording)
        status, headers, body = self.owner.send(CHANGES, form, prefix="/edit")
        self.assertEqual(status, 303, body[:160])
        self.assertEqual(headers["Location"], "/edit" + CHANGES)
        return form

    def test_return_save_only_copy_then_resend_and_settle(self):
        cards = self.page(self.owner).select("article")
        self.assertEqual([c.summary.text for c in cards], ["Add a note", "Add a note"])
        self.assertTrue(cards[0].select_one("textarea[name=text]").has_attr("required"))
        self.assertFalse(cards[0].select_one("textarea[name=wording]").has_attr("required"))
        old = self.add()
        self.assertNotIn("Use this wording", self.page(self.owner).text)
        self.assertNotIn("Post note", self.page(self.writer).text)
        self.assertIn("Read 1 paragraph note", self.page(self.writer, PAGE).text)
        early = self.form(self.writer, "Use this wording")
        revision = self.page(self.owner, PAGE).select_one("form:has([value=return]) input")["value"]
        request = dict(action="return", reason=REASON, revision=revision)
        self.assertEqual(self.owner.send(PAGE, request)[0], 303)
        self.assertEqual(self.writer.send(CHANGES, early)[0], 409)
        before = deepcopy(self.f.threads[FID])
        self.assertFalse(self.store.can_open(self.case.user, "First"))
        self.assertEqual(self.f.text[FID], BASE)
        use = self.form(self.writer, "Use this wording")
        with patch.object(self.store, "save", wraps=self.store.save) as save:
            code, headers, body = self.writer.send(CHANGES, use)
            self.assertEqual(code, 303, body[:200])
            self.assertEqual(headers["Location"], "/edit/?lang=en#copy=first")
            self.assertEqual(save.call_count, 1)
            self.assertEqual(save.call_args.args[0], COPY)
        self.assertEqual(self.f.text[COPY], "A red bird.\n\nAnother small bird.")
        self.assertEqual(self.f.text[FID], BASE)
        self.assertEqual(self.f.threads[FID], before)
        self.assertEqual(self.writer.send(CHANGES, use)[0], 409)
        result = self.case.submit("red")
        self.assertEqual((result["id"], result["sent"], result["number"]), (self.ticket, 2, 1))
        self.assertEqual(self.owner.send(CHANGES, old)[0], 409)
        self.assertEqual(self.writer.send(CHANGES, use)[0], 409)
        self.assertNotIn("Use this wording", self.page(self.writer).text)
        note = self.page(self.owner).select_one(".paragraph-note")
        self.assertIn("on round 1", note.text)
        self.assertIn("A green bird.", note.text)
        settle = fields(note.button)
        self.assertEqual(self.owner.send(CHANGES, settle)[0], 303)
        self.assertEqual(self.owner.send(CHANGES, settle)[0], 409)
        history = self.page(self.writer, PAGE + "?tab=rounds")
        latest, earlier = history.select("section > div > details")
        self.assertNotIn(NOTE, latest.text)
        self.assertIn("Settled", earlier.select_one("article .paragraph-note").text)
        self.assertIn(NOTE, earlier.text)
        self.assertNotIn("paragraph_comments", str(self.store.thread_list(FID)))

    def test_optional_wording_and_private_visibility(self):
        payload = self.add("", 1)
        page = self.page(self.writer)
        self.assertNotIn("Suggested wording", page.text)
        self.assertIsNone(page.find("data"))
        self.assertNotIn(NOTE, page.select("article")[0].text)
        self.assertIn(NOTE, page.select("article")[1].text)
        self.assertNotIn(self.f.mod, str(page))
        for browser in (self.f.b, self.f.account("fern")[1]):
            for form in (None, payload):
                self.assertEqual(browser.send(CHANGES, form)[0], 404)
        with patch.object(proposal_page, "published", return_value=True):
            self.f.flags["public_copies"] = True
            self.assertNotIn(NOTE, self.page(self.f.b).text)
            self.assertEqual(self.f.b.send(CHANGES, payload)[0], 404)
        for key in ("paragraph_comments", "proposal_rounds"):
            with patch.dict(self.f.flags, {key: False}):
                self.assertNotIn(NOTE, self.page(self.writer).text)
                self.assertEqual(self.owner.send(CHANGES, payload)[0], 404)
        paused = CHANGES.replace("/en/", "/fa/")
        self.assertNotIn(NOTE, self.page(self.owner, paused).text)
        self.assertEqual(self.owner.send(paused, payload)[0], 404)

    def test_form_validation_and_privacy(self):
        good = dict(self.form(self.owner, "Post note"), text=NOTE, wording=WORDING)
        for changes, status in [
                (dict(text=" "), 400), (dict(text="x"*1001), 400), (dict(text="@private"), 422),
                (dict(wording="@private"), 422), (dict(wording="a\n\nb"), 400),
                (dict(wording="{++extra++}"), 400), (dict(wording="x"*4001), 400),
                (dict(action="note-4"), 409), (dict(revision="wrong"), 409)]:
            self.assertEqual(self.owner.send(CHANGES, good | changes)[0], status)
        self.assertEqual(self.owner.send(CHANGES, good, origin="https://else.invalid")[0], 403)
        with patch.object(self.store, "privacy_ready", return_value=False):
            self.assertEqual(self.owner.send(CHANGES, good)[0], 422)
        self.assertNotIn(NOTE, self.page(self.writer).text)

    def test_forgery_drift_and_unrelated_edits(self):
        owner_form = self.add()
        use = self.form(self.writer, "Use this wording")
        forged = dict(use, revision=owner_form["revision"])
        self.assertEqual(self.owner.send(CHANGES, forged)[0], 403)
        self.assertEqual(self.writer.send(CHANGES, dict(use, wording="Other."))[0], 400)
        self.assertEqual(self.writer.send(CHANGES, dict(use, action="use-1-2"))[0], 409)
        with patch.dict(self.f.c, branch="copy/replaced"):
            self.assertEqual(self.writer.send(CHANGES, use)[0], 409)
        with patch.object(self.store, "privacy_ready", return_value=False):
            self.assertEqual(self.writer.send(CHANGES, use)[0], 422)
        self.f.text[COPY] = "A later edit.\n\nAnother small bird."
        self.assertEqual(self.writer.send(CHANGES, use)[0], 409)
        self.assertIn("later edit", self.f.text[COPY])
        self.f.text[COPY] = "A green bird.\n\nA private edit.\n"
        self.assertEqual(self.writer.send(CHANGES, use)[0], 303)
        self.assertEqual(self.f.text[COPY], "A red bird.\n\nA private edit.\n")

    def test_last_block_preserves_neighbouring_text_and_endings(self):
        self.add("Another large bird.", 1)
        use = self.form(self.writer, "Use this wording")
        for separator, end in [("\n\n", ""), ("\r\n\r\n", "\r\n"), ("\n \n", "\r\n")]:
            prefix = "A **green** bird." + separator
            self.f.text[COPY] = prefix + "Another small bird." + end
            self.assertEqual(self.writer.send(CHANGES, use)[0], 303)
            self.assertEqual(self.f.text[COPY], prefix + "Another large bird." + end)


class ReviewNotes(collab.ReviewFixture):
    def setUp(self):
        super().setUp()
        self.flags["paragraph_comments"] = self.store.paragraph_comments = True
        self.enterContext(patch.object(collab.inbox, "paragraphs", return_value=[]))

    def test_carried_paragraph_keeps_distinct_comments(self):
        path = REVIEW_PAGE + "?tab=changes"
        def annotate(text):
            card = next(c for c in soup(self.call(OWNER, path)).select("article") if "green" in c.text)
            payload = fields(card.find("button", string="Post note"))
            self.call(OWNER, path, dict(payload, text=text), 303)

        annotate("First observation.")
        self.send(SECOND)
        annotate("Second observation.")
        subs = self.store.threads.rows[self.cid]["submissions"]
        first, second = [s["paragraph_comments"][0] for s in subs]
        self.assertEqual(first["paragraph"], second["paragraph"])
        self.assertEqual(collab.inbox.paragraph(first)["status"], "open")
        history = soup(self.call(SENDER, REVIEW_PAGE + "?tab=rounds"))
        notes = history.select(".paragraph-note")
        self.assertEqual(len(notes), 2)
        self.assertIn("on round 2", notes[0].text)
        self.assertIn("Second observation.", notes[0].text)
        self.assertIn("on round 1", notes[1].text)
        self.assertIn("First observation.", notes[1].text)

    def test_human_request_and_verdict_share_a_round(self):
        path = REVIEW_PAGE + "?tab=changes"
        look = collab.LOOK
        self.assertNotIn("Add a note", self.call(look, path))
        self.call(OWNER, REVIEW_PAGE, self.form(OWNER, "ask", pen=look["name"]), 303)
        payload = dict(fields(soup(self.call(look, path)).find("button", string="Post note")), text=NOTE)
        self.call(dict(look, revoked=True), path, payload, 404)
        self.call(look, path, payload, 303)
        self.call(look, REVIEW_PAGE, self.form(look, "needs", summary="Check colour."), 303)
        self.assertIn("Add a note", self.call(look, path))
        self.assertNotIn(look["id"], self.call(SENDER, path))
        self.send(SECOND)
        self.assertNotIn("Add a note", self.call(look, path))
        self.assertIn("Needs changes on round 1", self.call(OWNER, path))
        self.assertIn(NOTE, soup(self.call(SENDER, path)).text)
        self.call(look, path, fields(soup(self.call(look, path)).find("button", string="Mark settled")), 303)
        self.assertIn("Settled", self.call(SENDER, path))
        self.assertNotIn(NOTE, str(self.store.thread_list(collab.FID)))


if __name__ == "__main__":
    unittest.main()
