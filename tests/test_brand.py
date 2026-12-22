"""Offline EN/FA brand checks. Run python3 -B tests/test_brand.py."""
from pathlib import Path
import sys
import unittest

from bs4 import BeautifulSoup
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import about_page
from build_hooks.reader_brand import render
import how_page
import landing_home


class Brand(unittest.TestCase):
    def test_public_and_technical_names(self):
        cfg = yaml.safe_load((ROOT / "site/landing.yml").read_text())
        home = dict(cfg["home"], provenance=cfg["home_provenance"], _langs=["en", "fa"])
        about = yaml.safe_load((ROOT / "site/about.yml").read_text())
        for lang, name in (("en", "Open Science"), ("fa", "علم باز")):
            landing = BeautifulSoup(landing_home.page(home, lang, "", None, None), "html.parser")
            directory = BeautifulSoup(about_page.page(about[lang], lang), "html.parser")
            how = BeautifulSoup(how_page.page(how_page.config(), lang), "html.parser")
            self.assertEqual(landing.title.text, name)
            self.assertTrue(landing.select_one(".ld-kicker").text.startswith(name + " · "))
            self.assertIn(name, directory.title.text)
            self.assertTrue(directory.select_one(f'a[href="/{lang}/how-it-works/#method"]'))
            self.assertEqual(how.text.count("OSOS"), 1)
            self.assertIn("Open Source Open Science (OSOS)", how.select_one("#method").text)
            for doc in (landing, directory, how):
                self.assertNotRegex(doc.title.text + doc.select_one('meta[name=description]')["content"],
                                    "OSOS|اوسوس")
            if lang == "en":
                self.assertIn("papers anyone can check and correct", landing.text)
                self.assertNotIn("On Open Science you", landing.text)
                for term in ("mistake", "every change", "open access", "open data and methods",
                             "open review", "open-source software", "Git", "source code", "new version"):
                    self.assertIn(term, how.text)

    def test_reader_labels_preserve_quoted_text_and_identifiers(self):
        protected = ('<blockquote>OSOS platform</blockquote><q>About OSOS</q>'
                     '<pre>OSOS</pre><script>window.OSOS_NAV = "OSOS";</script>'
                     '<code>osos/I-001</code><a href="/git/osos/osos">Code</a>')
        page = ('<title>Paper · OSOS</title><a class="brand" href="/fa/">OSOS</a>'
                '<footer>اوسوس خودش هم باز است</footer>' + protected)
        result = render(page, "fa/wiki-science/index.html")
        self.assertIn("<title>Paper · علم باز</title>", result)
        self.assertIn('href="/fa/">علم باز</a>', result)
        self.assertIn(protected, result)
        self.assertEqual(render(result, "fa/wiki-science/index.html"), result)
        record = '<title>OSOS in 2026 · OSOS</title><main><p>We chose OSOS in 2026.</p><p>About OSOS</p></main>'
        self.assertEqual(render(record, "en/record/osos-i-001/index.html"),
                         record.replace(" · OSOS", " · Open Science"))


if __name__ == "__main__":
    unittest.main()
