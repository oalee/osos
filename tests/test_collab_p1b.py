"""Offline collaboration acceptance. Synthetic sessions, release indexes, Git and SQLite."""
import json
import os
from pathlib import Path
import shutil
import subprocess
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from test_fp05c8 import Fixture, OWNER, SENDER, PAGE, FID, ROOT, server, inbox, mentions
import test_fp0304
import advice
import features
import following
import release_status

LOOK = dict(SENDER, id="private-uid", name="Blue Elm")
RELEASE = "/api/release-status?id=One/text.md"


class ReviewFixture(Fixture):
    form, view = test_fp0304.Loop.form, test_fp0304.Loop.view

    def setUp(self):
        super().setUp()
        self.flags.update(review_requests=True, mentions=False, review_session=True, release_status=True)
        self.store.review_papers["One"]["main"] = Path("/fixture/paper")
        self.enterContext(patch.object(mentions, "people", return_value=[SENDER, LOOK]))
        self.store.thread_action(FID, LOOK, dict(action="new", text="Hello", tid="c00001"))
        self.cid = self.send()["id"]
        self.path = "/api/inbox?id=One/text.md&review=" + self.cid


class Review(ReviewFixture):
    def get(self):
        return json.loads(self.call(OWNER, self.path))

    def decide(self, item, state="accepted", code=200, **extra):
        part = next(p for p in item["paragraphs"] if p["state"] == "open")
        payload = dict(id=FID, proposal=self.cid, review_revision=item["revision"],
                       status=state, tids=[part["id"]], reason="Source missing." if state == "rejected" else "")
        return self.post("changedecide", OWNER, payload | extra, code)

    def test_request_once_and_advice_only(self):
        before = self.paper
        form = self.form(OWNER, "ask", pen=LOOK["name"])
        self.assertIn("Ask someone to look", self.call(OWNER))
        self.call(OWNER, PAGE, form, 303)
        self.call(OWNER, PAGE, form, 409)
        row, = self.view(LOOK)["waiting"]
        self.assertEqual((row["state"], row["actor"], row["number"]), ("asked", "Elm", 1))
        self.assertEqual(self.view(LOOK)["waiting"], [row])
        self.assertNotIn(LOOK["id"], str(self.store.thread_list(FID)))
        self.assertNotIn("recipient", self.call(OWNER))
        self.call(SENDER, PAGE, self.form(SENDER, "needs"), 403)
        yes = self.form(LOOK, "right", summary="The source checks out.")
        self.call(dict(LOOK, roots=[]), PAGE, yes, 404)
        self.call(LOOK, PAGE, yes, 303)
        self.call(LOOK, PAGE, yes, 403)
        self.assertIn("Blue Elm</bdi> · Looks right", self.call(OWNER))
        self.assertFalse(self.view(LOOK)["waiting"])
        self.assertEqual(self.paper, before)
        self.assertEqual(self.store.threads.rows[self.cid]["status"], "open")
        self.post("changedecide", LOOK, dict(id=FID, tids=[self.get()["paragraphs"][0]["id"]], status="accepted"), 403)
        self.flags.update(public_copies=True)
        self.copy.update(visibility="public", public_head=self.copy["head"])
        for word in ("Blue Elm", "Looks right", "Ask someone"):
            self.assertNotIn(word, self.call(None))

    def test_ai_separate_scoped_and_off(self):
        with patch.object(mentions, "agents", return_value=[("Finch", "draft-uid")]):
            form = self.form(OWNER, "ask", pen="Finch")
            self.call(OWNER, PAGE, form, 303)
            self.assertEqual(advice.agent_requests(self.store, FID, "other"), [])
            event, = advice.agent_requests(self.store, FID, "draft-uid")
            self.assertFalse(advice.agent_requests(self.store, FID, "draft-uid", answer="accepted", event=event["event"]))
            self.assertTrue(advice.agent_requests(self.store, FID, "draft-uid", answer="needs", event=event["event"]))
            self.assertFalse(advice.agent_requests(self.store, FID, "draft-uid"))
            page = self.call(OWNER)
            self.assertIn("AI advice</h2><ul><li><bdi>Finch</bdi> · Needs changes", page)
            discussion, aside = self.call(OWNER, PAGE + "?tab=discussion").split("<aside>")
            self.assertNotIn("Finch", discussion)
            self.assertIn("AI advice</h2><ul><li><bdi>Finch", aside)
            self.assertEqual(self.store.threads.rows[self.cid]["status"], "open")
            self.flags["review_requests"] = False
            self.assertNotIn("Finch", self.call(OWNER))
            self.call(OWNER, PAGE, form, 404)

    def test_rounds_keep_carried_edits_and_attribute_the_request(self):
        self.flags["proposal_checks"] = False
        with patch.object(server.review, "now", return_value="2026-12-19T13:00:00Z"):
            self.call(OWNER, PAGE, self.form(OWNER, "return", reason="Please check the colour."), 303)
        self.send(test_fp0304.SECOND)
        for user in (OWNER, SENDER):
            page = self.call(user, PAGE + "?tab=rounds")
            self.assertNotIn('href="?tab=checks"', page)
            self.assertNotIn("Checks · Unavailable", page)
            latest, first = page.split("<summary>Round 1 ·")
            delta, second = latest.split("Full proposal compared with the paper at submission")
            self.assertIn("<details><summary>What changed since round 1</summary>", delta)
            self.assertIn("<del>blue</del>", delta)
            self.assertNotIn("green", delta)
            for body, colour in ((first, "blue"), (second, "red")):
                self.assertIn(f"<ins>{colour} </ins>", body)
                self.assertIn("<ins>green </ins>", body)
            self.assertIn("Asked for changes by <bdi>Elm</bdi></b> · <time>2026-12-19</time>", first)
            self.assertIn("Please check the colour.", first)
        self.flags["proposal_checks"] = True
        self.assertIn('href="?tab=checks"', self.call(OWNER))

    def test_discussion_keeps_human_advice_with_its_round(self):
        path = PAGE + "?tab=discussion"

        def timeline(user):
            return self.call(user, path).split("<aside>")[0]

        # A quick return and resubmission can share a timestamp with an answer.
        at = self.store.threads.rows[self.cid]["sent_at"]
        with patch.object(advice.review, "now", return_value=at):
            self.call(OWNER, PAGE, self.form(OWNER, "ask", pen=LOOK["name"]), 303)
            self.assertNotIn("Blue Elm", timeline(SENDER))
            self.call(LOOK, PAGE, self.form(LOOK, "needs", summary="Check the colour."), 303)
            for user in (OWNER, LOOK, SENDER):
                body = timeline(user)
                self.assertIn("Blue Elm</bdi>", body)
                self.assertEqual(body.count("Round 1 · Needs changes"), 1)
                self.assertNotIn(LOOK["id"], body)
            self.call(OWNER, PAGE, self.form(OWNER, "return", reason="Please check the colour."), 303)
            self.send(test_fp0304.SECOND)
            self.assertIn("Blue Elm</bdi> · Needs changes on round 1", self.call(OWNER))
            self.call(OWNER, PAGE, self.form(OWNER, "ask", pen=LOOK["name"]), 303)
            self.assertEqual(len(self.view(LOOK)["waiting"]), 1)
            self.call(LOOK, PAGE, self.form(LOOK, "right", summary="The colour is correct."), 303)
        body = timeline(SENDER)
        labels = ["Round 1 · Sent", "Round 1 · Needs changes", "Asked for changes",
                  "Please check the colour.", "Round 2 · Sent", "Round 2 · Looks right"]
        positions = [body.index(label) for label in labels]
        self.assertEqual(positions, sorted(positions))
        self.assertEqual(body.count("Blue Elm</bdi>"), 2)
        self.assertFalse(self.view(LOOK)["waiting"])
        change = self.store.threads.rows[self.cid]
        self.assertEqual(change["status"], "open")
        self.assertEqual(change["submissions"][0]["advice"],
                         [dict(name="Blue Elm", recipient=LOOK["id"], answer="needs", answered=at,
                               summary="Check the colour.")])
        visible = next(row for row in self.store.thread_list(FID) if row["id"] == self.cid)
        self.assertNotIn("advice", visible["submissions"][0])
        self.flags["review_requests"] = False
        self.assertNotIn("Blue Elm", timeline(OWNER))
        self.flags["review_requests"] = True
        self.call(SENDER, PAGE, self.form(SENDER, "withdraw"), 303)
        self.assertNotIn("Blue Elm", self.call(OWNER, path))
        self.assertEqual(self.store.threads.rows[self.cid]["submissions"], [])

    def test_unanswered_request_expires_without_a_discussion_event(self):
        self.call(OWNER, PAGE, self.form(OWNER, "ask", pen=LOOK["name"]), 303)
        stale = self.form(LOOK, "right")
        self.send(test_fp0304.SECOND)
        self.call(LOOK, PAGE, stale, 409)
        self.assertFalse(self.view(LOOK)["waiting"])
        self.assertNotIn("advice", self.store.threads.rows[self.cid]["submissions"][0])
        self.assertNotIn("Blue Elm", self.call(SENDER, PAGE + "?tab=discussion"))

    def test_advice_is_private_and_escaped(self):
        path = PAGE + "?tab=discussion"
        self.call(OWNER, PAGE, self.form(OWNER, "ask", pen=LOOK["name"]), 303)
        self.call(LOOK, PAGE, self.form(LOOK, "right", summary="Looks good."), 303)
        request, = self.store.threads.rows[self.cid]["requests"]
        request["name"] = "Blue <Elm>"
        body = self.call(SENDER, path)
        self.assertIn("Blue &lt;Elm&gt;</bdi>", body.split("<aside>")[0])
        self.assertNotIn("Blue <Elm>", body)
        self.assertNotIn(request["event"], body)
        self.call(dict(LOOK, revoked=True), path, code=404)
        self.flags["public_copies"] = True
        self.copy.update(visibility="public", public_head=self.copy["head"])
        self.assertNotIn("Blue", self.call(None, path))

    def test_session_partial_both_tabs_and_drift(self):
        row, = self.view(OWNER)["review_order"]
        self.assertEqual(row["tid"], self.cid)
        self.call(LOOK, self.path, code=404)
        item = self.get()
        self.decide(item, code=409, tids=[p["id"] for p in item["paragraphs"]])
        self.decide(item, code=409, proposal="other")
        self.paper += "\n\nAnother edit."
        self.decide(item, code=409)
        current = self.get()
        self.decide(current)
        self.decide(current, code=409)
        self.assertEqual(self.view(OWNER)["review_order"], [row])
        current = self.get()
        self.assertEqual([p["state"] for p in current["paragraphs"]], ["accepted", "open"])
        self.decide(current, "rejected")
        self.assertTrue(self.get()["done"])
        self.assertNotIn("review_order", self.view(OWNER))
        self.assertIn("Another edit.", self.paper)

    def test_never_batch_across_proposals(self):
        item = self.get()
        first, second = [p["id"] for p in item["paragraphs"]]
        self.store.threads.rows[second]["change"] = "another"
        self.post("changedecide", OWNER, dict(id=FID, tids=[first, second], status="accepted"), 409)
        self.assertEqual(self.store.threads.rows[first]["status"], "open")

    def test_unresolved_claim_stays(self):
        item = self.get()
        self.store.threads.rows[self.cid]["claims"] = [dict(statement="Really?", evidence="needs", supports=[])]
        self.decide(item, code=409)
        for _ in range(2):
            self.decide(self.get())
        self.assertEqual(self.get()["claims"][0]["state"], "open")
        self.assertEqual(self.view(OWNER)["review_order"][0]["tid"], self.cid)

    def test_exact_release_and_private_preview(self):
        self.decide(self.get())
        def view():
            data = self.call(LOOK, RELEASE)
            for forbidden in ("Another green", "Source missing", "private-uid", "fixture", "accepted_file", self.cid):
                self.assertNotIn(forbidden, data)
            return json.loads(data)["accepted"]
        with patch.object(release_status.subprocess, "run") as git:
            git.return_value = SimpleNamespace(returncode=1)
            self.assertIsNone(view()[0]["version"])
            self.assertIn("Accepted, not yet released", self.call(LOOK))
            git.return_value = SimpleNamespace(returncode=0, stdout=b"A blue bird.\n\nAnother bird.\n")
            self.assertIsNone(view()[0]["version"])
            git.return_value.stdout = git.return_value.stdout[:-1]
            self.assertEqual(view(), [dict(number=1, paragraph=1, text="A blue bird.", version=3)])
            self.assertEqual(git.call_args.args[0][-1], "refs/tags/paper/sample/v3:./text.md")
            self.assertIn("Released in version 3", self.call(OWNER))
        self.decide(self.get(), "rejected")
        with patch.object(release_status, "released", return_value=None):
            self.assertEqual(len(view()), 1)
        self.call(None, RELEASE, code=401)
        self.call(dict(LOOK, roots=[]), RELEASE, code=404)
        self.call(dict(LOOK, ai=True), RELEASE, code=404)

    def test_two_acceptances_one_artifact_and_undo(self):
        self.decide(self.get())
        self.assertEqual(self.decide(self.get()), {"ok": True})
        with patch.object(release_status, "released", return_value=release_status.digest(self.paper)):
            rows = json.loads(self.call(LOOK, RELEASE))["accepted"]
            self.assertEqual([r["version"] for r in rows], [3, 3])
            self.store.change_undo(FID, OWNER, next(reversed(self.store.undo)))
            rows = json.loads(self.call(LOOK, RELEASE))["accepted"]
            self.assertEqual([r["version"] for r in rows], [None])

    def test_superseded_acceptance_is_not_in_later_release(self):
        def accepted(before, after):
            return dict(kind="suggestion", status="accepted", change="p", landed=after,
                        **release_status.snapshot(before, after))
        rows = {"first": accepted("Original", "Blue"), "second": accepted("Blue", "Green")}
        with patch.object(release_status, "released", return_value=release_status.digest("Green")):
            view = release_status.listing(self.store.review_papers["One"], rows)
        self.assertEqual([r["version"] for r in view], [None, 3])

    def test_account_owner_and_revocation(self):
        owner = server.auth.PersonSession(OWNER, account="elm", roles={"One": "author"})
        with patch.object(server.accounts, "DB", "/fixture/unused"):
            self.assertIn("revision", json.loads(self.call(owner, self.path)))
            owner["roles"] = {"One": "reviewer"}
            self.call(owner, self.path, code=404)

    def test_switches_and_wlf(self):
        flags = json.loads((ROOT / "editor/config.json").read_text())["features"]
        self.assertEqual(set(flags), set(features.NAMES))
        self.assertEqual({k for k, v in flags.items() if v}, {
            "open_copies", "proposal_pages", "proposal_rounds", "inbox", "review_session",
            "inbox_invited", "mentions", "issue_lists", "assignments", "proposal_links",
            "review_requests", "following", "error_pilot", "proposal_checks"})
        self.assertFalse(json.loads((ROOT / "editor/config.json").read_text())["proposals"]["claim_assessments"])
        self.store.review_papers["One"]["slug"] = "wlf-test"
        self.call(OWNER, self.path, code=404)
        self.call(OWNER, RELEASE, code=404)
        self.assertFalse(advice.enabled(self.store, FID))
        self.store.review_papers["One"]["slug"] = "sample"
        self.flags.update(review_session=False, release_status=False)
        self.call(OWNER, self.path, code=404)
        self.call(OWNER, RELEASE, code=404)


