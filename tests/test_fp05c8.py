"""Offline FP-05 and C8 acceptance. Only synthetic manuscripts and grants."""
from contextlib import nullcontext
import json
import os
from pathlib import Path
import runpy
import shutil
import sqlite3
import subprocess
import sys
import time
import unittest
from unittest.mock import patch

import test_fp0304 as fixture
from test_fp0304 import FID, PAGE, OWNER, SENDER, ROOT, server, inbox, proposals
from test_platform import Browser
import accounts
import comments
import identity
import mentions
import test_open_signup as signup


class Startup(unittest.TestCase):
    def test_accounts_on(self):
        # Execute server.py as __main__, with its normal command line, real
        # config parser and Store. Replace disk, workers, signals and socket.
        cfg = json.dumps(dict(roots=[], review_dir="/fixture/review", collab_start=False))
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        accounts.initialize(db)
        identity.upgrade(db)
        with (patch.dict(os.environ, {"OSOS_EDITOR_DB": "/fixture/private.db"}, clear=True),
              patch.object(sys, "argv", ["server.py"]),
              patch.object(accounts, "DB", "/fixture/private.db"),
              patch.object(accounts, "connect", return_value=nullcontext(db)),
              patch.object(Path, "exists", return_value=True),
              patch.object(Path, "read_text", return_value=cfg),
              patch.object(Path, "mkdir"), patch.object(os, "chmod"),
              patch("http.server.ThreadingHTTPServer") as http, patch("threading.Thread"),
              patch("signal.signal"), patch("builtins.print")):
            runpy.run_path(str(ROOT / "editor/server.py"), run_name="__main__")
            self.assertTrue(accounts.enabled())
            http.return_value.serve_forever.assert_called_once()

    def test_picker(self):
        node = os.environ.get("NODE") or shutil.which("node")
        if not node:
            self.skipTest("Node required for picker controls")
        subprocess.run([node, str(ROOT / "tests/mention_picker.mjs")], check=True)

    def test_defaults(self):
        flags = json.loads((ROOT / "editor/config.json").read_text())["features"]
        self.assertIs(flags["proposal_checks"], False)
        self.assertIs(flags["mentions"], False)


class Fixture(unittest.TestCase):
    git, update, write, units, call, send = fixture.Loop.git, fixture.Loop.update, fixture.Loop.write, fixture.Loop.units, fixture.Loop.call, fixture.Loop.send

    def setUp(self):
        fixture.Loop.setUp(self)
        self.flags.update(proposal_checks=True, mentions=True)
        self.store.bib = lambda fid: {"entries": {"bird": {}}}
        self.store.privacy_warn = server.Store.privacy_warn.__get__(self.store)
        self.enterContext(patch.object(server.privacy_scan, "words", return_value={"privateword", "unusedsecret"}))
        self.browser = Browser(self.handler)

    def post(self, path, user, data, code=200):
        with (patch.object(self.handler, "user", return_value=user),
              patch.object(server.auth, "user_for_cookie", return_value=user)):
            status, headers, body = self.browser.send("/api/" + path, data, editor=True)
        self.assertEqual(status, code, body[:160])
        self.assertNotIn("unusedsecret", body)
        self.assertNotIn("privateword", body)
        return json.loads(body)


