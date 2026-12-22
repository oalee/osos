"""Offline J11 rehearsal with real account sessions, HTTP and SQLite transactions."""
from contextlib import nullcontext
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from bs4 import BeautifulSoup
import test_open_signup as signup
import test_public_copies
from test_platform import Browser, ROOT, auth, identity
import account_data
import contributions
import project_start as projects

sys.path.insert(0, str(ROOT / "tools"))
import contribution_door

URL = projects.ROUTE
SCRATCH = ROOT.parent / "osos-scratch-projstart"
DRAFT = dict(title="River watch", q1="River levels change quickly.", q2="Walkers need safe routes.",
             q3="Record the water level at the bridge.", q4="Compare readings on rainy days.",
             q5="An hour a week.", q6="https://example.org/study", q7="Missing readings.",
             q8="I don’t know", model="Example model")
NOTE = "Private note for the first look."
REASON = "Private decision for the member."


class Journey(signup.SignupFixture):
    account = test_public_copies.Copies.account

    def setUp(self):
        super().setUp()
        self.uid, self.member = self.account("brook")
        self.mod, self.author = self.account("birch", "author")
        self.db.execute("INSERT INTO roles VALUES(?,'*','author')", (self.mod,))
        self.other_id, self.other = self.account("raven", "author")
        self.store.cfg["features"]["project_start"] = True
        config = SimpleNamespace(read_text=lambda: json.dumps(self.store.cfg))
        self.enterContext(patch.object(contribution_door.notes, "EDITOR", config))
        self.repo = self.enterContext(patch.object(projects, "repository"))

    def get(self, browser, query="", code=200):
        status, headers, body = browser.send(URL + query)
        self.assertEqual(headers["Cache-Control"], "no-store")
        self.assertEqual(status, code, body[:300])
        return BeautifulSoup(body, "html.parser")

    def fields(self, browser, query, op):
        page = self.get(browser, query)
        form = page.select_one(f'input[name=op][value="{op}"], select[name=op] option[value="{op}"]').find_parent("form")
        self.assertEqual(form["action"], URL)
        return dict({x["name"]: x["value"] for x in form.select('input[type="hidden"]')}, op=op)

    def post(self, browser, fields, code=303, **kw):
        status, headers, body = browser.send(URL, fields, **kw)
        self.assertEqual(status, code, body[:300])
        return headers.get("Location", "").removeprefix(URL)

    def save(self, query="?new", **changes):
        return self.post(self.member, {**self.fields(self.member, query, "save"), **DRAFT, **changes})

    def send(self, query, code=303):
        return self.post(self.member, dict(self.fields(self.member, query, "send"), reply=NOTE, consent="yes"), code)

    def decision(self, query, op="accept"):
        return dict(self.fields(self.author, query, op), reason=REASON)

    def test_rehearsal(self):
        self.assertEqual(contribution_door.route("en", "project", [], [], False), ("open", "account", URL))
        self.assertIn(URL, self.member.send("/account/")[2])
        self.assertIn(URL, self.member.send("/account/inbox/")[2])
        self.assertEqual(Browser(self.handler).send(URL)[0], 303)
        doc = self.get(self.member, "?new")
        self.assertEqual((doc.html["lang"], doc.html["dir"]), ("en", "ltr"))
        self.assertEqual(len(doc.select("textarea")), 8)
        template = (ROOT / "docs/proposal-template.md").read_text()
        for i, question in enumerate(projects.QUESTIONS, 1):
            self.assertIn(f"{i}. {question}", template)
            self.assertIn(f"{i}. {question}", doc.text)
        query = self.save(q4="")
        self.assertNotIn("Send for", self.get(self.member, query).text)
        self.assertIn("River watch", self.get(self.member).text)
        self.assertNotIn("River watch", self.get(self.author).text)
        self.get(self.author, query, 404)
        self.get(self.other, query, 404)
        edit = query.replace("view", "edit")
        self.assertEqual(self.get(self.member, edit).select_one('[name=q2]').text, DRAFT["q2"])
        self.save(edit)
        self.assertIn("AI assistance", self.get(self.member, query).text)
        self.send(query)
        self.assertIn("Held for a first look", self.get(self.member, query).text)
        self.assertIn("River watch", self.get(self.author).text)
        self.assertNotIn("River watch", self.get(self.other).text)
        self.get(self.other, query, 404)
        self.get(self.member, edit, 409)
        self.assertIn(NOTE, self.get(self.author, query).text)
        self.post(self.author, self.decision(query, "return"))
        self.get(self.author, query, 404)
        self.assertIn(REASON, self.get(self.member, query).text)
        self.save(edit, q4="Read the gauge twice.")
        self.send(query)
        self.repo.assert_not_called()
        decision = self.decision(query)
        self.post(self.author, decision)
        self.post(self.author, decision, 409)
        self.repo.assert_called_once()
        _, slug, _, files = self.repo.call_args.args
        self.assertEqual(slug, "river-watch")
        self.assertEqual(set(files), {"README.md", "index.html"})
        for value in files.values():
            for private in (NOTE, REASON, self.uid, self.mod, "Birch", "rainy days", "/fixtures"):
                self.assertNotIn(private, value)
            for approved in ("Brook", "River watch", "Read the gauge twice.", "Example model"):
                self.assertIn(approved, value)
        user = auth.user_for_cookie(self.member.session)
        self.assertEqual(user["roles"], {"project:river-watch": "maintainer"})
        self.assertEqual(user["role"], "reader")
        self.assertFalse(auth.is_real_author(user))
        self.assertNotIn("project:river-watch", self.store.roots)
        self.assertNotIn("project:river-watch", self.store.proposals["spaces"])
        page = self.get(self.member, query).select_one('[href^="?page="]')["href"]
        self.assertIn("Project lead", self.get(self.member, page).text)
        self.get(self.other, page, 404)
        self.assertIn(REASON, self.get(self.member, query).text)
        self.assertNotIn(REASON, self.get(self.member, page).text)

    def test_scoped_git_download(self):
        query = self.send(self.save())
        self.post(self.author, self.decision(query))
        page = self.get(self.member, query.replace("view", "page"))
        url = page.select_one("a[download]")["href"]
        with patch.object(projects, "download", return_value=b"fixture") as read:
            status, headers, body = self.member.send(URL + url)
            self.assertEqual((status, headers["Cache-Control"], body), (200, "no-store", "fixture"))
            self.assertIn("project.bundle", headers["Content-Disposition"])
            self.get(self.author, url, 404)
            self.get(self.other, url, 404)
            self.db.execute("DELETE FROM roles WHERE uid=?", (self.uid,))
            self.get(self.member, url, 404)
            read.assert_called_once()

    def test_collision_and_removal(self):
        first = self.send(self.save())
        self.post(self.author, self.decision(first))
        second = self.send(self.save())
        self.post(self.author, self.decision(second), 409)
        self.repo.assert_called_once()
        self.db.execute("UPDATE intake SET state='removed',payload='{}' WHERE state='held'")
        self.get(self.author, second, 404)
        self.get(self.member, second, 404)
        self.send(self.save(title="Another study"))

    def test_private_grant_and_bounded_forms(self):
        form = dict(self.fields(self.member, "?new", "save"), **DRAFT)
        for column in ("ai", "disabled", "pending"):
            self.db.execute(f"UPDATE accounts SET {column}=1 WHERE id=?", (self.uid,))
            self.post(self.member, form, 403)
            self.db.execute(f"UPDATE accounts SET {column}=0 WHERE id=?", (self.uid,))
        self.assertEqual(self.db.execute("SELECT count(*) FROM project_starts").fetchone()[0], 0)
        self.post(self.member, [*form.items(), ("op", "accept")], 403)
        self.post(self.member, dict(form, role="maintainer"), 400)
        self.post(self.member, dict(form, q2="z"*50000), 403)

    def test_closed(self):
        self.assertIs(json.loads((ROOT / "editor/config.json").read_text())["features"]["project_start"], False)
        form = self.fields(self.member, "?new", "save")
        for value in (False, None, "true", 1):
            self.store.cfg["features"]["project_start"] = value
            self.get(self.member, code=404)
            self.post(self.member, form, 404)
            self.assertNotIn(URL, self.member.send("/account/")[2])
            self.assertEqual(contribution_door.route("en", "project", [], [], False)[0], "off")
        self.repo.assert_not_called()

    def test_session_origin_and_revision(self):
        form = dict(self.fields(self.member, "?new", "save"), **DRAFT)
        self.post(self.member, form, 403, origin="https://elsewhere.invalid")
        self.post(self.member, dict(form, csrf="wrong"), 403)
        self.post(self.member, dict(form, uid=self.mod), 400)
        query = self.save()
        old = self.fields(self.member, query, "send")
        self.save(query.replace("view", "edit"), q2="A newer answer")
        self.post(self.member, dict(old, consent="yes", reply=""), 409)
        self.post(self.member, dict(self.fields(self.member, query, "send"), reply=""), 400)
        self.send(query)
        decision = self.decision(query)
        self.post(self.author, dict(decision, reason=""), 400)
        self.post(self.author, dict(decision, role="maintainer"), 400)
        with patch.dict(os.environ, OSOS_MADE_BY="agent"):
            self.post(self.author, decision, 404)
        self.db.execute("DELETE FROM roles WHERE uid=? AND project='*'", (self.mod,))
        self.post(self.author, decision, 404)
        self.db.execute("DELETE FROM sessions WHERE uid=?", (self.uid,))
        self.post(self.member, form, 403)
        self.repo.assert_not_called()

    def test_no_self_review_or_disabled_owner(self):
        self.db.execute("INSERT INTO roles VALUES(?,'*','author')", (self.uid,))
        query = self.send(self.save())
        own = dict(self.fields(self.member, "?new", "save"), op="accept", number="1", revision="2", reason="Yes")
        self.post(self.member, own, 403)
        decision = self.decision(query)
        self.db.execute("UPDATE accounts SET disabled=1 WHERE id=?", (self.uid,))
        self.post(self.author, decision, 403)
        self.repo.assert_not_called()

    def test_failure_rolls_back_and_decline_closes(self):
        query = self.send(self.save())
        self.repo.side_effect = OSError("/private/path")
        self.post(self.author, self.decision(query), 503)
        self.assertFalse(self.db.execute("SELECT * FROM roles WHERE uid=?", (self.uid,)).fetchall())
        self.assertIn("Held for a first look", self.get(self.member, query).text)
        self.post(self.author, self.decision(query, "decline"))
        self.assertIn("Not accepted", self.get(self.member, query).text)
        self.assertIn(REASON, self.get(self.member, query).text)
        self.get(self.member, query.replace("view", "edit"), 409)
        self.repo.assert_called_once()

    def test_privacy_and_escape(self):
        query = self.save(q1='<script>alert(1)</script>')
        self.assertFalse(self.get(self.member, query).select("script"))
        edit = query.replace("view", "edit")
        for value in ("I-987", "/home/user/secret", "xdeadbeef", "user@private", "C:\\work"):
            self.send(self.save(edit, q1=value), 422)
        self.send(self.save(edit, title="WLF"), 400)
        self.store.privacy_ready = lambda: False
        self.send(self.save(edit), 503)
        self.store.privacy_ready = lambda: True
        self.send(query)
        self.store.privacy_warn = lambda _: True
        self.post(self.author, self.decision(query), 422)
        self.repo.assert_not_called()

    def test_budgets_and_single_pending(self):
        form = dict(self.fields(self.member, "?new", "save"), **DRAFT)
        with patch.object(contributions.shutil, "disk_usage", return_value=SimpleNamespace(free=100)):
            self.post(self.member, form, 503)
        self.post(self.member, dict(form, q2="a"*421), 400)
        with patch.object(contributions, "SITE_BYTES", 4096):
            self.post(self.member, form, 429)
        query = self.save()
        with patch.object(contributions, "QUEUE", 0):
            self.send(query, 503)
        self.send(query)
        self.send(self.save(title="Other"), 409)
        for _ in range(10):
            self.post(self.member, form)
        self.post(self.member, form, 429)

    def test_shared_daily_limit_always_held(self):
        for i in range(5):
            query = self.send(self.save(title="Study " + str(i)))
            self.assertEqual(self.db.execute("SELECT count(*) FROM intake WHERE state='held'").fetchone()[0], 1)
            self.post(self.author, self.decision(query, "accept" if not i else "decline"))
        self.send(self.save(), 429)

    def test_discard_and_account_cleanup(self):
        query = self.save()
        export = json.loads(self.member.send("/account/data/")[2])
        self.assertEqual(export["project_proposals"][0]["title"], "River watch")
        self.post(self.member, self.fields(self.member, query, "discard"))
        self.get(self.member, query, 404)
        self.save()
        self.db.execute("UPDATE accounts SET deleted=1,disabled=1 WHERE id=?", (self.uid,))
        account_data.cleanup(self.store, self.uid)
        self.assertEqual(self.db.execute("SELECT count(*) FROM project_starts").fetchone()[0], 0)


