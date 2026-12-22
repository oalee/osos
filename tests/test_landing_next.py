"""Offline landing checks. Set LANDING_BROWSER=1 with Playwright for mobile lab LCP."""
import json
import os
from pathlib import Path
import re
import sys
import unittest
from unittest.mock import Mock, patch
from urllib.parse import urlsplit

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import landing_next as landing
import site_search
import topbar_nav


def fixture():
    words = landing.copy()
    context = words["context"].replace("12", '<a href="#ref-12">12</a>')
    reader = f'''<a data-pdf="PDF" href="/papers/open-science-civic-tech/v2.pdf">PDF</a>
    <div id="reading"><p id="p-1-2">"{words["excerpt"]}" <a href="#ref-12">12</a></p>
    <h3 id="s-3-3">3.3</h3><p id="p-3-42">{context} {words["claim"]}</p>
    <p id="ref-12">{words["source"]} <a href="{landing.DOI}">doi</a></p></div>'''
    lesson = '<h2 id="the-short-answer">Lesson</h2>' + " ".join(q for _, q in words["levels"])
    return reader, lesson


def contrast(a, b):
    def luminance(rgb):
        def linear(x):
            return x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4
        return sum(k * linear(v / 255) for k, v in zip((.2126, .7152, .0722), bytes.fromhex(rgb)))
    low, high = sorted((luminance(a), luminance(b)))
    return (high + .05) / (low + .05)


