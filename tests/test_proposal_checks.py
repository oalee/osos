"""English paper checks through the in-memory proposal and HTTP fixtures."""
from copy import deepcopy
import unittest
from unittest.mock import patch

from bs4 import BeautifulSoup

import test_fp0304
from test_fp0304 import BASE, FIRST, SECOND, OWNER, SENDER, PAGE, proposals, server
from test_fp05c8 import Fixture
import proposal_checks


CHECKS = PAGE + "?tab=checks"
LINK = 'href="?tab=checks"'


class RoundChecks(Fixture):
    form = test_fp0304.Loop.form

    def propose(self, text, **evidence):
        self.text = text
        view = self.store.copy_status(SENDER, "Mine")
        key = view["changes"][0]["key"]
        claim = dict(statement="Birds sing.", paragraphs=[key], **evidence)
        return self.store.send_change(SENDER, dict(
            copy="Mine", title="Bird colours", summary="Compare the observations.",
            claims=[claim], fingerprint=view["fingerprint"]))

    def rounds(self, user=OWNER):
        page = BeautifulSoup(self.call(user, CHECKS), "html.parser")
        self.assertIsNotNone(page.select_one('a[href="?tab=checks"][aria-current="page"]'))
        return [d for d in page.select("details") if d.summary.text.startswith("Round ")]

    @staticmethod
    def marks(detail):
        return {li["data-check"]: li.b.text for li in detail.select("li[data-check]")}

    def test_rounds_recheck_original_claim_citation_privacy_and_base(self):
        cid = self.propose("Blue [@missing].\n\nAnother green bird.", evidence="needs")["id"]
        self.copy["base_version"] = self.store.review_papers["One"]["released_version"] = 4
        self.propose("Red [@bird].\n\nAnother green bird.", evidence="needs", settle="Count songs.")
        self.propose("Grey [@bird].\n\nAnother green bird.", evidence="source", source="Field notes")
        self.text = "Unsent [@missing]."
        self.store.privacy_warn = lambda text: "Blue" in text
        original = deepcopy(self.store.threads.rows)
        for user in (SENDER, OWNER):
            latest, middle, first = self.rounds(user)
            self.assertTrue(latest.has_attr("open"))
            self.assertFalse(first.has_attr("open"))
            self.assertIn("Round 3", latest.summary.text)
            self.assertEqual(set(self.marks(latest).values()), {"Pass"})
            self.assertEqual(self.marks(middle), dict.fromkeys(
                ["privacy", "citations", "claims", "version"], "Pass"))
            self.assertEqual(self.marks(first), dict.fromkeys(
                ["privacy", "citations", "claims", "version"], "Failed"))
            self.assertIn("based on version 3", first.text)
            self.assertIn("current version is 4", first.text)
            self.assertIn("saved changes", first.text)
            page = self.call(user, CHECKS)
            for hidden in ("Blue", "Unsent", "@missing", "Field notes", "Count songs.", cid,
                           "/fixture", "head-", "copy/private"):
                self.assertNotIn(hidden, page)
        self.assertEqual(original, self.store.threads.rows)
        self.assertEqual(original[cid]["status"], "open")
        self.store.review_papers["One"]["released_version"] = 5
        self.flags["copy_updates"] = True
        self.assertEqual(self.call(SENDER, CHECKS).count("Update my copy"), 1)
        self.assertNotIn("Update my copy", self.call(OWNER, CHECKS))
        self.assertEqual([self.marks(d)["version"] for d in self.rounds()], ["Failed"] * 3)

    def test_legacy_passages_include_carried_edits_without_inheriting_other_claims(self):
        self.flags["proposal_checks"] = False
        text = "Blue.\n\nAnother green bird [@missing]."
        key = proposals.units(BASE, text, str, "text.md")[1]["key"]
        cid = self.send(text, title="Birds", paragraph_reasons={key: "Earlier note."})["id"]
        self.propose(text.replace("Blue", "Red"), evidence="needs")
        self.send(SECOND)
        change = self.store.threads.rows[cid]
        self.assertNotIn("check_input", change)
        change["submissions"][0].pop("base_version")
        self.flags["proposal_checks"] = True
        self.store.privacy_warn = lambda text: "Earlier note." in text
        latest, middle, first = self.rounds()
        self.assertEqual(self.marks(first), dict(privacy="Failed", citations="Failed", claims="Pass"))
        self.assertIn("starting version was not recorded", first.text)
        self.assertEqual(self.marks(middle), dict(privacy="Failed", citations="Failed",
                                                 claims="Failed", version="Pass"))
        self.assertEqual(self.marks(latest), dict(privacy="Pass", citations="Pass",
                                                 claims="Pass", version="Pass"))

    def test_send_blocked_only_for_privacy_and_unavailable_scan(self):
        cid = self.propose("Blue [@missing].", evidence="needs")["id"]
        before = deepcopy(self.store.threads.rows)
        for ready, text, status in [(True, "privateword", 422), (False, SECOND, 503)]:
            self.store.privacy_ready = lambda: ready
            with self.assertRaises(server.Api) as error:
                self.send(text)
            self.assertEqual(error.exception.code, status)
        self.assertEqual(before, self.store.threads.rows)
        only, = self.rounds()
        self.assertEqual(self.marks(only)["privacy"], "Unavailable")
        self.assertNotIn("privateword", self.call(OWNER, CHECKS))
        self.assertEqual(before[cid]["sent"], 1)

    def test_wrong_snapshot_missing_release_and_incomplete_round(self):
        cid = self.send()["id"]
        self.send(SECOND)
        change = self.store.threads.rows[cid]
        change["check_input"].update(head="old", text="privateword [@missing].")
        self.store.review_papers["One"].pop("released_version")
        latest, earlier = self.rounds()
        for detail in (latest, earlier):
            self.assertEqual(self.marks(detail), dict(privacy="Pass", citations="Pass", claims="Pass"))
            self.assertIn("current version is unavailable", detail.text)
        # A partial round is not evidence that the whole round passed.
        change["submissions"][0]["parts"].append("missing")
        latest, = self.rounds()
        self.assertIn("Round 2", latest.summary.text)
        change["submissions"][1]["parts"].append("missing")
        self.assertNotIn(LINK, self.call(OWNER))
        self.assertNotIn("data-check", self.call(OWNER, CHECKS))

    def test_no_empty_tab_and_no_checks_across_access_boundaries(self):
        self.send()
        self.send(SECOND)
        with patch.object(proposal_checks, "submitted", return_value={}):
            self.assertNotIn(LINK, self.call(OWNER))
            self.assertNotIn(LINK, self.call(OWNER, CHECKS))
        self.flags["proposal_checks"] = False
        self.assertNotIn(LINK, self.call(SENDER, CHECKS))
        self.flags.update(proposal_checks=True, public_copies=True)
        self.copy.update(visibility="public", public_head=self.copy["head"])
        withdraw = self.form(SENDER, "withdraw")
        with patch.object(proposal_checks, "evaluate", side_effect=AssertionError):
            for user in (None, dict(SENDER, id="peer"), dict(SENDER, revoked=True), dict(OWNER, ai=True)):
                page = self.call(user, CHECKS)
                self.assertNotIn(LINK, page)
                self.assertNotIn("data-check", page)
            self.call(SENDER, PAGE, withdraw, 303)
            self.assertNotIn("data-check", self.call(OWNER, CHECKS))

    def test_history_only_on_english_checks_tab_with_rounds_enabled(self):
        self.send(FIRST)
        self.send(SECOND)
        with patch.object(proposal_checks, "evaluate", wraps=proposal_checks.evaluate) as run:
            self.assertIn(LINK, self.call(OWNER))
            self.assertEqual(run.call_count, 1)
        with patch.object(proposal_checks, "by_round", side_effect=AssertionError):
            self.assertEqual(self.call(OWNER, CHECKS.replace("/en/", "/fa/")).count("data-check="), 7)
        self.flags["proposal_rounds"] = False
        latest, = self.rounds()
        self.assertIn("Round 2", latest.summary.text)


if __name__ == "__main__":
    unittest.main()
