"""Step 2 with synthetic sessions, in-memory manuscripts and real HTTP handlers."""
from copy import deepcopy
import json
import unittest
from unittest.mock import patch
from urllib.parse import urlencode

import test_open_step3 as fixtures
from test_journey_fix import BASE, FID, PAGE, ROOT, REASON, auth, contributions, proposals, server, soup
from e2e_step2 import sent_at
import marks
import advice

ACCOUNT = "/account/inbox/"
INBOX = "/api/inbox"
SUMMARY = "Colour correction"
SECOND = "Describe the second bird"
WLF = "WLF/paper.md"
NOTE = "Please cite the field guide."
CONFIRM = "The field guide confirms the colour."


def detail(ticket, fid=FID):
    return INBOX + "?" + urlencode(dict(id=fid, review=ticket))


class Step2(unittest.TestCase):
    def setUp(self):
        # Reuse the two-paper fixture, before any of the Step 3 switches.
        x = self.x = fixtures.Step3()
        self.addCleanup(x.doCleanups)
        x.setUp()
        self.enterContext(patch.object(server.review_session.say, "answer_days", return_value=7))
        self.f = x.f
        self.owner, self.reviewer, self.guest = x.owner, x.first, x.guest
        _, self.member = self.f.account("juniper")
        uid, self.other = self.f.account("willow")
        x.db.execute("INSERT INTO roles VALUES(?, 'Second', 'author')", (uid,))
        self.ticket = x.fixture.submit("green")["id"]
        # A second sender with a separate saved branch, as in e2e_step2.seed.
        _, cedar = self.f.account("cedar")
        draft = BASE.replace("Another", "A second")
        part, = proposals.units(BASE, draft, str, "paper.md")
        form = proposals.check_form(dict(summary=SECOND, wording_only=True), [part["key"]], x.store.privacy_warn)
        payload = dict(title=SECOND, form=form, slug="first", doc="paper.md", base_version=2,
                       base="start", head="cedar", branch="copy/cedar", copy="Copy by Cedar",
                       before=BASE, after=draft, paragraphs=[{k: part[k] for k in ("key", "n", "before", "after")}])
        self.second, held = contributions.admit(x.db, auth.user_for_cookie(cedar.session), "First",
                                                 "proposal", payload, server.Api)
        self.assertTrue(held)

    def admit(self):
        for i, (ticket, handle) in enumerate(((self.ticket, "brook"), (self.second, "cedar"))):
            with patch.object(server.review, "now", return_value=sent_at(i)):
                self.x.fixture.moderate(ticket, handle=handle)

    def excluded_papers(self):
        # Simulate misplaced private threads, even a stale WLF grant. Neither
        # the name nor the counts may appear in the First author's queue.
        self.x.store.review_papers["WLF"] = dict(self.f.sp, label="WLF", slug="wlf")
        self.x.db.execute("INSERT INTO roles VALUES(?, 'WLF', 'author')", (self.f.mod,))
        for fid, title in ((fixtures.OTHER, "Other paper only"), (WLF, "WLF only")):
            rows = self.f.threads[fid] = deepcopy(self.f.threads[FID])
            for sid in rows.pop(self.second)["suggestions"]:
                del rows[sid]
            # Keep the same ticket to force scope checks on the document too.
            rows[self.ticket].update(summary=title, title=title)

    def invitations(self):
        # The reviewer must already be known on this paper. No directory bypass.
        self.x.thread(self.reviewer)
        _, self.unasked = self.x.reviewer("pine", "First")
        self.x.enable("inbox_invited", "review_requests")

    def check_reviews(self):
        change = self.f.threads[FID][self.ticket]
        answers = advice.human_answers(change)
        self.assertEqual([(a["name"], a["answer"], a["summary"]) for a in answers],
                         [("Ash", "needs", NOTE), ("Birch", "right", CONFIRM)])
        self.assertEqual(change["status"], "open")
        self.assertEqual(marks.clean(self.f.text[FID]), BASE)
        self.assertFalse(self.x.inbox(self.reviewer)["waiting"])
        for who in (self.owner, self.reviewer):
            html = soup(who.send(PAGE)[2])
            self.assertEqual([e.text for e in html.select(".timeline .verdict")],
                             ["Round 1 · Needs changes", "Round 1 · Looks right"])
        for who in (self.member, self.other, self.guest):
            code, _, body = who.send(PAGE)
            self.assertEqual(code, 404)
            self.assertNotIn(NOTE, body)

    def test_opening_switches(self):
        flags = json.loads((ROOT / "editor/config.json").read_text())["features"]
        # Steps 2 and 3 live since 2026-12-22; inbox_decisions is not part of them
        live = dict(inbox=True, review_session=True, inbox_invited=True, review_requests=True, inbox_decisions=False)
        self.assertEqual({k: flags[k] for k in live}, live)

    def test_final_paragraph_suggestions_preserve_the_original_ending(self):
        for ending in ("", "\n", "  \n"):
            text = BASE + ending
            marked, edits = proposals.plan(text, text + "\n\nExtra.", text, str)
            self.assertEqual(len(edits), 1)
            self.assertEqual(marks.clean(marked), text)

    def test_scope_and_revocation(self):
        x = self.x
        self.assertFalse(x.inbox(self.owner)["waiting"])
        for who in (self.member, self.other, self.reviewer):
            self.assertNotIn(SUMMARY, who.send(ACCOUNT)[2])
        self.assertEqual(self.guest.send(ACCOUNT)[0], 303)
        self.admit()
        self.excluded_papers()
        view = x.inbox(self.owner)
        self.assertEqual([r["summary"] for r in view["waiting"]], [SUMMARY, SECOND])
        self.assertEqual([r["tid"] for r in view["review_order"]], [self.ticket, self.second])
        self.assertNotIn("WLF", str(view))
        self.assertEqual(x.inbox(self.other)["waiting"][0]["summary"], "Other paper only")
        self.assertEqual(x.inbox(self.member), dict(waiting=[], yours=[], errors=[]))
        x.api(self.owner, detail(self.ticket, WLF), code=403)
        x.api(self.owner, detail(self.ticket, fixtures.OTHER), code=404)
        x.api(self.guest, INBOX, code=401)
        x.api(self.reviewer, INBOX, code=404)
        item = x.api(self.owner, detail(self.ticket))
        part = item["paragraphs"][0]
        data = dict(id=FID, proposal=self.ticket, review_revision=item["revision"], status="accepted",
                    tids=[part["id"]], shown={part["id"]: part["after"]}, reason=CONFIRM)
        for switch in ("inbox", "review_session"):
            with patch.dict(x.flags, {switch: False}):
                x.api(self.owner, detail(self.ticket), code=404)
                x.api(self.owner, "/api/changedecide", data, 404)
        x.revoke(self.f.mod)
        for who in (self.owner, self.other, self.member, self.reviewer):
            x.api(who, detail(self.ticket), code=404)
            x.api(who, "/api/changedecide", data, 403)
        self.assertEqual(marks.clean(self.f.text[FID]), BASE)

    def test_sequential_decisions(self):
        self.admit()
        x = self.x
        for ticket, status, reason in [(self.ticket, "accepted", CONFIRM),
                                        (self.ticket, "rejected", NOTE), (self.second, "returned", REASON)]:
            row = x.inbox(self.owner)["review_order"][0]
            self.assertEqual(row["tid"], ticket)
            item = x.api(self.owner, detail(ticket))
            data = dict(id=FID, proposal=ticket, review_revision=item["revision"], status=status, reason=reason)
            if status != "returned":
                part = next(p for p in item["paragraphs"] if p["state"] == "open")
                data.update(tids=[part["id"]], shown={part["id"]: part["after"]})
            x.api(self.owner, "/api/changedecide", data)
            if status == "accepted":
                x.api(self.owner, "/api/changedecide", data, 409)
        self.assertFalse(x.inbox(self.owner)["waiting"])
        self.assertEqual(self.f.text[FID], BASE.replace("blue", "green"))
        self.assertIn(NOTE, x.writer.send(PAGE)[2])

    def test_invited_reviews_are_advice(self):
        self.admit()
        self.invitations()
        x = self.x
        x.submit_form(self.owner, x.form(self.owner, "ask", pen="Ash"))
        row, = x.inbox(self.reviewer)["waiting"]
        self.assertEqual((row["tid"], row["state"]), (self.ticket, "asked"))
        self.assertFalse(x.inbox(x.second)["waiting"])
        self.assertFalse(x.inbox(self.unasked)["waiting"])
        self.assertIsNone(soup(self.unasked.send(PAGE)[2]).aside.select_one("[name=summary]"))
        x.api(self.reviewer, detail(self.ticket), code=404)
        x.submit_form(self.reviewer, x.form(self.reviewer, "needs", summary=NOTE))
        x.submit_form(self.owner, x.form(self.owner, "right", summary=CONFIRM))
        self.check_reviews()


if __name__ == "__main__":
    unittest.main()
