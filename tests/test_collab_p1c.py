"""Offline C18 and C19. Synthetic HTTP, memory SQLite, no service or local user files."""
from contextlib import contextmanager, nullcontext
from http.client import HTTPResponse
import io
import json
import os
from pathlib import Path
import re
import runpy
import sqlite3
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import test_open_signup as fixtures
from test_platform import Browser, ROOT, PERSON, accounts, auth, identity, server
from items_fixture import generate
import items_index as items
from tools import open_queue, privacy_scan
from say import discussion, server as say


class Startup(unittest.TestCase):
    def test_account_unit(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        accounts.initialize(db)
        identity.upgrade(db)
        cfg = json.dumps(dict(roots=[], review_dir="/fixture/review", collab_start=False, public_host="test.invalid"))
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
            http.return_value.serve_forever.assert_called_once()
            client = Browser(http.call_args.args[1])
            self.assertIn("/account/style.css", client.send("/account/login/")[2])
            self.assertEqual(json.loads(client.send("/api/me")[2]), {"signed_in": False})
            self.assertEqual(client.send("/account/style.css")[0], 200)

    def test_old_schema_upgrade_preserves_grants_and_sessions(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        accounts.initialize(db)
        with patch.object(identity, "SCHEMA", identity.SCHEMA.replace("'co_writer',", "")):
            identity.upgrade(db)
        owner = identity.grant(db, "author", ["First"])
        db.execute("INSERT INTO sessions VALUES('fake',?,123,0)", (owner,))
        identity.upgrade(db)
        identity.upgrade(db)
        self.assertEqual(db.execute("SELECT * FROM roles").fetchall(), [(owner, "First", "author")])
        self.assertEqual(db.execute("SELECT uid FROM sessions").fetchall(), [(owner,)])
        identity.grant(db, "co_writer", ["First"])


class Invitations(unittest.TestCase):
    url = "/account/invitations/"

    def setUp(self):
        self.fixture = fixtures.OpenSignup()
        self.addCleanup(self.fixture.doCleanups)
        self.fixture.setUp()
        self.db = self.fixture.db
        self.store = self.fixture.store
        self.store.cfg.update(signup="invite", public_host="test.invalid")
        self.flags = self.store.cfg["features"]
        self.owner = self.fixture.author()
        self.flags["owner_invites"] = True

    def form(self, client=None):
        page = (client or self.owner).send(self.url)[2]
        return dict(re.findall('name="(csrf|request|project)" value="([^"]+)"', page), role="reviewer")

    def create(self, role="reviewer"):
        data = dict(self.form(), role=role)
        if role == "co_writer":
            data["section"] = "Discussion"
        code, headers, body = self.owner.send(self.url, data)
        self.assertEqual(code, 200, body)
        self.assertEqual(headers["Cache-Control"], "no-store")
        self.assertEqual(body.count("/edit/i/"), 1)
        link = re.search("https://test.invalid/edit(/i/[A-Za-z0-9_-]+)", body)[1]
        secret = link.split("/")[-1]
        self.assertNotIn(secret, str(headers))
        self.assertNotIn(secret, self.owner.send(self.url)[2])
        self.assertNotIn(secret, "\n".join(self.db.iterdump()))
        self.assertEqual(self.owner.send(self.url, data)[0], 403)
        return link, data["request"]

    def redeem(self, link):
        client = Browser(self.fixture.handler)
        status, headers, body = client.send(link, prefix="/edit")
        self.assertEqual(status, 303)
        self.assertEqual(headers["Location"], "/account/signup/")
        self.assertNotIn(link, body + client.send("/account/signup/")[2])
        user = self.fixture.join(client)
        self.assertEqual(Browser(self.fixture.handler).send(link, prefix="/edit")[0], 410)
        return client, user

    def test_owner_single_use_and_revoke_all_sessions(self):
        self.assertIn(self.url, self.owner.send("/account/")[2])
        link, key = self.create()
        client, user = self.redeem(link)
        self.assertEqual(user["roles"], {"First": "reviewer"})
        self.assertIn(PERSON["name"], self.owner.send(self.url)[2])
        other = Browser(self.fixture.handler)
        self.assertEqual(other.post("login", handle=PERSON["handle"], password=PERSON["password"])[0], 303)
        self.assertTrue(auth.user_for_cookie(other.session))
        self.assertEqual(self.owner.post("invitations", project="First", revoke=key)[0], 303)
        for browser in (client, other):
            self.assertIsNone(auth.user_for_cookie(browser.session))
        self.assertIn("Revoked", self.owner.send(self.url)[2])
        self.assertFalse(identity.person(self.db, user["id"])["roles"])
        self.assertTrue(auth.user_for_cookie(self.owner.session))

    def test_owner_scope_and_wlf(self):
        blocked = self.form()
        for label in ("WLF", "Blind", "Private", "Other", "Second", "*", "wlf-propaganda"):
            self.assertEqual(self.owner.send(self.url, dict(blocked, project=label))[0], 403)
        for role in ("author", "maintainer", "co_writer", "reader"):
            self.assertEqual(self.owner.send(self.url, dict(blocked, role=role))[0], 403)
        self.assertEqual(self.owner.send(self.url, blocked, origin="https://else.invalid")[0], 403)
        with patch.dict(self.store.projects, First="wlf-propaganda"):
            self.assertEqual(self.owner.send(self.url, blocked)[0], 403)
        self.assertFalse(self.db.execute("SELECT * FROM paper_invitations").fetchall())
        link, key = self.create()
        second = self.fixture.author(scope="Second", name="Elsewhere")
        self.assertNotIn(key, second.send(self.url)[2])
        self.assertEqual(second.post("invitations", project="Second", revoke=key)[0], 403)
        self.assertEqual(self.owner.post("invitations", project="First", revoke=key)[0], 303)
        self.assertEqual(second.send(link, prefix="/edit")[0], 410)

    def test_switch_ai_and_revoked_owner(self):
        self.assertFalse(json.loads((ROOT/"editor/config.json").read_text())["features"]["owner_invites"])
        data = self.form()
        with patch.dict(self.flags, owner_invites=False):
            self.assertNotIn(self.url, self.owner.send("/account/")[2])
            self.assertEqual(self.owner.send(self.url)[0], 404)
            self.assertEqual(self.owner.send(self.url, data)[0], 404)
        with patch.dict(os.environ, OSOS_MADE_BY="agent"):
            self.assertEqual(self.owner.send(self.url, data)[0], 403)
        self.db.execute("UPDATE accounts SET ai=1")
        self.assertEqual(self.owner.send(self.url, data)[0], 403)
        self.db.execute("UPDATE accounts SET ai=0")
        self.db.execute("DELETE FROM roles")
        self.assertEqual(self.owner.send(self.url, data)[0], 403)

    def test_cowriter_never_decides_or_invites(self):
        self.flags["co_writers"] = True
        self.store.proposals["spaces"]["First"].pop("released_version")
        link, key = self.create("co_writer")
        client, user = self.redeem(link)
        self.assertEqual(user["roles"], {"First": "co_writer"})
        self.assertTrue(self.store.can_open(user, "First"))
        self.assertTrue(self.store.hidden_for(user, "First", "other.md"))
        self.assertFalse(self.store.can_open(user, "Second"))
        self.assertEqual(client.send(self.url)[0], 403)
        with self.assertRaises(server.Api):
            server.require_decider(user, "First/paper.md")
        self.flags["co_writers"] = False
        self.assertFalse(self.store.can_open(user, "First"))
        self.assertEqual(self.owner.post("invitations", project="First", revoke=key)[0], 303)
        self.assertIsNone(auth.user_for_cookie(client.session))


class Discussion(unittest.TestCase):
    item = "/en/ideas/shared-reading/"

    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        discussion.initialize(self.db)
        self.enterContext(patch.dict(os.environ, OSOS_MADE_BY="person", OSOS_NOTE_PUBLIC="/fixture"))
        self.enterContext(patch.object(privacy_scan, "words", return_value=["fixtureprivate"]))
        self.enterContext(patch.object(say, "SITE", "preview"))
        self.enterContext(patch.object(say, "PENDING", "/fixture/pending.jsonl"))
        self.enterContext(patch.object(say, "HITS", say.collections.defaultdict(say.collections.deque)))
        self.enterContext(patch.object(discussion, "queue", self.queue))

    @contextmanager
    def queue(self, pending, write=False):
        self.assertEqual(pending, "/fixture/pending.jsonl")
        with self.db:
            yield self.db

    def preview(self):
        self.enterContext(patch.object(discussion.notes, "settings",
                                      return_value={"public_discussion": {"preview": True}}))
        self.enterContext(patch.object(discussion.notes, "EDITOR", SimpleNamespace(
            read_text=lambda: '{"features":{"public_discussion":true}}')))
        self.enterContext(patch.object(Path, "resolve", lambda p, **kw: p))
        self.enterContext(patch.object(Path, "stat", return_value=SimpleNamespace(st_size=100)))
        self.enterContext(patch.object(Path, "read_text", return_value=discussion.marker(self.item)))

    def request(self, data=None, status=200, lang="en"):
        body = json.dumps(data).encode() if data else b""
        method = "POST" if data else "GET"
        query = "" if data else "&item=" + self.item + "&lang=" + lang
        head = [f"{method} /say?discussion{query} HTTP/1.0", "Host: test.invalid",
                "Origin: https://test.invalid", "X-OSOS-Discussion: 1", "Content-Type: application/json", f"Content-Length: {len(body)}"]
        req = io.BytesIO(("\r\n".join(head)+"\r\n\r\n").encode() + body)
        buf = io.BytesIO()
        say.H(SimpleNamespace(makefile=lambda *_: req, sendall=buf.write), ("127.0.0.1", 1), None)
        buf.seek(0)
        with HTTPResponse(SimpleNamespace(makefile=lambda *_: buf)) as r:
            r.begin()
            result = json.load(r)
            self.assertEqual(r.status, status, result)
            return result.get("html", "")

    def review(self, *args):
        open_queue.main(["discussion", *args, "--pending", "/fixture/pending.jsonl"])

    def test_off_and_item_template(self):
        self.assertFalse(discussion.enabled())
        self.request(status=403)
        self.request(dict(item=self.item, subject="Fact", text="Private"), 403)
        for kind in ("idea", "question", "problem"):
            row = dict(next(generate(1, kind)), url=self.item, needs=[])
            detail = dict(people=[], original=row["title"], body="Test", links=[], days=[], record={})
            lang = "en"
            with self.subTest(kind=kind):
                page = items.item_page(None, row, detail, lang, "")
                self.assertIn(items.label(lang, items.DISCUSSION), page)
                self.assertNotIn("discussion.js", page)
                page = items.item_page(None, row, detail, lang, "", True)
                self.assertIn(discussion.marker(self.item), page)
                self.assertNotIn("data-item-discussion", items.item_page(
                    None, dict(row, project=["wlf-propaganda"]), detail, lang, "", True))

    def test_review_and_close(self):
        self.preview()
        self.request(dict(item=self.item, subject="First step", text="Original message"), 202)
        self.assertNotIn("Original message", self.request())
        with patch.dict(os.environ, OSOS_MADE_BY="agent"), self.assertRaises(PermissionError):
            discussion.decide(self.db, 1, "approve")
        self.review("approve", "1")
        self.assertIn("Original message", self.request())
        self.request(dict(item=self.item, reply="1", text="Another view"), 202)
        self.assertNotIn("Another view", self.request())
        self.review("approve", "2")
        self.request(dict(item=self.item, reply="1", text="Later view"), 202)
        for outcome, reason in (("other", "Not valid"), ("adopted", " "), ("rejected", "I-123")):
            with self.assertRaises(ValueError):
                discussion.decide(self.db, 1, "close", outcome, reason)
        with patch.dict(os.environ, OSOS_MADE_BY="agent"), self.assertRaises(PermissionError):
            discussion.decide(self.db, 1, "close", "adopted", "Confirmed")
        self.review("close", "1", "--state", "partly-adopted", "--reason", "Evidence & scope")
        with self.assertRaises(ValueError):
            discussion.decide(self.db, 3, "approve")
        self.review("decline", "3")
        self.request(dict(item=self.item, reply="1", text="Too late"), 400)
        self.request(dict(item=self.item, subject="Second step", text="Still open"), 202)
        self.review("approve", "4")
        page = self.request()
        parts = ["Still open", "Partly adopted", "Evidence &amp; scope", "Original message",
                 "<details><summary>1 reply before this outcome", "Another view"]
        self.assertEqual(sorted(parts, key=page.index), parts)
        self.assertNotRegex(page, "Later view|/fixture|ticket|pending|Too late")

    def test_preview_storage_boundary(self):
        session = ROOT / "site/_build/say-preview-private/tmpabcdef12"
        path = session / "pending.jsonl"
        info = SimpleNamespace(st_mode=0o40700, st_uid=os.getuid())
        with (patch.object(Path, "resolve", lambda p: p), patch.object(Path, "stat", return_value=info),
              patch.object(Path, "exists", return_value=False)):
            self.assertEqual(discussion.queue_path(path), session / "discussion.sqlite")
            info.st_mode |= 0o004
            with self.assertRaises(PermissionError):
                discussion.queue_path(path)
            with self.assertRaises(PermissionError):
                discussion.queue_path(discussion.join_requests.DEFAULT_PENDING)

    def test_four_outcomes_only(self):
        self.preview()
        for ticket, outcome in enumerate(("adopted", "partly-adopted", "set-aside", "rejected"), 1):
            discussion.submit(self.db, self.item, dict(subject="Question", text="Some words"))
            discussion.decide(self.db, ticket, "approve")
            discussion.decide(self.db, ticket, "close", outcome, "A reason")
            with self.assertRaises(ValueError):
                discussion.decide(self.db, ticket, "close", "rejected", "Changed mind")
        page = self.request()
        for label in ("Adopted", "Partly adopted", "Set aside", "Rejected"):
            self.assertIn(label, page)
        self.assertNotIn('name="reply"', page)

    def test_unknown_item_and_private_data(self):
        self.preview()
        for item, text in [("/en/ideas/missing/", "Other"), ("/en/problems/wlf/", "Other"),
                           (self.item, "/home/fixture"), (self.item, "fixtureprivate"), (self.item, "Q-012")]:
            self.request(dict(item=item, subject="Fact", text=text), 400)
        self.assertFalse(self.db.execute("SELECT * FROM messages").fetchall())
        with patch.object(say, "SITE", "live"):
            self.request(status=403)


if __name__ == "__main__":
    unittest.main()
