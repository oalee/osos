"""Private queue to static door and form gates. No disk-backed queues or listener."""
from datetime import date, timedelta
from contextlib import nullcontext
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch, mock_open

from bs4 import BeautifulSoup
import test_cjp1 as journey
from say import meter, notes, server, status_page
from say_fixture import request
from tools import contribute_page as guide

DAY = date(2026, 12, 19)
PRIVATE = "P-123 /home/private/fixture"
UNTIL = "2026-12-26"


def answer(delay, age=0, **extra):
    end = DAY - timedelta(days=age)
    return dict(dict(sent=(end-timedelta(days=delay)).isoformat(), date=end.isoformat(),
                     state="answered", note=PRIVATE, id=PRIVATE, credit=PRIVATE), **extra)


class Meter(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(meter, "today", return_value=DAY))
        self.config = dict(contribution_meter=True, kind_pauses={"idea": UNTIL, "wording": UNTIL},
                           receipt_lookup=True, note_kinds={"live": ["wording", "error"]}, receipt_withdraw=True, answer_days=7)

    def test_calendar_window_and_last_twenty(self):
        rows = [dict(project="note", private=True, text=PRIVATE), dict(project="open", status="seen"),
                dict(project="note", private=True, returned=PRIVATE), dict(project="other"),
                dict(project="open", test_account=True)]
        outcomes = [answer(n) for n in range(1,21)] + [
            answer(99, 29, state="not-published", code="advertisement"),
            answer(99, 30, state="not-published", code="names-a-person"),
            answer(90, state="seen"), answer(90, -1), answer(90, test_account=True)]
        counts = meter.measure(rows, outcomes, DAY)
        self.assertEqual(counts, dict(total=24,waiting=2,done=21,median=10.5,ads=1,names=0))
        self.assertNotIn(PRIVATE, json.dumps(counts))
        self.config["contribution_counts"] = counts
        self.assertEqual(notes.promise(self.config), 10.5)
        with patch.object(notes, "settings", return_value=self.config):
            self.assertEqual(server.answer_days(), 10.5)
        self.assertEqual(notes.promise(dict(self.config, answer_days=15)), 15)
        self.assertEqual(notes.promise(dict(answer_days=2, contribution_counts=meter.measure([],[],DAY))), 7)
        with self.assertRaises(ValueError):
            meter.numbers(dict(counts, done=PRIVATE))

    @patch.object(guide.door, "error_pilot", return_value=False)
    def test_static_and_enhanced_door(self, pilot):
        cfg = guide.read("contribute.yml")
        counts = meter.measure([], [answer(11, state="not-published", code="names-a-person")], DAY)
        for key in (None, "bring", "fix"):
            html = guide.page(cfg, "en", 7, True, True, counts=dict(counts, extra=PRIVATE),
                              pauses=meter.pauses(self.config), kinds={"error", "wording"}, selected=key)
            self.assertNotIn(PRIVATE, html)
            doc = BeautifulSoup(html, "html.parser")
            if not key:
                self.assertIn("usual answer in 11 days", doc.select_one(".meter").text)
                self.assertIn("1 naming a person", doc.select_one(".meter").text)
                self.assertIn("/contribute/status/", html)
            if key != "fix":
                self.assertIn("Paused until " + UNTIL, doc.select_one("[data-action=idea]").text)
            if key != "bring":
                self.assertNotIn("/say", str(doc.select_one("[data-action=wording]")))
                self.assertIn("do=error", doc.select_one("[data-action=error] a")["href"])
        self.assertEqual(meter.pauses(self.config, date.fromisoformat(UNTIL)), {})
        self.assertEqual(meter.pauses(dict(self.config, contribution_meter=False)), {})
        self.assertFalse(guide.read("chipin.yml")["contribution_meter"])

    def test_server_rechecks_paused_kinds(self):
        with patch.object(Path, "read_text", return_value='{"features":{"reader_reports":true}}'):
            self.assertEqual(notes.enabled(self.config), {"error"})
        status_page.words()
        with (patch.object(notes, "settings", return_value=self.config),
              patch.object(server, "limited", return_value=False),
              patch.object(server, "store") as store,
              patch("builtins.open", mock_open(read_data="receipt_lookup: true\nopen_writing: {live: [idea, report, problem]}\n"))):
            self.assertEqual(server.open_kinds(), {"report", "problem"})
            status, body = request("/say", json.dumps(dict(project="open",kind="idea",part="new")).encode())
            self.assertEqual(status,503)
            self.assertEqual(json.loads(body)["paused_until"], UNTIL)
            store.assert_not_called()
            self.assertEqual(request("/say?status")[0], 200)

    def test_inbox_pause_and_refresh(self):
        f = journey.Inbox()
        self.addCleanup(f.doCleanups)
        f.setUp()
        f.add(text=PRIVATE)
        decisions = journey.review
        target = Path("/fixture/contribution-meter.json")
        self.enterContext(patch.dict(os.environ, OSOS_CONTRIBUTION_METER=str(target)))
        self.enterContext(patch.object(notes, "settings", return_value=self.config))
        self.enterContext(patch.object(notes, "checked", side_effect=Path))
        self.enterContext(patch.object(decisions.join_requests, "DEFAULT_PENDING", "/fixture/pending.jsonl"))
        self.enterContext(patch.object(Path, "exists", return_value=True))
        self.enterContext(patch.object(Path, "read_text", return_value=json.dumps(answer(12))))
        self.enterContext(patch.object(notes, "locked", side_effect=lambda *a, **k: nullcontext(f.rows)))
        replace = self.enterContext(patch.object(decisions.marks, "atomic"))

        def submit(payload, actor=journey.AUTHOR):
            decisions.submit(f.store, decisions.auth.PersonSession(actor), payload, "session")
            self.assertEqual(replace.call_args.args[0], target)
            return replace.call_args.args[1].decode()

        with self.assertRaises(PermissionError):
            submit(dict(pause="idea", until=UNTIL), journey.MAINT)
        for kind, day in (("report", UNTIL), ("remove-name", UNTIL), ("idea","yesterday"), ("idea",DAY.isoformat())):
            with self.assertRaises(ValueError):
                submit(dict(pause=kind, until=day))
        replace.assert_not_called()
        raw = submit(dict(pause="problem", until=UNTIL))
        self.assertNotIn(PRIVATE, raw)
        with patch.object(Path, "read_text", return_value=raw):
            snapshot = meter.snapshot(self.config)
        self.assertEqual(notes.promise(snapshot),12)
        self.assertEqual(snapshot["contribution_counts"]["waiting"],1)
        self.assertEqual(meter.pauses(snapshot)["problem"],UNTIL)
        self.assertNotIn("idea", json.loads(submit(dict(pause="idea",until="")))["pauses"])
        self.assertEqual(json.loads(submit(dict(meter="refresh")))["pauses"],self.config["kind_pauses"])


if __name__ == "__main__":
    unittest.main()
