"""Offline FP-07/08/09. In-memory HTTP, account database, release and repository fixtures."""
from contextlib import nullcontext
from copy import deepcopy
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import test_open_signup as fixtures
from test_platform import Browser, ROOT, identity, server
import account_ui
import copy_publication as pub
import marks
import proposals
import proposal_page


URL = "/en/papers/first/copies/"
BASE = "Same.\n\nOld paper.\n\nOld copy.\n\nAnchor.\n\nRemoved.\n\nEnd."
CURRENT = BASE.replace("Old paper.", "Published change.")
COPY = BASE.replace("Old copy.", "My edit.").replace("Removed.\n\n", "") + "\n\nAdded."
ORIGINAL = """---
title: A study
license: CC-BY-4.0
author: Original author
reviewed: true
people: [hidden]
---
# A study

Text {==here==}{>>c7k2m<<} and {~~words~>unpublished~~}{>>s4x9q<<}.

![Figure](figs/chart.png)

## References

One book.
"""


class Copies(unittest.TestCase):
    connect = fixtures.OpenSignup.connect

    def account(self, handle, role="reader"):
        uid = identity.grant(self.db, role, ["First"] if role == "author" else [])
        self.db.execute("UPDATE accounts SET handle=?,display_name=?,pending=0 WHERE id=?", (handle, handle.title(), uid))
        session = identity.secret()
        self.db.execute("INSERT INTO sessions VALUES(?,?,?,0)", (identity.digest(session), uid, time.time()+900))
        browser = Browser(self.handler)
        browser.jar[account_ui.SESSION] = session
        return uid, browser

    def setUp(self):
        fixtures.OpenSignup.setUp(self)
        self.uid, self.writer = self.account("brook")
        self.mod, self.editor = self.account("birch", "author")
        self.db.execute("INSERT INTO self_registered(uid) VALUES(?)", (self.uid,))
        self.flags = self.store.cfg["features"]
        self.flags.update(public_copies=True, own_paper_from_this=True)
        self.sp = self.store.proposals["spaces"]["First"]
        self.sp["released_version"] = 4
        self.c = dict(uid=self.uid, kind="paper", root="First", slug="first", doc="paper.md",
                      id="abc123", dir="/fixtures/osos-copies/abc123",
                      root_path="/fixtures/osos-copies/_mirror/released/first",
                      branch="copy/private", base_version=2, base="start")
        self.store.copies["Copy by Brook"] = self.c
        self.drafts = {"saved": COPY, "later": "Private newer edit."}
        self.head = "saved"
        self.releases = {2: BASE, 4: CURRENT}
        self.enterContext(patch.object(proposals, "released_text", lambda sp: self.releases[sp["released_version"]]))
        self.enterContext(patch.object(proposals, "locked", lambda _: nullcontext()))
        self.enterContext(patch.object(proposals, "_save"))
        self.enterContext(patch.object(proposals, "show", lambda folder, head, doc: self.drafts[head]))
        self.enterContext(patch.object(proposals, "_git", lambda folder, *args, **kw: SimpleNamespace(stdout=self.head)))
        self.projects = {}
        self.enterContext(patch.object(pub, "projects", lambda store: deepcopy(self.projects)))
        self.enterContext(patch.object(pub, "save_project", lambda store, c: self.projects.update({c["branch"]: deepcopy(c)})))

    def call(self, suffix="", browser=None, form=None, code=None, prefix=URL):
        result, headers, body = (browser or self.b).send(prefix + suffix, form)
        self.assertEqual(result, code or (303 if form else 200), body[:500])
        self.assertIn("noindex", headers["X-Robots-Tag"])
        return body

    def share(self, audience="held", page="make/", code=None):
        return self.call(page, self.writer, dict(action="visibility", audience=audience), code)

    def stamp(self):
        return re.search('name="stamp" value="([^"]+)"', self.call("look/", self.editor))[1]

    def approve(self):
        self.call("look/", self.editor, dict(action="pass", stamp=self.stamp()))

    def test_defaults_wlf_and_denied_roots(self):
        self.assertIn('"public_copies": true', self.b.send("/api/me?paper=first")[2])
        for key in ("public_copies", "own_paper_from_this"):
            self.assertIs(json.loads((ROOT/"editor/config.json").read_text())["features"][key], False)
        for slug in ("blind", "private", "wlf", "other"):
            for action in ("", "make/", "own/", "copy/brook/compare/"):
                self.call(action, self.editor, code=404, prefix=URL.replace("first", slug))
        self.flags.update(public_copies=False, own_paper_from_this=False)
        for path in ["", "make/", "look/", "own/", "make/compare/"]:
            self.call(path, self.editor, code=404)
        self.flags.update(public_copies=True)
        self.sp["main"] = Path("/fixtures/wlf-paper")
        self.call(code=404)

    def test_hold_atomic_save_consent_and_revocation(self):
        self.assertIn('value="private" checked', self.call("make/", self.writer))
        self.share()
        self.assertIn("Waiting for a first look", self.call("make/", self.writer))
        self.call("look/", self.writer, code=404)
        self.call("copy/brook/", code=404)
        self.call("copy/brook/compare/", self.editor, code=404)
        self.assertNotIn("Brook", self.call())
        stamp = self.stamp()
        self.share("private")
        self.call("look/", self.editor, dict(action="pass", stamp=stamp), 409)
        self.share()
        self.head = "later"
        self.approve()
        body = self.call("copy/brook/")
        self.assertIn("A copy by Brook. Not the paper. Not reviewed.", body)
        self.assertIn("Report a problem", body)
        self.assertIn("My edit.", body)
        for forbidden in ("Private newer", "Cite", self.uid, "copy/private", "/fixtures", "saved"):
            self.assertNotIn(forbidden, body)
        self.assertIn("Brook", self.call())
        self.share("private")
        self.call("copy/brook/", code=404)
        self.assertNotIn("Brook", self.call())
        self.call("make/compare/", self.editor, code=404)

    def test_privacy_failure_decline_and_recheck(self):
        self.store.privacy_ready = lambda: False
        self.assertIn("Kept private", self.share(code=422))
        self.store.privacy_ready = lambda: True
        self.drafts["saved"] += " @private"
        self.assertNotIn("@private", self.share(code=422))
        self.assertEqual(self.c["visibility"], "private")
        self.drafts["saved"] = COPY
        self.share()
        self.call("look/", self.editor, dict(action="decline", stamp=self.stamp()))
        self.assertEqual(self.c["visibility"], "private")
        self.share()
        data = dict(action="pass", stamp=self.stamp())
        with patch.dict(os.environ, OSOS_MADE_BY="ai"):
            self.call("look/", self.editor, data, 403)
        self.store.privacy_warn = lambda _: True
        self.call("look/", self.editor, data, 422)
        self.assertEqual(self.c["visibility"], "private")
        self.call("copy/brook/", code=404)

    def test_private_compare_and_public_diff(self):
        self.call("make/compare/", code=404)
        self.call("copy/brook/compare/", self.editor, code=404)
        body = self.call("make/compare/", self.writer)
        self.assertIn("2 versions behind", body)
        self.assertIn("2 changed, 1 added, 1 removed", body)
        self.assertEqual(body.count("The paper changed</h2>"), 1)
        self.assertEqual(body.count("The copy changed</h2>"), 3)
        self.assertNotIn("Anchor.", body)
        self.assertIn("1 changed, 1 added, 1 removed", self.call("make/compare/?against=base", self.writer))
        self.share()
        self.approve()
        self.assertIn("Anchor.", self.call("copy/brook/compare/?view=whole"))
        self.assertIn('class="pair"', self.call("copy/brook/compare/?view=side"))
        self.assertIn('dir="rtl"', self.call("copy/brook/compare/", prefix=URL.replace("en", "fa")))

    def test_test_account_excluded_from_public_copies(self):
        self.share()
        self.approve()
        self.assertIn("Brook", self.call())
        self.db.execute("UPDATE accounts SET test=1 WHERE id=?", (self.uid,))
        self.assertNotIn("Brook", self.call())
        self.assertNotIn("<article>", self.call())
        self.call("copy/brook/", code=404)

    def test_only_public_rows_paginate_and_scope(self):
        self.flags["proposal_pages"] = True
        self.threads["First/paper.md"] = {"x": dict(kind="change", uid=self.uid, status="open",
            branch="copy/private", head="saved", number=1, title="Better wording", author="Brook",
            copy="Copy by Brook", id="x")}
        self.share()
        self.approve()
        for i in range(499):
            handle = "reader" + str(i)
            uid, _ = self.account(handle)
            item = deepcopy(self.c)
            item["uid"] = uid
            item["edition"].update(handle=handle, pen=handle.title())
            self.store.copies[handle] = item
        self.store.copies["hidden"] = dict(self.c, uid="hidden", visibility="private")
        for page in [1, 10]:
            body = self.call("?page="+str(page))
            self.assertEqual(body.count("<article>"), 50)
            self.assertIn("500 · Recently changed", body)
            self.assertNotIn("hidden", body)
        self.assertEqual(self.call("?view=open").count("<article>"), 1)
        self.db.execute("INSERT INTO paper_blocks VALUES(?,?)", (self.uid, "First"))
        self.call("copy/brook/", code=404)
        self.assertEqual(self.call("?view=open").count("<article>"), 0)

    def test_projection(self):
        self.drafts["saved"] += "\n\nI-067 /home/test/secret [ref](../private) xabc123 <script>bad</script>"
        self.share()
        self.approve()
        for url in ("copy/brook/", "copy/brook/compare/"):
            html = self.call(url)
            for raw in ("I-067", "/home", "../private", "xabc123", "<script>"):
                self.assertNotIn(raw, html)

    def test_approval_is_bound_to_the_admitted_proposal(self):
        ticket = dict(kind="change", head="saved", branch=self.c["branch"], copy="Copy by Brook",
                      uid=self.uid, status="open", number=1, title="Better wording", author="Brook", id="ticket")
        threads = self.threads["First/paper.md"] = {"ticket": ticket}
        self.share()
        self.assertIn("Better wording", self.call("look/", self.editor))
        def published(**changes):
            return proposal_page.published(self.store, self.sp, dict(ticket, **changes), threads)
        self.assertFalse(published())
        self.approve()
        self.assertTrue(published())
        for fields in (dict(head="later"), dict(id="other"), dict(title="New title"),
                       dict(branch="changed"), dict(status="held")):
            self.assertFalse(published(**fields))
        self.share("private")
        self.assertFalse(published())

    def test_start_private_and_reject_cross_site_change(self):
        self.store.copies.clear()
        def create(user, paper):
            self.assertEqual(paper, "first")
            self.store.copies["Copy by Brook"] = self.c
        with patch.object(self.store, "copy_start", create):
            self.share("private")
        self.assertEqual(self.c["visibility"], "private")
        result = self.writer.send(URL+"make/", dict(action="visibility", audience="held"),
                                  origin="https://other.invalid")
        self.assertEqual(result[0], 404)
        self.assertEqual(self.c["visibility"], "private")
        self.call("own/", self.editor, dict(action="create", title="A new study",
                  version="5", intent="More evidence."), 404)
        with self.assertRaises(pub.Refused):
            pub.asset(self.sp, 2, "../private.png")

    def test_project_clean_start_and_permanent_credit(self):
        self.releases[2] = ORIGINAL
        data = dict(action="create", title="A new study", version="2", intent="Test an alternative.")
        self.call("own/", self.writer, data, 403)
        self.threads["First/paper.md"] = {"s": dict(kind="suggestion", status="accepted", change="x", uid=self.uid)}
        self.call("own/", self.writer, dict(data, title=" A   STUDY "), 422)
        self.store.cfg["proposals"]["papers"]["First"]["origins"] = {"2": {"files": ["figs/chart.png", "refs.bib"]}}
        files, commands = {}, []
        def write(p, data):
            files[p.name] = data
        def git(folder, *args, **kwargs):
            commands.append(args)
            return SimpleNamespace(stdout=self.head)
        with (patch.object(proposals, "_git", git), patch.object(Path, "mkdir"),
              patch.object(Path, "write_bytes", write), patch.object(pub, "asset", return_value=b"asset")):
            self.call("own/", self.writer, data)
        self.assertEqual([x[0] for x in commands], ["init", "add", "commit"])
        self.assertEqual(set(files), {"README.md", "paper.md", "chart.png", "refs.bib"})
        for value in (b"reviewed: true", b"people:", b"unpublished", b"c7k2m", b"Original author"):
            self.assertNotIn(value, files["paper.md"])
        self.assertIn(b"References", files["paper.md"])
        self.assertIn(b"CC-BY-4.0", files["README.md"])
        self.assertNotIn("A new study", self.call("?view=papers"))
        self.call("paper/brook/", code=404)
        self.drafts["saved"] = files["paper.md"].decode()
        with patch.object(marks, "atomic"), patch.object(pub, "commit"):
            self.call("own/", self.writer, dict(action="save", body="Entirely new.", saved="saved", based="forged"))
        self.drafts["saved"] = "Entirely new."
        credit = "Based on “A study”, version 2, by Original author."
        self.assertIn(credit, self.call("own/", self.writer))
        self.share(page="own/")
        self.call("paper/brook/", code=404)
        self.approve()
        self.assertIn("A new study", self.call("?view=papers"))
        self.assertIn(credit, self.call("paper/brook/"))
        self.assertIn("Entirely new.", self.call("paper/brook/"))
        self.share("private", "own/")
        self.call("paper/brook/", code=404)