class LandingNext(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.words = landing.copy()
        cls.reader, cls.lesson = fixture()
        sources = landing.sources(cls.reader, cls.lesson, cls.words)
        cls.counts = dict(zip(landing.problems.ROOTS, [(0, 1), (12, 0), (1, 2), (3, 5)], strict=True))
        cls.html = landing.page(cls.words, sources, cls.counts)
        cls.doc = BeautifulSoup(cls.html, "html.parser")
        cls.css = (ROOT / "shell/landing-next.css").read_text()
        cls.js = (ROOT / "shell/landing-next.js").read_text()

    def test_preview_only(self):
        files = {}
        root = Path("build")
        inputs = {root / route.strip("/") / "index.html": text
                  for route, text in zip((landing.PAPER, landing.LESSON), fixture())}
        read = Path.read_text
        with patch.object(landing, "problem_counts", return_value=self.counts), \
             patch.object(Path, "mkdir"), \
             patch.object(Path, "read_text", lambda p: inputs[p] if p in inputs else read(p)), \
             patch.object(Path, "write_text", lambda p, s: files.update({p: s})), \
             patch.object(Path, "write_bytes", lambda p, b: files.update({p: b.decode()})):
            landing.build(root)
        self.assertEqual(files, {root / "en/landing-next/index.html": self.html,
                                 root / "en/_app/landing-next.css": self.css,
                                 root / "en/_app/landing-next.js": self.js})
        self.assertEqual(self.words["brand"], "Open Source Science")
        self.assertIn(self.words["brand"], self.doc.title.text)
        self.assertEqual(self.doc.select_one(".hero .label").text, self.words["brand"])
        self.assertEqual(self.doc.h1.text, "Science you can check.")
        self.assertTrue(self.doc.select_one('meta[name=robots][content=noindex]'))
        source = Mock()
        source.read_text.return_value = self.html
        self.assertIsNone(site_search.page(source, "/en/landing-next/", "en"))
        self.assertNotIn("/landing-next/", topbar_nav.nav("en"))
        self.assertNotRegex(self.html, r'(/home/|/tmp/|\b[IQD]-\d{3}|/edit/)')

    def test_explicit_public_links_only(self):
        root = "problem/" + landing.problems.ROOTS[0]
        graph = {
            root: dict(kind="problem"),
            "problem/child": dict(kind="problem", parent=root),
            "linked": dict(kind="idea", addresses=[root, "problem/child"]),
            "neighbor": dict(kind="idea", area="science"),
            "hidden": dict(kind="idea", addresses=[root]),
            "study": dict(kind="project", works_on=["problem/child"]),
            "blind": dict(kind="project", works_on=[root]),
        }
        def collect(dist, rows):
            for key, record in graph.items():
                if record["kind"] == "project":
                    continue
                slug = landing.items_index.public_id(key)
                kind = record["kind"]
                rows.append(dict(kind=kind, id=slug, url=f"/en/{kind}s/{slug}/", title=slug, topics=[],
                                 state="open", languages=["en"], needs=[], area="science", private=key == "hidden"))

        projects = [dict(k="project", s=k, u=f"/en/projects/{k}/", t=k, st="Active", tp=[], n=[], d="")
                    for k in ("study", "blind")]
        doors = {p["s"]: {"home": p["u"]} for p in projects}
        with patch.object(landing.idea_map, "load_graph", return_value={"projects": [{"slug": "blind", "blind": True}]}), \
             patch.object(landing.idea_map, "placement_graph", return_value=graph), \
             patch.object(landing.items_index, "collect", collect), \
             patch.object(Path, "read_text", side_effect=[json.dumps({"projects": doors}), json.dumps({"rows": projects})]):
            counts = landing.problem_counts(Path("build"))
        self.assertEqual(list(counts.values()), [(1, 1), (0, 0), (0, 0), (0, 0)])

    def test_collective(self):
        self.assertEqual(self.doc.select_one(".levels + section + section h2").text, self.words["future"])
        section = self.doc.select_one(".levels + .collective")
        self.assertEqual(section.select_one(".lead").text, self.words["vision"])
        self.assertEqual([a.h3.text for a in section.select(".tiles a")],
                         [title for title, _ in landing.problems.CARDS])
        self.assertEqual([a.span.text for a in section.select(".tiles a")],
                         ["0 ideas · 1 project", "12 ideas · 0 projects", "1 idea · 2 projects", "3 ideas · 5 projects"])
        self.assertEqual(section.select_one(".team b:last-child").text, "AI")
        self.assertIn("People check", section.select_one(".team p").text)

    def test_retire_when_new_version_replaces_demo(self):
        reader = self.reader.replace("v2.pdf", "v3.pdf")
        with patch.object(landing, "copy", return_value=self.words), \
             patch.object(Path, "read_text", side_effect=[reader, self.lesson]), \
             patch.object(Path, "unlink", autospec=True) as retire, patch("sys.stderr"):
            landing.build(Path("build"))
        retire.assert_called_once_with(Path("build/en/landing-next/index.html"), missing_ok=True)

    def test_evidence(self):
        self.assertEqual(self.doc.figure.a["href"], landing.PAPER + "#p-3-42")
        self.assertEqual(self.doc.figure.blockquote.text, self.words["context"] + " " + self.words["claim"])
        self.assertTrue(self.doc.find("a", href=landing.DOI))
        paper = (ROOT / "site/projects/open-science-civic-tech/open-science-civic-tech-paper.md").read_text()
        self.assertIn(self.doc.figure.blockquote.text, paper.replace("*", ""))
        for key in ("excerpt", "source"):
            self.assertIn(self.words[key], paper)
        lesson = (ROOT / "site/what-is-open-science.md").read_text()
        for level, quote in self.words["levels"]:
            self.assertIn(quote, lesson)
            self.assertIn(quote, self.doc.select_one(".levels").text)

    def test_drift(self):
        for old in ("v2.pdf", "s-3-3", self.words["claim"], self.words["excerpt"],
                    self.words["source"], landing.DOI, "#ref-12"):
            with self.subTest(old=old), self.assertRaises(ValueError):
                landing.sources(self.reader.replace(old, "changed"), self.lesson, self.words)
        with self.assertRaises(ValueError):
            landing.sources(self.reader, self.lesson.replace("cook", "chef"), self.words)

    def test_no_script_story_and_focus_order(self):
        self.assertEqual(len(self.doc.select("main > section")), 6)
        self.assertEqual([h.name for h in self.doc.select("h1,h2,h3")],
                         ["h1", "h2", "h2"] + ["h3"] * 5 + ["h2"] + ["h3"] * 3 + ["h2"] + ["h3"] * 4 + ["h2"] + ["h3"] * 3)
        self.assertFalse(self.doc.select('main [hidden], [tabindex]:not([tabindex="-1"])'))
        self.assertEqual([a["href"] for a in self.doc.select("main a")], [
            "#check", landing.PAPER + "#p-3-42", landing.PAPER + "#p-3-42",
            landing.DOI, landing.PAPER + "versions/", landing.LESSON + "#the-short-answer",
            "/en/learn/", *(f"/en/problems/{slug}/" for slug in landing.problems.ROOTS),
            "/en/problems/", "#check", "/git/osos/osos/projects/1", "/en/how-it-works/"])
        steps = self.doc.select("#check .steps li")
        self.assertEqual(len(steps), 5)
        self.assertIn(self.words["claim"], steps[0].text)
        self.assertIn(self.words["excerpt"], steps[1].text)
        self.assertIn(self.words["edit"], steps[2].ins.text)
        self.assertIn("v2 still public", steps[3].text)
        self.assertIn("Demo only · v2 → v3", steps[4].text)
        self.assertEqual(len(self.doc.select('.revision[aria-hidden=true] blockquote')), 1)
        revision = self.doc.select_one(".revision")
        self.assertEqual(revision.select_one(".context").text, self.words["context"])
        self.assertEqual(revision.find("del").text, self.words["claim"])
        self.assertEqual(revision.ins.text, self.words["edit"])
        self.assertIn("IntersectionObserver", self.js)
        self.assertIn("prefers-reduced-motion: reduce", self.css)
        self.assertIn("prefers-reduced-motion: reduce", self.js)
        self.assertNotRegex(self.js, r'preventDefault|scrollTo|scrollIntoView|innerHTML')

    def test_contrast(self):
        for block in self.css.split("}")[0:2]:
            c = dict(re.findall(r"--(\w+): #([0-9a-f]{6});", block))
            minimum = min(contrast(c[ink], c[paper]) for ink in ["ink", "soft", "blue"]
                          for paper in ["sheet", "bg", "wash"])
            print(c["bg"], "minimum contrast", round(minimum, 2))
            self.assertGreaterEqual(minimum, 4.5)
        self.assertGreaterEqual(contrast("c9d4ef", "101933"), 4.5)
        self.assertGreaterEqual(contrast("353d51", "b5bac6"), 4.5)

    def assets(self):
        tags = topbar_nav.fallback("en") + topbar_nav.nav("en") + topbar_nav.TAG
        shell = ROOT / "shell"
        return {"/en/landing-next/": self.html.replace("<body>", "<body>" + tags),
                "/en/_app/landing-next.css": self.css,
                "/en/_app/landing-next.js": self.js,
                "/assets/osos-topbar.js": (shell / "topbar.js").read_text() + (shell / "reader-help.js").read_text(),
                "/assets/osos-topbar.css": (shell / "topbar.css").read_text() + (shell / "look.css").read_text()}

    @unittest.skipUnless(os.getenv("LANDING_BROWSER") == "1", "opt-in offline Playwright scroll test")
    def test_sticky(self):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={"width": 1024, "height": 768})
            page.set_content(str(self.doc.main))
            page.add_style_tag(content=self.css)
            page.add_script_tag(content=self.js)
            paper = page.locator(".revision")
            self.assertEqual(paper.evaluate("el => getComputedStyle(el).position"), "sticky")
            for n in (1, 2, 3, 4, 5, 4, 3, 2, 1):
                step = page.locator(".steps li").nth(n - 1)
                step.evaluate("el => el.scrollIntoView({block:'center'})")
                page.wait_for_selector(f'#check[data-step="{n}"]', timeout=2000)
                self.assertLess(paper.bounding_box()["x"], step.bounding_box()["x"])
                self.assertEqual(paper.locator("del").is_visible(), n <= 3)
                self.assertEqual(paper.locator("ins").is_visible(), n >= 3)
            page.emulate_media(reduced_motion="reduce")
            page.wait_for_selector(".revision", state="hidden")
            self.assertEqual(page.locator(".steps blockquote:visible").count(), 5)
            page.set_viewport_size({"width": 375, "height": 812})
            page.emulate_media(reduced_motion="no-preference")
            self.assertFalse(paper.is_visible())
            self.assertGreaterEqual(page.locator(".frame p").first.evaluate("el => parseFloat(getComputedStyle(el).fontSize)"), 17)
            browser.close()

    def test_initial_bytes(self):
        size = sum(len(v.encode()) for v in self.assets().values())
        print("Unminified bytes including shared navigation", size)
        self.assertLess(size, 300000)
        self.assertFalse(self.doc.select("img,video,iframe"))
        self.assertNotIn("url(", self.css)

    @unittest.skipUnless(os.getenv("LANDING_BROWSER") == "1", "opt-in offline Playwright mobile lab")
    def test_mobile_lcp(self):
        from playwright.sync_api import sync_playwright
        files = self.assets()

        def respond(route):
            path = urlsplit(route.request.url).path
            if path not in files:
                route.abort()
                return
            mime = {"js": "application/javascript", "css": "text/css"}
            route.fulfill(body=files[path], content_type=mime.get(path.split(".")[-1], "text/html"))

        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={"width": 375, "height": 812}, is_mobile=True, device_scale_factor=2)
            page.route("**/*", respond)
            cdp = page.context.new_cdp_session(page)
            cdp.send("Emulation.setCPUThrottlingRate", {"rate": 4})
            page.add_init_script("""new PerformanceObserver(list => {
                window.lcp = list.getEntries().pop().startTime;
            }).observe({type:'largest-contentful-paint', buffered:true})""")
            page.goto("https://preview.invalid/en/landing-next/")
            page.wait_for_timeout(1800)
            lcp = page.evaluate("window.lcp")
            print("Offline 4x CPU mobile LCP (ms)", lcp)
            self.assertGreater(lcp, 0)
            self.assertLess(lcp, 1500)
            self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
            browser.close()


if __name__ == "__main__":
    unittest.main()