class RepositoryPlan(unittest.TestCase):
    def test_isolated_git_and_atomic_install(self):
        store = SimpleNamespace(review_dir=Path("/fixtures/review"))
        contents = projects.files(dict(DRAFT, pen="Brook", test=False), lambda x: x)
        parent = store.review_dir / "started-projects"
        stage = parent / "stage"
        written = {}
        with (patch.object(Path, "mkdir"), patch.object(Path, "exists", return_value=False),
              patch.object(Path, "rename", autospec=True) as move,
              patch.object(tempfile, "TemporaryDirectory", return_value=nullcontext(stage)) as temp,
              patch.object(Path, "write_text", lambda p, text, **kw: written.update({p: text})),
              patch.object(subprocess, "run") as git):
            projects.repository(store, "river-watch", "private-receipt", contents)
            temp.assert_called_once_with(dir=parent)
            move.assert_called_once_with(stage / "project", parent / "river-watch")
            self.assertEqual({p.name for p in written}, {"README.md", "index.html", "first-look"})
            calls = [call.args[0][3:] for call in git.call_args_list]
            self.assertEqual([cmd[0] for cmd in calls], ["init", "add", "commit", "bundle", "bundle"])
            self.assertEqual(calls[1][1:], ["--", "README.md", "index.html"])
            self.assertEqual(calls[3], ["bundle", "create", ".git/start.bundle", "main"])
            for call in git.call_args_list:
                self.assertEqual(call.kwargs["cwd"], stage / "project")
                self.assertNotIn("GIT_DIR", call.kwargs["env"])
                self.assertTrue(call.kwargs["check"])
            move.reset_mock()
            git.side_effect = subprocess.CalledProcessError(1, "git")
            with self.assertRaises(subprocess.CalledProcessError):
                projects.repository(store, "river-watch", "private-receipt", contents)
            move.assert_not_called()


