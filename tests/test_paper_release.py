"""FP-14 with real HTTP, decision writers, version renderers and an in-memory journal."""
from pathlib import Path
import json
import os
import sqlite3
import unittest
from unittest.mock import patch

import e2e_journey as walk
import test_e2e_journey
from test_journey_fix import FID, PAGE, ROOT, auth, contributions, proposals, server, soup
import paper_release as release

URL = "/en/papers/first/release/"
SECOND = PAGE.replace("/1/", "/2/")
LINE = "in the paper since version 3"


class Edition(unittest.TestCase):
    review_through_partial_acceptance = test_e2e_journey.Journey.review_through_partial_acceptance

    def setUp(self):
        f, _, first, _, accepted = self.review_through_partial_acceptance("fp14")
        self.f = f.f
        self.store = f.store
        self.owner, self.writer = f.owner, f.writer
        self.rows = f.f.threads[FID]
        self.first = self.rows[first["id"]]
        self.uid, self.other = f.f.account("cedar")
        draft = walk.PAPER.replace("Several observers", "Three observers")
        unit, = proposals.units(walk.PAPER, draft, str, "paper.md")
        form = proposals.check_form(dict(summary="Count the observers", wording_only=True),
                                    [unit["key"]], f.store.privacy_warn)
        payload = dict(title="Count the observers", form=form, slug="first", doc="paper.md", base_version=2,
                       base="start", head="cedar", branch="copy/cedar", copy="Copy by Cedar",
                       before=walk.PAPER, after=draft,
                       paragraphs=[{k: unit[k] for k in ("key", "n", "before", "after")}])
        ticket, held = contributions.admit(f.f.db, auth.user_for_cookie(self.other.session), "First",
                                           "proposal", payload, server.Api)
        self.assertTrue(held)
        f.moderate(ticket, handle="cedar")
        self.second = self.rows[ticket]
        page = soup(self.owner.send(SECOND)[2])
        revision = page.select_one('form:has([value="accept-all"]) [name=revision]')["value"]
        self.assertEqual(self.owner.send(SECOND, dict(action="accept-all", revision=revision))[0], 303)
        self.text = f.f.text[FID]
        self.assertIn("At noon", self.text)
        self.assertIn(walk.PAPER_OBSERVERS, self.text)
        self.refs = {2: "old"}
        self.checks = [("Check the depth.", "Read the gauge.")]
        self.commits = [([ticket], accepted, self.text), ([first["id"]], walk.PAPER, accepted)]
        self.enterContext(patch.object(release, "acceptances", side_effect=lambda *a: self.commits))
        self.enterContext(patch.object(release, "repository", side_effect=self.repo))
        self.enterContext(patch.object(release, "tags", side_effect=lambda sp: self.refs))
        self.commands = self.enterContext(patch.object(release, "git", side_effect=self.git))
        self.printed = self.enterContext(patch.object(release, "render_pdf", return_value=b"%PDF-1.7\n%%EOF"))
        # Keep the real schema and independent connections without files.
        connect = sqlite3.connect
        def ledger(*args):
            return connect("file:editions?mode=memory&cache=shared", uri=True)
        self.db = ledger()
        self.addCleanup(self.db.close)
        self.enterContext(patch.object(release.sqlite3, "connect", ledger))
        self.enterContext(patch.object(Path, "exists", return_value=True))

    def repo(self, sp, error):
        versions = [dict(title="River observations", author="Willow", number=i, day="2026-12-22",
                         pdf_url=f"/papers/first/v{i}.pdf") for i in range(2, max(self.refs)+2)]
        return dict(head="new", refs=dict(self.refs), rec=dict(title="River observations"),
                    checks=list(self.checks), versions=versions, text=self.text,
                    old=self.text if 3 in self.refs else walk.PAPER)

    def git(self, sp, *args, data):
        if args == ("mktag",):
            self.assertIn(b"object new\ntype commit\ntag paper/first/v3\n", data)
            for name in (b"Brook", b"Cedar", b"/fixtures"):
                self.assertNotIn(name, data)
            return "annotation\n"
        self.assertEqual(args, ("update-ref", "--stdin"))
        self.assertEqual(data, b"verify HEAD new\nverify refs/tags/paper/first/v2 old\n"
                               b"create refs/tags/paper/first/v3 annotation\n")
        self.assertNotIn(3, self.refs)
        self.refs[3] = "annotation"

    def review(self):
        status, headers, body = self.owner.send(URL)
        self.assertEqual(status, 200, body)
        self.assertEqual(headers["Cache-Control"], "no-store")
        page = soup(body)
        self.assertEqual(page.h1.text, "Ready for a new edition")
        return page, {el["name"]: el["value"] for el in page.select("form input")}

    def test_fp14_two_proposals_release_retry_and_recover(self):
        page, data = self.review()
        self.assertEqual([x.text for x in page.select("ol bdi")], ["Brook", "Cedar"])
        for text in ("Check the depth.", "Read the gauge.", "At noon", "Three observers", "Release version 3"):
            self.assertIn(text, page.text)
        self.assertIn("Several observers", page.select_one("pre").text)
        for text in (walk.DECLINE, walk.REVISE, "Local observers", self.uid, self.first["id"], "/fixtures"):
            self.assertNotIn(text, str(page))
        self.assertNotIn(LINE, self.writer.send(PAGE)[2])
        self.assertEqual(self.writer.send(URL, data)[0], 404)
        status, _, receipt = self.owner.send(URL, data)
        self.assertEqual(status, 200, receipt)
        self.assertIn("Released version 3", receipt)
        self.assertEqual(self.owner.send(URL, data)[2], receipt)
        self.printed.assert_called_once()
        printed = self.printed.call_args.args[0]
        self.assertIn("At noon", printed)
        self.assertIn("Three observers", printed)
        self.assertNotIn("Local observers", printed)
        self.assertEqual(self.f.sp["released_version"], 3)
        self.f.sp["released_version"] = 2
        release.restore(self.store)
        self.assertEqual(self.f.sp["released_version"], 3)
        self.assertEqual(self.refs, {2: "old", 3: "annotation"})
        self.assertEqual(self.owner.send(URL, dict(data, operation="f"*48))[0], 409)
        self.assertEqual(self.owner.send(URL, dict(data, revision="a"*64))[0], 409)
        _, other_author = self.f.account("pine", "author")
        self.assertEqual(other_author.send(URL, data)[0], 409)
        self.assertNotIn("Release version 4", self.owner.send(URL)[2])
        row, = self.db.execute("SELECT event,credits,pdf FROM editions")
        self.assertEqual(json.loads(row[0]), dict(state="pending", kind="paper_release", slug="first", version=3))
        self.assertEqual(len(json.loads(row[1])), 2)
        self.assertEqual(self.owner.send(URL + "v3.pdf")[2], row[2].decode())
        html = self.owner.send(URL + "v3/")[2]
        self.assertIn("Version 3 (latest)", html)
        self.assertIn("Version 2", html)
        for member, path, handle in ((self.writer, PAGE, "brook"), (self.other, SECOND, "cedar")):
            self.assertIn(LINE, member.send(path)[2])
            self.assertIn(LINE, soup(member.send("/account/")[2]).select_one("#credits").text)
            api = "/api/profile-credits?handle=" + handle
            self.assertIn(LINE, member.send(api)[2])
            self.assertNotIn(LINE, self.f.b.send(api)[2])
            self.assertEqual(member.send(URL + "v3.pdf")[0], 404)
            self.assertNotIn(handle.title(), html)
        self.refs[3] = "different"
        self.assertNotIn(LINE, self.writer.send(PAGE)[2])

    def test_public_profile_requires_profile_and_proposal_consent(self):
        import profile_credits
        _, data = self.review()
        self.assertEqual(self.owner.send(URL, data)[0], 200)
        api = "/api/profile-credits?handle=brook"
        with patch.object(profile_credits, "released_profile", return_value=True):
            self.assertNotIn(LINE, self.f.b.send(api)[2])
            with patch.dict(self.f.flags, public_copies=True), patch.object(
                    server.proposal_page, "published", return_value=True):
                row, = json.loads(self.f.b.send(api)[2])["credits"]
                self.assertIn(LINE, row["text"])
                self.assertFalse(row["private"])
                self.assertNotIn(self.first["id"], str(row))
                self.assertIn(LINE, self.f.b.send(PAGE)[2])
                self.assertNotIn(walk.DECLINE, self.f.b.send(PAGE)[2])

    def test_no_credit_for_prior_or_missing_acceptances(self):
        self.commits.clear()
        status, _, page = self.owner.send(URL)
        self.assertEqual(status, 200)
        self.assertIn("No new accepted edits", page)
        self.assertIsNone(soup(page).form)

    def test_scope_and_explicit_confirmation(self):
        self.assertFalse(json.loads((ROOT / "editor/config.json").read_text())["features"]["paper_release"])
        for who in (self.writer, self.f.b, self.other):
            self.assertEqual(who.send(URL)[0], 404)
        self.assertEqual(self.owner.send(URL.replace("first", "second"))[0], 404)
        _, data = self.review()
        self.assertEqual(self.owner.send(URL, dict(data, confirm=""))[0], 400)
        self.assertEqual(self.owner.send(URL, data, origin="https://else.invalid")[0], 403)
        with patch.dict(os.environ, OSOS_MADE_BY="ai"):
            self.assertEqual(self.owner.send(URL, data)[0], 403)
        for target, changes in [(self.f.flags, dict(paper_release=False)), (self.f.sp, dict(wlf_text=True)),
                                (self.store.projects, {"First": "wlf-propaganda"})]:
            with patch.dict(target, changes):
                self.assertEqual(self.owner.send(URL, data)[0], 404)
        self.assertNotIn(3, self.refs)

    def test_cached_support_does_not_close_a_changed_source(self):
        claim = dict(statement="Does the gauge work?", evidence="source", source="Calibration log",
                     state="supported", supports=self.second["suggestions"])
        self.second["claims"] = [claim]
        self.second["submissions"][-1]["claims"] = [claim["statement"]]
        page, data = self.review()
        self.assertIn("Calibration log", page.text)
        if hasattr(proposals, "claim_revision"):
            claim["assessment"] = dict(by="person", reviewer=self.f.mod, at="2026-12-22",
                                       reason="Checked the log.", verdict="supported",
                                       revision=proposals.claim_revision(self.second, claim))
            page, data = self.review()
            self.assertNotIn("Calibration log", page.text)
        claim["source"] = "Revised log"
        self.assertIn("Revised log", self.review()[0].text)
        self.assertEqual(self.owner.send(URL, data)[0], 409)

    def test_stale_evidence_credit_text_and_supersession(self):
        self.first["claims"] = [dict(statement="Water level?", evidence="needs", settle="Measure again.",
                                     state="accepted")]
        page, data = self.review()
        self.assertIn("Measure again.", page.text)
        self.first["claims"].clear()
        self.assertEqual(self.owner.send(URL, data)[0], 409)
        _, data = self.review()
        part = self.rows[self.second["suggestions"][0]]
        with patch.dict(part, author="Another pen"):
            self.assertEqual(self.owner.send(URL, data)[0], 409)
        self.text = self.f.text[FID] = self.text.replace("Three observers", "Four observers")
        self.assertEqual(self.owner.send(URL, data)[0], 409)
        self.assertNotIn("Cedar", self.review()[0].text)
        self.assertFalse(self.printed.called)

    def test_scan_manuscript_and_metadata_without_rejecting_style_or_bibtex(self):
        _, data = self.review()
        self.store.privacy_warn = server.Store.handle_hit
        self.assertEqual(self.owner.send(URL, data)[0], 200)

    def test_private_handle_blocks_before_print(self):
        self.text = self.f.text[FID] = self.text + "\n\n@private"
        _, data = self.review()
        self.assertEqual(self.owner.send(URL, data)[0], 422)
        self.assertFalse(self.printed.called)
        self.assertNotIn(3, self.refs)

    def test_failure_and_revocation_during_print(self):
        _, data = self.review()
        self.printed.side_effect = ValueError()
        self.assertEqual(self.owner.send(URL, data)[0], 503)
        self.assertNotIn(3, self.refs)
        self.printed.side_effect = lambda *a: self.checks.clear() or b"PDF"
        self.assertEqual(self.owner.send(URL, data)[0], 409)
        _, data = self.review()
        def revoke(*args):
            self.f.db.execute("DELETE FROM roles WHERE uid=?", (self.f.mod,))
            return b"PDF"
        self.printed.side_effect = revoke
        self.assertIn(self.owner.send(URL, data)[0], (403, 404))
        self.assertFalse(self.commands.called)

    def test_interrupted_tag_is_invisible_and_retry_finishes_once(self):
        _, data = self.review()
        with patch.object(release, "activate", side_effect=OSError):
            self.assertEqual(self.owner.send(URL, data)[0], 503)
        self.assertNotIn(LINE, self.writer.send(PAGE)[2])
        self.assertEqual(self.f.sp["released_version"], 2)
        self.assertEqual(self.owner.send(URL, data)[0], 200)
        self.assertIn(LINE, self.writer.send(PAGE)[2])
        self.printed.assert_called_once()


if __name__ == "__main__":
    unittest.main()
