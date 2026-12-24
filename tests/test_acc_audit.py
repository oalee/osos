"""Offline account journeys and public projections. No listener or private files."""
from contextlib import nullcontext
import sqlite3
import json
from pathlib import Path
import re
import os
import shutil
import subprocess
import sys
import time
import unittest
from unittest.mock import patch
from urllib.parse import unquote

from bs4 import BeautifulSoup
import yaml

from test_open_signup import SignupFixture, Browser, PERSON, PASSWORD, ROOT, identity, auth
from test_claim_name import admin
import contributions
import decisions
import inbox
import proposals
import proposal_page

sys.path.append(str(ROOT / "tools"))
import credit_labels
import people
import people_index
import paper_history


class Accounts(SignupFixture):
    def setUp(self):
        super().setUp()
        self.enterContext(patch.object(proposals, "locked", return_value=nullcontext()))

    def profile(self, name, **fields):
        return self.b.post("profile", name=name, **fields)

    def test_rename_clock_and_login(self):
        uid = self.join()["id"]
        self.assertEqual(self.profile("аdmin")[0], 400)
        self.assertEqual(self.profile("Red Robin")[0], 303)
        renamed = identity.settings(self.db, uid)[0]
        identity.upgrade(self.db)
        self.assertIn("readonly", self.b.send("/account/")[2])
        self.assertEqual(self.profile("Red Robin", about="Updated")[0], 303)
        self.assertEqual(identity.settings(self.db, uid)[0], renamed)
        with patch.object(time, "time", return_value=renamed + 90*86400 - 1):
            self.db.execute("UPDATE sessions SET expires=?", (time.time()+86400,))
            self.assertIn("90 days", self.profile("Blue Robin")[2])
            self.assertFalse(self.db.execute("SELECT 1 FROM reservations WHERE skeleton=?",
                             (identity.account_names.skeleton("Blue Robin"),)).fetchone())
            with patch.object(time, "time", return_value=renamed + 90*86400):
                self.assertEqual(self.profile("Blue Robin")[0], 303)
        for key in ("Blue Robin", PERSON["handle"]):
            self.assertEqual(Browser(self.handler).post("login", handle=key, password=PASSWORD)[0], 303)
        self.assertEqual(Browser(self.handler).post("login", handle="Red Robin", password=PASSWORD)[0], 400)
        self.assertEqual(Browser(self.handler).post("signup", name="Rеd Robin", handle="another", password=PASSWORD)[0], 400)

    def test_invite_codes_and_recovery(self):
        code = identity.secret()
        self.db.execute("INSERT INTO invites VALUES(?,NULL,?)", (identity.digest(code), time.time()+900))
        self.b.send("/i/" + code, prefix="/edit")
        page = self.b.send("/account/signup/")[2]
        self.assertIn("Expires", page)
        self.assertNotIn(code, page)
        status, _, page = self.b.post("signup", confirm=False, **PERSON)
        self.assertEqual(status, 200)
        codes = BeautifulSoup(page, "html.parser").pre.text.splitlines()
        self.assertEqual(len(set(codes)), 8)
        href = BeautifulSoup(page, "html.parser").select_one('a[download="codes.txt"]')["href"]
        self.assertEqual(unquote(href.split(",", 1)[1]).splitlines(), codes)
        self.assertIsNone(auth.user_for_cookie(self.b.session))
        self.b.confirm(page)
        other = Browser(self.handler)
        status, headers, _ = other.post("login", handle=PERSON["name"], password=PASSWORD,
                                        remember="yes", next="/en/people/")
        self.assertEqual((status, headers["Location"]), (303, "/en/people/"))
        self.assertIn("Max-Age=2592000", str(headers))
        form = dict(handle=PERSON["handle"], password=PASSWORD + " again", code=codes[0])
        self.assertEqual(self.b.post("recover", **form)[0], 200)
        self.assertIsNone(auth.user_for_cookie(other.session))
        self.assertEqual(other.post("recover", **form)[0], 400)

    def test_generic_errors_and_session_scope(self):
        self.join()
        for action in ("login", "recover"):
            responses = []
            for name in (PERSON["handle"], "unknown-reader"):
                status, _, page = Browser(self.handler).post(action, handle=name, password="wrong", code="wrong")
                self.assertEqual(status, 400)
                responses.append(re.sub('name="csrf" value="[^"]+"', "", page))
            self.assertEqual(*responses)
        other = Browser(self.handler)
        status, headers, _ = other.post("login", **PERSON, next="//outside.invalid/")
        self.assertEqual((status, headers["Location"]), (303, "/account/"))
        self.assertNotIn("Max-Age", headers.get_all("Set-Cookie")[0])
        self.assertEqual(other.post("logout", next="/en/people/")[1]["Location"], "/en/people/")
        self.assertTrue(auth.user_for_cookie(self.b.session))
        self.assertEqual(other.post("login", **PERSON)[0], 303)
        self.assertEqual(self.b.post("everywhere")[0], 303)
        self.assertIsNone(auth.user_for_cookie(other.session))

    def export(self):
        self.db.execute("UPDATE self_registered SET admitted=1")
        with patch.object(admin.subprocess, "check_output", side_effect=[str(ROOT), "", "", ""]), \
                patch.object(Path, "write_text") as write:
            admin.export(self.db, ROOT)
        return yaml.safe_load(write.call_args.args[0])

    def test_private_settings(self):
        uid = self.join()["id"]
        form = dict(about="I study birds", settings="yes", en="yes", hide_active="yes",
                    hide_comments="yes", hours="yes", unlisted="yes", quiet_reply="yes",
                    email="private@example.invalid", test="yes", ai="yes")
        with patch.object(identity, "EMAIL", True):
            self.assertEqual(self.profile(PERSON["name"], **form)[0], 303)
        self.assertEqual(auth.user_for_cookie(self.b.session)["quiet"], ["reply"])
        status, headers, raw = self.b.send("/account/data/")
        self.assertEqual(status, 200)
        self.assertEqual(headers["Cache-Control"], "no-store")
        self.assertIn("attachment", headers["Content-Disposition"])
        data = json.loads(raw)
        self.assertEqual(data["email"], form["email"])
        self.assertTrue(data["preferences"]["quiet_reply"])
        self.assertNotIn(uid, raw)
        self.assertNotIn(self.b.session, raw)
        self.assertNotIn("password", raw)
        self.assertEqual(Browser(self.handler).send("/account/data/")[0], 303)
        page = self.export()
        self.assertFalse(page["listed"] or page["test"] or page["ai"])
        self.assertEqual(page["languages"], ["en"])
        self.assertFalse(page["show"]["comments"] or page["show"]["active"])
        self.assertTrue(page["show"]["hours"])
        self.assertNotIn("private@", str(page))
        self.assertNotIn("quiet", str(page))

    def leave(self, choice):
        uid = self.join()["id"]
        self.profile(PERSON["name"], about="Private after leaving")
        self.export()
        form = dict(credit=choice, current=PASSWORD)
        self.assertEqual(self.b.post("delete", **form)[0], 400)
        self.assertEqual(self.b.post("delete", name="Wrong Name", **form)[0], 400)
        self.assertEqual(self.b.post("delete", name=PERSON["name"], current="bad", credit=choice)[0], 400)
        self.assertIsNotNone(auth.user_for_cookie(self.b.session))
        copy = dict(uid=uid, kind="paper", root="First", slug="first")
        self.store.copies.update(mine=copy, sent=dict(copy, change="sent"), other=dict(copy, uid="other"),
                                 published=dict(copy, edition={"version": 1}),
                                 excluded=dict(copy, root_path="/fixtures/WLF"))
        with patch.object(proposals, "discard", return_value=True) as discard:
            self.assertEqual(self.b.post("delete", name=PERSON["name"], **form)[0], 303)
            discard.assert_called_once_with(self.store.review_dir, "mine")
        for table in ("sessions", "credentials", "recovery", "roles", "invites"):
            self.assertFalse(self.db.execute(f"SELECT * FROM {table}").fetchall())
        self.assertIsNotNone(identity.settings(self.db, uid)[1])
        self.assertEqual(identity.settings(self.db, uid)[2], {})
        self.assertEqual(Browser(self.handler).post("signup", **PERSON)[0], 400)

    def test_keep(self):
        self.leave("keep")
        page = self.export()
        self.assertFalse(page["about"] or page["listed"])
        html = people_index.member_profile("en", dict(page, work=[dict(project="river", kind="accepted",
            date="2026-01-01")], projects=[dict(slug="river", title="River")]))
        self.assertIn(f"Left {people_index.brand.EN} " + page["left"], html)
        self.assertIn("Accepted change", html)
        self.assertIn(PERSON["name"], html)

    def test_former(self):
        self.leave("former")
        with patch.object(Path, "exists", return_value=True), patch.object(Path, "is_symlink", return_value=False), \
                patch.object(Path, "resolve", lambda p: p), patch.object(Path, "stat") as stat, \
                patch.object(Path, "read_text", return_value="platform_account: true\nid: paper-reader"), \
                patch.object(admin.subprocess, "check_output", side_effect=[str(ROOT), "", "", ""]) as git:
            stat.return_value.st_nlink = 1
            admin.export(self.db, ROOT)
        self.assertIn("rm", git.call_args_list[2].args[0])
        event = paper_history.metadata("Owner", "2026-01-01",
            "Change: accept\nSuggested-by: Paper Reader\nAccount-credit: paper-reader", {}, {}, set(), False)
        self.assertEqual(event["people"], ["a former contributor"])

    def test_accepted_comment_follows_credit_choice(self):
        uid = self.join()["id"]
        moderator = self.author()
        reader = Browser(self.handler)
        self.join(reader, name="Another Reader", handle="another-reader")
        self.comment()
        self.decide(moderator, "accept", ticket=contributions.waiting(self.db, {"First"})[0][0])
        self.assertEqual(self.profile("Red Robin")[0], 303)
        self.db.execute("UPDATE accounts SET test=1 WHERE id=?", (uid,))
        post, = self.read(reader)
        self.assertEqual((post["author"], post["test_account"]), ("Red Robin", True))
        self.assertEqual(self.b.post("delete", name="Red Robin", current=PASSWORD, credit="former")[0], 303)
        post, = self.read(reader)
        self.assertEqual(post["author"], "a former contributor")
        self.assertNotIn("Red Robin", str(post))

    def test_cleanup_scope(self):
        import account_data
        uid = self.join()["id"]
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        for table in ("follows", "outcomes"):
            db.execute(f"CREATE TABLE {table}(recipient TEXT)")
            db.executemany(f"INSERT INTO {table} VALUES(?)", [(uid,), ("other",)])
        self.store.copies["old"] = dict(uid=uid, kind="paper", root="First", slug="first")
        with patch.object(Path, "exists", return_value=True), patch.object(account_data, "closing", nullcontext), \
                patch.object(inbox, "database", return_value=db), patch.object(proposals, "discard") as discard, \
                patch.object(proposals, "load", return_value={"old": dict(uid="other")}):
            self.assertEqual(self.b.post("delete", name=PERSON["name"], current=PASSWORD, credit="keep")[0], 303)
            discard.assert_not_called()
        for table in ("follows", "outcomes"):
            self.assertEqual(db.execute(f"SELECT recipient FROM {table}").fetchall(), [("other",)])

    def test_cleanup_error_and_retry(self):
        import account_data
        uid = self.join()["id"]
        self.store.copies["mine"] = dict(uid=uid, kind="paper", root="First", slug="first")
        with patch.object(proposals, "discard", return_value=False):
            response = self.b.post("delete", name=PERSON["name"], current=PASSWORD, credit="keep")
        self.assertEqual(response[0], 503)
        self.assertIsNone(auth.user_for_cookie(self.b.session))
        query = "SELECT cleanup_pending FROM account_settings"
        self.assertEqual(self.db.execute(query).fetchone(), (1,))
        with patch.object(proposals, "discard", return_value=True):
            account_data.cleanup(self.store, uid)
            account_data.cleanup(self.store, uid)
        self.assertEqual(self.db.execute(query).fetchone(), (0,))

    def test_for_you(self):
        owner = self.author()
        path = "/account/for-you/"
        self.assertEqual(owner.send(path)[0], 404)
        self.store.cfg["features"].update(inbox=True, inbox_decisions=True, owner_invites=True)
        view = dict(errors=[], waiting=[dict(kind="join", size=2), dict(kind="change", size=1)],
                    paper_reports={"reviews": 2}, total=3)
        with patch.object(decisions, "present", return_value=view):
            me = json.loads(owner.send("/api/me")[2])
            self.assertTrue(me["for_you"] and me["dashboard"] and me["invitations"])
            self.assertEqual(me["waiting"], 5)
            self.assertEqual(self.request(owner, "inbox?count=1")["waiting"], me["waiting"])
            page = owner.send(path)[2]
            self.assertIn("Waiting for you · 5", page)
            self.assertIn("Open the dashboard", page)
            view.update(errors=["people"])
            self.assertIsNone(json.loads(owner.send("/api/me")[2])["waiting"])
            self.assertEqual(self.request(owner, "inbox?count=1"), {})
            self.assertIn("We couldn’t count what’s waiting", owner.send(path)[2])
            view.update(errors=[], waiting=[], paper_reports={}, total=0)
            self.assertEqual(json.loads(owner.send("/api/me")[2])["waiting"], 0)
            self.assertIn(path, owner.send("/account/")[2])
        self.assertEqual(self.b.send(path)[0], 303)

    def test_reader_inbox(self):
        self.join()
        self.store.cfg["features"].update(inbox=True)
        me = json.loads(self.b.send("/api/me")[2])
        self.assertTrue(me["for_you"])
        self.assertNotIn("dashboard", me)
        self.assertEqual(me["waiting"], 0)
        self.assertIn("Open my inbox", self.b.send("/account/for-you/")[2])
        status, headers, _ = self.b.send("/inbox/", prefix="/edit")
        self.assertEqual((status, headers["Location"]), (302, "../?inbox=1"))
        self.assertEqual(self.request(self.b, "inbox?count=1")["waiting"], 0)