class Checks(Fixture):
    def form(self, text):
        self.text = text
        view = self.store.copy_status(SENDER, "Mine")
        return dict(copy="Mine", action="check", fingerprint=view["fingerprint"], summary="Correction",
                    title="Birds", claims=[dict(statement="Birds sing.", evidence="needs",
                                               paragraphs=[view["changes"][0]["key"]])])

    def test_private_before_send_and_older_submission(self):
        data = self.form("Birds sing [@missing].\n\nprivateword")
        checks = self.post("copy", SENDER, data)["checks"]
        self.assertEqual([x["check"] for x in checks if not x["passed"]], ["privacy", "citations", "claims"])
        self.post("copy", SENDER, dict(data, action="send"), 422)
        self.assertFalse(self.store.threads.rows)
        self.assertEqual(self.sequence, 0)
        # Rehearse a later scanner update on a previously admitted manuscript.
        self.store.privacy_warn = lambda _: False
        self.post("copy", SENDER, dict(data, action="send"))
        self.store.privacy_warn = server.Store.privacy_warn.__get__(self.store)
        self.text = "A later save."
        for who in (SENDER, OWNER):
            page = self.call(who, PAGE + "?tab=checks")
            self.assertEqual(page.count("<b>Failed</b>"), 3)
            self.assertIn("Checks 4/7", page)
            for hidden in ("privateword", "unusedsecret", "@missing", "/fixture", "head-"):
                self.assertNotIn(hidden, page)
        other = dict(SENDER, id="third")
        self.assertNotIn("data-check", self.call(other, PAGE + "?tab=checks"))
        self.assertNotIn("check_input", str(self.store.thread_list(FID)))

    def test_private_explanation_checked_before_sending(self):
        data = self.form("Birds sing.")
        key, = data["claims"][0]["paragraphs"]
        data["paragraph_reasons"] = {key: "privateword"}
        checks = self.post("copy", SENDER, data)["checks"]
        self.assertFalse(next(line["passed"] for line in checks if line["check"] == "privacy"))
        self.post("copy", SENDER, dict(data, action="send"), 422)
        self.assertFalse(self.store.threads.rows)
        self.assertEqual(self.sequence, 0)

    def test_valid_and_pinned(self):
        data = self.form("Birds [@bird] [1]. [See](#ref-1)\n\n[1] Water.")
        data["claims"][0].update(settle="Count songs")
        checks = self.post("copy", SENDER, data)["checks"]
        self.assertTrue(all(x["passed"] for x in checks), checks)
        self.post("copy", SENDER, dict(data, action="send"))
        self.assertIn("Checks 7/7", self.call(OWNER))
        self.copy["base_version"] = 4
        self.store.review_papers["One"]["released_version"] = 4
        self.assertIn("Checks 6/7", self.call(SENDER))
        self.assertIn("بررسی‌ها", self.call(OWNER, PAGE.replace("en/", "fa/") + "?tab=checks"))

    def test_advisory_and_fail_closed(self):
        data = self.form("پرنده [bad](#gone) [99].\n\n```")
        checks = self.post("copy", SENDER, data)["checks"]
        self.assertEqual({x["check"] for x in checks if not x["passed"]},
                         {"links", "citations", "build", "english", "claims"})
        self.store.privacy_ready = lambda: False
        self.assertFalse(self.post("copy", SENDER, data)["checks"][0]["passed"])
        self.post("copy", SENDER, dict(data, action="send"), 503)
        self.store.privacy_ready = lambda: True
        self.post("copy", SENDER, dict(data, action="send"))

    def test_scope_and_off(self):
        data = self.form("A blue bird.")
        for user in (OWNER, dict(SENDER, ai=True), dict(SENDER, revoked=True)):
            self.post("copy", user, data, 403)
        self.store.review_papers["One"]["wlf_text"] = True
        self.post("copy", SENDER, data, 403)
        self.flags["proposal_checks"] = False
        self.post("copy", SENDER, data, 404)


