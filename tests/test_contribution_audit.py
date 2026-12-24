"""Offline routes from the landing page to a contribution and back to the reader."""
from pathlib import Path
import shutil
import subprocess
import sys
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from bs4 import BeautifulSoup
import yaml

import test_fp0102 as copies
import test_fp0304 as rounds
import test_open_signup as signup
import test_public_copies as public

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import contribute_page
import contribution_door as door
import landing_home
import paper_results
import papers
from say import paper_reports


def doc(html):
    return BeautifulSoup(html, "html.parser")


class Entry(unittest.TestCase):
    def test_from_hero_to_paper_without_scripts(self):
        cfg = yaml.safe_load((ROOT / "site/landing.yml").read_text())
        home = dict(cfg["home"], provenance=cfg["home_provenance"], _langs=["en", "fa"])
        landing = doc(landing_home.page(home, "en", "<video></video>", None, None))
        link = landing.select_one('.ld-hero a[href="/en/contribute/"]')
        self.assertIn("Contribute", link.text)
        self.assertEqual(len(landing.select('a[href="/en/contribute/"]')), 1)
        cfg = contribute_page.read("contribute.yml")
        page = doc(contribute_page.page(cfg, "en", 7, True, True))
        self.assertTrue(page.select_one('header#paper .paper-copy'))
        self.assertTrue(page.select_one('#paper a[href="/en/papers/open-science-civic-tech/"]'))
        tile = doc(contribute_page.page(cfg, "en", 7, True, True, selected="review"))
        self.assertEqual(tile.select_one(".choices"), page.select_one("#sheet-review .choices"))
        for key in ("check", "reproduce"):
            row = tile.select_one(f'[data-action="{key}"]')
            self.assertEqual(row["data-state"], "off")
            self.assertNotIn("/say", row.a["href"])

    def test_open_needs_both_intake_and_a_published_target(self):
        def route(action, kinds):
            return door.route("en", action, kinds, (), False)
        self.assertIn("do=check", route("check", {"check"})[2])
        catalog = {"open-science-civic-tech": {"results": {"sample": {"statement": "A result"}}}}
        data = {"claims": [], "findings": []}
        with patch.object(paper_reports, "catalog", return_value=catalog), \
                patch.object(paper_results, "results", return_value=data):
            self.assertEqual(route("reproduce", {"reproduce"})[0], "off")
            data["findings"].append({"statement": "A result"})
            self.assertEqual(route("reproduce", ())[0], "off")
            self.assertEqual(route("reproduce", {"reproduce"}),
                             ("open", "reader", door.notes.PAPER + "results/"))

    def test_closed_choices_lead_somewhere_related(self):
        for action, target in (("support", "finances"), ("ai", "provenance"), ("project", "start-a-project"),
                               ("fault", "contribute/tasks/design")):
            state, _, url = door.route("en", action, (), {"design"}, False)
            self.assertEqual((state, url), ("off", f"/en/{target}/"))
        self.assertEqual(door.route("en", "review", (), (), False)[:2], ("off", "invite"))

    def test_paragraph_availability_and_context(self):
        passage = '<p id="p-test-1">Passage</p>'
        self.assertEqual(papers.paragraph_actions(passage, "/en/wlf-paper/"), passage)
        for enabled in (set(), {"source"}, {"wording", "error", "source"}):
            with (patch.object(papers, "live_kinds", return_value=enabled),
                  patch.object(papers, "error_pilot", return_value=False)):
                group = doc(papers.paragraph_actions(passage, door.notes.PAPER)).select_one(".rp-note")
            self.assertEqual(len(group.select("a")), 5)
            for a in group.select("a"):
                url = urlsplit(a["href"])
                query = parse_qs(url.query)
                on = query["do"][0] in enabled
                self.assertEqual(query["on"], [door.notes.PAPER + "#p-test-1"])
                self.assertEqual(url.path == "/say", on)
                self.assertEqual("Off for now" in (a.text if enabled else group.text), not on)


