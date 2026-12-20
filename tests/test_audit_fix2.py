"""Private proposal and account UI, synthetic releases and in-memory stores only."""
import os
import shutil
import subprocess
import unittest
from unittest.mock import patch

import test_fp0304 as rounds
import test_fp05c8 as checks
import test_cj1718 as reports
import test_open_signup as members
import test_public_copies as copies
import decisions
import inbox
import proposal_checks
import release_status


class Audit(unittest.TestCase):
    def fixture(self, case):
        obj = case()
        self.addCleanup(obj.doCleanups)
        obj.setUp()
        return obj

    def test_checks_by_access_and_result(self):
        f = self.fixture(checks.Fixture)
        f.send()
        path = rounds.PAGE + "?tab=checks"
        f.flags["proposal_checks"] = False
        self.assertIn("Checks · Unavailable", f.call(path=path))
        f.flags["proposal_checks"] = True
        with patch.object(proposal_checks, "submitted", return_value={}):
            self.assertIn("Checks are running", f.call(path=path))
        self.assertIn("Checks · Unavailable", f.call(dict(rounds.SENDER, id="other"), path))
        f.store.privacy_ready = lambda: False
        self.assertIn('data-check="privacy"><b>Unavailable', f.call(path=path))
        f.store.privacy_ready = lambda: True
        f.store.review_papers["One"]["released_version"] = 4
        self.assertIn('data-check="version"><b>Failed', f.call(path=path))
        self.assertNotIn("Update my copy", f.call(path=path))
        f.flags["copy_updates"] = True
        self.assertIn('href="/edit/?lang=en&amp;update=1#copy=sample">Update my copy', f.call(path=path))
        self.assertNotIn("Update my copy", f.call(rounds.OWNER, path))
        f.copy["base_version"] = 4
        self.assertNotIn("Update my copy", f.call(path=path))

    def test_original_and_owner_precede_title(self):
        f = self.fixture(copies.Copies)
        f.releases[4] = copies.ORIGINAL
        page = f.call("own/", f.writer).split('name="title"')[0]
        self.assertIn("You own the new paper", page)
        self.assertIn("Based on “A study”, version 4, by Original author.", page)
        self.assertIn("sends no changes to the original", page)
        self.assertNotIn("hidden", page)
        self.assertFalse(f.projects)
        f.store.privacy_ready = lambda: False
        self.assertNotIn("Original author", f.call("own/", f.writer))

    def test_first_look_and_next_review(self):
        f = self.fixture(members.SignupFixture)
        f.store.cfg["features"]["inbox"] = True
        f.join()
        owner = f.author("maintainer")
        self.assertTrue(f.comment()["held"])
        page = owner.send("/account/inbox/")[2]
        self.assertIn("Show in member discussion", page)
        self.assertIn('href="/edit/inbox/">Review proposals after the first look', page)
        status, _, personal = f.b.send("/account/inbox/")
        self.assertEqual(status, 200)
        self.assertIn("Your contributions", personal)
        self.assertNotIn("Show in member discussion", personal)
        self.assertNotIn("Review proposals after the first look", personal)

    def test_queue_labels(self):
        f = self.fixture(members.SignupFixture)
        owner = f.author()
        f.store.cfg["features"].update(inbox=True, inbox_decisions=True)
        view = dict(errors=[], waiting=[dict(kind="change"), dict(kind="change", state="asked")],
                    paper_reports={"reviews": 2, "results": 1})
        with patch.object(decisions, "present", return_value=view):
            page = owner.send("/account/for-you/")[2]
        for label in ("First look", "Decide which wording", "Give a second opinion",
                      '#reviews">Answer review points', '#results">Check reports from people who repeated the work'):
            self.assertIn(label, page)

    def test_decision_at_zero_and_release(self):
        f = self.fixture(rounds.Loop)
        cid = f.send(title="Colour correction")["id"]
        self.assertIn("Waiting for the author to review your proposal", f.call())
        tids = f.store.threads.rows[cid]["suggestions"]
        f.store.change_decide(rounds.FID, rounds.OWNER, dict(tids=tids, status="accepted"))
        view = f.view()
        self.assertEqual(view["waiting"], [])
        f.flags["release_status"] = True
        dest = '/en/papers/sample/versions/#v3'
        with patch.object(release_status, "released", return_value=None):
            self.assertNotIn(dest, f.call())
        with patch.object(release_status, "listing", return_value=[dict(number=1, version=3, paragraph=1)]):
            self.assertIn(dest, f.call())
        member = self.fixture(members.SignupFixture)
        member.join()
        member.store.cfg["features"]["inbox"] = True
        with patch.object(inbox, "project", return_value=view):
            page = member.b.send("/account/for-you/")[2]
            self.assertIn("Waiting for you · 0", page)
            self.assertIn('href="/edit' + rounds.PAGE + '">Accepted', page)
            self.assertNotIn("One/text.md", page)
            self.assertNotIn("Colour correction", member.b.send("/api/me")[2])

    def test_review_credit_after_approval(self):
        f = self.fixture(reports.Reports)
        f.act(f.reviewer, **dict(reports.SHEET, credit="unnamed"))
        self.assertNotIn("Check review credit", f.panel(f.reviewer))
        f.resolve()
        f.respond()
        self.assertIn(f'/en/papers/{reports.SLUG}/versions/#v2">Check review credit', f.panel(f.reviewer))
        self.assertNotIn("Silver Ash", f.panel(f.reviewer))

    def test_controls(self):
        node = os.getenv("NODE") or shutil.which("node")
        if not node:
            self.skipTest("Node required for editor controls")
        for script in ("copy_update.mjs", "writer_comments.mjs", "audit_fix2.mjs"):
            subprocess.run([node, rounds.ROOT / "tests" / script], cwd=rounds.ROOT, check=True)


if __name__ == "__main__":
    unittest.main()
