"""Offline save boundaries and private proposal discussion. Synthetic papers only."""
import os
import subprocess
import unittest
from unittest.mock import patch

import test_collab_p0b as files
import test_fp0304 as pages
from test_collab_p0b import FID, OWNER, server


class LiveSaves(unittest.TestCase):
    git, reload = files.Paper.git, files.Paper.reload

    def setUp(self):
        self.enterContext(patch.object(server.accounts, "DB", None))
        files.Paper.setUp(self)
        self.ola = dict(OWNER, name="Ola Owner", revoked=False)
        self.ari = dict(self.ola, id="ari", name="Ari Writer")
        self.enterContext(patch.object(server.auth, "load", return_value={
            "users": {u["id"]: u for u in (self.ola, self.ari)}}))

    def type_words(self, who, before, after):
        current = self.store.read(FID, user=who)
        self.assertIn(before, current["text"])
        self.store.collab_write(FID, current["text"].replace(before, after),
                                current["version"], current["text"], [who["id"]])

    def test_scoped_flush_consumes_all_writers_once(self):
        self.type_words(self.ari, "Alpha", "First")
        self.type_words(self.ola, "beta", "second")
        self.type_words(self.ari, "First", "One")
        self.store.flush(FID, self.ola["id"])
        self.assertFalse(self.store.pending)
        message = self.git("log", "-1", "--format=%B")
        blame = self.store.blame(FID, self.ola)["paragraphs"]
        row, = [p for p in blame if p["plain"] == "One and second."]
        for who in (self.ola, self.ari):
            self.assertEqual(message.count("Co-authored-by: " + who["name"] + " <"), 1)
            self.assertEqual(row["author"].count(who["name"]), 1)
        self.assertNotIn("@", row["author"])
        self.assertEqual(blame[-1]["author"], "Fixture")
        self.type_words(self.ola, "second", "two")
        self.store.flush(FID)
        self.assertNotIn("Ari", self.git("log", "-1", "--format=%an %B"))
        self.assertEqual(self.store.blame(FID, self.ola)["paragraphs"][1]["author"], "Ola Owner")

    def test_named_save_and_failed_commit_retry(self):
        self.type_words(self.ari, "Alpha", "First")
        self.type_words(self.ola, "beta", "second")
        current = self.store.read(FID, user=self.ola)
        real = server.git

        def reject_commit(*args, **kwargs):
            if "commit" in args:
                return subprocess.CompletedProcess(args, 1, "", "fixture failure")
            return real(*args, **kwargs)

        with patch.object(server, "git", side_effect=reject_commit):
            with self.assertRaises(server.Api):
                self.store.flush(FID, self.ola["id"])
        self.store.save(FID, current["text"], current["version"], None, self.ola,
                        message="Both observations", named=True)
        self.assertFalse(self.store.pending)
        self.assertIn("Ari Writer", self.git("log", "-1", "--format=%B"))
        self.assertEqual(self.git("show", "HEAD:site/projects/study/sample.md"), current["text"])

    def test_unrelated_paper_with_wlf_alias_refused(self):
        self.store.projects["Paper"] = "wlf-propaganda"
        with self.assertRaises(server.Api) as denied:
            self.store.collab_write(FID, "changed", "", "", [self.ari["id"]])
        self.assertEqual(denied.exception.code, 403)
        self.assertEqual(self.path.read_text(), files.TEXT)


class Discussion(unittest.TestCase):
    git, update, write, units, call, send, form = (
        getattr(pages.Loop, name) for name in ("git", "update", "write", "units", "call", "send", "form"))

    def setUp(self):
        pages.Loop.setUp(self)
        self.flags.update(proposal_links=True, issue_lists=True)
        self.store.review_papers["One"].update(main=self.store.roots["One"], docs=["text.md"])

    def test_exact_paragraph_shared_replies_and_withdrawal(self):
        for tid, quote, text in [("c12345", "A bird.", "Please check <colour>."),
                                 ("c12346", "Another", "Unchanged paragraph."),
                                 ("c12347", "bird", "Ambiguous.")]:
            self.store.thread_action(pages.FID, pages.OWNER, dict(
                action="new", type="comment", tid=tid, quote=quote, text=text))
            self.store.thread_action(pages.FID, pages.OWNER, dict(action="resolve", tid=tid))
        sent = self.send(text="A blue bird.\n\nAnother bird.")
        body = self.call(pages.SENDER, pages.PAGE + "?tab=discussion")
        self.assertIn("Please check &lt;colour&gt;.", body)
        self.assertIn("?tab=changes#round-1-paragraph-1", body)
        for hidden in ("Unchanged paragraph.", "Ambiguous.", "c12345"):
            self.assertNotIn(hidden, body)
        rows = self.store.threads.rows
        thread = rows["c12345"]
        thread["messages"].append(dict(who="Ola", text="Checked.", t=thread["created"]))
        self.assertIn("Checked.", self.call(pages.OWNER))
        with patch.dict(self.flags, proposal_links=False):
            self.assertNotIn("Checked.", self.call(pages.OWNER))
        for role in ("public", "contributor"):
            page = server.proposal_page.render(self.store, pages.SENDER, "en", "sample",
                pages.FID, rows, rows[sent["id"]], role, "overview")
            self.assertNotIn("Checked.", page)
        thread["status"] = "withdrawn"
        self.assertNotIn("Checked.", self.call(pages.SENDER))

    def test_ai_cannot_use_an_owners_decision_form(self):
        self.send()
        data = self.form(pages.OWNER, "accept-0", reason="Checked the source.")
        before = self.paper
        self.call(dict(pages.OWNER, ai=True), pages.PAGE, data, 404)
        with patch.dict(os.environ, OSOS_MADE_BY="agent"):
            self.call(pages.OWNER, pages.PAGE, data, 403)
        self.assertEqual(self.paper, before)


if __name__ == "__main__":
    unittest.main()
