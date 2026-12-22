"""Offline release and navigation checks. Run python3 -B tests/test_roadmap.py."""
from datetime import date
from pathlib import Path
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
        (cls.dist / "en/_app/shell.css").write_text("")
        (cls.dist / "fa/roadmap/index.html").write_text("unchanged")
        with patch.object(board.mirror, "admin_secret", side_effect=AssertionError):
            roadmap.build(cls.dist, TODAY)
        cls.html = (cls.dist / "en/roadmap/index.html").read_text()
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
        self.assertIn('/en/roadmap/infra-bug/#filters',
                      (self.dist / 'en/roadmap/infra-all/index.html').read_text())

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