class Follow(Fixture):
    def setUp(self):
        super().setUp()
        self.store.cfg["signup"] = "open"  # Reader inbox eligibility is independent of follows.
        self.flags["follow_inbox"] = True
        self.store.cfg["follow_release_api"] = "/fixture/released"
        self.item = dict(url="/en/ideas/garden/", title="Garden", id="internal")
        self.paper_row = dict(url="/en/papers/birds/", title="Birds")
        self.items = [self.item, dict(url="/en/ideas/wlf/", title="No")]
        self.papers = dict(papers=dict(birds=self.paper_row))
        self.enterContext(patch.object(Path, "resolve", lambda path, **k: path))
        self.enterContext(patch.object(Path, "exists", lambda path: path.name == "outcomes.sqlite"))
        self.enterContext(patch.object(Path, "read_text", lambda path: json.dumps(
            self.items if path.name == "items.json" else self.papers)))
        self.reader = dict(LOOK, account="elm", roles={}, roots=[], role="reader")

    def events(self, user=None):
        data = json.loads(self.call(user or self.reader, "/api/inbox"))
        self.assertFalse(data["errors"])
        return data["following"]

    def test_item_and_paper(self):
        for row in (self.item, self.paper_row):
            url = row["url"]
            data = dict(url=url, action="follow")
            self.assertTrue(self.post("follow", self.reader, data)["following"])
            self.assertFalse(self.events())
            row["updated"] = "2026-12-19"
            self.post("follow", self.reader, data)
            event, = self.events()
            self.assertEqual(event["url"], url)
            self.assertNotIn("internal", str(event))
            self.assertEqual(self.events(), [event])
            self.assertFalse(self.events(SENDER))
            row["title"] += " now"
            self.post("follow", self.reader, dict(action="seen", **event), 409)
            self.post("follow", self.reader, dict(action="seen", **self.events()[0]))
            self.assertFalse(self.events())
            self.post("follow", self.reader, dict(action="unfollow", url=url))
            row["title"] += " again"
            self.assertFalse(self.events())

    def test_follow_before_first_outcome_and_source_failure(self):
        url = self.item["url"]
        self.post("follow", self.reader, dict(url=url, action="follow"))
        self.assertTrue(json.loads(self.call(self.reader, "/api/follow?url=" + url))["following"])
        event, = inbox.outcomes(self.store, LOOK["id"], {"receipt": {"state": "accepted"}}, None)
        self.assertFalse(event["read"])
        self.items[:] = []
        self.assertFalse(self.events())
        with patch.object(following, "catalogue", side_effect=OSError):
            data = json.loads(self.call(self.reader, "/api/inbox"))
            self.assertIn("following", data["errors"])
            self.assertNotIn("following", data)

    def test_exclusions(self):
        for url in ("/en/ideas/wlf/", "/en/ideas/unknown/", "https://other.invalid/", "/local"):
            self.post("follow", LOOK, dict(url=url, action="follow"), 404)
        for user in (None, dict(LOOK, ai=True), dict(LOOK, guest=True), dict(LOOK, revoked=True)):
            self.call(user, "/api/follow?url=/en/ideas/garden/", code=401 if user is None else 404)
        self.flags["follow_inbox"] = False
        self.call(LOOK, "/api/follow?url=/en/ideas/garden/", code=404)
        self.assertNotIn("following", json.loads(self.call(LOOK, "/api/inbox")))


class Client(unittest.TestCase):
    def test_review_session(self):
        node = os.environ.get("NODE") or shutil.which("node")
        if not node:
            self.skipTest("Node required for session controls")
        subprocess.run([node, str(ROOT / "tests/review_session.mjs")], check=True)


if __name__ == "__main__":
    unittest.main()