class Account(signup.SignupFixture):
    def test_copy_menu_matches_access(self):
        self.store.cfg["features"]["open_copies"] = False
        self.assertIn("reviewer invitation", self.b.send("/account/signup/")[2])
        self.join()
        def account_links(browser):
            page = doc(browser.send("/account/")[2])
            self.assertTrue(page.select_one('a[href="/en/contribute/"]'))
            return [a["href"] for a in page.select('a[href^="/edit/#fork="]')]
        self.assertEqual(account_links(self.b), [])
        reviewer = self.author(role="reviewer", scope="Second")
        self.assertEqual(account_links(reviewer), ["/edit/#fork=second&lang=en"])
        self.store.cfg["features"]["open_copies"] = True
        self.assertCountEqual(account_links(self.b), ["/edit/#fork=first&lang=en", "/edit/#fork=second&lang=en"])

    def test_after_recovery_codes_return_to_contribution(self):
        path = "/en/contribute/review/"
        page = self.b.send("/account/signup/?next=" + path)[2]
        url, fields = copies.Copies.form(self, page, "signup")
        status, _, page = self.b.send(url, dict(fields, name=signup.PERSON["name"]))
        self.assertEqual(status, 200)
        url, fields = copies.Copies.form(self, page, "signup")
        status, _, codes = self.b.send(url, dict(fields, **signup.PERSON))
        self.assertEqual(status, 200)
        url, fields = copies.Copies.form(self, codes, "confirm")
        status, headers, _ = self.b.send(url, dict(fields, saved="yes"))
        self.assertEqual((status, headers["Location"]), (303, path))


class Routes(unittest.TestCase):
    def fixture(self, case):
        obj = case()
        self.addCleanup(obj.doCleanups)
        obj.setUp()
        return obj

    def test_copies_return_to_editor_and_original_to_public_site(self):
        fixture = self.fixture(public.Copies)
        path = public.URL + "make/"
        status, _, page = fixture.writer.send(path, prefix="/edit")
        self.assertEqual(status, 200)
        self.assertIn(f'href="/edit{public.URL}"', page)
        self.assertIn('href="/en/papers/first/"', page)
        status, headers, _ = fixture.writer.send(path, dict(action="visibility", audience="held"), prefix="/edit")
        self.assertEqual((status, headers["Location"]), (303, "/edit" + path))

    def test_proposal_decision_returns_to_editor(self):
        fixture = self.fixture(rounds.Loop)
        fixture.send()
        form = fixture.form(rounds.OWNER, "return", reason="Please clarify.")
        with patch.object(fixture.handler, "user", return_value=rounds.OWNER):
            browser = signup.Browser(fixture.handler)
            status, headers, _ = browser.send(rounds.PAGE, form, prefix="/edit")
            self.assertEqual((status, headers["Location"]), (303, "/edit" + rounds.PAGE))
            self.assertIn("Please clarify.", browser.send(rounds.PAGE, prefix="/edit")[2])

    @unittest.skipUnless(shutil.which("node"), "JavaScript fixture requires Node")
    def test_numbered_link_and_account_menu(self):
        main = (ROOT / "editor/src/main.js").read_text()
        top = (ROOT / "shell/topbar.js").read_text()
        status = main[main.index("const statusUrl ="):main.index("async function proposalPage(")]
        inbox = top[top.index("var summary = menu.firstChild;"):top.index("if (me.following) {")]
        join = top[top.index("const back =", top.index("function refreshAccount")):top.index("if (!me || !me.signed_in")]
        script = """
        const assert = require("node:assert/strict"), lang = "en", accountLang = "", ROOT = "/en";
        const accountWord = en => en, el = (_, props) => props, applyAccountTheme = () => {};
        """ + status + """
        assert.equal(statusUrl({slug:"sample", number:1}), "/edit/en/papers/sample/changes/1/");
        for (const [count, follow_inbox, expected] of [[null,false,0],[0,false,1],[3,true,1],[null,true,1]]) {
          const me = {waiting: count, follow_inbox}, rows = [], badges = [];
          const menu = {firstChild:{appendChild:n=>badges.push(n)}}, links = {firstChild:{after:n=>rows.push(n)}};
        """ + inbox + """
          assert.equal(rows.length, expected);
          if (expected) assert.equal(rows[0].href, "/account/for-you/");
          assert.equal(badges.length, Number(count > 0));
        }
        const location = {pathname: "/en/contribute/review/", search:"?private=1"};
        const account = {appendChild:n=>assert.equal(n.href, "/account/signup/?next=" + encodeURIComponent(location.pathname))};
        if (true) {
        """ + join
        subprocess.run(["node", "-e", script], check=True)


if __name__ == "__main__":
    unittest.main()
