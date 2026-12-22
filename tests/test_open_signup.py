"""Offline account, HTTP and paper intake tests. No files, listeners or real editor configuration."""
from contextlib import contextmanager
import importlib.util
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from test_platform import Browser, PASSWORD, PERSON, ROOT, accounts, auth, identity, server
import comments
import contributions as intake
import marks
import proposals


class Startup(unittest.TestCase):
    def test_legacy_start_with_no_account_environment(self):
        # Exercise main and real config parsing without opening any store,
        # starting threads, binding a listener or looking at an actual user file.
        fixture = Path("/fixtures/editor")
        cfg = json.dumps(dict(roots=[], signup="invite", collab_start=False))
        with (patch.dict(os.environ, {}, clear=True), patch.object(accounts, "DB", None),
              patch.object(auth, "HERE", fixture), patch.object(auth, "USERS", fixture/"users.local.json"),
              patch.object(server, "HERE", fixture), patch.object(sys, "argv", ["server.py"]),
              patch.object(Path, "exists", return_value=True), patch.object(Path, "read_text", return_value=cfg),
              patch.object(server, "Store") as store, patch.object(server, "ThreadingHTTPServer") as http,
              patch.object(server.threading, "Thread"), patch.object(server.signal, "signal"),
              patch.object(server, "run_collab") as collab, patch("builtins.print")):
            server.main()
            auth.fixture_only()
            self.assertFalse(accounts.enabled())
            self.assertEqual(identity.signup_mode(store.call_args.args[0]), "invite")
            http.return_value.serve_forever.assert_called_once()
            collab.assert_not_called()
            os.environ["OSOS_EDITOR_STRICT"] = "1"
            with self.assertRaises(RuntimeError):
                auth.fixture_only()
            with patch.object(server.argparse.ArgumentParser, "error", side_effect=SystemExit), self.assertRaises(SystemExit):
                server.main()
            store.assert_called_once()