SCRATCH = ROOT.parent / "osos-scratch-fp0708"


@unittest.skipUnless(SCRATCH.is_dir() and os.access(SCRATCH, os.W_OK), "isolated scratch directory unavailable")
class ProjectGit(unittest.TestCase):
    def test_only_one_root_commit_and_no_shared_history(self):
        with tempfile.TemporaryDirectory(dir=SCRATCH) as tmp:
            directory = Path(tmp)
            store = SimpleNamespace(review_dir=directory, proposals={"dir": tmp},
                                    cfg={"proposals": {"papers": {"First": {}}}},
                                    without_metadata=server.Store.without_metadata,
                                    privacy_warn=lambda text: False, privacy_ready=lambda: True)
            sp = dict(main=directory, label="First", slug="first", doc="source.md", released_version=2)
            pub.proposals._git(directory, "init", "-q", "-b", "main")
            (directory/"source.md").write_text(ORIGINAL)
            (directory/"discussion.md").write_text("private discussion")
            pub.commit(directory, "Original", "Private history", ["source.md", "discussion.md"])
            proposals._git(directory, "tag", "paper/first/v2")
            (directory/"source.md").write_text("Unreleased")
            import sqlite3
            with sqlite3.connect(":memory:") as db:
                db.execute("CREATE TABLE self_registered(uid)")
                with (patch.object(pub, "mine", return_value=(None, None)),
                      patch.object(pub.accounts, "connect", return_value=nullcontext(db))):
                    item = pub.create_project(store, sp, dict(id="owner", name="Brook"), 2, "A new study", "Another method.")
            def git(*args):
                return proposals._git(item["dir"], *args).stdout.strip()
            self.assertEqual(git("rev-list", "--all", "--count"), "1")
            self.assertEqual(git("ls-files").splitlines(), ["README.md", "paper.md"])
            self.assertIn("Based on", git("show", "HEAD:README.md"))
            self.assertNotIn("Unreleased", git("show", "HEAD:paper.md"))
            self.assertNotIn("unpublished", git("show", "HEAD:paper.md"))
            self.assertEqual(git("remote"), "")
            self.assertEqual(git("status", "--porcelain"), "")


