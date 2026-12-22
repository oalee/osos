"""Offline rehearsal with only the three opening flags in a temporary in-memory config."""
import json
import shutil
import subprocess
import unittest
from unittest.mock import patch

import test_journey_fix as journey
from test_journey_fix import FID, PAGE, REASON, ROOT, proposals, soup

FLAGS = ("open_copies", "proposal_pages", "proposal_rounds")
DECLINE = "Please cite the observation."
CREDIT = "Accepted edits credited to Brook."


class Opening(unittest.TestCase):
    def setUp(self):
        f = self.fixture = journey.Member()
        self.addCleanup(f.doCleanups)
        f.setUp()
        flags = f.store.cfg["features"]
        flags.clear()
        flags.update(dict.fromkeys(FLAGS, True))
        self.owner, self.writer = f.owner, f.writer

    def decide(self, part, status, reason=""):
        body = dict(id=FID, tids=[part["id"]], status=status, reason=reason,
                    shown={part["id"]: part["new_plain"]})
        response = self.owner.send("/api/changedecide", body, prefix="/edit", editor=True)
        self.assertEqual(response[0], 200, response[2])

    def test_admit_ask_resend_partial_credit_and_next_first_look(self):
        f = self.fixture
        sent = f.submit("green")
        ticket = sent["id"]
        self.assertTrue(sent["held"])
        self.assertEqual(self.owner.send(PAGE)[0], 404)
        f.moderate(ticket)
        self.assertEqual(f.f.b.send(PAGE)[0], 404)
        form = soup(self.owner.send(PAGE)[2]).select_one('form:has([value="return"])')
        request = dict(action="return", reason=REASON, revision=form.select_one('[name="revision"]')["value"])
        self.assertEqual(self.writer.send(PAGE, request)[0], 403)
        self.assertEqual(self.owner.send(PAGE, dict(request, reason=""))[0], 400)
        with patch.dict(f.f.flags, proposal_rounds=False):
            self.assertEqual(self.owner.send(PAGE, request)[0], 404)
        self.assertEqual(self.owner.send(PAGE, request)[0], 303)
        self.assertIn(REASON, self.writer.send(PAGE)[2])
        self.assertIn("#copy=first", self.writer.send(PAGE)[2])
        again = f.submit("red")
        self.assertEqual((again["id"], again["sent"], again["number"], again["held"]), (ticket, 2, 1, False))
        self.assertEqual(self.owner.send(PAGE, request)[0], 409)
        rounds = self.writer.send(PAGE + "?tab=rounds")[2]
        for label in ("Round 1", "Round 2", REASON):
            self.assertIn(label, rounds)
        threads = f.f.threads[FID]
        first, second = proposals.parts(threads, threads[ticket])
        self.decide(second, "rejected", DECLINE)
        self.assertNotIn(CREDIT, self.writer.send("/account/")[2])
        self.decide(first, "accepted")
        self.assertEqual(f.f.text[FID], "A red bird.\n\nAnother bird.")
        for path in (PAGE, "/account/"):
            html = self.writer.send(path)[2]
            self.assertEqual(html.count(CREDIT), 1)
            self.assertEqual(html.count("Thank you for improving the paper."), 1)
            self.assertIn("Accepted in part", html)
            self.assertIn("when we next publish updated profiles on the site", html)
            self.assertNotIn(CREDIT, self.owner.send(path)[2])
        self.assertEqual(len(soup(html).select("#submissions li")), 1)
        self.assertIn("/edit" + PAGE, html)
        self.assertIn(DECLINE, self.writer.send(PAGE)[2])
        self.assertIn(CREDIT, f.store.proposal_status(f.user, ticket)["credit"])
        self.assertFalse(f.store.can_open(f.user, "First"))
        before = f.f.text[FID]
        next_send = f.submit("purple")
        self.assertTrue(next_send["held"])
        self.assertNotEqual(next_send["id"], ticket)
        self.assertNotIn(next_send["id"], threads)
        self.assertEqual(f.f.text[FID], before)
        self.assertIn("purple", self.owner.send("/account/inbox/")[2])
        self.assertEqual(self.owner.send(PAGE.replace("/1/", "/2/"))[0], 404)
        f.moderate(next_send["id"])
        next_change = threads[next_send["id"]]
        self.assertEqual(next_change["number"], 2)
        self.assertEqual(next_send["paragraphs"], 1)
        only, = proposals.parts(threads, next_change)
        self.assertEqual(only["new_plain"], "A purple bird.")
        self.assertTrue(only["conflict"])
        for empty in (" ", "Kept the current wording."):
            response = self.owner.send("/api/changedecide", dict(id=FID, tids=[only["id"]],
                status="rejected", reason=empty), prefix="/edit", editor=True)
            self.assertEqual(response[0], 400)
        why = "The field notes confirm red."
        self.decide(only, "rejected", why)
        self.assertIn(why, self.writer.send(PAGE.replace("/1/", "/2/"))[2])
        status = f.store.copy_status(f.user, "Copy by Brook")
        self.assertFalse(status["outstanding"])
        self.assertEqual([x["reason"] for x in status["changes"] if x["omitted"]], [why, DECLINE])
        self.assertIn("declined", self.resend(400))
        # Revise the older declined edit only. The more recent one stays out.
        draft = "A purple bird.\n\nAnother large bird."
        units = proposals.units(journey.BASE, draft, str, "paper.md")
        f.f.head = "large"
        f.f.drafts["large"] = draft
        f.store._copy_units = lambda *a: (units, [("paper.md", journey.BASE, draft, 0)])
        third = json.loads(self.resend(200))
        self.assertEqual(third["paragraphs"], 1)
        f.moderate(third["id"])
        revised, = proposals.parts(threads, threads[third["id"]])
        self.assertEqual(revised["new_plain"], "Another large bird.")

    def resend(self, code, **fields):
        f = self.fixture
        status = f.store.copy_status(f.user, "Copy by Brook")
        data = dict(action="send", copy="Copy by Brook", summary="Updated summary",
                    wording_only=True, fingerprint=status["fingerprint"], **fields)
        result = self.writer.send("/api/copy", data, prefix="/edit", editor=True)
        self.assertEqual(result[0], code, result[2])
        return result[2]

    def test_returning_after_group_decline(self):
        f = self.fixture
        ticket = f.submit("green")["id"]
        f.moderate(ticket)
        threads = f.f.threads[FID]
        parts = proposals.parts(threads, threads[ticket])
        self.assertEqual(len(parts), 2)
        data = dict(id=FID, tids=[p["id"] for p in parts], status="rejected",
                    shown={p["id"]: p["new_plain"] for p in parts}, reason=DECLINE)
        result = self.owner.send("/api/changedecide", data, prefix="/edit", editor=True)
        self.assertEqual(result[0], 200, result[2])
        self.assertEqual(f.f.text[FID], journey.BASE)
        self.assertEqual(f.f.drafts["green"], "A green bird.\n\nAnother small bird.")
        self.assertEqual([p["reason"] for p in parts], [DECLINE, DECLINE])
        f.f.c["base_version"] = 1
        account = soup(self.writer.send("/account/")[2])
        self.assertEqual(account.select_one("#copies a")["href"], "/edit/#fork=first&lang=en")
        self.assertIn("version 4", account.select_one("#copies").text)
        self.assertEqual(account.select_one("#submissions").text.count(DECLINE), 1)
        self.assertNotIn(CREDIT, account.text)
        self.assertIn("Revise my copy", self.writer.send("/account/inbox/")[2])
        receipt = self.writer.send(PAGE)[2]
        self.assertIn("Unchanged declined edits are left out", receipt)
        self.assertIn("#copy=first", receipt)
        self.assertNotIn("Revise my copy", self.owner.send(PAGE)[2])
        with patch.object(f.store, "copy_info", return_value={"copy": None}):
            self.assertNotIn("Revise my copy", self.writer.send(PAGE)[2])

    def test_return_requires_wording_or_private_reply(self):
        f = self.fixture
        ticket = f.submit("green")["id"]
        f.moderate(ticket)
        form = soup(self.owner.send(PAGE)[2]).select_one('form:has([value="return"])')
        request = dict(action="return", reason=REASON, revision=form.select_one('[name="revision"]')["value"])
        self.assertEqual(self.owner.send(PAGE, request)[0], 303)
        for fields in ({}, dict(reply="  "), dict(reply="...")):
            self.assertIn("No wording changed", self.resend(400, **fields))
        self.resend(422, reply="@private")
        self.resend(400, reply="a" * 301)
        self.assertEqual(f.f.threads[FID][ticket]["sent"], 1)
        reply = "I checked <both> observations."
        # A copy-only sender cannot supply a task link, even an explicit JSON null.
        self.resend(403, reply=reply, fixes=None)
        result = json.loads(self.resend(200, reply=reply))
        self.assertEqual((result["sent"], result["id"]), (2, ticket))
        for suffix in ("", "?tab=rounds", "?tab=discussion"):
            self.assertIn(reply, soup(self.owner.send(PAGE + suffix)[2]).text)
        self.assertEqual(len(proposals.parts(f.f.threads[FID], f.f.threads[FID][ticket])), 2)

    def test_moderator_decline_after_draft_changes(self):
        f = self.fixture
        ticket = f.submit("green")["id"]
        result = self.owner.post("inbox", project="First", operation="decline",
                                 handle="brook", reason=DECLINE, ticket=ticket)
        self.assertEqual(result[0], 303)
        with patch.object(f.store, "_copy_units", return_value=([], [])):
            status = f.store.copy_status(f.user, "Copy by Brook")
        self.assertEqual(status["changes"], [])
        self.assertEqual([(p["state"], p["reason"]) for p in status["request"]["paragraphs"]],
                         [("declined", DECLINE)] * 2)
        self.assertNotIn("credit", status["request"])

    def test_plan_and_opening_flags(self):
        plan = (ROOT / "docs/design/opening-plan.md").read_text()
        first = plan.split("## Recommended opening order")[1].split("2. **")[0]
        flags = json.loads((ROOT / "editor/config.json").read_text())["features"]
        for flag in FLAGS:
            self.assertIn("`" + flag + "`", first)
            self.assertIs(flags[flag], True)
        self.assertIs(flags["public_copies"], False)
        self.assertIn("paper/open-science-civic-tech/v2", plan)

    @unittest.skipUnless(shutil.which("node"), "JavaScript checks require Node")
    def test_runtime_switch_and_banner(self):
        subprocess.run(["node", ROOT / "tests/open_step1.mjs"], check=True)


if __name__ == "__main__":
    unittest.main()
