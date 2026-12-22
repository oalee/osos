"""FP-10 / J13. Only an owner-confirmed release can complete a code proposal."""
import io
import json
from pathlib import Path
from unittest.mock import mock_open, patch
import unittest

from test_fp1011 import AccountFixture, MAIL, intake, patch_box


class CodeRelease(AccountFixture):
    def setUp(self):
        super().setUp()
        self.fixture_queue()
        self.cfg["features"]["release_status"] = True
        self.enterContext(patch.object(patch_box, "check", return_value=True))
        self.submit()
        self.row = self.rows.pop()
        self.key = self.row["receipt_hash"]
        self.decision = dict(kind="code", id=self.row["id"], state="accepted",
                             date="2025-01-02", ref="/private/work", receipt_hash=self.key)
        self.outcomes = [self.decision]
        self.cfg["code_releases"] = {self.row["id"]: "20250103-123456"}
        self.live = "Live since release 20250103-123456"
        # Both views read the same synthetic ledger. Keep the actual receipt lookup.
        self.enterContext(patch.object(intake.receipts, "open", mock_open(), create=True))
        self.enterContext(patch.object(intake.receipts.fcntl, "flock"))
        self.read = self.enterContext(patch.object(Path, "open", autospec=True, side_effect=self.stream))
        self.enterContext(patch.object(Path, "exists", return_value=True))

    def submit(self):
        status, response = self.api(dict(code=self.code(), title="Alert", why="Check",
                                         credit="yes", branch="f"*64, patch=MAIL))
        self.assertEqual(status, 201)
        self.url = json.loads(response)["url"]

    def stream(self, path, *args, **kwargs):
        self.assertEqual(path, Path("/fixtures/queue").with_name("outcomes.jsonl"))
        return io.StringIO("".join(json.dumps(row) + "\n" for row in self.outcomes))

    def pages(self):
        for url in ("/account/", self.url):
            status, headers, body = self.b.send(url)
            self.assertEqual(status, 200)
            self.assertEqual(headers["Cache-Control"], "no-store")
            for secret in (self.key, self.row["id"], "/private/work", "check.py"):
                self.assertNotIn(secret, body)
            yield body

    def test_owner_confirmation_and_rollback(self):
        for state in ("accepted", "published"):
            self.decision["state"] = state
            for body in self.pages():
                self.assertEqual(body.count(self.live), 1)
        self.cfg["code_releases"].clear()
        for body in self.pages():
            self.assertIn("Release unconfirmed", body)
            self.assertNotIn("Live", body)

    def test_wrong_round_invalid_and_future_releases(self):
        for stamp in ("20250101-123456", "20250230-123456", "29990101-000000", "/private/work", 1):
            self.cfg["code_releases"][self.row["id"]] = stamp
            for body in self.pages():
                self.assertIn("Release unconfirmed", body)
        self.cfg["code_releases"] = {"other": "20250103-123456"}
        for body in self.pages():
            self.assertIn("Release unconfirmed", body)

    def test_latest_decision_and_reopened_patch(self):
        self.outcomes.append(dict(self.decision, state="not-published"))
        for body in self.pages():
            self.assertNotIn(self.live, body)
        self.outcomes.pop()
        self.rows.append(dict(self.row, returned="Please revise"))
        for url in ("/account/", self.url):
            self.assertNotIn(self.live, self.b.send(url)[2])
        self.submit()
        self.assertEqual(self.rows[0]["round"], 2)
        self.assertNotIn(self.live, self.b.send("/account/")[2])

    def test_single_scan_for_recent_proposals_and_unavailable_ledger(self):
        self.submit()
        self.rows.clear()
        self.read.reset_mock()
        status, _, account = self.b.send("/account/")
        self.assertEqual(status, 200)
        self.assertEqual(account.count(self.live), 1)
        self.read.assert_called_once()
        self.read.side_effect = OSError()
        status, _, account = self.b.send("/account/")
        self.assertEqual(status, 200)
        self.assertNotIn(self.live, account)

    def test_private_and_switch_off(self):
        other = self.browser("river")
        self.assertEqual(other.send(self.url)[0], 404)
        self.assertNotIn(self.live, other.send("/account/")[2])
        self.cfg["features"]["release_status"] = False
        for body in self.pages():
            self.assertNotIn("Live", body)
            self.assertNotIn("Release unconfirmed", body)
        self.cfg["features"]["platform_proposals"] = False
        self.assertEqual(self.b.send(self.url)[0], 404)
        self.assertNotIn(self.live, self.b.send("/account/")[2])


if __name__ == "__main__":
    unittest.main()
