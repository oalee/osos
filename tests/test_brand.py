"""Offline EN/FA brand checks. Run python3 -B tests/test_brand.py."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

from bs4 import BeautifulSoup
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import brand
import about_page
from build_hooks.reader_brand import render
import how_page
import landing_home


class Brand(unittest.TestCase):
    def test_no_brand_literals(self):
        # Scan untracked templates too. Keep generated editor bundles, local
        # configuration, dependency trees and private files out of this check.
        paths = []
        for folder in ("shell", "tools", "editor/src", "editor/static", "editor/templates"):
            for path in (ROOT / folder).rglob("*"):
                if ("node_modules" in path.parts or path.is_symlink() or ".local." in path.name
                        or path.name in ("app.js", "app.css") and path.parent.name == "static"):
                    continue
                if path.suffix in {".js", ".css", ".ts", ".mjs", ".html", ".py", ".sh", ".jinja", ".jinja2", ".json"}:
                    paths.append(path)
        paths.extend((ROOT / "editor").glob("*.py"))
        blocked = {*brand.DATA["name"].values(), *brand.DATA["descriptor"].values(), brand.TECHNICAL}
        errors = []
        for path in paths:
            text = path.read_text(encoding="utf-8")
            if brand.READER_LABEL.search(text):
                errors.append((str(path.relative_to(ROOT)), brand.PREVIOUS["en"]))
            for label in blocked:
                if label.casefold() in text.casefold():
                    errors.append((str(path.relative_to(ROOT)), label))
        self.assertEqual(errors, [], "Read public labels from site/brand.yml")

    def test_rename_reaches_browser_and_editor(self):
        import landing_next
        sys.path.insert(0, str(ROOT / "editor"))
        import editor_brand
        with patch.object(brand, "EN", "R&D's Lab"), patch.object(brand, "FA", "نمونه"), \
                patch.object(editor_brand.brand, "EN", "R&D's Lab"), patch.object(editor_brand.brand, "FA", "نمونه"):
            # Use the same template function as the editor GET handler.
            editor = BeautifulSoup(editor_brand.shell(
                (ROOT / "editor/static/index.html").read_text()), "html.parser")
            self.assertEqual(editor.html["data-brand-fa"], "نمونه")
            self.assertEqual(editor.select_one("#bar-osos").text, "R&D's Lab")
            self.assertEqual(landing_next.copy()["brand"], "R&D's Lab")
            self.assertIn("نمونه", how_page.config()["fa"]["open"]["tools"])
            for rel in ("topbar.js", "shell.js", "papers.js", "receipt.js"):
                script = brand.script((ROOT / "shell" / rel).read_text())
                self.assertNotIn("BrandName", script)
                self.assertTrue("نمونه" in script or r"R&D\u0027s Lab" in script)
            self.assertEqual(brand.title("A paper · R&amp;D&#x27;s Lab"), "A paper")

    def test_reader_keeps_the_movement_and_citations(self):
        sample = ("<p>Open science is a movement. علم باز</p>"
                  "<p>Open Science: One Term, Five Schools of Thought</p>"
                  "<p>UNESCO Recommendation on Open Science</p><p>Center for Open Science</p>"
                  "<blockquote>Open Science</blockquote>")
        self.assertEqual(render(sample, "en/vision/index.html"), sample)
        self.assertEqual(render("<h1>The vision of Open Science</h1>", "en/vision/index.html"),
                         f"<h1>The vision of {brand.EN}</h1>")

    def test_public_and_technical_names(self):
        cfg = yaml.safe_load((ROOT / "site/landing.yml").read_text())
        home = dict(cfg["home"], provenance=cfg["home_provenance"], _langs=["en", "fa"])
        about = yaml.safe_load((ROOT / "site/about.yml").read_text())
        for lang, name in brand.DATA["name"].items():
            landing = BeautifulSoup(landing_home.page(home, lang, "", None, None), "html.parser")
            directory = BeautifulSoup(about_page.page(about[lang], lang), "html.parser")
            how = BeautifulSoup(how_page.page(how_page.config(), lang), "html.parser")
            self.assertEqual(landing.title.text, name)
            self.assertEqual(landing.select_one(".ld-kicker").text, name + " · " + brand.DATA["descriptor"][lang])
            self.assertIn(name, directory.title.text)
            self.assertTrue(directory.select_one(f'a[href="/{lang}/how-it-works/#method"]'))
            self.assertEqual(how.text.count("OSOS"), 1)
            self.assertIn(brand.TECHNICAL, how.select_one("#method").text)
            for doc in (landing, directory, how):
                self.assertNotRegex(doc.title.text + doc.select_one('meta[name=description]')["content"],
                                    "OSOS|اوسوس")
            if lang == "en":
                self.assertIn(name + " combines the methods of open science and open-source software", how.text)
                self.assertNotIn(f"On {name} you", landing.text)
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
        self.assertIn(f"<title>Paper · {brand.FA}</title>", result)
        self.assertIn(f'href="/fa/">{brand.FA}</a>', result)
        self.assertIn(protected, result)
        self.assertEqual(render(result, "fa/wiki-science/index.html"), result)
        record = '<title>OSOS in 2026 · OSOS</title><main><p>We chose OSOS in 2026.</p><p>About OSOS</p></main>'
        self.assertEqual(render(record, "en/record/osos-i-001/index.html"),
                         record.replace(" · OSOS", f" · {brand.EN}"))


if __name__ == "__main__":
    unittest.main()
