"""Offline landing checks. Set LANDING_BROWSER=1 with Playwright for mobile lab LCP."""
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import a11y_check
import health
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

    def setup_build(self, root, inputs):
        for route, text in zip((landing.PAPER, landing.LESSON), inputs, strict=True):
            path = root / route.strip("/") / "index.html"
            path.parent.mkdir(parents=True)
            path.write_text(text)
        (root / "fa").mkdir()
        (root / "fa/index.html").write_text("original reader")

    def test_live_and_incremental_build(self):
        with tempfile.TemporaryDirectory() as dist, patch.object(landing, "problem_counts", return_value=self.counts):
            root = Path(dist)
            self.setup_build(root, fixture())
            old = root / "en/landing-next/index.html"
            old.parent.mkdir()
            old.write_text("stale preview")
            for _ in range(2):
                landing.build(root)
                self.assertEqual((root / "fa/about-osos/index.html").read_text(), "original reader")
                self.assertEqual((root / "en/_app/landing-next.css").read_text(), self.css)
                self.assertEqual((root / "en/_app/landing-next.js").read_text(), self.js)
                self.assertEqual((root / "en/index.html").read_text(), self.html)
                for lang in ("en", "fa"):
                    url = f"/{lang}/"
                    path = root / lang / "index.html"
                    self.assertTrue(health.matches(url, path.read_bytes()))
                    self.assertIsNotNone(site_search.page(path, url, lang))
                    doc = BeautifulSoup(path.read_text(), "html.parser")
                    self.assertFalse(doc.select("meta[name=robots], [data-pagefind-ignore], video, [autoplay]"))
                    self.assertEqual(doc.select_one(".hero .label").text, landing.brand.name(lang))
                    self.assertEqual(doc.select_one(".levels #video")["href"], url + "video/osos-pilot-layman/")
                    self.assertEqual({a["hreflang"]: a["href"] for a in doc.select("link[hreflang]")},
                                     {"en": "/en/", "fa": "/fa/"})
                    self.assertEqual(list(a11y_check.check_html(path.read_text())), [])
                    self.assertNotRegex(str(doc), r'(/home/|/tmp/|\b[IQD]-\d{3}|/edit/|BrandName)')
                for lang, slug in (("en", "landing-next"), ("en", "landing-draft"), ("fa", "landing-draft")):
                    path = root / lang / slug / "index.html"
                    redirect = BeautifulSoup(path.read_text(), "html.parser")
                    self.assertEqual(redirect.select_one("meta[http-equiv=refresh]")["content"], f"0;url=/{lang}/")
                    self.assertEqual(redirect.a["href"], f"/{lang}/")
                    self.assertIsNone(site_search.page(path, f"/{lang}/{slug}/", lang))
        self.assertIn(self.words["brand"], self.doc.title.text)
        self.assertEqual(self.doc.h1.text, "Science that stays open.")
        self.assertEqual(len(self.doc.select(".walls li")), 4)
        self.assertNotIn("/landing-next/", topbar_nav.nav("en"))

    def test_localized_screens_and_access(self):
        fa = landing.copy("fa")
        doc = BeautifulSoup(landing.page(fa, landing.PAPER + "#p-3-42", self.counts, "fa"), "html.parser")
        self.assertEqual((doc.html["lang"], doc.html["dir"]), ("fa", "rtl"))
        self.assertTrue(doc.select_one('link[href="/assets/vazirmatn.css"]'))
        self.assertEqual(len(doc.select("main > section")), 6)
        self.assertEqual(len(doc.select(".steps li")), 5)
        self.assertEqual(len(doc.select(".trio li")), 6)
        self.assertEqual([a.h3.text for a in doc.select(".tiles a")], fa["problem_titles"])
        self.assertIn("۱۲ ایده · ۰ پروژه", doc.select_one(".tiles").text)
        self.assertNotRegex(doc.main.get_text().replace("PDF", "").replace("AI", ""), "[A-Za-z0-9]")
        self.assertEqual({a["href"] for a in doc.select('main a[href^="/en/"]')}, {landing.PAPER + "#p-3-42"})
        self.assertIn("←", doc.select_one(".hero .try").text)
        for text in ("signed-in members", "one paper", "report errors in English", "propose changes privately"):
            self.assertIn(text, self.doc.select_one(".today").text)
        for text in ("یک مقاله", "اعضا", "پس از ورود", "به انگلیسی خطا", "خصوصی"):
            self.assertIn(text, doc.select_one(".today").text)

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

    def test_stale_evidence_stops_the_build_before_writing(self):
        with tempfile.TemporaryDirectory() as dist:
            root = Path(dist)
            self.setup_build(root, (self.reader.replace("v2.pdf", "v3.pdf"), self.lesson))
            with self.assertRaises(ValueError):
                landing.build(root)
            self.assertFalse((root / "en/index.html").exists())
            self.assertEqual((root / "fa/index.html").read_text(), "original reader")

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
                         ["h1", "h2"] + ["h3"] * 4 + ["h2"] + ["h3"] * 5 + ["h2"] + ["h3"] * 3 + ["h2"] + ["h3"] * 4 + ["h2"] + ["h3"] * 3)
        self.assertFalse(self.doc.select('main [hidden], [tabindex]:not([tabindex="-1"])'))
        self.assertEqual([a["href"] for a in self.doc.select("main a")], [
            "#check", landing.PAPER + "#p-3-42", "/en/dead-ends/", landing.PAPER + "#p-3-42",
            landing.DOI, landing.PAPER + "versions/", landing.LESSON + "#the-short-answer",
            "/en/video/osos-pilot-layman/", "/en/learn/", *(f"/en/problems/{slug}/" for slug in landing.problems.ROOTS),
            "/en/problems/", "#check", "/git/osos/osos/projects/1", "/en/contribute/", "/en/how-it-works/"])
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
        return {"/en/": self.html.replace("<body>", "<body>" + tags),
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
            page.goto("https://preview.invalid/en/")
            page.wait_for_timeout(1800)
            lcp = page.evaluate("window.lcp")
            print("Offline 4x CPU mobile LCP (ms)", lcp)
            self.assertGreater(lcp, 0)
            self.assertLess(lcp, 1500)
            self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
            browser.close()


if __name__ == "__main__":
    unittest.main()