class SignupFixture(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.execute("PRAGMA foreign_keys=ON")
        accounts.initialize(self.db)
        identity.upgrade(self.db)
        self.db.commit()
        self.enterContext(patch.dict(os.environ, OSOS_MADE_BY="person", OSOS_PRIVACY_LISTS=os.devnull))
        os.environ.pop("OSOS_SIGNUP", None)
        self.enterContext(patch.object(accounts, "DB", ":memory:"))
        self.enterContext(patch.object(accounts, "connect", self.connect))
        self.enterContext(patch.object(intake.shutil, "disk_usage", return_value=SimpleNamespace(free=4 << 30)))
        self.enterContext(patch.object(identity, "SIGNUP", "invite"))
        self.enterContext(patch.object(identity, "EMAIL", False))
        # Repository I/O ends at the fixture boundary. Real session, grants,
        # proposal validation, suggestion planning and HTTP handler run above it.
        self.store = s = server.Store.__new__(server.Store)
        labels = ["First", "Second", "Blind", "Private", "Other", "WLF"]
        s.roots = {label: Path("/fixtures")/label for label in labels}
        s.cfg = dict(signup="open", roots=[dict(label=k, path=str(v)) for k, v in s.roots.items()],
                     proposals=dict(allow=labels, papers={k: dict(slug=k.lower(), doc="paper.md", released_version=2)
                                                         for k in labels if k != "Other"}),
                     private_roots=["Private"], blind_roots=["Blind"], features={"open_copies": True})
        s.review_dir = Path("/fixtures/review")
        s.proposals = proposals.cfg_of(s.cfg, None, s.review_dir)
        s.blind, s.private = {"Blind"}, {"Private"}
        s.projects, s.copies, s.top_cache = {}, {}, {}
        s.paper_labels = set(s.proposals["spaces"])
        s.review_papers = s.proposals["spaces"]
        s.publish_roots = set()
        s.known, s.pending, s.undo = {}, {}, {}
        s.lock = server.SAVE_LOCK
        s.sandbox = s.reports = None
        s.paragraph_comments = True
        s.privacy_ready = lambda: True
        s.privacy_warn = lambda text: "@private" in text
        self.text = {"First/paper.md": "Original words.", "Second/paper.md": "Second paper."}
        self.enterContext(patch.object(proposals, "_git", lambda directory, *_args, **_kw:
                                      SimpleNamespace(returncode=0, stdout=self.text[directory.name+"/paper.md"])))
        self.threads = {}
        s.threads = SimpleNamespace(load=lambda fid: self.threads.setdefault(fid, {}),
                                    update=lambda fid, fn, *args: fn(self.threads.setdefault(fid, {})))
        s.document = lambda fid, path: self.text[fid]
        s.write_document = lambda fid, path, old, text: self.text.update({fid: text})
        s.top = lambda label: None
        s.flush = lambda *a, **k: None
        self.enterContext(patch.object(proposals, "load", lambda _: s.copies))
        self.handler = server.make_handler(s, 0, "test.invalid")
        self.b = Browser(self.handler)

    @contextmanager
    def connect(self, path=None, write=False):
        self.db.execute("SAVEPOINT fixture")
        try:
            yield self.db
        except BaseException:
            self.db.execute("ROLLBACK TO fixture")
            raise
        finally:
            self.db.execute("RELEASE fixture")

    def join(self, browser=None, **changes):
        browser = browser or self.b
        result = browser.post("signup", **dict(PERSON, **changes))
        self.assertEqual(result[0], 200, result[2])
        return auth.user_for_cookie(browser.session)

    def author(self, role="author", scope="First", name="editorial"):
        browser = Browser(self.handler)
        uid = identity.grant(self.db, role, [scope])
        code = identity.secret()
        self.db.execute("INSERT INTO invites VALUES(?,?,NULL)", (identity.digest(code), uid))
        self.join(browser, invite=code, handle=name, name=name)
        return browser

    def request(self, browser, path, data=None, status=200):
        result = browser.send("/api/" + path, data, prefix="/edit", editor=True)
        self.assertEqual(result[0], status, result[2])
        return json.loads(result[2])

    def comment(self, browser=None, text="A comment.", paper="First", status=200):
        fid = paper + "/paper.md"
        data = dict(id=fid, action="create", text=text, paragraph=comments.paragraphs(self.text[fid])[0]["id"])
        with patch.object(Path, "read_text", return_value=self.text[fid]):
            return self.request(browser or self.b, "comments", data, status)

    def read(self, browser=None):
        with patch.object(Path, "read_text", return_value=self.text["First/paper.md"]):
            return self.request(browser or self.b, "comments?discussion=1&id=First/paper.md")["threads"]

    def decide(self, moderator, op, scope="First", ticket=None, status=303):
        data = dict(project=scope, operation=op, reason="Review decision", handle=PERSON["handle"])
        if ticket:
            data["ticket"] = ticket
        response = moderator.post("inbox", **data)
        self.assertEqual(response[0], status, response[2])


class OpenSignup(SignupFixture):
    def test_open_config_invite_fallback_and_upgrade(self):
        self.assertEqual(json.loads((ROOT/"editor/config.json").read_text())["signup"], "open")
        self.assertEqual(identity.signup_mode({}), "invite")
        with self.assertRaises(ValueError):
            identity.signup_mode(dict(signup=True))
        self.store.cfg["signup"] = "invite"
        self.assertEqual(self.b.post("signup", **PERSON)[0], 400)
        self.assertEqual(self.b.post("signup", invite="fake", **PERSON)[0], 400)
        code = identity.secret()
        self.db.execute("INSERT INTO invites VALUES(?,NULL,NULL)", (identity.digest(code),))
        user = self.join(invite=code)
        self.assertEqual(self.b.post("signup", invite=code, **PERSON)[0], 400)
        identity.upgrade(self.db)
        self.assertEqual(auth.user_for_cookie(self.b.session)["role"], "reader")
        self.assertEqual(self.store.space_for(user)["slug"], "first")

    def test_public_door_and_no_profile_before_admission(self):
        def door(slug):
            return json.loads(self.b.send("/api/me?paper="+slug)[2])
        self.assertTrue(door("first")["may_copy"])
        self.assertNotIn("may_copy", door("wlf"))
        with patch.dict(self.store.cfg, signup="invite"):
            self.assertEqual(door("first"), {"signed_in": False, "features": {"open_copies": True}})
        user = self.join()
        admin = self.author()
        self.comment()
        spec = importlib.util.spec_from_file_location("admin_tool", ROOT/"tools/accounts.py")
        cli = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cli)
        self.db.execute("UPDATE accounts SET dirty=0 WHERE id!=?", (user["id"],))
        repo = Path("/fixtures/repo")
        def git(command, **_):
            return str(repo) if "--show-toplevel" in command else ""
        with patch.object(cli.subprocess, "check_output", git), patch.object(Path, "write_text") as out:
            cli.export(self.db, repo)
            out.assert_not_called()
            self.decide(admin, "accept", ticket=intake.waiting(self.db, {"First"})[0][0])
            cli.export(self.db, repo)
            out.assert_called_once()
            content = out.call_args.args[0]
            self.assertIn("Paper Reader", content)
            for value in (user["id"], "/fixtures", "A comment.", "intake"):
                self.assertNotIn(value, content)

    def test_open_scriptless_challenge_and_pending(self):
        page = self.b.send("/account/signup/?lang=fa")[2]
        self.assertNotIn("<script", page)
        self.assertIn('dir="rtl"', page)
        token = re.search('name="csrf" value="([^"]+)"', page)[1]
        _, _, page = self.b.send("/account/signup/?lang=fa", dict(csrf=token, suggest="yes"))
        self.assertIn('dir="rtl"', page)
        self.assertIn('name="answer"', page)
        self.assertEqual(self.b.post("signup", answer="0", **PERSON)[0], 400)
        self.assertEqual(self.b.post("signup", invite="bad", **PERSON)[0], 400)
        self.assertEqual(self.b.post("signup", challenge="bad", **PERSON)[0], 400)
        _, _, result = self.b.post("signup", confirm=False, role="author", ai="1", test="1", **PERSON)
        self.assertFalse(auth.user_for_cookie(self.b.session))
        self.request(self.b, "copy", {"action":"start"}, 401)
        self.b.confirm(result)
        user = auth.user_for_cookie(self.b.session)
        self.assertEqual((user["role"], user["roles"], user["test"]), ("reader", {}, False))
        self.assertNotIn(user["id"], self.b.send("/api/me")[2])
        self.assertNotIn("/fixtures", self.b.send("/account/")[2])
        self.assertFalse(json.loads(self.b.send("/api/me")[2])["can_decide"])
        self.assertFalse(self.db.execute("SELECT admitted FROM self_registered").fetchone()[0])

    def test_challenge_bound_expiring_single_use(self):
        a,b,proof = identity.challenge("browser")
        form = dict(challenge=proof, answer=str(a+b))
        self.assertFalse(identity.solved(self.db, "other", form))
        self.assertTrue(identity.solved(self.db, "browser", form))
        self.assertFalse(identity.solved(self.db, "browser", form))
        a,b,proof = identity.challenge("browser")
        with patch.object(time, "time", return_value=time.time()+601):
            self.assertFalse(identity.solved(self.db, "browser", dict(challenge=proof, answer=str(a+b))))

    def test_signup_limits(self):
        with patch.object(identity, "SIGNUP_CLIENT", 2), patch.object(identity, "SIGNUP_GLOBAL", 4):
            def register(ip):
                a,b,proof = identity.challenge("browser")
                return identity.submit(self.db, "signup", dict(PERSON, challenge=proof, answer=str(a+b)),
                                       "", ip, mode="open", nonce="browser")
            for ip in ("2001:db8::1", "2001:db8::2"):
                self.assertIsNone(identity.submit(self.db, "signup", {}, "", ip, mode="open"))
            self.assertFalse(register("2001:db8::3"))
            self.assertIsNone(identity.submit(self.db, "signup", {}, "", "192.0.2.1", mode="open"))
            self.assertIsNone(identity.submit(self.db, "signup", {}, "", "192.0.2.2", mode="open"))
            self.assertFalse(register("192.0.2.3"))
            self.assertFalse(self.db.execute("SELECT 1 FROM accounts").fetchone())
            with patch.object(time, "time", return_value=time.time()+identity.WINDOW+1):
                self.assertTrue(register("192.0.2.3"))
            self.assertNotIn("192.0.2", str(self.db.execute("SELECT key FROM attempts").fetchall()))

    def test_return_and_suggestion_without_availability_probe(self):
        from account_ui import destination
        url = "/edit/#fork=second&lang=fa"
        self.assertEqual(destination(url, "", self.store), url)
        for bad in ("/edit/#fork=wlf&lang=fa", "//other.invalid/", url + "&to=bad"):
            self.assertEqual(destination(bad, "", self.store), "")
        reply = self.b.post("signup", name="Two Words", suggest="yes", password=PASSWORD, next=url)
        self.assertIn('name="handle" value="two-words"', reply[2])
        self.assertNotIn(PASSWORD, reply[2])
        self.assertFalse(self.db.execute("SELECT 1 FROM accounts").fetchone())
        _, _, page = self.b.post("signup", confirm=False, next=url, **PERSON)
        self.assertIn('name="next" value="/edit/#fork=second&amp;lang=fa"', page)
        token = re.search('name="csrf" value="([^"]+)"', page)[1]
        result = self.b.send("/account/confirm/", dict(csrf=token, saved="yes", next=url))
        self.assertEqual(result[1]["Location"], url)

    def test_declined_first_and_replies(self):
        self.join()
        admin = self.author()
        self.comment()
        self.decide(admin, "decline", ticket=intake.waiting(self.db, {"First"})[0][0])
        self.assertTrue(self.comment()["held"])
        ticket = intake.waiting(self.db, {"First"})[0][0]
        self.decide(admin, "accept", ticket=ticket)
        other = Browser(self.handler)
        self.join(other, name="A visitor", handle="a-visitor")
        data = dict(id="First/paper.md", action="reply", thread=ticket, text="Thanks")
        self.assertTrue(self.request(other, "comments", data)["held"])
        self.assertFalse(self.read()[0]["replies"])
        self.assertFalse(self.request(self.b, "comments", data).get("held"))
        self.assertEqual(len(self.read()[0]["replies"]), 1)
        self.assertNotIn("uid", str(self.read()))
        self.request(other, "comments", dict(data, action="resolve"), 403)

    def test_release_pin(self):
        sp = self.store.proposals["spaces"]["First"]
        with patch.object(proposals, "_git", return_value=SimpleNamespace(
                returncode=0, stdout="Released {++hidden++}")) as git:
            self.assertEqual(proposals.released_text(sp), "Released ")
            git.assert_called_once_with(sp["main"], "show", "refs/tags/paper/first/v2:./paper.md", check=False)
            git.return_value.returncode = 1
            with self.assertRaises(proposals.Refused):
                proposals.released_text(sp)
        sp.pop("released_version")
        self.assertNotIn("First", dict(intake.spaces(self.store)))

    def test_no_enumeration_and_reserved(self):
        self.join()
        b = Browser(self.handler)
        for action in ("login", "recover"):
            failures = [b.post(action, handle=name, password="wrong", code="wrong")
                        for name in ("missing", PERSON["handle"])]
            self.assertEqual([r[0] for r in failures], [400, 400])
            self.assertEqual(failures[0][2], failures[1][2])
        for name in ("OSOS support", "sуstem", "ناظر", "Pаper Reader", "Paper Reader"):
            self.assertEqual(b.post("signup", name=name, handle="unique-address", password=PASSWORD)[0], 400)
        self.assertEqual(self.db.execute("SELECT count(*) FROM accounts").fetchone()[0], 1)

    def test_comment_hold_cross_paper_limits_and_acceptance(self):
        user = self.join()
        admin = self.author(role="maintainer")
        other = Browser(self.handler)
        self.join(other, name="Someone else", handle="someone-else")
        self.assertTrue(self.comment(text="Check <b>this</b>")["held"])
        self.assertTrue(self.comment(paper="Second")["held"])
        self.assertEqual(self.read(other), [])
        inbox = admin.send("/account/inbox/")[2]
        self.assertIn(intake.FIRST, inbox)
        self.assertIn("Check &lt;b&gt;this&lt;/b&gt;", inbox)
        self.assertNotIn("Second", inbox)
        self.assertNotIn(user["id"], inbox)
        self.assertIn("Your contributions", self.b.send("/account/inbox/")[2])
        for _ in range(intake.NEW_DAILY-2):
            self.assertTrue(self.comment()["held"])
        self.comment(status=429)
        ticket = intake.waiting(self.db, {"First"})[0][0]
        self.decide(admin, "accept", ticket=ticket)
        self.decide(admin, "accept", ticket=ticket, status=409)
        self.assertEqual(len(self.read(other)), 1)
        self.assertTrue(self.db.execute("SELECT admitted FROM self_registered WHERE uid=?", (user["id"],)).fetchone()[0])
        self.comment(status=429)
        self.db.execute("UPDATE accounts SET created=created-? WHERE id=?", (7*intake.DAY,user["id"]))
        self.assertFalse(self.comment().get("held"))
        self.assertEqual(len(self.read(other)), 2)
        self.decide(admin, "remove")
        self.assertEqual(self.read(other), [])
        self.assertFalse(intake.waiting(self.db, {"First"}))
        self.assertTrue(intake.waiting(self.db, {"Second"}))
        self.decide(admin, "block")
        self.assertTrue(auth.user_for_cookie(self.b.session))
        self.comment(status=403)
        self.assertTrue(self.comment(paper="Second")["held"])

    def test_reviewer_cannot_quote_working_draft_to_members(self):
        reviewer = self.author(role="reviewer")
        root = self.store.roots["First"]
        draft = "Unreleased manuscript."
        data = dict(id="First/paper.md", action="create", text="Check this", quote=draft,
                    paragraph=comments.paragraphs(draft)[0]["id"])
        self.store.threads.base = Path("/fixtures/review")
        with (patch.object(self.store, "resolve", return_value=("First", root, root/"paper.md")),
              patch.object(Path, "read_text", return_value=draft),
              patch.object(Path, "is_dir", return_value=True),
              patch.object(Path, "glob", return_value=[])):
            self.request(reviewer, "comments", data, 409)
            data["paragraph"] = comments.paragraphs(self.text[data["id"]])[0]["id"]
            self.request(reviewer, "comments", data, 400)
        self.assertFalse(intake.waiting(self.db, {"First"}))

    def test_report_and_global_block(self):
        user = self.join()
        admin = self.author(scope="*")
        reporter = Browser(self.handler)
        self.join(reporter, name="Another reader", handle="another-reader")
        receipts = [reporter.post("report", handle=h, reason="Test report")
                    for h in ("missing", user["account"])]
        self.assertEqual([r[0] for r in receipts], [303, 303])
        self.assertEqual(receipts[0][1]["Location"], receipts[1][1]["Location"])
        self.assertIn("Test report", admin.send("/account/inbox/")[2])
        self.assertNotIn("another-reader", admin.send("/account/inbox/")[2])
        self.assertTrue(self.comment()["held"])
        self.decide(admin, "block", scope="*")
        self.assertIsNone(auth.user_for_cookie(self.b.session))
        self.assertEqual(self.b.post("login", **PERSON)[0], 400)
        self.decide(admin, "remove", scope="*")
        self.assertEqual(self.db.execute("SELECT payload FROM intake WHERE kind='comment'").fetchone(), ("{}",))
        self.assertFalse(self.db.execute("SELECT 1 FROM sessions WHERE uid=?", (user["id"],)).fetchone())

    def test_ai_no_decisions_and_grant_scope(self):
        self.join()
        admin = self.author()
        self.decide(admin, "block", status=400)  # No work on this paper yet.
        self.comment()
        self.decide(admin, "block", scope="*", status=403)
        self.decide(admin, "remove", scope="Second", status=403)
        with patch.dict(os.environ, OSOS_MADE_BY="ai"):
            self.decide(admin, "block", status=403)
        u = auth.user_for_cookie(admin.session)
        self.assertFalse(intake.moderators(self.store, auth.PersonSession(u, ai=True)))
        self.db.execute("UPDATE accounts SET ai=1 WHERE id=?", (u["id"],))
        self.assertIsNone(auth.user_for_cookie(admin.session))
        self.assertEqual(admin.send("/account/inbox/")[0], 303)
        self.assertTrue(auth.user_for_cookie(self.b.session))

    def test_paper_scope_and_wlf(self):
        u = self.join()
        self.assertEqual(set(dict(intake.papers(self.store, u))), {"First", "Second"})
        self.assertEqual(self.store.space_for(u, "second")["label"], "Second")
        self.assertFalse(self.store.can_open(u, "First"))
        self.request(self.b, "save", {"id":"First/paper.md","text":"No."}, 403)
        self.request(self.b, "thread", {"id":"First/paper.md","action":"discuss"}, 403)
        self.request(self.b, "collab/auth?id=First/paper.md", status=403)
        self.request(self.b, "copy", {"action":"start","paper":"wlf"}, 403)
        self.request(self.b, "copy", {"action":"start","paper":"other"}, 404)
        self.request(self.b, "copy", {"action":"start","paper":"second","doc":"secret.md"}, 404)
        self.store.paragraph_comments = False
        self.comment(status=404)
        self.store.paragraph_comments = True
        self.store.projects["Second"] = "%57LF"
        self.assertFalse(self.store.space_for(u, "second"))
        self.comment(paper="Second", status=403)
        self.store.proposals["spaces"]["First"]["wlf_text"] = True
        self.assertFalse(self.store.space_for(u))
        self.comment(status=403)

    def test_fork_and_proposal_private_then_review(self):
        u = self.join()
        admin = self.author(scope="Second")
        s = self.store
        fid = "Second/paper.md"
        base, draft = self.text[fid], "Corrected words."
        c = dict(uid=u["id"], kind="paper", root="Second", doc="paper.md", slug="second",
                 id="abc123", dir="/fixtures/osos-copies/abc123",
                 root_path="/fixtures/osos-copies/_mirror/released/second",
                 branch="copy/example", base="base", change=None)
        units = proposals.units(base, draft, s.plain, c["doc"])
        copy = "Copy by Paper Reader"
        with (patch.object(proposals, "mirror_sync"), patch.object(proposals, "create", return_value=(copy,c,True)),
              patch.object(server, "git", return_value=SimpleNamespace(stdout="pinned")) as git,
              patch.object(Path, "is_dir", return_value=True), patch.object(Path, "is_file", return_value=True),
              patch.object(s, "_copy_units", return_value=(units, [(c["doc"],base,draft,0)]))):
            start = self.request(self.b, "copy", dict(action="start", paper="second"))
            self.assertEqual(start["copy"], copy)
            self.assertTrue(s.can_open(u, copy))
            self.assertFalse(s.can_open(auth.user_for_cookie(admin.session), copy))
            form = dict(action="send", copy=copy, summary="Fix words", wording_only=True,
                        fingerprint=proposals.fingerprint("base", [x["key"] for x in units]))
            response = self.request(self.b, "copy", form)
            ticket = response["id"]
            self.assertTrue(response["held"])
            self.request(self.b, "copy", form, 409)
            self.assertFalse(any("commit" in call.args for call in git.call_args_list))
            self.assertEqual(self.text[fid], base)
            self.assertFalse(self.threads)
            self.assertTrue(s.proposal_status(u,ticket)["held"])
            with patch.dict(s.cfg["features"], inbox=True):
                queue = self.b.send("/account/for-you/")[2]
                self.assertIn("Yours, waiting on others", queue)
                self.assertIn("Paper proposal", queue)
                self.assertIn("Fix words", queue)
                self.assertNotIn(ticket, queue)
            self.assertIn("Held for a first look", self.b.send("/account/")[2])
            self.assertEqual(s.copy_status(u,copy)["changes"][0]["state"], "waiting")
            self.assertIn("<ins>Corrected</ins>", admin.send("/account/inbox/")[2])
            self.assertNotIn("/fixtures", admin.send("/account/inbox/")[2])
            self.decide(admin, "accept", scope="Second", ticket=ticket)
            self.assertEqual(marks.clean(self.text[fid]), base)
            self.assertEqual(s.proposal_status(u,ticket)["paragraphs"][0]["state"], "open")
            account = self.b.send("/account/")[2]
            self.assertIn("Sent, waiting", account)
            self.assertIn(f'/edit/?proposal={ticket}&amp;lang=en&amp;paper=second', account)
            self.assertNotIn(ticket, admin.send("/account/")[2])
            self.assertFalse(s.can_open(u,"Second"))
            self.assertEqual(self.threads[fid][ticket]["uid"], u["id"])
            self.decide(admin, "remove", scope="Second")
            self.assertEqual(self.text[fid], base)
            self.assertEqual(self.threads[fid][ticket]["status"], "withdrawn")
            self.assertNotIn(ticket, self.b.send("/account/")[2])
            with self.assertRaises(server.Api):
                s.proposal_status(u,ticket)


if __name__ == "__main__":
    unittest.main()
