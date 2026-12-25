"""Step 3 with real HTTP handlers and synthetic sessions. No listeners or disk stores."""
from contextlib import nullcontext
import json
from pathlib import Path
import sqlite3
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import test_open_step1 as step1
from test_journey_fix import FID, PAGE, ROOT, REASON, proposals, server, soup
from say import reader_reports

SWITCHES = ("issue_lists", "assignments", "proposal_links", "inbox_invited",
            "mentions", "review_requests", "paragraph_comments")
LIST = "/api/paper-work?list=1&paper=first"
OTHER = "Second/paper.md"
COMMENTS = "/api/comments?discussion=1&id=" + FID
PUBLIC = "/api/reader-reports"
ISSUE = "Private colour question"
ANSWER = "The observation supports this."


class Step3(unittest.TestCase):
    decide = step1.Opening.decide

    def setUp(self):
        step1.Opening.setUp(self)
        self.f = self.fixture.f
        self.store = s = self.fixture.store
        self.db = self.f.db
        self.f.releases[4] = self.f.text[FID]
        self.flags = self.f.flags
        self.flags.update(inbox=True, review_session=True)
        self.ash, self.first = self.reviewer("ash", "First")
        _, self.second = self.reviewer("oak", "Second")
        self.guest = self.f.b

        # The Step 1 fixture supplies the manuscript, saved copies and review threads.
        # Keep the extra private assignment file and outcomes database in memory too.
        files = {}

        class ReviewPath(type(Path())):
            def exists(self):
                return self in files or self.name == "outcomes.sqlite"

            def read_text(self):
                return files[self]

        s.review_dir = s.threads.base = ReviewPath("/fixtures/review")
        self.enterContext(patch.object(server.comments, "save", side_effect=lambda base, path, data, pen:
                                      files.update({path: json.dumps(data)})))
        outcomes = sqlite3.connect(":memory:")
        self.addCleanup(outcomes.close)
        self.enterContext(patch.object(server.inbox, "database", return_value=outcomes))
        self.enterContext(patch.object(server.inbox, "closing", nullcontext))
        self.enterContext(patch.object(server.join_requests, "enabled", return_value=False))

    def reviewer(self, name, paper):
        uid, client = self.f.account(name)
        self.db.execute("INSERT INTO roles VALUES(?,?,'reviewer')", (uid, paper))
        return uid, client

    def revoke(self, uid):
        self.db.execute("DELETE FROM roles WHERE uid=?", (uid,))

    def enable(self, *names):
        self.flags.update(dict.fromkeys(names, True))
        self.store.paragraph_comments = self.flags.get("paragraph_comments", False)

    def api(self, who, path, body=None, code=200):
        status, headers, raw = who.send(path, body, prefix="/edit", editor=True)
        self.assertEqual(status, code, (path, raw[:200]))
        self.assertIn("no-store", headers["Cache-Control"])
        return json.loads(raw)

    def thread(self, who, action="new", text=ISSUE, fid=FID, tid="c12345", code=200):
        return self.api(who, "/api/thread", dict(id=fid, action=action, tid=tid, type="error",
                                                text=text, quote="bird"), code)

    def inbox(self, who):
        result = self.api(who, "/api/inbox")
        self.assertFalse(result["errors"])
        self.assertEqual(self.api(who, "/api/inbox?count=1"), dict(waiting=len(result["waiting"])))
        return result

    def issue(self, who):
        return next(t for t in self.api(who, LIST)["threads"] if t["kind"] == "error")

    def admit(self):
        sent = self.fixture.submit("green")
        self.assertTrue(sent["held"])
        self.assertEqual(self.first.send(PAGE)[0], 404)
        self.fixture.moderate(sent["id"])
        return sent["id"]

    def form(self, who, action, **data):
        html = soup(who.send(PAGE)[2])
        return dict(action=action, revision=html.select_one('[name="revision"]')["value"], **data)

    def submit_form(self, who, data, code=303):
        self.assertEqual(who.send(PAGE, data)[0], code)

    def reports(self):
        # A separate, pre-existing reader queue. issue_lists never opens intake.
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.executescript("""CREATE TABLE reports(id,body,state,created);
                            CREATE TABLE reviews(receipt,summary);""")
        for i, (state, summary, flags) in enumerate([
                ("closed", "Fixed colour", {}), ("approved", "Open correction", {}),
                ("waiting", "Unscreened", {}), ("declined", "Rejected", {}),
                ("closed", "Test report", {"test_account": True}),
                ("closed", "Hidden", {"private": True}),
                ("closed", "/home/example/private", {}),
                ("closed", "Old decision", {"pen": "/home/example"}),
                ("closed", "Bad anchor", {"anchor": "u123abc45"}),
                ("closed", "Bad version", {"version": "/home/example"}),
                ("closed", "Wrong paper", {"slug": "wlf-propaganda"}),
                ("closed", "u123abc45", {}), ("closed", "blockedword", {})]):
            body = dict(slug=reader_reports.PAPER, lang="en", version=2, anchor="p-intro-1",
                        problem="Unedited submission", evidence="Private evidence") | flags
            db.execute("INSERT INTO reports VALUES(?,?,?,?)", (i, json.dumps(body), state, i))
            db.execute("INSERT INTO reviews VALUES(?,?)", (i, summary))
        queue = reader_reports.Queue.__new__(reader_reports.Queue)
        queue.enabled, queue.path = True, ":memory:"
        queue.scan = lambda text: "blockedword" in text
        self.enterContext(patch.object(reader_reports, "sqlite3", SimpleNamespace(connect=lambda _: db)))
        self.enterContext(patch.object(reader_reports, "closing", nullcontext))
        self.store.reports = queue

    def test_project_issues_are_private_and_recheck_grants(self):
        path = "/api/paper-work?issues=1&paper=first"
        self.enable("issue_lists")
        self.thread(self.first)
        self.api(self.guest, path, code=401)
        self.api(self.writer, path, code=404)
        self.api(self.second, path, code=404)
        self.assertEqual(self.api(self.first, path), {"issues": [{"kind": "error", "text": ISSUE}]})
        self.thread(self.owner, "resolve")
        self.assertEqual(self.api(self.first, path), {"issues": []})
        self.thread(self.owner, "reopen")
        self.revoke(self.ash)
        self.api(self.first, path, code=404)
        self.store.projects["First"] = "wlf-propaganda"
        self.api(self.owner, path, code=404)

    def test_lists_and_public_errors(self):
        # Live since 2026-12-22 (docs/design/opening-plan.md Step 3): all but paragraph comments, which wait for a named moderator.
        flags = json.loads((ROOT / "editor/config.json").read_text())["features"]
        self.assertEqual({k: flags[k] for k in SWITCHES}, dict(dict.fromkeys(SWITCHES, True), paragraph_comments=False))
        self.flags.update(dict.fromkeys(SWITCHES, False))   # the rest of this test checks the switched-off behaviour
        self.thread(self.first)
        self.api(self.first, LIST, code=404)
        self.enable("issue_lists")
        self.api(self.guest, PUBLIC, code=404)
        self.reports()
        approved = dict(anchor="p-intro-1", version=2, summary="Open correction")
        with patch.dict(self.flags, issue_lists=False):
            self.assertEqual(self.api(self.guest, PUBLIC)["errors"], [approved])
        self.assertEqual(self.api(self.guest, PUBLIC)["errors"],
                         [approved, dict(approved, summary="Fixed colour", state="resolved")])
        self.assertEqual(self.issue(self.first)["text"], ISSUE)
        self.api(self.guest, LIST, code=401)
        self.api(self.writer, LIST, code=404)
        self.api(self.first, "/api/paper-waiting?paper=first", code=404)
        self.api(self.first, "/api/assignment", dict(id=FID, person="me"), 404)

    def assign(self, person, item, code=200):
        self.api(self.owner, "/api/assignment", dict(id=FID, item=item, person=person), code)

    def test_reassign_after_departure(self):
        self.enable("issue_lists", "assignments")
        self.thread(self.owner)
        item = self.issue(self.owner)["item"]
        _, replacement = self.reviewer("fern", "First")
        people = {p["name"]: p["handle"] for p in self.api(self.owner, LIST)["people"]}
        self.assertEqual(set(people), {"Ash", "Birch", "Fern"})
        self.assign(people["Ash"], item)
        self.assertTrue(self.issue(self.first)["assigned_to_me"])
        self.api(replacement, "/api/assignment", dict(id=FID, item=item, person="me"), 403)
        self.revoke(self.ash)
        self.assign(people["Ash"], item, 404)
        self.assertIsNone(self.issue(self.owner)["assignee"])
        self.assign(people["Fern"], item)
        self.assertTrue(self.issue(replacement)["assigned_to_me"])
        self.api(self.first, LIST, code=404)

    def link(self, data, code=200):
        self.api(self.owner, "/api/proposal-link", data, code)

    def test_stale_link_and_partial_acceptance(self):
        self.enable("issue_lists", "assignments", "proposal_links")
        self.thread(self.first)
        ticket = self.admit()
        item = self.issue(self.first)["item"]
        link = dict(id=FID, proposal=ticket, item=item, action="link")
        self.thread(self.owner, "resolve")
        self.link(link, 409)
        self.thread(self.owner, "reopen")
        self.link(dict(link, item=server.paper_tasks.item_key(OTHER, "c12345")), 404)
        self.link(link)
        self.link(link, 409)
        self.assertIn(ISSUE, self.first.send(PAGE)[2])
        with patch.dict(self.store.cfg, reviewer_hide={"First": ["*.md"]}):
            self.assertEqual(self.first.send(PAGE)[0], 404)
            self.api(self.first, LIST, code=404)
        self.assertNotIn(ISSUE, self.writer.send(PAGE)[2])
        rows = self.f.threads[FID]
        a, b = proposals.parts(rows, rows[ticket])
        self.decide(a, "accepted")
        close = dict(link, action="close")
        self.link(close, 409)
        self.decide(b, "rejected", "Keep the original wording.")
        self.link(close, 409)
        issue = self.issue(self.owner)
        self.assertEqual(issue["state"], "open")
        self.assertEqual(issue["changes"][0]["number"], 1)
        self.assertFalse(issue["changes"][0]["can_close"])
        self.assertIn("Accepted in part", self.writer.send(PAGE)[2])

    def test_separate_papers_hidden_files_and_no_delegation(self):
        self.enable("issue_lists")
        self.api(self.first, "/api/inbox", code=404)
        self.enable("inbox_invited")
        for client, fid, other, slug in ((self.first, FID, OTHER, "first"), (self.second, OTHER, FID, "second")):
            self.thread(client, fid=fid)
            self.thread(client, "reply", "Not my paper", other, code=403)
            self.assertIn(ISSUE, str(self.api(client, LIST.replace("first", slug))))
            self.api(client, LIST.replace("first", other.split("/")[0].lower()), code=404)
        uid, owner = self.f.account("cedar")
        self.db.execute("INSERT INTO roles VALUES(?, 'Second', 'author')", (uid,))
        self.thread(self.owner, "reply", "First reply")
        self.thread(owner, "reply", "Second reply", OTHER)
        for client, fid, other in ((self.first, FID, OTHER), (self.second, OTHER, FID)):
            view = self.inbox(client)
            self.assertEqual([r["fid"] for r in view["waiting"]], [fid])
            self.assertNotIn(other, str(view))
            event = view["waiting"][0]["event"]
            with patch.dict(self.store.cfg, reviewer_hide={fid.split("/")[0]: ["*.md"]}):
                self.assertNotIn(fid, str(self.inbox(client)))
                self.api(client, "/api/inbox/read", dict(event=event), 404)
                self.api(client, "/api/file?id=" + fid, code=403)
        self.thread(self.first, "resolve", code=403)
        version = self.store.read(FID)["version"]
        self.api(self.first, "/api/save", dict(id=FID, text="Shared overwrite", base_version=version), 403)
        self.assertFalse(self.flags.get("co_writers") or self.flags.get("part_maintainers"))

    def test_resume_uses_the_requested_paper(self):
        self.enable("issue_lists")
        # A reviewer of Second already has an ordinary open copy of First.
        self.db.execute("INSERT INTO roles VALUES(?, 'Second', 'reviewer')", (self.f.uid,))
        self.fixture.submit("green")
        view = self.api(self.writer, "/api/paper-work?paper=second")
        self.assertEqual(view, {"mode": "copy", "resume": None})
        self.api(self.writer, LIST, code=404)

    def test_ambiguous_revoked_and_repeated_mentions(self):
        self.enable("issue_lists", "inbox_invited", "mentions")
        self.thread(self.owner)
        self.thread(self.first, tid="c12346")
        twin, other = self.reviewer("twin", "First")
        self.db.execute("UPDATE accounts SET display_name='ASH' WHERE id=?", (twin,))
        self.thread(other, tid="c12347")
        self.assertFalse(self.api(self.owner, LIST)["mentions"])
        self.thread(self.owner, "reply", "@[Ash] check this")
        for who in (self.first, other):
            self.assertFalse(self.inbox(who)["waiting"])
        self.revoke(twin)
        self.assertEqual(self.api(self.owner, LIST)["mentions"], [dict(name="Ash", draft=False)])
        reply = self.thread(self.owner, "reply", "@[Ash] check this @[ASH] @Unknown")
        self.assertNotIn("delivery", str(reply))
        self.assertNotIn(self.ash, str(reply))
        view = self.inbox(self.first)
        row, = view["waiting"]
        self.assertEqual(row["state"], "mention")
        self.assertFalse(view["yours"])
        self.assertNotIn("check this", str(view))
        self.api(self.second, "/api/inbox/read", dict(event=row["event"]), 404)
        self.api(self.first, "/api/inbox/read", dict(event=row["event"]))
        # Repeated pings cannot multiply waiting work. The write budget applies too.
        for _ in range(57):
            self.thread(self.owner, "reply", "@Ash")
        self.thread(self.owner, "reply", "@Ash", code=429)
        view = self.inbox(self.first)
        self.assertEqual(len(view["waiting"]), 1)
        self.assertEqual(len(view["yours"]), 0)
        self.thread(self.first, "reply", "Seen")
        view = self.inbox(self.first)
        self.assertFalse(view["waiting"])
        self.assertEqual(len(view["yours"]), 1)
        self.revoke(self.ash)
        self.assertFalse(self.api(self.owner, LIST)["mentions"])
        self.api(self.first, "/api/inbox/read", dict(event=view["yours"][0]["event"]), 404)
        self.assertNotIn(FID, str(self.inbox(self.first)))

    def test_revocation_and_request_expiry(self):
        self.enable("issue_lists", "inbox_invited", "review_requests")
        self.thread(self.first)
        ticket = self.admit()
        ask = self.form(self.owner, "ask", pen="Ash")
        self.submit_form(self.owner, ask)
        self.submit_form(self.owner, ask, 409)
        self.assertEqual(self.inbox(self.first)["waiting"][0]["state"], "asked")
        answer = self.form(self.first, "right", summary=ANSWER)
        self.api(self.first, "/api/changedecide", dict(id=FID, status="accepted",
                 tids=self.f.threads[FID][ticket]["suggestions"]), 403)
        self.revoke(self.ash)
        self.assertNotIn(ticket, str(self.inbox(self.first)))
        self.submit_form(self.first, answer, 404)
        self.submit_form(self.owner, self.form(self.owner, "return", reason=REASON))
        self.db.execute("INSERT INTO roles VALUES(?, 'First', 'reviewer')", (self.ash,))
        self.assertFalse(self.inbox(self.first)["waiting"])
        again = self.fixture.submit("red")
        self.assertEqual((again["id"], again["sent"]), (ticket, 2))
        self.assertFalse(self.inbox(self.first)["waiting"])
        self.submit_form(self.first, answer, 409)
        self.submit_form(self.owner, self.form(self.owner, "ask", pen="Ash"))
        self.submit_form(self.first, self.form(self.first, "right", summary=ANSWER))
        self.assertFalse(self.inbox(self.first)["waiting"])
        self.assertIn(ANSWER, self.owner.send(PAGE + "?tab=discussion")[2])
        self.assertNotIn(ANSWER, self.writer.send(PAGE)[2])
        self.assertEqual(self.f.threads[FID][ticket]["status"], "open")

    def comment(self, who, data, code=200):
        return self.api(who, "/api/comments", dict(id=FID, **data), code)

    def moderate_comment(self, op, handle, ticket=None):
        data = dict(project="First", operation=op, handle=handle, reason="Repeated abuse" if not ticket else "")
        if ticket:
            data["ticket"] = ticket
        self.assertEqual(self.owner.post("inbox", **data)[0], 303)

    def test_member_hold_lost_anchor_abuse_and_removal(self):
        self.api(self.writer, COMMENTS, code=404)
        self.enable("paragraph_comments")
        self.thread(self.first)
        rows = self.api(self.writer, COMMENTS)
        self.assertFalse(rows["threads"])
        data = dict(action="create", text="Check this colour", kind="question",
                    paragraph=rows["paragraphs"][0]["id"])
        self.assertTrue(self.comment(self.first, data)["held"])
        self.assertFalse(self.api(self.writer, COMMENTS)["threads"])
        ticket, = self.db.execute("SELECT ticket FROM intake WHERE state='held'").fetchone()
        self.moderate_comment("accept", "ash", ticket)
        reply = dict(action="reply", thread=ticket, text="Please check the source")
        self.assertTrue(self.comment(self.writer, reply)["held"])
        self.assertNotIn(reply["text"], str(self.api(self.first, COMMENTS)))
        held, = self.db.execute("SELECT ticket FROM intake WHERE state='held'").fetchone()
        self.moderate_comment("accept", "brook", held)
        abuse = "Unwanted repeat reply"
        self.assertFalse(self.comment(self.writer, dict(reply, text=abuse)).get("held"))
        self.assertIn(abuse, str(self.api(self.first, COMMENTS)))
        self.f.releases[4] = "Different passage."
        self.comment(self.first, data, 409)
        thread, = self.api(self.writer, COMMENTS)["threads"]
        self.assertEqual((thread["match"], thread["anchor"], thread["quote"]), ("lost", None, "A blue bird."))
        for _ in range(3):
            self.comment(self.writer, reply)
        self.comment(self.writer, reply, 429)
        for op in ("block", "remove"):
            self.moderate_comment(op, "brook")
            self.comment(self.writer, reply, 403)
        thread, = self.api(self.first, "/api/comments?id=" + FID)["threads"]
        self.assertFalse(thread["replies"])
        self.assertNotIn(abuse, str(self.db.execute("SELECT payload FROM intake").fetchall()))

    def test_all_switches_with_invited_advice_and_manual_close(self):
        self.enable(*SWITCHES)
        self.thread(self.first)
        ticket = self.admit()
        item = self.issue(self.owner)["item"]
        link = dict(id=FID, proposal=ticket, item=item, action="link")
        self.link(link)
        before = self.f.text[FID]
        self.submit_form(self.owner, self.form(self.owner, "ask", pen="Ash"))
        self.assertEqual(self.inbox(self.first)["waiting"][0]["number"], 1)
        self.submit_form(self.first, self.form(self.first, "right", summary=ANSWER))
        self.assertEqual(self.f.text[FID], before)
        rows = self.f.threads[FID]
        for part in proposals.parts(rows, rows[ticket]):
            self.decide(part, "accepted")
        issue = self.issue(self.owner)
        self.assertEqual(issue["state"], "open")
        self.assertTrue(issue["changes"][0]["can_close"])
        close = dict(link, action="close")
        self.api(self.first, "/api/proposal-link", close, 403)
        self.link(close)
        self.assertEqual(self.issue(self.first)["state"], "resolved")
        self.link(close, 409)

    def test_forged_wlf_project_alias_excluded(self):
        self.enable(*SWITCHES)
        self.store.projects["First"] = "wlf-propaganda"
        self.api(self.first, LIST, code=404)
        self.api(self.first, COMMENTS, code=403)
        self.api(self.first, "/api/assignment", dict(id=FID, person="me"), 403)
        self.thread(self.first, code=403)
        self.assertNotIn(FID, str(self.inbox(self.first)))


if __name__ == "__main__":
    unittest.main()