class Public(unittest.TestCase):
    def test_account_menu(self):
        node = os.getenv("NODE") or shutil.which("node")
        if not node:
            self.skipTest("Set NODE for the offline account menu")
        subprocess.run([node, ROOT/"tests/account_menu.cjs"], cwd=ROOT, check=True)

    def test_scale_and_marks(self):
        pages = {}
        emit = pages.__setitem__
        members = [dict(id=f"pen{i}", display_name=f"Pen {i}", languages=["en"]) for i in range(1000)]
        members += [dict(id="agent", display_name="Draft Helper", ai=True, run_by="River"),
                    dict(id="sample", display_name="Synthetic Pen", test=True),
                    dict(id="hidden", display_name="Unlisted Pen", listed=False)]
        people_index.directory(emit, "en", members, dict(words={"en": dict(title="Science")}, people=[]), "")
        for person in members[-3:-1]:
            people_index.member_profile("en", person, emit)
        base = "/en/people/"
        self.assertEqual(sum(not p["ai"] for p in json.loads(pages[base+"rows.json"])), 1000)
        for path, html in pages.items():
            self.assertNotIn("Unlisted Pen", html)
            if path.endswith(".json"):
                continue
            doc = BeautifulSoup(html, "html.parser")
            for name, mark in [("Draft Helper", "AI agent"), ("Synthetic Pen", "Test account")]:
                for node in doc.find_all(string=re.compile(name)):
                    host = node.find_parent(["title", "li", "h1", "h2"])
                    self.assertTrue(host and mark in host.text, path)
        self.assertNotIn("Synthetic Pen", pages[base])
        self.assertIn("Draft Helper", pages[base])
        self.assertEqual(credit_labels.byline(dict(role="Contributor (test account)"), "Sample"), "Test account · Sample")
        self.assertEqual(credit_labels.byline(dict(ai=True), "Helper"), "AI agent · Helper")
        change = dict(author="Synthetic Pen", test_account=True, title="Revision", number=1, sent_at="2026-01-01")
        html = proposal_page.heading("en", "river", change, "open", 0, 1, ["changes"], "changes")[0]
        self.assertIn("Test account · <bdi>Synthetic Pen", html)

    def test_comment_scale_and_blind(self):
        person = dict(id="pen", platform_account=True, display_name="Sample Pen", projects=[dict(slug="river", title="River")])
        comment = dict(kind="comment", date="2026-01-01", scope="river", fields={"Contributor": "pen"})
        with patch.object(people, "git_work", return_value=[]):
            person["work"] = people.contributions([comment]*5000 + [dict(comment, visibility="blind"),
                dict(comment, scope="sealed")], {"pen": person}, lambda slug: slug == "river")["pen"]
        pages = {}
        people_index.member_profile("en", person, pages.__setitem__)
        base = "/en/people/pen/browse/tab/comments/page/"
        self.assertEqual(len(person["work"]), 5000)
        self.assertEqual(pages[base+"100/"].count('class="item-row"'), 50)
        self.assertNotIn(base+"101/", pages)


if __name__ == "__main__":
    unittest.main()
