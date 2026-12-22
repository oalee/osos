"""CJ-01. Exercise the private inbox projection with four offline stores."""
from contextlib import nullcontext
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from test_collab_inbox import OWNER, READER, ROOT, server
import decisions
from say import join_requests
from tools import contrib_index


class Index(unittest.TestCase):
    def setUp(self):
        self.queue = [dict(project="note", private=True, id="note-one", kind="wording",
                           status="seen", time="2026-12-01T22:00:00Z", text="private wording",
                           part="/en/papers/example/", anchor="p-intro-1", receipt_hash="private receipt")]
        self.enterContext(patch.object(decisions, "queue", side_effect=lambda: nullcontext((self.queue, None))))
        self.enterContext(patch.object(decisions.auth, "load", return_value={"users": {}}))
        self.enterContext(patch.object(decisions, "journal", return_value=nullcontext(None)))
        self.enterContext(patch.object(decisions.inbox, "outcomes", side_effect=AssertionError))
        self.enterContext(patch.object(join_requests, "enabled", return_value=True))
        self.join = dict(receipt="private join", pen="Finch", created=1796169600,
                         area="Methods", track="paper", text="private offer")
        self.enterContext(patch.object(join_requests, "pending_metadata", side_effect=lambda detail=False:
            [self.join] if detail else [(self.join["receipt"], self.join["created"])]))
        self.report = dict(slug="example", lang="en", version=2, anchor="p-methods-1",
                           pen="Elm", problem="private report")
        reports = Mock()
        reports.waiting.return_value = [("private report key", self.report)]
        reports.pending_metadata.return_value = [("private report key", 1796256000, False)]
        self.change = dict(id="thread-one", uid="writer", author="Owl", kind="change",
                           status="open", created="2026-12-05T00:30:00+02:00", summary="private change",
                           suggestions=["part"], claims=[])
        threads = Mock()
        threads.load.return_value = {"thread-one": self.change, "part": dict(
            id="part", kind="suggestion", status="open", uid="writer", change="thread-one")}
        self.flags = dict(inbox=True, inbox_decisions=True)
        self.store = SimpleNamespace(
            cfg=dict(features=self.flags), review_papers={"Paper": dict(slug="example", doc="paper.md")},
            private=set(), blind=set(), projects={}, roots={"Paper": Path("papers")},
            can_open=lambda *_: True, hidden_for=lambda *_: False, lock=nullcontext(),
            resolve=Mock(), threads=threads, paragraph_comments=False,
            reports=reports, report_author=lambda u: u == OWNER, report_label="Paper",
            request_status=server.Store.request_status)

    def rows(self):
        return contrib_index.rows(self.store, OWNER)

    def test_four_sources_private_and_repeatable(self):
        public = ROOT / "site" / "_build" / "html"
        before = set(public.rglob("*contrib*index*"))
        with patch("builtins.open", side_effect=AssertionError("unexpected file access")):
            rows = self.rows()
            self.assertEqual(json.dumps(rows), json.dumps(self.rows()))
        self.assertEqual(set(public.rglob("*contrib*index*")), before)
        self.assertEqual(len({r["id"] for r in rows}), 4)
        for r in rows:
            self.assertEqual(set(r), {"id", "kind", "target", "by", "sent", "state", "outcome", "credit"})
            self.assertIsNone(r["outcome"])
        self.assertEqual([(r["kind"], r["by"], r["state"], r["credit"]) for r in rows], [
            ("wording", "a reader", "seen", None), ("join", "Finch", "sent", None),
            ("error", "Elm", "sent", "Elm"), ("change", "Owl", "sent", "Owl")])
        self.assertEqual([r["sent"] for r in rows], [f"2026-12-0{i}" for i in range(1, 5)])
        self.assertEqual([r["target"] for r in rows], ["/en/papers/example/#p-intro-1", None,
            "/en/papers/example/#p-methods-1", "/en/papers/example/"])
        self.assertNotRegex(json.dumps(rows), r"private|thread-one|note-one|paper.md|T\d\d:")

    def test_wlf_denial_survives_every_source(self):
        self.queue[0]["part"] = "/en/papers/W%254CF/"
        self.join["area"] = "WLF"
        self.report["slug"] = "wlf"
        self.store.review_papers["Paper"]["slug"] = "wlf"
        self.assertEqual(self.rows(), [])
        self.store.threads.load.assert_not_called()
        self.store.reports.waiting.assert_not_called()

    def test_report_target_cannot_override_allowed_paper(self):
        self.report["slug"] = "W%254CF"
        self.assertEqual([r["kind"] for r in self.rows()], ["wording", "join", "change"])

    def test_claim_and_scoped_maintainer(self):
        self.flags["journeys"] = True
        self.queue[0]["lang"] = "en"
        self.store.cfg["journey_grants"] = {
            "helper": dict(scopes=["language:en"], kinds=["wording"])}
        helper = dict(id="helper", account="elm", name="Elm", role="reader", roles={})
        owner = dict(uid="writer", name="Linden")
        with patch.object(decisions, "_claims", return_value={"private receipt": owner}), \
                patch.object(decisions.journeys, "ledger", side_effect=AssertionError):
            row, = contrib_index.rows(self.store, helper)
            self.assertEqual((row["by"], row["credit"]), ("Linden", "Linden"))
            self.assertNotIn("owner", self.queue[0])
            self.queue[0]["lang"] = "fa"
            self.assertEqual(contrib_index.rows(self.store, helper), [])
        self.store.threads.load.assert_not_called()

    def test_denied_before_read(self):
        for user in (None, READER, dict(OWNER, ai=True), dict(OWNER, revoked=True)):
            with self.assertRaises(PermissionError):
                contrib_index.rows(self.store, user)
        self.flags["inbox_decisions"] = False
        with self.assertRaises(PermissionError):
            self.rows()
        self.store.threads.load.assert_not_called()
        decisions.queue.assert_not_called()

    def test_pending_scope_and_stable_ids(self):
        self.queue.append(dict(self.queue[0], id="extra", project="open", part="/home/someone/",
                               pen="private token", pseudonym="River", kind="idea"))
        first = self.rows()
        self.queue.reverse()
        self.assertEqual(first, self.rows())
        idea, = [r for r in first if r["kind"] == "idea"]
        self.assertIsNone(idea["target"])
        self.assertEqual(idea["by"], "River")
        self.queue[0]["status"] = "review"
        self.queue[1]["returned"] = True
        self.change["status"] = "withdrawn"
        rows = self.rows()
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[0], dict(idea, state="review"))

    def test_scheduled_and_unavailable_sources(self):
        key = decisions.digest(["note", "note-one", self.queue[0]])
        with patch.object(decisions, "scheduled", return_value=[dict(members=json.dumps([key]))]):
            self.assertEqual([r["kind"] for r in self.rows()], ["join", "error", "change"])
        self.store.reports.waiting.side_effect = OSError("private")
        with self.assertRaisesRegex(RuntimeError, "^Contribution sources unavailable$"):
            self.rows()


if __name__ == "__main__":
    unittest.main()
