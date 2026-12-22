"""Offline cross-checks for the opt-in English science profiles."""
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

from bs4 import BeautifulSoup

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import people_pages as pp
import time_view as tv


class People(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.history = tv.load()
        cls.people = pp.pos.load()

    def test_gates(self):
        for timeline, profiles in (("0", "1"), ("1", "0")):
            with patch.dict(os.environ, OSOS_TIME_VIEW=timeline, OSOS_SCI_PEOPLE=profiles):
                self.assertEqual(pp.science_pages("en", self.people, self.fail, []), {})
                self.assertNotIn("tv-profiles", tv.page(self.history, "en"))

    def test_invalid_credit(self):
        with patch.dict(self.history["moments"][0], contributors=["missing"]):
            self.assertTrue(any("unknown contributor" in err for err in tv.check(self.history)))

    @patch.dict(os.environ, OSOS_TIME_VIEW="1", OSOS_SCI_PEOPLE="1")
    def test_round_trip(self):
        pages = {}
        graph = BeautifulSoup(tv.page(self.history, "en"), "html.parser")
        sections = pp.science_pages("en", self.people, pages.__setitem__, [])
        order = [p["id"] for p in self.people["people"]]
        with patch.object(pp, "wlinks", return_value=[]):
            for p in self.people["people"]:
                slug = p["id"]
                pages[f"/en/people/{slug}/"] = pp.profile(
                    "en", self.people, "", p, order, moments=sections.get(slug, ""))
        expected = {}
        for m in sorted(self.history["moments"], key=lambda m: (m["year"], m["id"])):
            node = graph.find(id="m-" + m["id"])
            actual = [a["href"] for a in node.select('a[href^="/en/people/"]')]
            self.assertEqual(actual, [f"/en/people/{slug}/" for slug in tv.credits(m)])
            for url in actual:
                self.assertIn(url, pages)
                expected.setdefault(url, []).append(m["id"])
        self.assertEqual(len(expected), 134)
        for slug, moments in {
            "caroline-herschel": ["comet-watch", "flamsteed-index"],
            "mary-somerville": ["heavens"],
            "john-napier": ["logarithms"],
            "henry-briggs": ["log-tables"],
            "andrew-senior": ["fold-distance", "fold-test"],
            "john-jumper": ["fold-distance", "fold-test"],
        }.items():
            self.assertEqual(expected[f"/en/people/{slug}/"], moments)
        self.assertEqual(expected["/en/people/einstein/"], ["einstein", "waves"])
        self.assertEqual(expected["/en/people/pierre-curie/"], ["curie"])
        for url, ids in expected.items():
            doc = BeautifulSoup(pages[url], "html.parser")
            if url.split("/")[-2] in self.history["profile_names"]:
                self.assertIn("AI draft", doc.text)
                self.assertTrue(doc.select('.psrc a[href^="https://"]'))
                self.assertFalse(doc.select("[hreflang]"))
            rows = doc.select(".pmoments > li")
            self.assertEqual(len(rows), len(ids))
            for row, key in zip(rows, ids):
                targets = [key]
                for edge in self.history["links"]:
                    if key in (edge["from"], edge["to"]):
                        targets.append(edge["from"] if key == edge["to"] else edge["to"])
                self.assertEqual([a["href"] for a in row.select('a[href^="/"]')],
                                 ["/en/science-through-time/#m-" + t for t in targets])
                for target in targets:
                    self.assertIsNotNone(graph.find(id="m-" + target))


if __name__ == "__main__":
    unittest.main()