class Startup(unittest.TestCase):
    def test_server_entry_with_accounts(self):
        # Start the real script in a fresh interpreter, with no operator config,
        # socket, secrets, live database, subprocess workers or user files.
        program = """
import runpy, sys, pathlib, unittest.mock as mock
sys.path.insert(0, 'editor')
import accounts, sqlite3, identity, contextlib
db = sqlite3.connect(':memory:')
accounts.initialize(db)
identity.upgrade(db)
assert accounts.DB == '/fixtures/private.sqlite'
def serve(self):
    assert accounts.enabled()
    print('accounts ready')
sys.argv = ['server.py']
with (mock.patch.object(accounts, 'connect', lambda: contextlib.nullcontext(db)),
      mock.patch('pathlib.Path.exists', return_value=True),
      mock.patch('pathlib.Path.read_text', return_value='{"roots":[],"collab_start":false,"review_dir":"/fixtures/review"}'),
      mock.patch('pathlib.Path.mkdir'), mock.patch('os.chmod'), mock.patch('threading.Thread.start'),
      mock.patch('socket.socket'), mock.patch('http.server.ThreadingHTTPServer.server_bind'),
      mock.patch('http.server.ThreadingHTTPServer.server_activate'),
      mock.patch('http.server.ThreadingHTTPServer.serve_forever', serve)):
    runpy.run_path('editor/server.py', run_name='__main__')
"""
        result = subprocess.run([sys.executable, "-B", "-c", program], cwd=ROOT, text=True,
                                env={"OSOS_EDITOR_DB": "/fixtures/private.sqlite", "PATH": os.defpath},
                                capture_output=True, timeout=15)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("accounts ready", result.stdout)


if __name__ == "__main__":
    unittest.main()
