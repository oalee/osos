"""Offline checks for the science timeline, its translations and evidence."""
from bisect import bisect
from collections import Counter
from copy import deepcopy
from html import escape
import json
from pathlib import Path
import re
import sys
import unittest
from urllib.parse import urlsplit

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import time_view


class TimelineEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = time_view.load()
        cls.by_id = {m["id"]: m for m in cls.data["moments"]}

    def test_coverage(self):
        self.assertEqual(time_view.check(self.data), [])
        self.assertGreaterEqual(len(self.by_id), 195)
        eras = Counter()
        for m in self.by_id.values():
            self.assertIs(type(m["year"]), int, m["id"])
            self.assertTrue(m["what"]["en"].strip(), m["id"])
            eras[bisect(self.data["eras"], m["year"])] += 1
        for era in range(len(self.data["eras"]) + 1):
            self.assertGreaterEqual(eras[era], 20)
        for lane in self.data["lanes"]:
            dates = [m["year"] for m in self.by_id.values() if m["lane"] == lane["id"]]
            self.assertGreaterEqual(len(dates), 30, lane["id"])
            self.assertLess(min(dates), 1500, lane["id"])
            self.assertGreaterEqual(max(dates), 2020, lane["id"])
        self.assertTrue({"built_on", "challenged", "applied"} <= {l["kind"] for l in self.data["links"]})

    def test_thin_periods_and_existing_profiles(self):
        moments = list(self.by_id.values())
        self.assertEqual([m["year"] for m in moments], sorted(m["year"] for m in moments))
        self.assertTrue(any(m["lane"] == "earth" and m["year"] < -500 for m in moments))
        self.assertGreaterEqual(sum(m["lane"] == "math" and 1500 <= m["year"] < 1800
                                    for m in moments), 6)
        page = BeautifulSoup(time_view.page(self.data, "en", design="tree"), "html.parser")
        for key, slug in (("hypatia-notes", "hypatia"), ("hatsubi", "seki-takakazu"),
                          ("mortality-chart", "florence-nightingale"),
                          ("hardy-letters", "srinivasa-ramanujan"),
                          ("green-belt", "wangari-maathai")):
            self.assertEqual(self.by_id[key]["person"], slug)
            card = str(page.find(id="m-" + key))
            self.assertIn(f'href="/en/people/{slug}/"', card)

    def test_sources_for_every_moment_and_link(self):
        for item in self.data["moments"] + self.data["links"]:
            with self.subTest(moment=item.get("id"), edge=(item.get("from"), item.get("to"))):
                refs = item["src"]
                self.assertIsInstance(refs, list)
                self.assertTrue(refs)
                hosts = []
                for ref in refs:
                    source = self.data["sources"][ref]
                    self.assertTrue(source["label"].strip())
                    url = urlsplit(source["url"])
                    self.assertEqual(url.scheme, "https")
                    self.assertIn(".", url.hostname)
                    self.assertIsNone(url.username)
                    hosts.append(url.hostname)
                self.assertTrue(any(not (host == "wikipedia.org" or host.endswith(".wikipedia.org"))
                                    for host in hosts), "needs independent evidence")

    def test_reject_broken_references(self):
        for section, key, value, message in (
            ("links", "from", "missing", "unknown moment"),
            ("links", "to", "missing", "unknown moment"),
            ("links", "src", [], "needs a known source"),
            ("links", "src", ["missing"], "needs a known source"),
            ("moments", "src", [], "no source"),
            ("moments", "src", ["missing"], "unknown source"),
        ):
            with self.subTest(section=section, key=key, value=value):
                d = deepcopy(self.data)
                d[section][0][key] = value
                self.assertIn(message, " ".join(time_view.check(d)))
        d = deepcopy(self.data)
        d["sources"]["uruk"].update(label=" ", url="file:///example")
        errors = " ".join(time_view.check(d))
        self.assertIn("no label", errors)
        self.assertIn("no https address", errors)

    def test_language_specific_links(self):
        for lang in time_view.LANGS:
            page = time_view.page(self.data, lang)
            graph = json.loads(re.search('id="tv-data">(.*?)</script>', page)[1])
            nodes = {n["id"] for n in graph["nodes"]}
            self.assertEqual(nodes, {m["id"] for m in self.by_id.values() if lang in m["what"]})
            self.assertEqual(nodes, set(re.findall(r'<li id="m-([^"]+)"', page)))
            edges = {(l["f"], l["t"], l["k"]) for l in graph["links"]}
            self.assertEqual(len(edges), len(graph["links"]))
            self.assertEqual(edges, {(l["from"], l["to"], l.get("kind_" + lang, l["kind"])) for l in self.data["links"]
                                     if lang in l["note"]})
            for a, b, kind in edges:
                self.assertTrue({a, b} <= nodes, (lang, a, b))
                self.assertIn('href="#m-%s"' % a, page)
                self.assertIn('href="#m-%s"' % b, page)
                self.assertIn("tv-r-" + kind, page)
        d = deepcopy(self.data)
        next(link for link in d["links"] if not link.get("english_only"))["to"] = "distant"
        self.assertIn("missing endpoint", " ".join(time_view.check(d)))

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

    def test_modern_moments(self):
        for key, year in (("raman", 1928), ("udp", 1950), ("lucy", 1974),
                          ("scielo", 1998), ("galaxy-zoo", 2007), ("open-landsat", 2008),
                          ("biorxiv", 2013), ("cancer-plan", 2013), ("sesame-users", 2018),
                          ("change-six", 2024)):
            with self.subTest(moment=key):
                m = self.by_id[key]
                self.assertEqual(m["year"], year)
                self.assertTrue(m["english_only"])
                self.assertEqual(set(m["what"]), {"en"})

    def test_tree_evidence(self):
        page = BeautifulSoup(time_view.page(self.data, "en", design="tree"), "html.parser")
        evidence = BeautifulSoup(time_view.evidence_page(self.data, "en"), "html.parser")
        self.assertEqual(len(evidence.select("article")), len(self.data["links"]))
        sections = {s["id"]: s for s in evidence.select("section[id^=sources-]")}
        self.assertEqual(len(sections), sum(bool(m.get("english_only")) for m in self.by_id.values()))
        for key, m in self.by_id.items():
            card = page.find(id="m-" + key)
            if not m.get("english_only"):
                self.assertEqual([a["href"] for a in card.select(".tv-src bdi a")],
                                 [self.data["sources"][r]["url"] for r in m["src"]])
                continue
            path, anchor = card.select_one(".tv-src a")["href"].split("#")
            self.assertEqual(path, "/en/science-through-time/evidence/")
            section = sections[anchor]
            self.assertEqual(section.h2.a["href"], "/en/science-through-time/#m-" + key)
            self.assertEqual([a["href"] for a in section.select(".tv-src a")],
                             [self.data["sources"][r]["url"] for r in m["src"]])
        lanes = {k: m["lane"] for k, m in self.by_id.items()}
        connected = set()
        cross = 0
        for link in self.data["links"]:
            a, b = link["from"], link["to"]
            connected.update((a, b))
            cross += lanes[a] != lanes[b]
            for first, second in ((a, b), (b, a)):
                row = page.find(id="m-" + first).find("a", attrs={"data-go": second}).find_parent("li")
                path, anchor = row.select_one('a[href*="/evidence/"]')["href"].split("#")
                self.assertEqual(path, "/en/science-through-time/evidence/")
                article = evidence.find("article", id=anchor)
                self.assertEqual(article.p.text, link["note"]["en"])
                self.assertCountEqual([x["href"] for x in article.select("h2 a")],
                                 ["/en/science-through-time/#m-" + key for key in (a, b)])
                self.assertEqual([x["href"] for x in article.select(".tv-src a")],
                                 [self.data["sources"][key]["url"] for key in link["src"]])
                if link.get("disputed"):
                    self.assertIsNotNone(row.select_one(".tv-dis"))
                    self.assertIn("tv-r-comparison", row["class"])
        self.assertLessEqual(len(lanes.keys() - connected), 46)
        self.assertGreaterEqual(cross, 18)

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
