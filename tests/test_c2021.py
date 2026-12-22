"""Offline editor acceptance using only in-memory documents and synthetic accounts."""
from contextlib import nullcontext
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from test_platform import Browser, accounts, identity
from test_fp05c8 import ROOT, Fixture, FID, OWNER, SENDER, server, proposals
import test_fp0304 as fp
import release_status
import sentence_review


class Startup(unittest.TestCase):
    def test_open_signup_account_routes(self):
        # Same routes as LiveUnitStart, using an in-memory listener and DB.
        cfg = json.loads((ROOT / "editor/config.json").read_text())
        fixture = json.dumps(dict(roots=[], public_host="test.invalid", features=cfg["features"],
                                  signup=cfg["signup"], review_dir="/fixture/review", collab_start=False))
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        accounts.initialize(db)
        identity.upgrade(db)
        with (patch.dict(os.environ, {"OSOS_EDITOR_DB":":memory:"}, clear=True),
              patch.object(accounts, "DB", ":memory:"),
              patch.object(accounts, "connect", return_value=nullcontext(db)),
              patch.object(server, "ThreadingHTTPServer") as http, patch.object(server.threading, "Thread"),
              patch.object(server.signal, "signal"), patch.object(sys, "argv", ["server.py"]),
              patch.object(Path, "exists", return_value=True), patch.object(Path, "mkdir"),
              patch.object(Path, "read_text", return_value=fixture), patch.object(os, "chmod"),
              patch("builtins.print")):
            server.main()
            http.return_value.serve_forever.assert_called_once()
            client = Browser(http.call_args.args[1])
            self.assertIn("/account/style.css", client.send("/account/login/")[2])
            self.assertEqual(json.loads(client.send("/api/me")[2]), {"signed_in":False, "signup":"open"})
            self.assertEqual(client.send("/account/style.css")[0], 200)


class Rich(unittest.TestCase):
    def test_defaults(self):
        config = json.loads((ROOT / "editor/config.json").read_text())
        self.assertEqual(config["signup"], "open")
        self.assertIs(config["features"]["rich_carets"], False)
        self.assertIs(config["features"]["sentence_review"], False)

    def test_sentence_controls(self):
        node = os.environ.get("NODE") or shutil.which("node")
        if not node:
            self.skipTest("Requires Node")
        subprocess.run([node, "tests/c21.mjs"], cwd=ROOT, check=True)

    def test_two_carets(self):
        modules = Path(os.environ.get("NODE_PATH", ROOT / "editor/node_modules"))
        node = os.environ.get("NODE") or shutil.which("node")
        if not node or not (modules / ".bin/esbuild").exists():
            self.skipTest("Requires Node and existing editor dependencies")
        bundle = subprocess.check_output([modules / ".bin/esbuild", "tests/c20.mjs", "--bundle",
            "--platform=node", "--loader:.css=empty"], cwd=ROOT, env=dict(os.environ, NODE_PATH=str(modules)))
        subprocess.run([node], input=bundle, check=True, timeout=15)


BASE = "Opening. Birds fly. Fish swim.\n\nNext paragraph."
PROPOSED = "Opening. Birds soar. Fish walk.\n\nNext paragraph."
RESULT = "Opening. Birds soar. Fish swim.\n\nNext paragraph."


