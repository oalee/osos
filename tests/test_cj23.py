"""Consume private C23 outbox pairs offline, with a fake notification adapter."""
import unittest
from unittest.mock import patch

from test_c23 import OutboxFixture, auth, inbox
from outside_delivery import deliver


class FakeAdapter:
    def __init__(self):
        self.calls = []
        self.sent = set()

    def notify_once(self, uid, event):
        self.calls.append((uid, event))
        if (uid, event) in self.sent:
            return False
        self.sent.add((uid, event))
        return True


class Delivery(OutboxFixture):
    def setUp(self):
        super().setUp()
        self.assertTrue(self.offer())
        self.pair, = self.outbox.items
        self.origins = {self.pair: "en"}
        self.adapter = FakeAdapter()

    def send(self, pair=None):
        return deliver(self.store, *(pair or self.pair),
                       origin_language=lambda uid, key: self.origins.get((uid, key)),
                       opted_in=self.preferences.get, adapter=self.adapter)

    def test_only_private_pair_and_one_alert_even_on_replay(self):
        self.assertTrue(self.send())
        self.assertFalse(self.send())
        self.assertEqual(self.adapter.sent, {("writer", self.event)})
        self.assertRegex(self.event, r"^[0-9a-f]{64}$")

    def test_original_door_must_be_known_english(self):
        self.user["lang"] = "en"
        for origin in ("fa", "fa-IR", "", None, "mixed", "unknown"):
            self.origins[self.pair] = origin
            self.assertFalse(self.send())
        self.origins.clear()
        self.assertFalse(self.send())
        self.assertEqual(self.adapter.calls, [])

    def test_switch_and_consent_after_queueing(self):
        with patch.object(auth, "load", side_effect=AssertionError):
            for value in (False, 1, "true", None):
                self.flags["outside_delivery"] = value
                self.assertFalse(self.send())
        self.flags["outside_delivery"] = True
        for consent in (False, None, 1, "yes"):
            self.preferences["writer"] = consent
            self.assertFalse(self.send())
        self.assertEqual(self.adapter.calls, [])

    def test_stale_or_inaccessible_pair(self):
        self.assertFalse(self.send(("writer", "Private proposal")))
        self.assertFalse(self.send(("writer", "0" * 64)))
        self.user["revoked"] = True
        self.assertFalse(self.send())
        self.user["revoked"] = False
        self.store.projects["One"] = "WLF"
        self.assertFalse(self.send())
        self.store.projects.clear()
        view = inbox.project(self.store, self.user)
        with patch.object(inbox, "project", return_value=view):
            view["yours"][0]["read"] = True
            self.assertFalse(self.send())
        self.change["status"] = "withdrawn"
        self.assertFalse(self.send())
        self.assertEqual(self.adapter.calls, [])


if __name__ == "__main__":
    unittest.main()
