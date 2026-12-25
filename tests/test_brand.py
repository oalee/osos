"""Run python3 -B tests/test_brand.py [DIST] to include the built EN/FA pages."""
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import sys
import unittest
from unittest.mock import patch

from bs4 import BeautifulSoup
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import brand
import about_page
from build_hooks.reader_brand import build, render
import how_page
import landing_fixture


class PublicWords(HTMLParser):
    """Check reader text independently of the builder, including accessible names."""
    ignored = {"script", "style", "pre", "code", "template"}
    titles = {"title", "h1", "h2", "h3", "h4", "h5", "h6"}
    paths = re.compile(r"https?://[^\s<>]+|(?:[\w.-]*/)+[\w./-]+|[\w.-]+\.(?:md|ya?ml|py|js|json|txt|html|pdf)\b")
    forbidden = re.compile(r"OSOS|اوسوس|BrandName(?:En|Fa)|BrandTechnical|سند طراحی علم باز|علم باز چگونه انجام می‌دهد")

    def __init__(self, route, labels_only=False):
        super().__init__()
        self.route = route
        self.labels_only = labels_only
        self.split_citation = False
        self.skip = []
        self.heading = None
        self.source_name = False
        self.errors = []

    def handle_starttag(self, tag, attrs):
        if tag in self.ignored:
            self.skip.append(tag)
        if self.skip:
            return
        attrs = dict(attrs)
        if tag in self.titles:
            self.heading = attrs.get("lang", "")
        if tag in ("bdi", "span") and attrs.get("lang") == "en" and self.route.startswith(
                ("fa/people/", "fa/dashboard/", "fa/questions/")):
            self.source_name = True
        for key in ("aria-label", "alt", "placeholder", "title"):
            self.check(attrs.get(key) or "")
        if tag == "meta" and attrs.get("name") == "description":
            self.check(attrs.get("content") or "")

    def handle_endtag(self, tag):
        if self.skip and self.skip[-1] == tag:
            self.skip.pop()
        if tag in self.titles:
            self.heading = None
        if tag in ("bdi", "span"):
            self.source_name = False

    def check(self, text):
        if not any(key in text for key in ("OSOS", "اوسوس", "Brand", *brand.PREVIOUS.values())):
            return
        text = self.paths.sub("", text)
        # Fecher and Friesike's title is split by a punctuation-only revision.
        if self.split_citation and text.strip() == "). " + brand.PREVIOUS["en"]:
            return
        if self.forbidden.search(text) or brand.READER_LABEL.search(text) or (
                brand.TECHNICAL.removesuffix(" (OSOS)") in text and "Methodology" not in text):
            self.errors.append(text.strip()[:120])

    def handle_data(self, text):
        if self.skip:
            return
        self.check(text)
        if not self.labels_only and self.heading is not None and self.route.startswith("fa/"):
            source = self.route.startswith("fa/item/work/") and self.heading == "en"
            if not source and not self.source_name and re.search(r"[A-Za-z][A-Za-z ,’'():-]{23,}[A-Za-z]", text):
                self.errors.append(text.strip()[:120])


def problems(source, route, labels_only=False):
    if route.strip("/").split("/")[0] == "git":
        return []
    parser = PublicWords(route, labels_only)
    parser.split_citation = ("Fecher" in source and "One Term, Five Schools of Thought" in source
                             and ("<ins>:</ins>" in source or "<del>:</del>" in source))
    parser.feed(source)
    parser.close()
    return parser.errors


