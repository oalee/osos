"""Offline WLF policy and member journey with real Git, SQLite and synthetic privacy words."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "editor"), str(ROOT / "tools"), str(ROOT)]
import wlf
import proposals as p

DOC = wlf.DOCS[1]
LABEL = wlf.LABEL + " 1"
SLUG = wlf.SLUG + "-1"
FID = LABEL + "/" + DOC
TEXT = "# Introduction\n\nA reader can check the first claim.\n"


class Manuscript(unittest.TestCase):
    def git(self, *args):
        return subprocess.check_output(["git", "-C", self.repo, *args], text=True)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        self.repo = self.work / "wlf-propaganda"
        self.repo.mkdir()
        self.enterContext(patch.object(wlf, "ROOT", self.repo))
        self.words = self.work / "words"
        self.words.write_text("syntheticaccount\n")
        self.enterContext(patch.dict(os.environ, OSOS_EDITOR_USERS=str(self.work / "users"),
            OSOS_PRIVACY_LISTS=str(self.words), OSOS_MADE_BY="person",
            GIT_AUTHOR_NAME="OSOS maintainer", GIT_COMMITTER_NAME="OSOS maintainer",
            GIT_AUTHOR_EMAIL="fixture@example.invalid", GIT_COMMITTER_EMAIL="fixture@example.invalid"))
        import server, accounts, privacy_scan
        from tools import privacy_scan as scan
        self.server = server
        for scanner in (privacy_scan, scan):
            self.enterContext(patch.object(scanner, "LISTS", [self.words]))
        self.enterContext(patch.object(accounts, "DB", str(self.work / "db")))
        Path(accounts.DB).touch()
        with accounts.connect(write=True) as db:
            accounts.initialize(db)
            server.identity.upgrade(db)
        self.paper = self.repo / "paper"
        self.paper.mkdir()
        for doc in wlf.DOCS:
            (self.paper / doc).write_text(TEXT)
        self.git("init", "-q", "-b", "main")
        self.git("add", ".")
        self.git("commit", "-qm", "Fixture")
        self.config = json.loads((ROOT / "editor/config.json").read_text())
        self.config = dict(features=self.config["features"], signup="open",
            roots=[dict(label=wlf.LABEL, path=str(self.paper))],
            projects={wlf.LABEL: wlf.SLUG}, review_dir=str(self.work / "review"),
            proposals=dict(allow=[wlf.LABEL], dir=str(self.work / "copies"), wlf_text=True,
                           papers={wlf.LABEL: self.config["proposals"]["papers"][wlf.LABEL]}))
        self.store = server.Store(self.config)
        self.member, self.member_session = self.account("brook", "reader")
        self.owner, self.session = self.account("birch", "author")

    def account(self, handle, role):
        import identity, accounts, auth
        with accounts.connect(write=True) as db:
            uid = identity.grant(db, role, [wlf.LABEL] if role != "reader" else [])
            db.execute("UPDATE accounts SET handle=?,display_name=?,pending=0 WHERE id=?", (handle, handle.title(), uid))
            session = identity.secret()
            db.execute("INSERT INTO sessions VALUES(?,?,?,0)", (identity.digest(session), uid, time.time()+900))
            return auth.PersonSession(identity.person(db, uid)), session

    def test_opt_in_only(self):
        self.assertEqual(set(self.store.review_papers), set(wlf.SECTIONS))
        self.assertEqual({e["path"] for e in self.store.list(self.owner)}, set(wlf.DOCS))
        for flag in (None, False, "true", 1):
            with patch.dict(self.config["proposals"], wlf_text=flag):
                self.assertIsNone(p.cfg_of(self.config, None, self.work / "review"))
        self.assertFalse(p.forbidden(LABEL, self.paper, self.paper / DOC, SLUG))
        self.assertTrue(p.forbidden("%2577%254c%2546"))

    def test_denials(self):
        for doc in ("wlf-data.md", "wlf-data-requests.md", "wlf-overview.md", "wlf-method.md",
                    "wlf-explainer.md", "wlf-paper-%2e%2e.md", "tweets.tex", "raw.csv", "notes.md"):
            (self.paper / doc).write_text("Private")
            self.assertTrue(p.forbidden(self.paper / doc))
            for person in (self.member, self.owner):
                with self.assertRaises(self.server.Api):
                    self.store.resolve(LABEL + "/" + doc, person)
        for name in ("data/notes.md", "raw.csv", "study/dataset.yml", "figures/private.json"):
            self.assertTrue(p.forbidden(LABEL, self.paper, name))
        requests = self.work / "osos-review/wlf-data-requests"
        requests.mkdir(parents=True)
        (requests / "notes.md").write_text("Private")
        self.store.roots["WLF data requests"] = requests
        for person in (self.owner, self.member):
            self.assertFalse(self.store.can_open(person, "WLF data requests"))
            with self.assertRaises(self.server.Api):
                self.store.resolve("WLF data requests/notes.md", person)
        for doc in ("../data/notes.md", "study/dataset.yml", "figures/../notes.md", "latex/sections/tweets.tex"):
            with self.assertRaises(p.Refused):
                p.wlf_text(self.paper, doc)
        self.assertFalse(self.store.can_open(self.member, LABEL))
        self.assertTrue(self.store.can_open(self.owner, LABEL))

    def test_recheck_links_and_source(self):
        src = self.paper / DOC
        src.unlink()
        src.symlink_to(self.paper / wlf.DOCS[2])
        with self.assertRaises(p.Refused):
            p.released_text(self.store.review_papers[LABEL])
        with self.assertRaises(self.server.Api):
            self.store.resolve(FID, self.owner)
        with self.assertRaises(p.Refused):
            p.pre_accept(self.store.review_papers[LABEL], self.paper, DOC, "Clean")

    def test_acceptance(self):
        space = self.store.review_papers[LABEL]
        p.pre_accept(space, self.paper, DOC, "Revised")
        merged = p.apply("{~~before~>SyntheticAccount~~}{>>s123456<<}", {"s123456": True})
        for text in (merged, "a\0b"):
            with self.assertRaises(p.Refused) as exc:
                p.pre_accept(space, self.paper, DOC, text)
            self.assertNotIn(text, str(exc.exception))
        self.words.unlink()
        with self.assertRaises(p.Refused):
            p.pre_accept(space, self.paper, DOC, "Revised")

    def test_decision_stops_before_save(self):
        for role in ("reader", "reviewer", "maintainer"):
            actor, _ = self.account("other" + role, role)
            with self.assertRaises(self.server.Api):
                self.store.change_decide(FID, actor, dict(status="accepted", tids=["s123456"]))
        self.assertEqual((self.paper / DOC).read_text(), TEXT)
        with self.assertRaises(self.server.Api):
            self.store.save(FID, "SyntheticAccount", self.store.read(FID, user=self.owner)["version"], None, self.owner)
        self.assertEqual((self.paper / DOC).read_text(), TEXT)

    def test_figures_and_bibliography(self):
        figures = self.paper / "figures"
        figures.mkdir()
        image = figures / "chart.png"
        image.write_bytes(b"fixture")
        self.assertEqual(self.store.asset(FID, "figures/chart.png"), image)
        image.write_bytes(b"SyntheticAccount")
        for path in ("figures/chart.png", "figures/../raw.png", "../data/chart.png"):
            with self.assertRaises(self.server.Api):
                self.store.asset(FID, path)
        ref = self.store.copy_start(self.member, paper=wlf.SLUG + "-9")
        file = ref["start"]
        before = self.store.read(file, user=self.member)
        self.store.save(file, "@article{entry, title={Synthetic example}}\n", before["version"], None, self.member)
        self.assertTrue(self.store.copy_status(self.member, ref["copy"])["changes"])

    def test_isolated_copy(self):
        for slug, doc in wlf.SLUGS.items():
            copy = self.store.copy_start(self.member, paper=slug)
            record = self.store.copies[copy["copy"]]
            self.assertEqual(p._git(record["dir"], "ls-files").stdout.strip(), doc)
            self.assertEqual(self.store.read(copy["start"], user=self.member)["text"], TEXT)
            with self.assertRaises(self.server.Api):
                self.store.read(copy["start"], user=self.owner)

    def test_unlisted_data_never_mirrored(self):
        import paper_wlf
        for name in ("data/notes.md", "raw-data.json", "paper/requests.md", "study/raw.yml",
                     "paper/figures/raw.csv", ".env"):
            self.assertFalse(paper_wlf.public_path(name))
        (self.repo / "raw-data.json").write_text("{}")
        self.git("add", ".")
        self.git("commit", "-qm", "No blocked words")
        with self.assertRaisesRegex(ValueError, "private path"):
            paper_wlf.audit(self.repo)

    def test_mirror_history(self):
        import paper_wlf, mirror_projects
        self.assertEqual(paper_wlf.audit(self.repo)[1:], (1, 1))
        (self.paper / DOC).write_text("SyntheticAccount")
        self.git("commit", "-qam", "SyntheticAccount")
        (self.paper / DOC).write_text(TEXT)
        self.git("commit", "-qam", "Clean again")
        with patch.object(mirror_projects, "api") as api, self.assertRaises(ValueError) as err:
            mirror_projects.mirror_paper({}, False, None)
        api.assert_not_called()
        self.assertIn(DOC, str(err.exception))
        self.assertIn("commit", str(err.exception))
        self.assertNotIn("SyntheticAccount", str(err.exception))

    def browser_issue(self, dist, transport):
        from playwright.sync_api import sync_playwright
        from urllib.parse import urlsplit, parse_qsl
        import papers

        def serve(route):
            req = route.request
            url = urlsplit(req.url)
            if url.path.startswith("/account/errors/"):
                payload = dict(parse_qsl(req.post_data, keep_blank_values=True)) if req.method == "POST" else None
                path = url.path + ("?" + url.query if url.query else "")
                status, _, text = transport.send(path, payload)
                return route.fulfill(status=status, body=text, content_type="text/html; charset=utf-8")
            if url.path.startswith(wlf.URL) or url.path == wlf.reader(SLUG):
                return route.fulfill(path=papers.path(dist, url.path))
            route.fulfill(status=404, body="")

        with sync_playwright() as pw:
            chrome = pw.chromium.launch()
            page = chrome.new_page()
            page.set_default_timeout(5000)
            page.route("**/*", serve)
            page.goto("https://test.invalid" + wlf.URL)
            page.locator(".pb-issue").click()
            page.locator(".repo-pick").first.click()
            page.locator("textarea[name=text]").fill("Please check the claim.")
            page.locator("form:has(textarea[name=text]) button").last.click()
            page.get_by_text("Waiting for review", exact=False).first.wait_for()
            page.goto("https://test.invalid" + wlf.reader(SLUG))
            href = page.locator('[data-copy="p-section-1-1"]').get_attribute("href")
            self.assertIn(SLUG, href)
            chrome.close()

    def test_walk(self):
        import contributions, paper_repo, papers, paper_workspace, account_ui
        from test_platform import Browser
        from say import join_requests, notes
        dist = self.work / "site"
        self.enterContext(patch.dict(os.environ, OSOS_NOTE_PUBLIC=str(dist)))
        self.enterContext(patch.object(join_requests, "DEFAULT_PENDING", str(self.work / "pending.jsonl")))
        self.enterContext(patch.object(notes, "EDITOR", type("Config", (), {"read_text":lambda _:json.dumps(self.config)})()))
        rec = dict(url=wlf.URL, title="Study", title_fa="پژوهش", source="wlf-paper.md",
                   git=wlf.FORGE + "/src/branch/main/paper", history=wlf.FORGE + "/commits/branch/main/paper")
        for lang in ("en", "fa"):
            nav = paper_repo.tabs(wlf.SLUG, rec, lang, "read", {})
            papers.page(dist, f"/{lang}/wlf-paper/", "Study", nav + '<div id="paper-bar" data-paper="wlf-propaganda"></div>')
        papers.page(dist, wlf.reader(SLUG), "Introduction", '<h1>Introduction</h1><article id="reading"><p>A reader can check the first claim.</p></article>')
        activity = dict(slug=wlf.SLUG, version={}, tab_urls=dict(read=wlf.URL), counts=dict(changes={}), life={})
        paper_repo.build(dist, wlf.SLUG, rec, activity, copies=True, reports=True, reviews=True)
        metadata = dist / "api/papers" / wlf.SLUG
        metadata.mkdir(parents=True)
        (metadata / "activity.json").write_text(json.dumps(activity))
        with patch.object(paper_workspace, "allowed_papers", return_value=wlf.SLUGS):
            paper_workspace.inject(dist)
        page = papers.path(dist, wlf.URL).read_text()
        self.assertIn('href="/en/wlf-paper/issues/new/"', page)
        picker = papers.path(dist, wlf.URL + "issues/new/").read_text()
        route = re.search('class="repo-pick" href="([^"]+)"', picker)[1]
        browser = Browser(self.server.make_handler(self.store, 0, "test.invalid"))
        browser.jar[account_ui.SESSION] = self.member_session
        status, _, info = browser.send("/api/me?paper=" + SLUG, prefix="/edit", editor=True)
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(info)["proposals"]["slug"], SLUG)
        if os.getenv("OSOS_WLF_BROWSER") == "1":
            self.browser_issue(dist, browser)
        else:
            status, _, compose = browser.send(route)
            self.assertEqual(status, 200)
            fields = dict(re.findall('type="hidden" name="([^"]+)" value="([^"]*)"', compose))
            status, _, result = browser.send("/account/errors/", dict(fields, text="Please check the claim."))
            self.assertEqual(status, 200)
            self.assertIn("Waiting for review", result)
            self.assertIn("p-section-1-1", result)
        section = papers.path(dist, wlf.reader(SLUG)).read_text()
        self.assertIn('data-copy="p-section-1-1"', section)
        response = browser.send("/api/copy", dict(action="start", paper=SLUG, doc=DOC), prefix="/edit", editor=True)
        self.assertEqual(response[0], 200)
        copy = json.loads(response[2])
        s = self.store
        entry = s.read(copy["start"], user=self.member)
        s.save(copy["start"], TEXT.replace("first", "main"), entry["version"], None, self.member)
        view = s.copy_status(self.member, copy["copy"])
        sent = s.send_change(self.member, dict(copy=copy["copy"], fingerprint=view["fingerprint"],
                                               summary="Clarify claim", wording_only=True, ai=False))
        self.assertTrue(sent["held"])
        contributions.decision(s, self.owner, dict(operation="accept", project=LABEL, handle="brook",
                                                    ticket=sent["id"]), self.server.Api, self.session)
        self.assertEqual((self.paper / DOC).read_text(), TEXT)
        owner = Browser(browser.handler)
        owner.jar[account_ui.SESSION] = self.session
        status, _, info = owner.send("/api/me?paper=" + SLUG, prefix="/edit", editor=True)
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(info)["paper_work"][FID], SLUG)
        status, _, info = owner.send("/en/papers/" + wlf.SLUG + "/changes/?count=1", prefix="/edit")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(info)["open"], 1)
        tids = s.threads.load(FID)[sent["id"]]["suggestions"]
        s.change_decide(FID, self.owner, dict(status="accepted", tids=tids))
        s.flush()
        self.assertEqual((self.paper / DOC).read_text(), TEXT.replace("first", "main"))
        self.assertEqual(self.git("log", "-1", "--format=%an").strip(), "OSOS maintainer")
        self.assertNotIn("brook", self.git("log", "-1", "--format=%B").lower())
        import paper_wlf
        self.assertTrue(paper_wlf.timeline(self.repo)[0][-1])


if __name__ == "__main__":
    unittest.main()
