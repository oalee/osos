"""Offline checks for UX-REVIEW-01. Optional arguments: shots directory and released HTML root."""
import json
from pathlib import Path
import re
import struct
import sys
import unittest

DOC = (Path(__file__).resolve().parents[1] / "docs/design/ux-review-codex.md").read_text()
SHOTS, RELEASE = (list(map(Path, sys.argv[1:])) + [None, None])[:2]


class Review(unittest.TestCase):
    def test_findings(self):
        sections = re.split(r"^## (\d+) · ", DOC, flags=re.M)
        self.assertEqual(list(map(int, sections[1::2])), list(range(1, 10)))
        for rank, body in zip(sections[1::2], sections[2::2]):
            with self.subTest(rank=rank):
                self.assertRegex(body, r"\(ux-codex-shots/[\w-]+\.png\)")
                self.assertRegex(body, r"(?s)```text\n.+?\n```")
                self.assertIn("](https://", body)
                self.assertIn("**One run", body)

    @unittest.skipUnless(SHOTS, "pass the coordination screenshot directory")
    def test_evidence(self):
        for name in set(re.findall(r"\(ux-codex-shots/([\w-]+\.png)\)", DOC)):
            with self.subTest(name=name):
                data = (SHOTS / name).read_bytes()
                self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
                width, height = struct.unpack(">II", data[16:24])
                expected = 430 if name == "tree.png" else 1280 if name.startswith("en_") else 1366 if "1366" in name else 375
                self.assertEqual(width, expected)
                self.assertGreater(height, 600)

    @unittest.skipUnless(RELEASE, "pass the 20261218-201420 HTML root to reproduce observations")
    def test_snapshot(self):
        from bs4 import BeautifulSoup
        for lang, term, total, titles, questions, related, links in (
            ("fa", "علم", 318, 19, 0, 0, 1856),
            ("en", "science", 358, 38, 5, 3, 1857),
        ):
            root = RELEASE / lang
            rows = json.loads((root / "search.json").read_text())
            self.assertEqual(len(rows), total)
            self.assertEqual(sum(term in r["title"].lower() for r in rows), titles)
            for route, selector, count in (
                ("questions", 'a[href*="/questions/research/"]', questions),
                ("papers", 'a[href$="#research-questions"]', related),
                ("idea-map", "a", links),
                ("people", "a", 216),
                ("vision", "figure.vz-tree", 1),
            ):
                with self.subTest(lang=lang, route=route):
                    main = BeautifulSoup((root / route / "index.html").read_text(), "html.parser").main
                    self.assertEqual(len(main.select(selector)), count)


if __name__ == "__main__":
    unittest.main(argv=sys.argv[:1])
