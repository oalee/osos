"""Offline HTTP journeys from static paper markup, without JavaScript or live data."""
from contextlib import nullcontext
from html import unescape
import json
import os
from pathlib import Path
import re
import sys
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit

from test_open_signup import SignupFixture, Browser, PASSWORD, PERSON, ROOT, accounts, auth, proposals, server
import account_ui
import contributions
import features
import paper_workspace
import papers


class Copies(SignupFixture):
    def setUp(self):
        super().setUp()
        # Real registry selection and duplicate check. Replace only disk/Git operations.
        self.enterContext(patch.object(proposals, "locked", lambda _: nullcontext()))
        self.enterContext(patch.object(proposals, "_save"))
        self.mirror = self.enterContext(patch.object(proposals, "mirror_sync"))
        self.enterContext(patch.object(Path, "mkdir"))
        self.enterContext(patch.object(Path, "is_file", return_value=True))
        self.enterContext(patch.object(Path, "is_dir", return_value=True))
        self.git = self.enterContext(patch.object(proposals, "_git"))
        self.git.return_value.stdout = ""
        self.store.document = lambda fid, path: self.text[fid]

    def entry(self, lang="en"):
        content = papers.manuscript("First\n\n## 2. Chapter\n\nSecond")
        article = ('<div id="paper-bar" data-paper="second"></div><section id="reading">'
                   + content + '<div class="rp-note"><a href="/report/">Report</a></div></section>')
        page = paper_workspace.copy_links(article, "second", lang)
        self.assertIn("Make your copy" if lang == "en" else "نسخهٔ خودتان را بسازید", page)
        self.assertIn('href="/report/"', page)
        self.assertNotIn("paper.md", page)
        self.assertNotIn("/fixtures", page)
        self.assertEqual(paper_workspace.copy_links(page, "second", lang), page)
        self.assertEqual(paper_workspace.copy_links(article.replace("second", "wlf"), "wlf", lang),
                         article.replace("second", "wlf"))
        return unescape(re.search(r'data-copy="p-2-1" href="([^"]+)"', page)[1])

    def form(self, page, action):
        self.assertNotIn("<script", page)
        url, fields = re.search(f'<form method="post" action="(/account/{action}/[^"]*)">(.*?)</form>',
                                page, re.S).groups()
        values = {k: unescape(v) for k, v in re.findall('type="hidden" name="([^"]+)" value="([^"]*)"', fields)}
        if "challenge" in values:
            values["answer"] = sum(map(int, re.search(r'>(\d+) \+ (\d+)<', fields).groups()))
        return unescape(url), values

    def test_join_codes_copy_paragraph(self):
        status, _, page = self.b.send(self.entry())
        self.assertEqual(status, 200)
        self.assertNotIn('name="password"', page)
        url, preview = self.form(page, "signup")
        status, _, page = self.b.send(url, dict(preview, name="Paper Reader"))
        self.assertEqual(status, 200)
        self.assertIn(f"up to {contributions.NEW_DAILY}", page)
        self.assertIn("straight to your private copy", page)
        self.assertIn('name="handle" value="paper-reader"', page)
        url, form = self.form(page, "signup")
        self.assertEqual(form["next"], preview["next"])
        status, _, page = self.b.send(url, dict(form, **PERSON))
        self.assertEqual(status, 200)
        self.assertIn("paper-reader", page)
        self.assertIn('name="saved" value="yes" required', page)
        url, confirm = self.form(page, "confirm")
        self.assertEqual(form["next"], confirm["next"])
        self.assertEqual(self.b.send(url, confirm)[0], 400)
        self.assertFalse(auth.user_for_cookie(self.b.session))
        self.mirror.assert_not_called()
        status, headers, _ = self.b.send(url, dict(confirm, saved="yes"))
        self.assertEqual(status, 303)
        self.assertEqual(headers["Location"], "/edit/?do=copy&paper=second&lang=en#p-2-1")
        self.assertEqual(self.mirror.call_args.args[0]["base_version"], 2)
        self.assertTrue(self.mirror.call_args.kwargs["released"])
        label, = self.store.copies
        self.text[label + "/paper.md"] = "First\n\n## 2. Chapter\n\nSecond <private>."
        target = urlsplit(headers["Location"])
        path = "/?" + target.query
        status, headers, page = self.b.send(path, prefix="/edit")
        self.assertEqual(status, 200)
        self.assertEqual(headers["Cache-Control"], "no-store")
        self.assertIn(f'<p id="{target.fragment}">Second &lt;private&gt;.</p>', page)
        self.assertIn("Your copy of Second", page)
        self.assertIn('href="/en/papers/second/"', page)
        self.assertNotIn(label, page)
        self.assertNotIn("/fixtures", page)
        self.assertEqual(self.author(scope="Second").send(path, prefix="/edit")[0], 404)

    def test_missing_release_is_actionable_without_repository_details(self):
        self.join()
        page = self.b.send(self.entry())[2]
        url, form = self.form(page, "copy")
        self.git.return_value.returncode = 128
        self.mirror.side_effect = lambda sp, **kw: proposals.released_text(sp)
        status, _, page = self.b.send(url, form)
        self.assertEqual(status, 503)
        self.assertIn("check the release tag", page)
        self.assertIn('href="/account/?lang=en&amp;next=', page)
        self.assertNotIn("/fixtures", page)
        self.assertNotIn("refs/", page)
        self.assertFalse(self.store.copies)
        self.git.assert_called_once_with(Path("/fixtures/Second"), "show",
                                         "refs/tags/paper/second/v2:./paper.md", check=False)

    def test_login_detour_and_resume(self):
        self.join()
        b = Browser(self.handler)
        page = b.send(self.entry("fa"))[2]
        link = unescape(re.search('href="(/account/login/[^"]+)"', page)[1])
        login = b.send(link)[2]
        self.assertIn('dir="rtl"', login)
        url, form = self.form(login, "login")
        status, headers, _ = b.send(url, dict(form, handle=PERSON["handle"], password=PASSWORD))
        self.assertEqual(status, 303)
        self.assertEqual(headers["Location"], "/edit/?do=copy&paper=second&lang=fa#p-2-1")
        self.assertEqual(len(self.store.copies), 1)
        self.assertEqual(b.send(self.entry("fa"))[1]["Location"], headers["Location"])
        self.mirror.assert_called_once()

    def test_signed_in_scriptless_creation_requires_same_origin(self):
        self.join()
        b = self.b
        page = b.send(self.entry("fa"))[2]
        self.mirror.assert_not_called()
        url, form = self.form(page, "copy")
        self.assertEqual(b.send(url, form, origin="https://else.invalid")[0], 403)
        self.assertEqual(b.send(url, form)[1]["Location"], form["next"])
        self.assertEqual(len(self.store.copies), 1)

    def test_recovery_detour_replaces_codes_before_opening_copy(self):
        page = self.b.post("signup", **PERSON)[2]
        code = re.search('<pre dir="ltr">([^<]+)</pre>', page)[1].split()[0]
        b = Browser(self.handler)
        page = b.send(self.entry())[2]
        for action in ("login", "recover"):
            href = unescape(re.search(f'href="(/account/{action}/[^"]+)"', page)[1])
            page = b.send(href)[2]
        url, data = self.form(page, "recover")
        page = b.send(url, dict(data, handle=PERSON["handle"], password=PASSWORD, code=code))[2]
        url, confirm = self.form(page, "confirm")
        self.mirror.assert_not_called()
        self.assertEqual(b.send(url, dict(confirm, saved="yes"))[1]["Location"],
                         "/edit/?do=copy&paper=second&lang=en#p-2-1")

    def test_proposal_uses_shared_new_account_budget(self):
        self.join()
        with patch.object(proposals, "released_text", return_value=self.text["First/paper.md"]):
            self.comment()
            self.comment(text="A second comment.")
        label = self.request(self.b, "copy", dict(action="start", paper="second"))["copy"]
        record = self.store.copies[label]
        base, draft = "Before.", "After."
        units = proposals.units(base, draft, self.store.plain, record["doc"])
        form = dict(action="send", copy=label, summary="Fix words", wording_only=True,
                    fingerprint=proposals.fingerprint(record["base"], [x["key"] for x in units]))
        with (patch.object(self.store, "_copy_units", return_value=(units, [(record["doc"], base, draft, 0)])),
              patch.object(server, "git") as git, patch.object(contributions, "NEW_DAILY", 2)):
            git.return_value.stdout = "pinned"
            self.assertIn("2 contributions", self.request(self.b, "copy", form, 429)["error"])
        self.assertTrue(self.request(self.b, "me?paper=second")["features"]["open_copies"])

    def held_edit(self):
        self.store.cfg["features"]["proposal_pages"] = True
        self.join()
        admin = self.author(scope="Second")
        label = self.request(self.b, "copy", dict(action="start", paper="second"))["copy"]
        record = self.store.copies[label]
        base, draft = self.text["Second/paper.md"], "Corrected words."
        units = proposals.units(base, draft, self.store.plain, record["doc"])
        key = units[0]["key"]
        form = dict(action="send", copy=label, summary="Fix words", wording_only=True,
                    fingerprint=proposals.fingerprint(record["base"], [key]),
                    paragraph_reasons={key: "Match <table>."})
        with (patch.object(self.store, "_copy_units", return_value=(units, [(record["doc"], base, draft, 0)])),
              patch.object(server, "git") as git):
            git.return_value.stdout = "pinned"
            held = self.request(self.b, "copy", form)
        self.assertTrue(held["held"])
        return admin, held["id"], record

    def test_first_look_includes_the_explanation_beside_the_edit(self):
        admin, ticket, _ = self.held_edit()
        preview = admin.send("/account/inbox/")[2]
        self.assertLess(preview.index("<ins>Corrected"), preview.index("Match &lt;table&gt;."))
        self.assertNotIn("Match <table>.", preview)
        with patch.object(self.store, "privacy_warn", side_effect=lambda text: "Match" in text):
            self.decide(admin, "accept", scope="Second", ticket=ticket, status=422)
        self.decide(admin, "accept", scope="Second", ticket=ticket)
        for browser in (admin, self.b):
            page = browser.send("/en/papers/second/changes/1/", prefix="/edit")[2]
            self.assertIn("Match &lt;table&gt;.", page)

    def test_proposer_can_compare_the_current_copy_after_first_look(self):
        admin, ticket, record = self.held_edit()
        path = "/en/papers/second/changes/1/"
        compare = "/en/papers/second/copies/make/compare/"
        self.assertEqual(self.b.send(path)[0], 404)
        # The release and working copy both move while the original is held.
        self.store.review_papers["Second"]["released_version"] = 3
        record["base_version"] = 3
        self.decide(admin, "accept", scope="Second", ticket=ticket)
        for prefix in ("", "/edit"):
            status, _, page = self.b.send(path, prefix=prefix)
            self.assertEqual(status, 200)
            self.assertIn("Round 1 was based on version 2.", page)
            self.assertNotIn("/versions/#v", page)
            self.assertIn(f'href="{prefix}{compare}"', page)
            self.assertIn("edits you saved after sending", page)
            for value in (record["branch"], record["dir"], ticket, "pinned"):
                self.assertNotIn(value, page)
            self.assertNotIn(compare, admin.send(path, prefix=prefix)[2])
        with (patch.object(proposals, "released_text", return_value="Latest paper."),
              patch.object(proposals, "show", return_value="Later edit.")):
            self.git.return_value.stdout = "later"
            status, _, body = self.b.send(compare, prefix="/edit")
            self.assertEqual(status, 200)
            self.assertIn("Later", body)
            self.assertEqual(admin.send(compare)[0], 404)
        with patch.dict(record, branch="copy/replacement"):
            self.assertNotIn(compare, self.b.send(path)[2])
        with patch.dict(self.store.cfg["features"], open_copies=False):
            self.assertNotIn(compare, self.b.send(path)[2])
            self.assertEqual(self.b.send(compare)[0], 404)
        self.db.execute("INSERT INTO paper_blocks VALUES(?,?)", (record["uid"], "Second"))
        self.assertEqual(self.b.send(path)[0], 404)
        self.assertEqual(self.b.send(compare)[0], 404)

    def test_no_external_or_ambiguous_intent(self):
        self.join()
        b = Browser(self.handler)
        for value in ("https://else.invalid/", "//else.invalid/", "/edit/?do=copy&paper=wlf&lang=en",
                      "/edit/?do=copy&paper=second&lang=en#p-2-1&to=bad", "/edit/../", "/edit/\\else.invalid"):
            self.assertEqual(account_ui.destination(value, "", self.store), "")
        status, headers, _ = b.post("login", handle=PERSON["handle"], password=PASSWORD, next="//else.invalid/")
        self.assertEqual((status, headers["Location"]), (303, "/account/"))
        self.mirror.assert_not_called()

    def test_gate_duplicate_and_revocation(self):
        config = json.loads((ROOT / "editor/config.json").read_text())
        self.assertIsInstance(config["features"]["open_copies"], bool)
        closed = json.loads(json.dumps(config))
        closed["features"]["open_copies"] = False
        with patch.object(Path, "read_text", return_value=json.dumps(closed)):
            self.assertFalse(paper_workspace.allowed_papers(copies=True))
        with patch.object(Path, "read_text", return_value=json.dumps(self.store.cfg)):
            self.assertEqual(set(paper_workspace.allowed_papers(copies=True)), {"first", "second"})
        user = self.join()
        start = dict(action="start", paper="first")
        self.assertTrue(self.request(self.b, "copy", start)["created"])
        error = self.request(self.b, "copy", start, 409)["error"]
        self.assertIn("one copy per paper", error)
        self.assertEqual(len(self.store.copies), 1)
        label, = self.store.copies
        self.store.cfg["features"]["open_copies"] = False
        self.assertFalse(features.switches(self.store.cfg)["open_copies"])
        self.assertIsNone(self.store.copy_info(user, "first"))
        self.assertFalse(self.store.can_open(user, label))
        self.request(self.b, "copy", start, 404)
        self.request(self.b, "copy", dict(action="send", copy=label), 404)
        self.request(self.b, "copy", status=404)
        self.assertEqual(self.b.send("/?do=copy&paper=first&lang=en", prefix="/edit")[0], 404)
        self.assertEqual(self.b.send("/account/copy/")[0], 404)
        self.assertEqual(self.b.send(self.entry())[0], 404)
        self.assertNotIn("may_copy", Browser(self.handler).send("/api/me?paper=first")[2])
        reviewer = auth.user_for_cookie(self.author(role="reviewer").session)
        self.assertIsNotNone(self.store.space_for(reviewer, "first"))
        self.assertIsNone(self.store.space_for(reviewer, "second"))

    def test_labels(self):
        words = json.loads((ROOT / "editor/src/fa.json").read_text())
        self.assertEqual(words["Make your copy"], "نسخهٔ خودتان را بسازید")
        self.assertEqual(words["Propose these changes"], "این تغییرها را پیشنهاد کنید")
        for path in ("editor/src/fa.json", "editor/src/main.js", "editor/writer.yml",
                     "editor/static/index.html", "shell/paper-bar.js", "site/contribute.yml", "site/map/views.yml"):
            self.assertNotIn("Send for " + "review", (ROOT / path).read_text())

    def test_account_unit_startup(self):
        # Same entry point, DB configured, no users override. No listener or workers.
        with (patch.dict(os.environ, {"OSOS_EDITOR_DB": ":memory:"}, clear=True),
              patch.object(sys, "argv", ["server.py"]), patch.object(server, "Store") as store,
              patch.object(server, "ThreadingHTTPServer") as http, patch.object(server.threading, "Thread"),
              patch.object(server.signal, "signal"), patch.object(server, "run_collab"), patch("builtins.print"),
              patch.object(Path, "read_text", return_value=json.dumps(self.store.cfg))):
            server.main()
            self.assertEqual(accounts.DB, os.environ["OSOS_EDITOR_DB"])
            self.assertTrue(accounts.enabled())
            self.assertEqual(store.call_args.args[0]["signup"], "open")
            http.return_value.serve_forever.assert_called_once()


if __name__ == "__main__":
    unittest.main()
