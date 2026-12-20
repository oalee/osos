"""Offline Story build, evidence and keyboard tests. Add --browser for Playwright."""
from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit

from bs4 import BeautifulSoup

from test_time_variants import BASE, ROOT, fixtures
from tools import a11y_check, design_variants, time_story, time_view

BASE_URL = BASE.format("en")
STORY = BASE_URL + "design/story/"
LANES = BASE_URL + "design/lanes/"


def build(enabled):
    with patch.object(design_variants, "live_kinds", return_value=()):
        return fixtures(story=enabled)


class Stories(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = time_view.load()
        cls.files = build("1")
        cls.doc = BeautifulSoup(cls.files[STORY], "html.parser")
        cls.lanes = BeautifulSoup(cls.files[LANES], "html.parser")

    def test_main_tree_and_visible_story(self):
        page = BeautifulSoup(self.files[BASE_URL], "html.parser")
        self.assertTrue(page.select_one('#tv[data-design="tree"]'))
        self.assertTrue(page.select_one('.ob-design[data-fixed-default]'))
        link = page.select_one("header.tv-hero > a.tv-story")
        self.assertEqual(link["href"], STORY)
        self.assertIn("Story", link.get_text())
        self.assertFalse(link.has_attr("hidden") or link.find_parent(hidden=True))
        self.assertFalse(link.find_parent("details"))
        self.assertEqual(page.select_one('[data-view="list"]').text, "Dated list")
        self.assertEqual(self.doc.select_one(".ts-exit").text, "Back to Tree")

    def test_trial_gate(self):
        with patch.dict(os.environ):
            os.environ.pop("OSOS_TIME_STORY", None)
            self.assertFalse(time_story.enabled(self.data, "en"))
        off = build("0")
        self.assertEqual(set(self.files) - set(off), {STORY, "/en/_app/time-story.js", "/en/_app/time-story.css"})
        for url, body in off.items():
            if url.startswith("/fa/"):
                self.assertEqual(body, self.files[url])
            if url.endswith("/"):
                self.assertNotIn("design/story/", body)
                self.assertNotIn("time-story.", body)
        for url in (BASE_URL, LANES):
            page = BeautifulSoup(self.files[url], "html.parser")
            self.assertEqual(page.select_one(".tv-hero a.tv-story")["href"], STORY)
            self.assertEqual(page.select_one("#tv")["data-design"], "tree" if url == BASE_URL else "lanes")
            self.assertNotIn("time-story.", self.files[url])
        for url in (BASE_URL, LANES, BASE_URL+"design/tree/", BASE_URL+"design/metro/", STORY):
            page = BeautifulSoup(self.files[url], "html.parser")
            menu = page.select(".ob-designs a[data-design]")
            self.assertEqual([a["data-design"] for a in menu], ["tree", "lanes", "metro", "story"])
            self.assertEqual(menu[-1]["href"], STORY)
            self.assertEqual(menu[-1].has_attr("aria-current"), url == STORY)
        self.assertEqual(self.doc.html["lang"], "en")
        self.assertEqual(self.doc.html["dir"], "ltr")
        self.assertEqual([a["hreflang"] for a in self.doc.select("[hreflang]")], ["en"])
        self.assertEqual(self.doc.select_one("meta[name=robots]")["content"], "noindex")
        self.assertNotIn(str(ROOT), self.files[STORY])
        self.assertNotIn("file://", self.files[STORY])
        self.assertIn("not reviewed by a person", self.doc.select_one(".tv-draft").text)
        self.assertEqual(self.doc.select_one("script[defer]")["src"], "/en/_app/time-story.js")
        self.assertEqual(list(a11y_check.check_html(self.files[STORY])), [])

    def test_script_free_readings_and_evidence(self):
        d = self.data
        by = {m["id"]: m for m in d["moments"]}
        edges = {(l["from"], l["to"]): l for l in d["links"]}
        self.assertEqual(time_view.check(d), [])
        self.assertEqual(len(self.doc.select(".ts-story")), 8)
        self.assertEqual(self.doc.select_one(".ts-prompt").text, self.doc.select_one("#ts-choose").text)
        self.assertEqual(len(self.doc.select(".ts-nav a")), 8)
        self.assertEqual([[step["moment"] for step in story["steps"]] for story in d["stories"]["en"][4:]], [
            ["leavitt", "andromeda", "recession", "distant"],
            ["diffraction", "franklin", "helix", "sequencing", "genome"],
            ["paper", "blocks", "type", "jikji"],
            ["ibn-sina", "nafis", "harvey"],
        ])
        for article, story in zip(self.doc.select(".ts-story"), d["stories"]["en"], strict=True):
            self.assertEqual(article.h2.text, story["title"])
            self.assertTrue(self.doc.find("a", href="#" + article["id"]))
            self.assertFalse(article.has_attr("hidden"))
            self.assertTrue(article.select_one(".ts-map[hidden][dir=ltr]"))
            self.assertEqual(len(article.select(".ts-fields span")), len(d["lanes"]))
            self.assertTrue(article.select("circle"))
            rows = {}
            for dot in article.select("circle"):
                x = float(dot["cx"].rstrip("%"))
                self.assertGreaterEqual(x - rows.get(dot["cy"], -10), 2.999)
                rows[dot["cy"]] = x
                for line in article.select(".ts-link"):
                    if float(line["x1"][:-1]) <= x <= float(line["x2"][:-1]):
                        self.assertNotAlmostEqual(float(dot["cy"][:-1]), float(line["y1"][:-1]), places=2)
            self.assertEqual(len(article.select(".ts-link")), len(story["steps"]) - 1)
            previous = None
            for item, stop, step in zip(article.select(".ts-step"), article.select(".ts-stop"), story["steps"], strict=True):
                m = by[step["moment"]]
                self.assertEqual(item.h3.text, step["heading"])
                self.assertEqual([p.text for p in item.select("p")], [step["text"]])
                self.assertLessEqual(len(item.p.text.split()), 55)
                self.assertEqual(stop.bdi.text, time_view.when("en", d["words"]["en"], m))
                self.assertIn(m["short"]["en"], stop["aria-label"])
                dest = item.select_one(".ts-exit")["href"]
                self.assertEqual(dest, BASE_URL + "#m-" + m["id"])
                self.assertTrue(BeautifulSoup(self.files[BASE_URL], "html.parser").find(id=urlsplit(dest).fragment))
                self.assertTrue(m["src"])
                refs = set(m["src"])
                if previous:
                    edge = edges[previous["id"], m["id"]]
                    self.assertLess(previous["year"], m["year"])
                    self.assertIn(edge["note"]["en"], item.details.text)
                    refs.update(edge["src"])
                self.assertEqual({a["href"] for a in item.details.select("a")},
                                 {d["sources"][k]["url"] for k in refs})
                previous = m

    def test_invalid_steps(self):
        for change, message in [({"moment": "unknown"}, "unknown or undated"),
                                ({"moment": "cloud-pi"}, "missing link"),
                                ({"moment": "rhind"}, "dates must increase"),
                                ({"text": "a\n\nb"}, "one paragraph"), ({"heading": " "}, "heading"),
                                ({"text": "word " * 56}, "55 words")]:
            with self.subTest(change=change):
                d = deepcopy(self.data)
                d["stories"]["en"][0]["steps"][1].update(change)
                self.assertIn(message, " ".join(time_view.check(d)))
        d = deepcopy(self.data)
        d["links"] = [l for l in d["links"] if l["to"] != "kashi"]
        self.assertIn("missing link to kashi", " ".join(time_view.check(d)))

    def test_copy_escaped(self):
        d = deepcopy(self.data)
        bad = '</p><img src=x onerror="bad()">'
        d["stories"]["en"][0]["steps"][0]["text"] = bad
        with patch.dict(os.environ, OSOS_TIME_STORY="1"):
            page = BeautifulSoup(time_view.page(d, "en", design="story"), "html.parser")
        self.assertFalse(page.select("img"))
        self.assertEqual(page.select_one(".ts-step p").text, bad)

    def test_interactions(self):
        # Pass the actual generated hierarchy to the dependency-free Node fixture.
        def tree(tag):
            children = [tree(t) for t in tag.find_all(recursive=False)]
            return [tag.name, tag.get("class", []), tag.get("id"), tag.get("href"),
                    "" if children else tag.text, children]
        payload = dict(reader=tree(self.doc.select_one(".ts-reader")),
                       map=json.loads(self.lanes.select_one("#tv-data").string))
        subprocess.run([os.environ.get("NODE", "node"), ROOT / "tests/time_story.cjs"],
                       input=json.dumps(payload), text=True, check=True)


LAYOUT = """() => {
    const root = document.querySelector('.ts-story:not([hidden])');
    const stops = Array.from(root.querySelectorAll('.ts-stop'));
    const step = root.querySelector('.ts-step:not([hidden])');
    const rect = el => el.getBoundingClientRect();
    const check = (v, msg) => {if (!v) throw new Error(msg)};
    check(root.querySelectorAll('[aria-current=step]').length === 1, 'current step');
    check(document.body.scrollWidth <= innerWidth, 'page overflow');
    let right = 0;
    for (const stop of stops) {
        const box = rect(stop), dot = rect(stop.querySelector('.ts-point'));
        const date = rect(stop.querySelector('bdi'));
        check(box.left >= right - .5 && box.width >= 44 && box.height >= 44, 'stop overlap');
        check(date.bottom < dot.top - 5, 'date hidden by ring');
        check(dot.left >= box.left && dot.right <= box.right, 'point outside target');
        right = box.right;
    }
    for (const el of step.querySelectorAll('button:not([hidden]), .ts-exit, summary')) {
        const box = rect(el);
        check(box.width >= 44 && box.height >= 44 && box.right <= innerWidth, 'action size');
    }
    return step.querySelector('.ts-exit').hash;
}"""


def browser():
    """Keep Playwright's own profile and screenshots in the requested scratch tree."""
    scratch = ROOT.parent / "osos-scratch-storymore"
    scratch.mkdir(mode=0o700, exist_ok=True)
    os.environ["TMPDIR"] = str(scratch)
    from playwright.sync_api import sync_playwright

    files = build("1")
    for ext, extra in (("css", "look"), ("js", "reader-help")):
        files["/assets/osos-topbar." + ext] = "\n".join(
            (ROOT / "shell" / f"{name}.{ext}").read_text() for name in ("topbar", extra))
    files["/en/_app/shell.css"] = (ROOT / "shell/shell.css").read_text()

    def local(route):
        url = urlsplit(route.request.url)
        if url.hostname != "fixture.invalid" or url.path not in files:
            return route.abort()
        mime = {".css": "text/css", ".js": "application/javascript"}
        route.fulfill(body=files[url.path], content_type=mime.get(Path(url.path).suffix, "text/html;charset=utf-8"))

    with sync_playwright() as pw:
        engine = pw.chromium.launch()
        for width, height in ((375, 812), (1366, 900)):
            page = engine.new_page(viewport=dict(width=width, height=height), reduced_motion="reduce")
            page.route("**/*", local)
            page.goto("https://fixture.invalid" + BASE_URL)
            assert page.locator('#tv[data-design="tree"]').is_visible()
            link = page.locator(".tv-story")
            assert link.is_visible() and link.bounding_box()["height"] >= 44
            link.focus()
            page.keyboard.press("Enter")
            page.locator(".ts-ready").wait_for()
            menu = page.locator(".ts-nav a")
            toggle = page.locator(".ts-toggle")
            for theme in ("light", "dark"):
                page.evaluate("theme => document.documentElement.dataset.theme = theme", theme)
                if width == 375:
                    toggle.press("Enter")
                assert menu.count() == 8
                for link in menu.all():
                    box = link.bounding_box()
                    assert box["height"] >= 44 and box["x"] >= 0 and box["x"] + box["width"] <= width
                    assert link.evaluate("a => a.scrollWidth <= a.clientWidth")
                menu.first.press("End")
                assert menu.last.evaluate("a => a === document.activeElement && getComputedStyle(a).outlineStyle !== 'none'")
                page.keyboard.press("Enter")
                assert menu.last.get_attribute("aria-current") == "true"
                if width == 375:
                    assert toggle.evaluate("b => b === document.activeElement && b.scrollWidth <= b.clientWidth")
            for s, choice in enumerate(page.locator(".ts-nav a").all()):
                if width == 375:
                    page.locator(".ts-toggle").click()
                choice.click()
                stops = page.locator(".ts-story:visible .ts-stop")
                for i in range(stops.count()):
                    if i:
                        page.keyboard.press("ArrowRight")
                    assert stops.nth(i).get_attribute("aria-current") == "step"
                    assert page.evaluate(LAYOUT) == "#" + urlsplit(page.url).fragment
                    if i in (0, stops.count() - 1):
                        page.screenshot(path=scratch / f"story-{width}-{s+1}-{i+1}.png")
            page.keyboard.press("ArrowLeft")
            at = urlsplit(page.url).fragment
            page.keyboard.press("Escape")
            page.wait_for_url("https://fixture.invalid" + BASE_URL + "#*")
            page.locator("#tv-selected").wait_for()
            assert at in urlsplit(page.url).fragment
            assert page.locator(".tv-story").get_attribute("href").endswith("#" + at)
            page.close()
        engine.close()


if __name__ == "__main__":
    if "--browser" in sys.argv:
        browser()
    else:
        unittest.main()