class Mentions(Fixture):
    def setUp(self):
        super().setUp()
        self.target = dict(SENDER, id="recipient-internal", name="Blue Elm")
        self.users = [OWNER, SENDER, self.target]
        self.enterContext(patch.object(mentions, "people", side_effect=lambda visible: self.users))
        self.new(self.target, "c00001")
        self.new(SENDER, "c00002")

    def new(self, user, tid):
        self.store.thread_action(FID, user, dict(action="new", text="Look here", tid=tid))

    def reply(self, text, tid="c00002"):
        return self.post("thread", SENDER, dict(id=FID, action="reply", tid=tid, text=text))

    def view(self, user):
        view = json.loads(self.call(user, "/api/inbox"))
        self.assertFalse(view["errors"])
        self.assertEqual(len(view["waiting"]), json.loads(self.call(user, "/api/inbox?count=1"))["waiting"])
        return view["waiting"] + view["yours"]

    def test_one_event_and_read(self):
        self.assertEqual(mentions.picker(self.store, SENDER, FID),
                         {"mentions": [{"name": "Blue Elm", "draft": False}]})
        result = self.reply("@[Blue Elm] check this @[BLUE ELM]", "c00001")
        self.assertNotIn("recipient-internal", str(result))
        self.assertNotIn("delivery", str(result))
        event, = self.view(self.target)
        self.assertEqual(event["state"], "mention")
        self.assertEqual(event["actor"], SENDER["name"])
        self.assertNotIn("check this", str(event))
        self.assertEqual(self.view(self.target), [event])
        with patch.object(Path, "exists", return_value=True):
            self.post("inbox/read", self.target, dict(event=event["event"]))
            self.assertTrue(self.view(self.target)[0]["read"])
        self.assertFalse(self.view(dict(self.target, roots=["Elsewhere"])))
        self.flags["mentions"] = False
        self.assertNotIn("mention", [e["state"] for e in self.view(self.target)])

    def test_quiet_notifications(self):
        self.reply("@[Blue Elm]")
        self.reply("An answer", "c00001")
        quiet = dict(self.target, quiet=["mention", "reply"])
        self.assertEqual(json.loads(self.call(quiet, "/api/inbox?count=1"))["waiting"], 0)
        self.assertCountEqual([row["state"] for row in self.view(quiet)], ["mention", "reply"])
        self.assertEqual(json.loads(self.call(self.target, "/api/inbox?count=1"))["waiting"], 2)

    def test_waiting_until_answered(self):
        self.reply("@[Blue Elm]")
        view = json.loads(self.call(self.target, "/api/inbox"))
        self.assertEqual(len(view["waiting"]), 1)
        self.assertFalse(view["yours"])
        event = view["waiting"][0]["event"]
        self.post("inbox/read", dict(self.target, roots=["Elsewhere"]), dict(event=event), 404)
        self.post("thread", self.target, dict(id=FID, action="reply", tid="c00002", text="Done"))
        view = json.loads(self.call(self.target, "/api/inbox"))
        self.assertFalse(view["waiting"])
        self.assertEqual(view["yours"][0]["event"], event)

    def test_no_membership_probe(self):
        self.users.append(dict(SENDER, id="invisible", name="Hidden"))
        self.reply("@Unknown @Hidden @Elm")
        self.assertFalse(self.view(self.target))
        twin = dict(self.target, id="twin", name="BLUE ELM")
        self.users.append(twin)
        self.new(twin, "c00003")
        for state in ({}, {"revoked": True}, {"ai": True}, {"roots": ["Elsewhere"]}, {"expires": 1}):
            if state:
                self.users = [SENDER, OWNER, dict(self.target, **state)]
            self.assertFalse(mentions.picker(self.store, SENDER, FID)["mentions"])
            self.reply("@[Blue Elm]")
            self.assertFalse(self.view(self.target))
        self.store.blind.add("One")
        self.assertFalse(mentions.picker(self.store, SENDER, FID))
        self.store.blind.clear()
        self.store.review_papers["One"]["wlf_text"] = True
        self.assertFalse(mentions.picker(self.store, SENDER, FID))

    def test_paragraph_and_agent(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        accounts.initialize(db)
        db.execute("INSERT INTO agents VALUES(?,?,?,?,?,?,0)", ("robot", "fixture", "One", "model", time.time()+60, 1))
        self.store.cfg["mention_agents"] = {"One": {"Finch": "robot"}}
        with patch.object(accounts, "DB", ":memory:"), patch.object(accounts, "connect", return_value=nullcontext(db)):
            self.reply("@Finch")
            self.assertFalse(mentions.draft_requests(self.store, FID, "robot"))
            self.reply("@draft[Finch] @draft[Finch]")
            request, = mentions.draft_requests(self.store, FID, "robot")
            self.assertEqual(set(request), {"kind", "at", "event"})
            self.assertFalse(mentions.draft_requests(self.store, FID, "other"))
            db.execute("UPDATE agents SET revoked=1")
            self.assertFalse(mentions.draft_requests(self.store, FID, "robot"))
        t = dict(id="123", state="open", replies=[], author="Elm", uid=OWNER["id"], time=server.review.now())
        self.store.threads.base = Path("/fixture")
        with patch.object(comments, "save"):
            comments.change(self.store, SENDER, FID, Path("/fixture"), [], [t],
                            dict(action="reply", thread="123", text="Hello @[Blue Elm]"), server.Api)
        self.store.paragraph_comments = True
        with patch.object(inbox, "paragraphs", return_value=[inbox.paragraph(t)]):
            event, = self.view(self.target)
            self.assertEqual((event["state"], event["kind"]), ("mention", "paragraph"))


class Accounts(unittest.TestCase):
    connect, join, author = signup.OpenSignup.connect, signup.OpenSignup.join, signup.OpenSignup.author
    request, decide = signup.OpenSignup.request, signup.OpenSignup.decide

    def setUp(self):
        signup.OpenSignup.setUp(self)
        self.store.cfg["features"].update(proposal_pages=True, proposal_checks=True, mentions=True,
                                          inbox=True, inbox_invited=True)

    def test_moderation(self):
        self.join()
        owner = self.author()
        s = self.store
        fid = "First/paper.md"
        c = dict(uid=server.auth.user_for_cookie(self.b.session)["id"], kind="paper", root="First",
                 slug="first", doc="paper.md", id="abc123", dir="/fixtures/osos-copies/abc123",
                 root_path="/fixtures/osos-copies/_mirror/released/first", base="base", base_version=2,
                 branch="copy/example", change=None)
        s.copies["Mine"] = c
        s.roots["Mine"] = Path(c["dir"])
        before, after = self.text[fid], "Changed words."
        units = proposals.units(before, after, s.plain, c["doc"])
        data = dict(action="send", copy="Mine", summary="Wording", wording_only=True,
                    fingerprint=proposals.fingerprint("base", [x["key"] for x in units]))
        with (patch.object(Path, "is_dir", return_value=True), patch.object(Path, "is_file", return_value=True),
              patch.object(server, "git") as git, patch.object(s, "_copy_units", return_value=(
                  units, [(c["doc"], before, after, 0)]))):
            git.return_value.stdout = "head"
            self.request(self.b, "copy", dict(data, title="@private"), 422)
            ticket = self.request(self.b, "copy", data)["id"]
            queue = owner.send("/account/inbox/")[2]
            self.assertIn("Paper preview builds", queue)
            self.assertIn("Send to the author for review", queue)
            self.assertTrue(all(x["passed"] for x in self.request(self.b, "proposal?id=" + ticket)["checks"]))
            self.decide(owner, "accept", ticket=ticket)
            self.assertIn("Checks 7/7", owner.send("/en/papers/first/changes/1/?tab=checks")[2])
            self.assertEqual(len(self.request(self.b, "proposal?id=" + ticket)["checks"]), 7)

    def test_active_paper_roles(self):
        s = self.store
        s.paragraph_comments = False
        fid = "First/paper.md"
        owner = server.auth.user_for_cookie(self.author().session)
        reader = server.auth.user_for_cookie(self.author("reviewer", name="meadow").session)
        self.threads[fid] = {"c00123": dict(kind="comment", status="open", uid=reader["id"], author=reader["name"])}
        def names():
            return [row["name"] for row in mentions.picker(s, owner, fid)["mentions"]]
        self.assertEqual(names(), ["meadow"])
        self.db.execute("UPDATE roles SET role='reader' WHERE uid=?", (reader["id"],))
        self.assertEqual(names(), [])
        self.db.execute("UPDATE roles SET role='reviewer' WHERE uid=?", (reader["id"],))
        self.db.execute("UPDATE accounts SET disabled=1 WHERE id=?", (reader["id"],))
        self.assertEqual(names(), [])


if __name__ == "__main__":
    unittest.main()