def scan(root, labels_only=False):
    count = 0
    languages = set()
    failed = []
    for path in root.rglob("*.html"):
        if path.is_symlink():
            continue
        route = path.relative_to(root).as_posix()
        if route.startswith("git/"):
            continue
        count += 1
        languages.add(route.partition("/")[0])
        source = path.read_text(encoding="utf-8")
        if labels_only and not any(key in source for key in
                                   ("OSOS", "اوسوس", "BrandName", "BrandTechnical", *brand.PREVIOUS.values(), "&#")):
            continue
        errors = problems(source, route, labels_only)
        if errors:
            failed.append((route, errors[:2]))
    if not count or not labels_only and not {"en", "fa"} <= languages:
        raise ValueError(f"Missing public HTML in {root}")
    print(f"Checked {count} HTML pages. {len(failed)} pages need attention.")
    return failed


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
        about = yaml.safe_load((ROOT / "site/about.yml").read_text())
        for lang, name in brand.DATA["name"].items():
            landing = BeautifulSoup(landing_fixture.home(lang), "html.parser")
            directory = BeautifulSoup(about_page.page(about[lang], lang), "html.parser")
            how = BeautifulSoup(how_page.page(how_page.config(), lang), "html.parser")
            self.assertTrue(landing.title.text.endswith(" · " + name))
            self.assertEqual(landing.select_one(".hero .label").text, name)
            self.assertIn(name, directory.title.text)
            self.assertTrue(directory.select_one(f'a[href="/{lang}/how-it-works/#method"]'))
            self.assertNotIn("OSOS", how.text)
            self.assertIn(name, how.select_one("#method").text)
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
        record = '<title>About OSOS · OSOS</title><main><q>We chose OSOS in 2026.</q><p>About OSOS</p></main>'
        self.assertEqual(render(record, "en/record/osos-i-001/index.html"),
                         f'<title>About {brand.EN} · {brand.EN}</title><main><q>We chose OSOS in 2026.</q>'
                         f'<p>About {brand.EN}</p></main>')

    def test_running_text_and_accessible_labels(self):
        for route in ("en/people/maintainer/", "en/projects/osos/", "en/records/osos/I-001/"):
            page = ('<p>Started OSOS.</p><h2>What OSOS is for</h2>'
                    '<a href="/en/projects/osos/" aria-label="OSOS project">OSOS</a>'
                    '<p>More about OSOS.</p>')
            self.assertEqual(len(problems(page, route)), 5)
            result = render(page, route)
            self.assertEqual(problems(result, route), [])
            self.assertIn(f"Started {brand.EN}.", result)
            self.assertIn('href="/en/projects/osos/"', result)
            self.assertEqual(render(result, route), result)
        self.assertTrue(problems('<q>OSOS</q>', 'fa/about/'))
        self.assertTrue(problems('<p>OSOS</p>', 'en/osos-paper/changes/1/'))

    def test_built_public_words(self):
        for text in ('OSOS', 'OSOS_KEEP_SCRATCH', 'OS&#79;S', 'اوسوس', 'The vision of Open Science', brand.TECHNICAL,
                     '<ins>OSOS</ins>', '<img alt="OSOS">', '<a href="/git/">OSOS</a>'):
            self.assertTrue(problems(text, 'en/example/'), text)
        for text in ('https://example.test/OSOS/', 'docs/VTAIWAN-FOR-OSOS.md', '/OSOS/source',
                     '<pre>OSOS</pre><code>OSOS</code>', 'Center for Open Science', 'علم باز'):
            self.assertFalse(problems(text, 'fa/example/'), text)
        self.assertFalse(problems('OSOS', '/git/osos/'))
        self.assertTrue(problems('docs/OSOS.md and OSOS', 'versions/'))

    def test_history_and_reader_prose(self):
        import versions_history
        import papers
        self.assertNotIn("OSOS", versions_history.plain("Editor pins OSOS_NOTE_PUBLIC", []))
        manuscript = "## 6. OSOS\n\nOSOS (Open Source Open Science) is a platform."
        with patch.object(brand, "EN", "R&D Lab"):
            article = papers.manuscript(manuscript)
            self.assertEqual(article.count("R&amp;D Lab"), 2)
            self.assertNotIn("OSOS", article)
            self.assertIn('id="p-6-1"', article)
        self.assertEqual(brand.prose("UNESCO Recommendation on Open Science"), "UNESCO Recommendation on Open Science")
        literals = "`OSOS` https://example.org/OSOS/ docs/OSOS.html"
        self.assertEqual(brand.prose("OSOS " + literals), brand.EN + " " + literals)

    def test_filters_and_project_trail_use_the_rendered_names(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            rows = root / "fa/people/rows.json"
            doors = root / "api/doors.json"
            script = root / "assets/osos-doors.js"
            for path in (rows, doors, script):
                path.parent.mkdir(parents=True, exist_ok=True)
            rows.write_text(json.dumps([{"title": "BrandNameEn platform", "url": "/fa/projects/osos/",
                                         "search": "OSOS", "summary": "ساختن OSOS"}], ensure_ascii=False))
            doors.write_text(json.dumps({"projects": {"join": {
                "title": "Join, participation officers and the Presidential Hackathon"}}}))
            script.write_text((ROOT / "assets/osos-doors.js").read_text())
            build(root)
            data = json.loads(rows.read_text())[0]
            self.assertIn(brand.FA, data["title"])
            self.assertIn(brand.FA, data["summary"])
            self.assertEqual(data["url"], "/fa/projects/osos/")
            self.assertEqual(data["search"], "OSOS")
            self.assertIn("مشارکت", json.loads(doors.read_text())["projects"]["join"]["title_fa"])
            self.assertNotIn("text: 'OSOS'", script.read_text())
            self.assertIn(brand.FA, script.read_text())
            self.assertIn(brand.EN, script.read_text())

    def test_translated_title_and_source(self):
        page = ('<title>Join, participation officers and the Presidential Hackathon · OSOS</title>'
                '<h1 lang="en" dir="ltr">Join, participation officers and the Presidential Hackathon</h1>'
                '<p>اوسوس</p><a href="/fa/item/work/abc/">A history of digital democracy</a>')
        route = "fa/taiwan-join/index.html"
        self.assertTrue(problems(page, route))
        result = render(page, route)
        self.assertEqual(problems(result, route), [])
        doc = BeautifulSoup(result, "html.parser")
        self.assertEqual(doc.h1["dir"], "rtl")
        self.assertEqual(doc.h1["lang"], "fa")
        self.assertIn("مشارکت", doc.h1.text)
        self.assertEqual(doc.title.text, doc.h1.text + " · " + brand.FA)
        self.assertEqual(doc.a["lang"], "en")
        self.assertIn("پیش‌نویس هوش مصنوعی", doc.text)
        self.assertEqual(render(result, route), result)
        self.assertTrue(problems('<h1>Research titles must be translated</h1>', "fa/item/work/a/"))
        self.assertFalse(problems('<h1 lang="en">Title of an original English source</h1>', "fa/item/work/a/"))


if __name__ == "__main__":
    if len(sys.argv) == 2 and Path(sys.argv[1]).is_dir():
        failures = scan(Path(sys.argv.pop()))
        for route, texts in failures[:30]:
            print(route, texts)
        if failures:
            sys.exit(1)
    unittest.main()
