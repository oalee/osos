"""Offline About, reader and participation checks. No generated tree or account files."""
import json
import os
import shutil
import subprocess
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

import test_open_signup as members
import test_paper_reading as reading
from test_uxfix03 import Fixture, site_search
from test_paper_reading import PAPER, ROOT, SLUG, parse, papers, versions
import about_page
import contribute_page as guide
import topbar_nav


def nav():
    return json.loads(parse(topbar_nav.nav("en")).script.string.split("=", 1)[1])


def contribute(**options):
    return parse(guide.page(papers.CONTRIBUTE, "en", 7, True, True, **options))


class Directory(unittest.TestCase):
    def test_one_about_in_bar_and_search(self):
        menu = [d["target"] for d in nav()["doors"] if d["label"] == "About"]
        self.assertEqual(menu, ["/en/about/"])
        root = Fixture("/public")
        source = about_page.page(guide.read("about.yml")["en"], "en")
        (root / "en/about/index.html").write_text(source)
        (root / "en/about-osos/index.html").write_text(
            '<main><h1>About OSOS</h1>Open science tour</main>')
        results = list(site_search.records(root, "en"))
        self.assertEqual([(r["url"], r["title"]) for r in results], [(menu[0], f"About {about_page.brand.EN}")])
        self.assertIn(about_page.brand.EN.lower(), results[0]["text"].lower())
        directory = parse(source)
        self.assertEqual(len(directory.select('main a[href="/en/how-it-works/#method"]')), 1)
        for route in ("vision", "governance"):
            self.assertEqual(len(directory.select(f'main a[href="/en/{route}/"]')), 1)

    def test_old_reader_retains_its_links_and_fragments(self):
        old = '<main id="main"><h1>OSOS</h1><p id="follow-h">Democracy</p></main>'
        words = guide.read("about.yml")["en"]["history"]
        self.assertEqual(about_page.historical_intro(old, words, False), old)
        preview = about_page.historical_intro(old, words, True)
        self.assertEqual(about_page.historical_intro(preview, words, True), preview)
        self.assertEqual(about_page.historical_intro(preview, words, False), old)
        doc = parse(preview)
        self.assertIn("Earlier", doc.aside.text)
        self.assertTrue(doc.select_one('aside a[href="/en/about/"]'))
        self.assertTrue(doc.select_one('aside a[href="/en/case/wlf-propaganda/"]'))
        self.assertTrue(doc.select_one('aside a[href="#follow-h"]'))
        self.assertEqual(doc.find(id="follow-h").text, "Democracy")


class Actions(unittest.TestCase):
    def setUp(self):
        # Exercise the public forms independently of the signed-in pilot.
        self.enterContext(patch.object(guide.door, "error_pilot", return_value=False))

    def test_static_and_dialog_examples_and_return_paths(self):
        doc = contribute()
        examples = papers.CONTRIBUTE["en"]["door"]["examples"]
        self.assertEqual(set(examples), {r["data-action"] for r in doc.select("[data-action]")})
        for tile in doc.select("[data-tile]"):
            key = tile["data-tile"]
            with self.subTest(tile=key):
                static = contribute(selected=key)
                self.assertEqual(static.main.a["href"], "/en/contribute/")
                dialog = doc.find(id="sheet-" + key)
                self.assertTrue(dialog.select_one("button[autofocus]"))
                self.assertEqual(static.select_one(".choices"), dialog.select_one(".choices"))
                for row in dialog.select('[data-state="off"]'):
                    self.assertTrue(row.small.text.endswith("."))
                    self.assertTrue(row.a.has_attr("data-example"))
                    self.assertRegex(row.a["href"], r"^/en/[^?]+/")
                    self.assertNotIn(row.a["href"], ("/en/problems/", "/en/ideas/", "/en/questions/",
                                                     "/en/papers/", "/en/contribute/tasks/"))
                    self.assertNotRegex(row.text, r"save the link|/home/|\b[A-Z]-\d+")
        self.assertIn("paywalls", doc.select_one('[data-action=problem] a').text)
        self.assertIn("method", doc.select_one('[data-action=error] a').text)
        self.assertEqual(doc.select_one('[data-action=ask]')["data-state"], "off")
        self.assertEqual(doc.select_one('[data-action=answer]')["data-state"], "invite")

    def test_open_paused_and_assigned_actions(self):
        doc = contribute(kinds={"ask", "error", "wording"}, writer=True, pauses={"wording": "2027-01-03"})
        for key in ("ask", "error"):
            row = doc.select_one(f'[data-action="{key}"]')
            self.assertEqual(row["data-state"], "open")
            self.assertIn("No account needed", row.text)
            self.assertIn(f"do={key}", row.a["href"])
        paused = doc.select_one("[data-action=wording]")
        self.assertIn("2027-01-03", paused.text)
        self.assertTrue(paused.select_one("a[data-example]"))
        self.assertNotIn("/say", str(paused))
        self.assertTrue(doc.select_one('[data-action=answer] a[href="/account/#answers"]'))
        self.assertEqual(doc.select_one("[data-action=write]")["data-state"], "invite")
        with patch.object(guide.door, "error_pilot", return_value=True):
            row = contribute(selected="fix").select_one("[data-action=error]")
            self.assertIn("pen name account", row.text)
            self.assertEqual(row.a["href"], PAPER + "#reading")

    def test_paper_phone_navigation(self):
        with patch.dict(os.environ):
            os.environ.pop("OSOS_PHONE_CONTRIBUTE", None)
            default = nav()
            self.assertTrue(default["pinContribute"])
            preview = dict(default, pinContribute=False)
        self.assertEqual(default["contribute"]["target"], "/en/contribute/")
        node = os.environ.get("NODE") or shutil.which("node")
        if node:
            subprocess.run([node, "tests/site_ux_p1.cjs"], cwd=ROOT, check=True, text=True,
                           input=json.dumps([default, preview]))


