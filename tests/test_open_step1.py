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
            self.assertIn("Accepted in part", html)
            self.assertIn("next profile export and site release", html)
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
        self.assertEqual(threads[next_send["id"]]["number"], 2)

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

    def test_plan_and_defaults(self):
        plan = (ROOT / "docs/design/opening-plan.md").read_text()
        first = plan.split("## Recommended opening order")[1].split("2. **")[0]
        flags = json.loads((ROOT / "editor/config.json").read_text())["features"]
        for flag in FLAGS:
            self.assertIn("`" + flag + "`", first)
            self.assertIsInstance(flags[flag], bool)
        self.assertIs(flags["public_copies"], False)
        self.assertIn("paper/open-science-civic-tech/v2", plan)

    @unittest.skipUnless(shutil.which("node"), "JavaScript checks require Node")
    def test_runtime_switch_and_banner(self):
        subprocess.run(["node", ROOT / "tests/open_step1.mjs"], check=True)


if __name__ == "__main__":
    unittest.main()
