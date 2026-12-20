"""Offline. Run python3 -B tests/test_landing_preview.py from the checkout."""
import os
from pathlib import Path
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from bs4 import BeautifulSoup

import test_paper_reading as reading
import a11y_check
import how_page
import landing_preview as preview
import site_search
import versions_page as versions


URLS = ["/en/preview/landing-a/", "/en/preview/landing-b/"]
STYLE = "en/_app/landing-preview.css"
CLAIM = "A rejected paper leaves no public trace of why."
EXCERPT = "discarded once a decision is made"
DOI = "https://doi.org/10.7554/eLife.83889"


class LandingTrials(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Generate the actual public reader and proposal links, without a server.
        cls.dist = reading.build(changed=False)
        cls.reader = reading.papers.path(cls.dist, reading.PAPER)
        cls.plain = cls.reader.read_text()
        cls.reader.write_text(reading.paper_workspace.copy_links(cls.plain, reading.SLUG, "en"))
        for lang in ("en", "fa"):
            (cls.dist / lang / "index.html").write_text(f'<video lang="{lang}"></video>')
        cls.baseline = cls.dist.files.copy()
        cls.words = versions.L.words()
        cls.pages = versions.model(cls.words)

    def setUp(self):
        self.dist.files.clear()
        self.dist.files.update(self.baseline)
        setting = patch.dict(os.environ, OSOS_LANDING_PREVIEW="1")
        setting.start()
        self.addCleanup(setting.stop)

    def versions_page(self, lang="en"):
        with patch.object(os.path, "isfile", lambda path: type(self.dist)(path).is_file()):
            html = versions.render(lang, self.words, self.pages, [], dist=self.dist)
        return BeautifulSoup(html, "html.parser")

    def test_opt_in_only_and_incremental_build_cleanup(self):
        os.environ.pop("OSOS_LANDING_PREVIEW")
        preview.build(self.dist)
        self.assertEqual(self.dist.files, self.baseline)
        os.environ["OSOS_LANDING_PREVIEW"] = "1"
        preview.build(self.dist)
        expected = {self.dist / STYLE, *(reading.papers.path(self.dist, url) for url in URLS)}
        self.assertEqual(set(self.dist.files) - self.baseline.keys(), expected)
        for path, body in self.baseline.items():
            self.assertEqual(path.read_text(), body)
        built = self.dist.files.copy()
        preview.build(self.dist)
        self.assertEqual(self.dist.files, built)
        os.environ["OSOS_LANDING_PREVIEW"] = "0"
        with patch.object(type(self.dist), "unlink", lambda path: path.files.pop(path), create=True):
            preview.build(self.dist)
        self.assertEqual(self.dist.files, self.baseline)

    def test_trial_links_only_on_english_versions_when_both_exist(self):
        self.assertFalse(self.versions_page().select('[href*="/preview/landing-"]'))
        preview.build(self.dist)
        english = self.versions_page()
        trial = english.select_one("#p-landing li.v-live + li.v-open[data-tags=experiment]")
        self.assertEqual([a["href"] for a in trial.select("a")], URLS)
        self.assertIn("Trial A", trial.text)
        self.assertIn("Trial B", trial.text)
        self.assertTrue(english.select_one('button[data-t="experiment"]'))
        self.assertFalse(self.versions_page("fa").select('[href*="/preview/landing-"]'))
        self.dist.files.pop(reading.papers.path(self.dist, URLS[0]))
        self.assertFalse(self.versions_page().select('[href*="/preview/landing-"]'))

    def test_guest_can_check_both_passages_before_signing_in(self):
        preview.build(self.dist)
        reader = self.dist.html(reading.PAPER)
        for url in URLS:
            opening = self.dist.html(url).select_one(".lp-example")
            self.assertFalse(opening.select("details, [hidden], script, form, video"))
            for phrase in (CLAIM, EXCERPT, "Source 12", "AI draft", "narrower claim", "?"):
                self.assertIn(phrase, opening.text)
            paper, source, copy = opening.select("a")
            self.assertEqual(urlsplit(paper["href"]).path, reading.PAPER)
            anchor = urlsplit(paper["href"]).fragment
            paragraph = reader.find(id=anchor)
            self.assertIn(CLAIM, paragraph.text)
            self.assertEqual(paragraph.a["href"], "#ref-12")
            ref = reader.select_one("#ref-12")
            self.assertIn(source.text, ref.text)
            self.assertEqual(source["href"], ref.a["href"])
            self.assertEqual(source["href"], DOI)
            self.assertIn("Sign in", copy.text)
            self.assertEqual(copy["href"], reader.select_one(f'a[data-copy="{anchor}"]')["href"])
            target = urlsplit(parse_qs(urlsplit(copy["href"]).query)["next"][0])
            self.assertEqual(target.fragment, anchor)
            self.assertEqual(parse_qs(target.query)["paper"], [reading.SLUG])
            self.assertEqual(parse_qs(target.query)["do"], ["copy"])

    def test_source_drift_stops_trial_generation(self):
        for phrase in (CLAIM, EXCERPT, DOI, 'id="s-3-3"', 'href="#ref-12"'):
            with self.subTest(phrase=phrase), self.assertRaisesRegex(ValueError, "source 12"):
                self.reader.write_text(self.plain.replace(phrase, "changed"))
                preview.build(self.dist)

    def test_renumbering_and_closed_copies(self):
        doc = BeautifulSoup(self.plain, "html.parser")
        paragraph = next(p for p in doc.select("#reading > p") if CLAIM in p.text)
        paragraph["id"] = "p-3-888"
        self.reader.write_text(str(doc))
        preview.build(self.dist)
        for url in URLS:
            opening = self.dist.html(url).select_one(".lp-example")
            self.assertEqual([a["href"] for a in opening.select("a")], [reading.PAPER + "#p-3-888", DOI])
            self.assertNotIn("Sign in", opening.text)

    def test_distinct_openings_same_diagram_then_ways_in(self):
        preview.build(self.dist)
        a, b = map(self.dist.html, URLS)
        self.assertIn(CLAIM, a.h1.text)
        self.assertTrue(b.h1.text.endswith("?"))
        self.assertEqual(len(b.select(".lp-pair blockquote")), 2)
        how = BeautifulSoup(how_page.page(how_page.config(), "en"), "html.parser")
        for doc, other in ((a, URLS[1]), (b, URLS[0])):
            self.assertTrue(doc.select_one("main > .lp-example + .lp-system + .lp-ways"))
            self.assertEqual(doc.select_one(".hs"), how.select_one("#design .hs"))
            links = {a["href"] for a in doc.select(".lp-ways a")}
            self.assertTrue({"/en/papers/", "/en/learn/", "/en/contribute/", "/en/#video"} <= links)
            self.assertEqual({a["href"] for a in doc.nav.select("a")}, {other, "/en/", "/versions/#p-landing"})

    def test_no_index_no_private_information_and_accessibility(self):
        preview.build(self.dist)
        for url in URLS:
            path = reading.papers.path(self.dist, url)
            doc = self.dist.html(url)
            self.assertIsNone(site_search.page(path, url, "en"))
            self.assertTrue(doc.select_one('html[lang=en][dir=ltr] main[data-pagefind-ignore]'))
            self.assertTrue(doc.select_one('meta[name=robots][content=noindex]'))
            self.assertTrue(doc.select_one('link[rel=canonical][href="/en/"]'))
            self.assertFalse(doc.select('link[hreflang], meta[http-equiv=refresh]'))
            self.assertTrue(doc.select_one(f'link[href="/{STYLE}"]'))
            self.assertEqual(list(a11y_check.check_html(path.read_text())), [])
            self.assertNotRegex(path.read_text(), r"\b[A-Z]+-\d+\b|/home/|/tmp/|file:|/say\?|/edit/|wlf")
        css = (self.dist / STYLE).read_text()
        self.assertNotRegex(css, r"(?:padding|margin|border)-(?:right|left)|url\(")
        self.assertIn("min-height: 44px", css)

    def test_preview_hook_follows_paper_actions(self):
        hooks = sorted((Path(preview.ROOT) / "tools/build_hooks").glob("*.sh"))
        workspace = next(p for p in hooks if p.name.endswith("-paper-workspace.sh"))
        trials = next(p for p in hooks if p.name.endswith("-landing-preview.sh"))
        self.assertLess(hooks.index(workspace), hooks.index(trials))
        self.assertIn('landing_preview.py" "$DIST"', trials.read_text())


if __name__ == "__main__":
    unittest.main()