@unittest.skipUnless(SCRATCH.is_dir() and os.access(SCRATCH, os.W_OK), "isolated scratch directory unavailable")
class ProjectGit(unittest.TestCase):
    def test_clean_root_and_retry(self):
        with tempfile.TemporaryDirectory(dir=SCRATCH) as tmp:
            store = SimpleNamespace(review_dir=Path(tmp))
            contents = projects.files(dict(DRAFT, pen="Brook", test=False), lambda x: x)
            projects.repository(store, "river-watch", "private-receipt", contents)
            projects.repository(store, "river-watch", "private-receipt", contents)
            with self.assertRaises(FileExistsError):
                projects.repository(store, "river-watch", "different", contents)
            path = Path(tmp) / "started-projects/river-watch"
            def git(*args):
                return subprocess.check_output(["git", "-C", path, *args], text=True)
            self.assertEqual(git("rev-list", "--all", "--count"), "1\n")
            self.assertEqual(git("branch", "--show-current"), "main\n")
            bundle = path / ".git/start.bundle"
            self.assertIn("refs/heads/main", git("bundle", "list-heads", str(bundle)))
            self.assertEqual(projects.download(store, dict(slug="river-watch", ticket="private-receipt")),
                             bundle.read_bytes())
            self.assertEqual(git("remote"), "")
            self.assertEqual(git("status", "--porcelain"), "")
            self.assertEqual(git("ls-files").splitlines(), sorted(contents))
            for name in contents:
                self.assertEqual(git("show", "HEAD:" + name), contents[name])


if __name__ == "__main__":
    unittest.main()