class Decisions(Fixture):
    def setUp(self):
        super().setUp()
        self.enterContext(patch.object(fp, "BASE", BASE))
        self.flags.update(sentence_review=True, review_session=True, release_status=True)
        self.store.review_papers["One"]["main"] = Path("/fixture/paper")
        self.store.review_papers["One"]["docs"] = ["text.md"]
        self.enterContext(patch.object(release_status, "released", return_value=None))
        self.paper = BASE
        self.cid = self.send(PROPOSED)["id"]
        self.path = "/api/inbox?id=One/text.md&review=" + self.cid
        self.rows = self.store.threads.rows
        self.tid, = self.rows[self.cid]["suggestions"]
        self.original = self.paper
        self.store.pending.clear()  # sender flush is mocked

    def preview(self):
        return next(t for t in self.store.thread_list(FID, self.paper) if t["id"] == self.tid)

    def payload(self, **kw):
        return dict(id=FID, tids=[self.tid], status="partial", sentences=[0], reason="Needs evidence.",
                    sentence_revision=self.preview()["sentence_revision"]) | kw

    def test_exact_credit_status_reason_and_undo(self):
        view = json.loads(self.call(OWNER, self.path))
        row = self.preview()
        self.assertEqual(row["sentence_revision"], view["revision"])
        self.assertEqual(row["choices"], view["paragraphs"][0]["choices"])
        self.assertEqual([x["after"] for x in row["choices"]], ["Birds soar.", "Fish walk."])
        response = self.post("changedecide", OWNER, self.payload())
        self.assertEqual(self.paper, RESULT)
        rows = self.store.threads.rows
        suggestion = rows[self.tid]
        self.assertEqual(suggestion["landed"], "Birds soar.")
        self.assertEqual(suggestion["applied"], RESULT.split("\n")[0])
        self.assertEqual(proposals.outcome(rows, rows[self.cid]), ("partial", 1, 2))
        paragraph, = self.store.proposal_status(SENDER, self.cid)["paragraphs"]
        self.assertEqual(paragraph["state"], "partial")
        self.assertEqual([x["state"] for x in paragraph["sentences"]], ["accepted", "declined"])
        self.assertEqual(paragraph["reason"], "Needs evidence.")
        self.assertEqual(self.store.copy_status(SENDER, "Mine")["outstanding"], [])
        self.assertIn("Accepted in part", self.call())
        self.assertIn("Needs evidence.", self.call())
        timeline = self.call(SENDER, fp.PAGE + "?tab=discussion").split("<aside>")[0]
        self.assertIn("Round 1 · Paragraph 1", timeline)
        self.assertIn("<b>Accepted in part</b>", timeline)
        self.assertIn("Needs evidence.", timeline)
        self.assertNotIn("<time></time>", timeline)
        self.assertIn("Needs evidence.", self.call(SENDER, "/api/inbox"))
        release, = json.loads(self.call(OWNER, "/api/release-status?id=" + FID))["accepted"]
        self.assertEqual(release["text"], "Birds soar.")
        entry, = self.store.pending.values()
        self.assertEqual(self.store.credit_lines({"names":entry["suggested_by"], "ids":entry["change_request"]}),
                         ["Suggested-by: Meadow", "Change-request: " + self.cid])
        self.check_blame()
        self.flags["public_copies"] = True
        self.copy.update(visibility="public", public_head=self.copy["head"])
        page = self.call(None)
        for private in (self.cid, self.tid, "/fixture", "Needs evidence."):
            self.assertNotIn(private, page)
        self.post("changeundo", OWNER, dict(id=FID, token=response["undo"]))
        self.assertEqual(self.paper, self.original)
        self.assertNotIn("Needs evidence.", self.call(SENDER, fp.PAGE + "?tab=discussion"))
        self.assertEqual(self.preview()["status"], "open")
        self.assertNotIn("landed", self.preview())

    def check_blame(self):
        history = "\x1f".join(["a", "Elm", "1", "Original", "", ""]) + "\n" + "\x1f".join(
            ["b", "Elm", "2", "Decision", self.cid, "Meadow"])
        def git(*args, **kw):
            return SimpleNamespace(returncode=0, stdout=history if "log" in args else
                                   BASE if "a:text.md" in args else self.paper)
        with (patch.object(server, "git", side_effect=git),
              patch.object(self.store, "vcs", return_value=("fixture", [], "text.md")),
              patch.object(self.store, "author_pens", return_value={"Elm"})):
            first, next_row = self.store.blame(FID, OWNER)["paragraphs"]
        self.assertFalse(first["proposed"])
        self.assertEqual(first["sentence_credit"], dict(author="Meadow", text="Birds soar."))
        self.assertNotIn("sentence_credit", next_row)

    def test_queue_other_choice_and_mixed_claim(self):
        self.rows[self.cid]["claims"] = [dict(statement="Claim", evidence="needs", supports=[self.tid])]
        packet = self.payload(sentences=[1], proposal=self.cid)
        packet["review_revision"] = packet["sentence_revision"]
        self.assertEqual(self.post("changedecide", OWNER, packet), {"ok": True})
        self.assertEqual(self.paper, "Opening. Birds fly. Fish walk.\n\nNext paragraph.")
        self.post("changedecide", OWNER, packet, 409)
        claim, = self.store.threads.rows[self.cid]["claims"]
        self.assertEqual((claim["state"], claim["accepted_supports"]), ("open", []))

    def test_stale_preview_and_invalid_selection(self):
        data = self.payload()
        for value in (None, [], [True], [-1], [2], [0, 0], [1, 0], ["Fish walk."]):
            self.post("changedecide", OWNER, data | dict(sentences=value), 400)
        for why in ("", "  ", 42):
            self.post("changedecide", OWNER, data | dict(reason=why), 400)
        self.post("changedecide", OWNER, data | dict(status="accepted"), 400)
        self.post("changedecide", OWNER, data | dict(sentence_revision=None), 409)
        self.assertEqual(self.paper, self.original)
        self.paper += " Changed elsewhere."
        self.post("changedecide", OWNER, data, 409)
        self.paper = self.original
        self.rows[self.cid]["summary"] = "Updated"
        self.post("changedecide", OWNER, data, 409)
        self.paper = self.original.replace("soar", "drift")
        self.post("changedecide", OWNER, self.payload(), 409)
        self.assertEqual(self.preview()["status"], "open")

    def test_independent_switches_and_whole_paragraph_fallback(self):
        self.flags.update(review_session=False, inbox=False, release_status=False)
        self.post("changedecide", OWNER, self.payload())
        self.assertEqual(self.paper, RESULT)
        for mark in ("{~~Birds fly. Fish swim.~>Birds **soar**. Fish walk.~~}",
                     "{~~Birds fly. Fish swim.~>Birds soar.~~}"):
            self.assertFalse(sentence_review.choices(dict(self.rows[self.tid], mark=mark)))

    def test_gates(self):
        data = self.payload()
        self.post("changedecide", SENDER, data, 403)
        self.post("changedecide", dict(OWNER, ai=True), data, 403)
        self.flags["sentence_review"] = False
        self.assertNotIn("choices", self.preview())
        self.post("changedecide", OWNER, data, 404)
        self.flags["sentence_review"] = True
        self.store.review_papers["One"]["slug"] = "wlf-manuscript"
        self.assertNotIn("choices", self.preview())
        self.post("changedecide", OWNER, data, 404)
        self.assertEqual(self.paper, self.original)

    def test_failed_save_rolls_back(self):
        with patch.object(self.store, "flush", return_value=None):
            self.post("changedecide", OWNER, self.payload(), 500)
        self.assertEqual(self.paper, self.original)
        self.assertNotIn("sentences", self.preview())
        self.assertFalse(self.store.pending)

    def test_added_sentences_and_multiline(self):
        for before, after, expect in [("", "One. Two.", "One."),
                                     ("Old.\nTail.", "New.\nOther.", "New.\nTail."),
                                     ("Old.", "Old. First. Second.", "Old. First.")]:
            text, items = proposals.plan(before, after, before, server.Store.plain)
            item, = items
            row = dict(kind="suggestion", status="open", change="request", id=item["id"],
                       mark=item["mark"], old_plain=item["old"], new_plain=item["new"])
            applied, fields = sentence_review.decide(text, row, [0], server.Api)
            self.assertEqual(applied, expect)
            self.assertEqual(len(fields["sentences"]), 2)


if __name__ == "__main__":
    unittest.main()
