"""Outside delivery acceptance with a real inbox projection and no transport."""
from contextlib import nullcontext
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "editor"), str(ROOT)]
import auth
import inbox
from outside_delivery import enqueue


class FakeOutbox:
    def __init__(self):
        self.items = set()

    def put_once(self, uid, event):
        before = len(self.items)
        self.items.add((uid, event))
        return len(self.items) != before


class OutboxFixture(unittest.TestCase):
    def setUp(self):
        self.flags = dict(inbox=True, inbox_invited=True, proposal_inbox=True,
                          proposal_pages=True, outside_delivery=True)
        self.user = dict(id="writer", role="reviewer", roots=["One"], name="Private name")
        self.enterContext(patch.object(auth, "load", return_value={"users": {"writer": self.user}}))
        self.enterContext(patch.object(inbox.join_requests, "enabled", return_value=False))
        self.enterContext(patch.object(Path, "exists", return_value=False))
        when = "2026-01-01T10:00:00+0000"
        self.change = dict(id="c", kind="change", number=1, uid="writer", author="Private name",
                           title="Private proposal", status="decided", sent=1, sent_at=when,
                           suggestions=["s"])
        part = dict(id="s", kind="suggestion", uid="writer", change="c", status="rejected",
                    closed=when, closed_by="Private reviewer", reason="Private reason",
                    new_plain="Private replacement")
        self.store = SimpleNamespace(
            cfg={"features": self.flags}, review_dir=Path("fixture"), lock=nullcontext(),
            review_papers={"One": dict(doc="paper.md", slug="paper")}, roots={"One": Path("One")},
            private=set(), blind=set(), projects={}, paragraph_comments=False,
            can_open=lambda *_: True, hidden_for=lambda *_: False, report_author=lambda *_: False,
            resolve=lambda *_: None, threads=SimpleNamespace(load=lambda _: {"c": self.change, "s": part}))
        view = inbox.project(self.store, self.user)
        self.assertEqual(view["errors"], [])
        row, = view["yours"]
        self.assertEqual((row["summary"], row["reason"]), ("Private proposal", "Private reason"))
        self.event = row["event"]
        self.outbox = FakeOutbox()
        self.preferences = {"writer": True}

    def offer(self, uid="writer"):
        return enqueue(self.store, uid, self.event, opted_in=self.preferences.get, outbox=self.outbox)


class OutsideDelivery(OutboxFixture):
    def test_off_by_default(self):
        config = json.loads((ROOT / "editor/config.json").read_text())
        self.assertIs(config["features"]["outside_delivery"], False)
        with patch.object(auth, "load", side_effect=AssertionError):
            for value in (False, "true", 1):
                self.flags["outside_delivery"] = value
                self.assertFalse(self.offer())
            del self.flags["outside_delivery"]
            self.assertFalse(self.offer())

    def test_duplicate_and_content(self):
        self.assertTrue(self.offer())
        self.assertFalse(self.offer())
        self.assertRegex(self.event, r"^[0-9a-f]{64}$")
        self.assertEqual(self.outbox.items, {("writer", self.event)})

    def test_consent_at_delivery(self):
        self.preferences.clear()
        self.assertFalse(self.offer())
        self.preferences["writer"] = True
        self.assertTrue(self.offer())
        self.preferences["writer"] = False
        self.change["sent"] += 1
        self.event = inbox.project(self.store, self.user)["yours"][0]["event"]
        self.assertFalse(self.offer())
        self.assertEqual(len(self.outbox.items), 1)
        self.assertNotIn(("writer", self.event), self.outbox.items)

    def test_read_or_incomplete_inbox(self):
        view = inbox.project(self.store, self.user)
        with patch.object(inbox, "project", return_value=view):
            view["yours"][0]["read"] = True
            self.assertFalse(self.offer())
            view["yours"][0]["read"] = False
            view["errors"].append("reviews")
            self.assertFalse(self.offer())
        self.assertFalse(self.outbox.items)

    def test_recheck_recipient_and_current_access(self):
        self.assertFalse(self.offer("other"))
        self.user["revoked"] = True
        self.assertFalse(self.offer())
        self.user["revoked"] = False
        self.store.projects["One"] = "WLF"
        self.assertFalse(self.offer())
        self.store.projects.clear()
        self.change["status"] = "withdrawn"
        self.assertFalse(self.offer())
        self.assertFalse(self.outbox.items)


if __name__ == "__main__":
    unittest.main()
