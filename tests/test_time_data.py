"""Offline checks for the bilingual science timeline and its evidence."""
from html import escape
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import time_view


class TimelineEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = time_view.load()
        cls.by_id = {m["id"]: m for m in cls.data["moments"]}

    def test_regional_cards(self):
        americas = "seven-deer chankillo maya-zero xultun andahuaylas inka-quipu"
        africa = "douroula igbo-ukwu great-zimbabwe benin-plaques konso timbuktu-stars"
        for lang in ("en", "fa"):
            page = time_view.page(self.data, lang)
            for key in (americas + " " + africa).split():
                with self.subTest(key=key, lang=lang):
                    m = self.by_id[key]
                    self.assertLess(m.get("to", m["year"]), 1900)
                    for field in ("short", "who", "place", "when", "what", "why"):
                        line = m[field][lang]
                        self.assertTrue(line.strip())
                        if lang == "fa":
                            self.assertRegex(line, "[آ-ی]")
                        if field != "short":
                            self.assertIn(escape(line), page)
                    self.assertTrue(m["src"])
                    for ref in m["src"]:
                        self.assertIn(escape(self.data["sources"][ref]["url"]), page)

    def test_disputed_dates_visible(self):
        for key in ("haytham", "igbo-ukwu"):
            m = self.by_id[key]
            self.assertTrue(m["disputed"])
            self.assertIn("disputed", m["when"]["en"])
            self.assertIn("اختلاف", m["when"]["fa"])
        self.assertIn("copied", self.by_id["timbuktu-stars"]["when"]["en"])

    def test_relationship_sources(self):
        links = {(r["from"], r["to"]): r for r in self.data["links"]}
        self.assertTrue(links["aristarchus", "copernicus"]["disputed"])
        self.assertIn(("seven-deer", "maya-zero"), links)
        for link in links.values():
            self.assertTrue(link["src"])
            for ref in link["src"]:
                self.assertRegex(self.data["sources"][ref]["url"], r"^https?://[^/]+")


if __name__ == "__main__":
    unittest.main()
