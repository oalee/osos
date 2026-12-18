"""UX-REVIEW-01. Run offline with optional arguments SHOTS and RELEASE_HTML."""
import json
from pathlib import Path
import re
import struct
import sys
import unicodedata
import unittest

DOC = (Path(__file__).resolve().parents[1] / "docs/design/ux-review-codex.md").read_text()
ARGS = sys.argv[1:] if __name__ == "__main__" else []
SHOTS, RELEASE = (list(map(Path, ARGS)) + [None, None])[:2]
PNG = r"\(\.\./\.\./\.\./osos-coordination/ux-codex-shots/([\w-]+\.png)\)"
PAGES = ("home contribute problems questions search papers paper people "
         "idea-map explore knowledge vision tree").split()


def normalize(value):
    """Match the December release's top bar without executing site scripts."""
    text = unicodedata.normalize("NFKC", value).lower()
    text = text.translate(str.maketrans("يىكآ", "ییکا"))
    text = re.sub("[٠-٩۰-۹]", lambda d: str(int(d[0])), text)
    return " ".join(re.sub("[\u0640\u064b-\u065f\u0670\u200c\u200d]", "", text).split())


def ranked(rows, query):
    """All matching titles, in stable rank order, before the twelve-row cut."""
    terms = normalize(query).split()
    if not terms:
        return []
    needle = "".join(terms)
    groups = {score: [] for score in (4, 3, 2, 1)}
    for row in rows:
        title = normalize(row["title"]).replace(" ", "")
        words = normalize(" ".join((row["title"], row["text"], row.get("aliases") or "")))
        if title == needle:
            score = 4
        elif needle in title:
            score = 3
        elif needle in words.replace(" ", ""):
            score = 2
        elif all(term in words for term in terms):
            score = 1
        else:
            continue
        groups[score].append(row["title"])
    return [title for group in groups.values() for title in group]


class Review(unittest.TestCase):
    def test_findings(self):
        findings, comparison = DOC.split("## Where I agree / disagree with Fable")
        self.assertIn("## Decisions for the author", comparison)
        sections = re.split(r"^## (\d+) · ", findings, flags=re.M)
        self.assertEqual(list(map(int, sections[1::2])), list(range(1, 10)))
        for rank, body in zip(sections[1::2], sections[2::2]):
            parts = re.split(r"^### ", body, flags=re.M)
            for part in parts[1:] or parts:
                with self.subTest(rank=rank, title=part.splitlines()[0]):
                    self.assertRegex(part, PNG)
                    self.assertRegex(part, r"(?s)```text\n.+?\n```")
                    self.assertIn("](https://", part)
                    self.assertIn("**One run", part)

    def test_matrix(self):
        matrix = DOC.split("## Screenshot matrix and reproduction")[1]
        expected = [f"release-{lang}-{width}-{page}.png" for page in PAGES
                    for width in (390, 1280) for lang in ("en", "fa")]
        self.assertEqual(re.findall(PNG, matrix), expected)

    def test_rank_model(self):
        rows = [{"title": f"book {i}", "text": "science"} for i in range(10_000)]
        rows.append({"title": "Science", "text": ""})
        self.assertEqual(ranked(rows, "science")[12], "book 11")
        self.assertEqual(normalize("كتاب\u200cهاي ١۲"), normalize("کتابهای 12"))

    @unittest.skipUnless(SHOTS, "pass the coordination screenshot directory")
    def test_evidence(self):
        for name in set(re.findall(PNG, DOC)):
            with self.subTest(name=name):
                data = (SHOTS / name).read_bytes()
                self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
                self.assertTrue(data.endswith(b"IEND\xaeB\x60\x82"))
                expected = {"tree.png": (430, 613), "tasks-en-375.png": (375, 800)}.get(name)
                if expected is None:
                    expected = (390, 844) if "-390" in name else (1280, 900)
                self.assertEqual(struct.unpack(">II", data[16:24]), expected)

    @unittest.skipUnless(RELEASE, "pass the HTML root of release 20261218-201420")
    def test_search(self):
        bar = (RELEASE / "assets/osos-topbar.js").read_text()
        self.assertIn(".slice(0, 12)", bar)
        for lang, term, total, hits, omitted in (
            ("fa", "علم باز", 318, 47, "مقاله‌ها"),
            ("en", "science", 358, 165, "What is science? The vision of OSOS"),
        ):
            rows = json.loads((RELEASE / lang / "search.json").read_text())
            self.assertEqual(len(rows), total)
            matches = ranked(rows, term)
            self.assertEqual((len(matches), matches[12]), (hits, omitted))
            self.assertEqual(sum("/questions/research/" in r["url"] for r in rows),
                             5 if lang == "en" else 0)

    @unittest.skipUnless(RELEASE, "pass the HTML root of release 20261218-201420")
    def test_snapshot(self):
        from bs4 import BeautifulSoup
        research = 'a[href*="/questions/research/"]'
        for lang, questions, related, links in (("fa", 0, 0, 1856), ("en", 5, 3, 1857)):
            def main(route):
                html = (RELEASE / lang / route / "index.html").read_text()
                return BeautifulSoup(html, "html.parser").main

            general = main("questions")
            self.assertEqual(len(general.select(research)), questions)
            self.assertEqual(len(general.select(f'a[href^="/{lang}/questions/"]'))
                             - questions - len(general.select(f'a[href="/{lang}/questions/"]')), 9)
            self.assertEqual(len(main("papers").select('a[href$="#research-questions"]')), related)
            for paper, count in (("papers/open-science-civic-tech", 4), ("wlf-paper", 1), ("osos-paper", 1)):
                with self.subTest(lang=lang, paper=paper):
                    self.assertEqual(len(main(paper).select("#research-questions " + research)), count)
            self.assertEqual(len(main("idea-map").select("a")), links)
            self.assertEqual(len(main("people").select("a")), 216)
            self.assertEqual(len(main("vision").select("figure.vz-tree button.vz-node")), 6)

    @unittest.skipUnless(RELEASE, "pass the HTML root of release 20261218-201420")
    def test_explorer(self):
        graph = (RELEASE / "api/graph-views.json").read_bytes()
        self.assertEqual(len(graph), 667385)
        data = json.loads(graph)
        self.assertEqual((len(data["nodes"]), len(data["edges"])), (665, 2505))
        self.assertEqual([n["kind"] for n in data["nodes"] if n.get("title_fa")], ["area"] * 5)
        self.assertEqual(data["workspace"]["graph"]["local_limit"], 60)


if __name__ == "__main__":
    unittest.main(argv=sys.argv[:1])
