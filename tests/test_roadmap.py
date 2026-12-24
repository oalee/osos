"""Offline release and navigation checks. Run python3 -B tests/test_roadmap.py."""
from datetime import date
from pathlib import Path
import os
import sys
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit

from bs4 import BeautifulSoup
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from test_internal_links import Build
from build_hooks import internal_links, roadmap
import how_page

board = roadmap.board
TODAY = date(2026, 12, 22)


def parse(text):
    return BeautifulSoup(text, "html.parser")


class Roadmap(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = board.inventory()
        cls.numbers = roadmap.issue_numbers(yaml.safe_load(board.EXPORT.read_text()))
        cls.dist = Build("/fixture")
        Build.files.clear()
        for name in ("shell.css", "ds.css"):
            (cls.dist / "en/_app" / name).write_text((ROOT / "shell" / name).read_text())
        (cls.dist / "fa/roadmap/index.html").write_text("unchanged")
        (cls.dist / "en/projects/osos/index.html").write_text("")
        with patch.object(board.mirror, "admin_secret", side_effect=AssertionError):
            roadmap.build(cls.dist, TODAY)
        cls.plan = yaml.safe_load((ROOT / "docs/board/roadmap.yml").read_text())
        cls.home = parse((cls.dist / "en/roadmap/index.html").read_text())
        cls.html = (cls.dist / "en/roadmap/work/index.html").read_text()
        cls.doc = parse(cls.html)

    @classmethod
    def tearDownClass(cls):
        Build.files.clear()

    def test_release_links_and_filters(self):
        self.assertEqual((self.dist / "fa/roadmap/index.html").read_text(), "unchanged")
        self.assertEqual(internal_links.missing_links(self.dist), {})
        self.assertEqual(set(roadmap.AREAS), set(board.FACETS["area"]))
        self.assertNotIn("<script", self.html)
        self.assertNotIn("/home/", self.html)
        self.assertNotIn("STEP2-DEFAULTS", self.html)
        self.assertNotIn("ROADMAP", self.html)
        self.assertIn("roadmap.py", (ROOT / "tools/build_hooks/roadmap.sh").read_text())
        for area in ["", *roadmap.AREAS]:
            for kind in ["", *board.OPTIONAL["type"]]:
                path = roadmap.url(area, kind).strip("/") + "/index.html"
                doc = parse((self.dist / path).read_text())
                self.assertEqual(bool(doc.select('meta[content=noindex]')), bool(area or kind))
                expected = [r for r in self.rows if (not area or r["area"] == area)
                            and (not kind or r.get("type", "task") == kind)]
                self.assertEqual(len(doc.select("#people li")), len(expected))
                self.assertEqual(len(doc.select('#filters a[aria-current]')), 2)
                for a in doc.select('a[href^="#"]'):
                    self.assertIsNotNone(doc.find(id=a["href"][1:]))
        self.assertIn('/en/roadmap/work/infra-bug/#filters',
                      (self.dist / 'en/roadmap/work/infra-all/index.html').read_text())

    def test_all_issues_link_by_number_not_position(self):
        for group, expected in (("people", self.rows),
                                ("iteration", [r for r in self.rows if r.get("iteration") == "2026-W52"]),
                                ("bugs", [r for r in self.rows if r.get("type") == "bug" and r["status"] != "done"])):
            links = self.doc.select(f"#{group} li a")
            self.assertEqual(len(links), len(expected))
            for r in expected:
                if r["id"] in self.numbers:
                    url = f'/git/osos/osos/issues/{self.numbers[r["id"]]}'
                    self.assertTrue(any(a["href"] == url and a.text == r["title"] for a in links))
                else:
                    self.assertTrue(any(a.text.startswith(r["title"]) and urlsplit(a["href"]).path
                                        == "/git/osos/osos/issues" for a in links))
        self.assertEqual(len(self.doc.select(".rm-track")), len(board.MILESTONES))
        self.assertEqual(len(self.doc.select("#iteration .rm-lane")), 4)

    def test_year_boundary_future_owner_closed_bug_and_percent(self):
        r = dict(self.rows[0], owner="lyra", type="bug", start="2026-12-30", due="2027-01-03",
                 iteration="2026-W53", status="in-progress", title="First")
        rows = [r, dict(r, id="NEXT", iteration="2027-W01", title="Second", status="done")]
        dates = board.calendar(rows)
        numbers = {r["id"]: 94, "NEXT": 12}
        doc = parse(roadmap.page(rows, dates, numbers, date(2027, 1, 1)))
        self.assertIn("2026-W53", doc.select_one("#iteration").text)
        self.assertEqual(doc.select_one(".rm-score strong").text, "50%")
        self.assertIn("Lyra", doc.select_one("#people").text)
        for group in ("iteration", "bugs"):
            self.assertEqual([a.text for a in doc.select(f"#{group} li a")], ["First"])
        self.assertEqual(doc.select_one("#bugs a")["href"], "/git/osos/osos/issues/94")
        self.assertIn("No matching issues this week", roadmap.page(rows, dates, numbers, TODAY))

    def test_screened_projection_and_undated_work(self):
        for bad in [0, -1, "123", True, "/account/"]:
            with self.assertRaises(board.BoardError):
                roadmap.issue_numbers([dict(id="FIRST", number=bad)])
        with self.assertRaises(board.BoardError):
            roadmap.issue_numbers([dict(id="A", number=1), dict(id="B", number=1)])
        old = dict(self.rows[0])
        for key in ("start", "due", "type", "iteration"):
            old.pop(key, None)
        doc = roadmap.page([old], board.calendar([old]), {}, TODAY)
        self.assertIn("Unscheduled", doc)
        self.assertIn("No matching open bugs", doc)
        self.assertIn("find issue", doc)
        self.assertNotIn(old["id"], doc)

    def test_plan_and_outcomes(self):
        plan = self.plan
        self.assertIn(plan["vision"], self.home.header.text)
        self.assertIn(plan["capacity"], self.home.header.text)
        self.assertEqual(len(self.home.select(".rp-quarters article")), 4)
        for q, article in zip(plan["quarters"], self.home.select(".rp-quarters article")):
            for field in [q["title"], q["goal"], q["gate"], *q["results"]]:
                self.assertIn(field, article.text)
        self.assertEqual(len(self.home.select(".rp-outcomes li")), 6)
        for t in plan["themes"]:
            self.assertIn(t["outcome"], self.home.select_one(".rp-outcomes").text)
        self.assertIn("2028", self.home.select_one("#later").text)
        for later in plan["later"]:
            self.assertIn(later["title"], self.home.select_one("#later").text)
        self.assertTrue(self.home.select_one('a[href="/en/roadmap/work/"]'))
        self.assertTrue(self.doc.select_one('a[href="/en/roadmap/"]'))
        self.assertFalse(self.home.select("#iteration, #bugs, #people, #milestones"))

    def test_static_timeline_table_and_details(self):
        items = roadmap.keyed(self.plan["items"])
        bars = self.home.select(".rp-lanes a")
        rows = self.home.select("#table tbody tr")
        self.assertEqual(len(bars), len(items))
        self.assertEqual(len(rows), len(items))
        self.assertEqual([th["data-sort"] for th in self.home.select("[data-sort]")], list(roadmap.FIELDS))
        self.assertEqual(len(self.home.select(".rp-axis .rp-quarter")), 4)
        self.assertFalse(self.home.select(".rp-now[hidden], #table[hidden], #timeline[hidden]"))
        self.assertEqual(len(self.home.select(".rp-lanes section")), len(self.plan["themes"]))
        first = self.plan["horizon"]["from"]
        days = (self.plan["horizon"]["practical_until"] - first).days + 1
        for bar, row in zip(bars, rows):
            key = row["data-key"]
            item = items[key]
            self.assertEqual(bar["href"], "#item=" + key)
            self.assertEqual(row.a["href"], bar["href"])
            self.assertEqual(row.a.text, item["title"])
            self.assertIn(roadmap.STATES[item["state"]], bar.text)
            self.assertEqual(bool(bar.select(".rp-flag")), bool(item.get("gate")))
            style = dict(pair.split(":") for pair in bar.i["style"].split(";"))
            self.assertAlmostEqual(float(style["left"][:-1])*days/100, (item["start"]-first).days, places=4)
            self.assertAlmostEqual(float(style["width"][:-1])*days/100, (item["target"]-item["start"]).days+1, places=4)
            detail = self.home.find(id="item=" + key)
            self.assertEqual(detail.h2.text, item["title"])
            self.assertIn(item.get("note", ""), detail.text)
            self.assertIn(item.get("owner", "Unassigned"), detail.text)
            self.assertIn(roadmap.keyed(self.plan["themes"])[item["theme"]]["outcome"], detail.text)
            for dep in item.get("depends", []):
                self.assertIn(items[dep]["title"], detail.find("h3", string="Depends on").find_next("div").text)
                blocks = self.home.find(id="item=" + dep).find("h3", string="Blocks").find_next("div")
                self.assertIn(item["title"], blocks.text)
            link = detail.find("a", string="Design document")
            self.assertTrue((ROOT / link["href"].split("/main/")[1]).is_file())

    def test_plan_links_and_projection(self):
        for a in self.home.select('a[href^="#"]'):
            self.assertIsNotNone(self.home.find(id=a["href"][1:]))
        self.assertEqual(len(self.home.select("[id]")), len({el["id"] for el in self.home.select("[id]")}))
        self.assertEqual(self.home.script["src"], "/en/_app/roadmap.js")
        self.assertEqual((self.dist / "en/_app/roadmap.js").read_text(), (ROOT / "shell/roadmap.js").read_text())
        for item in self.plan["items"]:
            if item.get("board"):
                self.assertNotIn(item["board"], str(self.home))
        self.assertNotIn("/home/", str(self.home))
        link = roadmap.resources({"board": ["A", "B"]}, {"design": "design/experience"}, {}, {"A": 11, "B": 4})
        self.assertEqual([a["href"] for a in parse(link).select('a[href*="/issues/"]')],
                         ["/git/osos/osos/issues/11", "/git/osos/osos/issues/4"])
        with self.assertRaises(board.BoardError):
            roadmap.resources({"design": "../private"}, {"design": "design/experience"}, {}, {})
        with self.assertRaises(board.BoardError):
            roadmap.keyed([{"id": "duplicate"}]*2)

    @unittest.skipUnless(os.getenv("ROADMAP_BROWSER") == "1", "Optional offline browser run")
    def test_browser(self):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={"width": 1366, "height": 900})
            errors = []
            page.on("pageerror", lambda exc: errors.append(str(exc)))

            def serve(route):
                path = urlsplit(route.request.url).path
                if path == "/en/roadmap/":
                    path += "index.html"
                file = self.dist / path.lstrip("/")
                if file.is_file():
                    mime = {".js": "application/javascript", ".css": "text/css", ".html": "text/html"}[file.suffix]
                    route.fulfill(body=file.read_text(), content_type=mime + "; charset=utf-8")
                else:
                    route.abort()

            page.route("**/*", serve)
            page.goto("https://fixture.invalid/en/roadmap/")
            page.click('[data-zoom="month"]')
            self.assertTrue(page.eval_on_selector("#timeline .rp-scroll", "s => s.scrollWidth > s.clientWidth"))
            page.select_option("#theme", "real-people")
            page.select_option("#state", "planned")
            page.select_option("#group", "owner")
            n = page.locator(".rp-lanes a").count()
            self.assertGreater(n, 0)
            page.focus("#tab-timeline")
            page.keyboard.press("ArrowRight")
            for field in roadmap.FIELDS:
                page.click(f'[data-sort="{field}"] button')
                self.assertEqual(page.locator("th[aria-sort]").get_attribute("data-sort"), field)
                if field in ("start", "target"):
                    index = roadmap.FIELDS.index(field)
                    dates = page.locator("tbody tr[data-key]").evaluate_all(
                        "rows => rows.map(row => row.cells[%d].getAttribute('data-date'))" % index)
                    self.assertEqual(dates, sorted(dates))
            self.assertEqual(page.locator("tbody tr[data-key]").count(), n)
            page.click("#tab-board")
            self.assertEqual(page.locator("#board a").count(), n)
            page.press('#board a[href="#item=five-readers"]', "Enter")
            self.assertTrue(page.url.endswith("#item=five-readers"))
            page.reload()
            self.assertTrue(page.is_visible("#drawer"))
            page.click('#drawer a[href="#item=landing-next"]')
            self.assertIn("New landing", page.inner_text("#item-title"))
            page.keyboard.press("Escape")
            self.assertFalse(page.is_visible("#drawer"))
            self.assertEqual(page.locator("#board a").count(), n)
            page.click("#clear")
            page.click("#tab-timeline")
            for width in (375, 1366, 1920):
                page.set_viewport_size({"width": width, "height": 812})
                self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
                self.assertEqual(page.locator(".rp-track").first.is_visible(), width > 760)
            self.assertEqual(errors, [])
            browser.close()

    def test_navigation(self):
        how = parse(how_page.page(how_page.config(), "en"))
        self.assertEqual(len(how.select('#recursive a[href="/en/roadmap/"]')), 1)
        for src in ("site/landing.yml", "site/about.yml", "shell/index.html"):
            self.assertNotIn("/en/roadmap/", (ROOT / src).read_text())
        bar = (ROOT / "shell/topbar.js").read_text()
        self.assertEqual(bar.count("'/en/roadmap/'"), 1)
        self.assertIn("codeLinks.push(['Roadmap', '/en/roadmap/'", bar)


if __name__ == "__main__":
    unittest.main()