class Access(members.SignupFixture):
    def test_signup_matches_guide_for_both_copy_policies(self):
        for copies in (False, True):
            self.store.cfg["features"]["open_copies"] = copies
            page = contribute(editor=self.store.cfg)
            rules = page.find(id="participation")
            self.assertIn("free", rules.text)
            self.assertNotIn("you can comment", page.text.lower())
            self.assertIn("More ways to contribute", page.select_one("#growth").text)
            self.assertIn("whether it is open", page.select_one("#growth").text)
            self.assertTrue(page.select_one("#paper #participation"))
            login = parse(self.b.send("/account/login/?next=" + PAPER)[2])
            signup = login.select_one('a[href^="/account/signup/"]')["href"]
            self.assertEqual(parse_qs(urlsplit(signup).query)["next"], [PAPER])
            form = parse(self.b.send(signup)[2])
            self.assertIn("Joining is free", form.text)
            for view in (rules, form):
                self.assertEqual("reviewer invitation" in view.text, not copies)
                self.assertEqual("one private copy per open paper" in view.text, copies)
            self.assertFalse(page.select('[data-paper=wlf-propaganda] :is(details, form, [data-copy])'))
        self.store.cfg["signup"] = "invite"
        restricted = contribute(editor=self.store.cfg)
        self.assertNotIn("Anyone can sign up", restricted.text)
        self.assertIn("invitation to register", restricted.header.text)
        self.assertNotIn("Joining is free", self.b.send("/account/signup/")[2])

    def test_dated_note_is_outside_working_and_fixed_text(self):
        fixed = (ROOT / versions.source_path(SLUG)).read_text()
        with (patch.dict(os.environ), patch.object(versions, "manuscript_at", return_value=fixed),
              patch.object(versions, "git", return_value="2026-12-17")):
            os.environ.pop("OSOS_PAPER_RULES", None)
            before = reading.build(changed=False).html(PAPER)
            printed = versions.print_html(SLUG, "paper/" + SLUG + "/v2")
            link = 'a[href="/en/contribute/#participation"]'
            self.assertFalse(before.select(link))
            os.environ["OSOS_PAPER_RULES"] = "1"
            dist = reading.build(changed=False)
            reader = dist.html(PAPER)
            self.assertEqual(before.select_one("#reading"), reader.select_one("#reading"))
            self.assertIn("Writing is by invitation", reader.select_one("#reading").text)
            self.assertEqual(versions.print_html(SLUG, "paper/" + SLUG + "/v2"), printed)
            self.assertNotIn("#participation", printed[0])
            self.assertTrue(reader.select_one('#paper-bar a[href^="/en/contribute/"]'))
            for route in (PAPER, PAPER + "versions/", PAPER + "versions/v2/"):
                note, = dist.html(route).select(link)
                self.assertIn("17 December 2026", note.parent.text)
                self.assertFalse(note.find_parent(id="reading"))
            self.assertFalse(papers.participation_note("/en/wlf-paper/"))
            self.assertFalse(dist.html(PAPER.replace("/en/", "/fa/")).select(link))


if __name__ == "__main__":
    unittest.main()
