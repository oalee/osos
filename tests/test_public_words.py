"""Offline regression tests, or scan a build with python3 -B tests/test_public_words.py DIST."""
import html
import json
import os
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

# These are unrelated works or definitions. Match individual phrases, never
# exempt a file (search and graph JSON can mix them with WLF material).
ALLOWLIST = (
    "National Taiwan University thesis",
    "the central thesis is that governments",
    "A thesis found in a search reads the same material",
    "persuasive documentary with a strong thesis",
    "the thesis gave fourteen papers",
    "پایان‌نامه‌های دو دانشجوی دکتری",
    "claims under one thesis",
    "claims under a thesis",
    "tree under a thesis",
)
LABEL = re.compile(r"\bthesis\b|(?<!\w)پایان[‌ ]?نامه(?!\w)", re.I)
DATED = re.compile(
    r"\b(?:2023 (?:WLF|Woman Life Freedom|initial|original) (?:study|analysis)|"
    r"(?:WLF|Woman Life Freedom|initial|original) study (?:of |in |from |\()?2023\b|"
    r"2023 study finished\b|مطالعه(?:ٔ|‌ی)? (?:اولیه )?(?:۲۰۲۳|2023)\b)", re.I)
ESCAPE = re.compile(r"\\u([a-fA-F0-9]{4})")


def violation(text):
    # JSON catalogues can escape Unicode, and HTML may itself be inside JSON.
    if r"\u" in text:
        text = ESCAPE.sub(lambda m: chr(int(m[1], 16)), text)
    if "&#" in text or "&zwnj;" in text:
        text = html.unescape(text)
    if "thesis" not in text.lower() and "پایان" not in text and "2023" not in text and "۲۰۲۳" not in text:
        return False
    text = re.sub(r"\\[nrt]", " ", text)
    if LABEL.search(text):
        for phrase in ALLOWLIST:
            text = text.replace(phrase, "")
        if LABEL.search(text):
            return True
    return bool(DATED.search(text))


def scan(files):
    count = 0
    failed = []
    for path, content in files:
        count += 1
        if violation(content):
            failed.append(path)
    return count, failed


def check_build(root):
    paths = (p for p in root.rglob("*") if p.suffix.lower() in {".html", ".json"}
             and p.is_file() and not p.is_symlink())
    count, failed = scan((p.relative_to(root), p.read_text(encoding="utf-8")) for p in paths)
    print(f"Public study wording: {len(failed)} offending files out of {count} HTML and JSON files")
    # Never include matched lines, source data or absolute paths in build logs.
    for path in failed:
        print(path)
    if not count:
        print("No public HTML or JSON found", file=sys.stderr)
    return int(not count or bool(failed))


class PublicWords(unittest.TestCase):
    def test_both_languages_and_escapes(self):
        for word in ("Thesis", "THESIS’s", "پایان‌نامه", "پایان&zwnj;نامه", "thes&#105;s"):
            self.assertTrue(violation(f"<p>{word}</p>"))
            self.assertTrue(violation(json.dumps({"title": word})))
        self.assertFalse(violation("hypothesis, synthesis, antithesis"))

    def test_mixed_index(self):
        for phrase in ALLOWLIST:
            self.assertFalse(violation(phrase))
            self.assertTrue(violation(phrase + " / WLF thesis"))
        self.assertEqual(scan([("en/x.html", "study"), ("fa/y.json", '"پایان‌نامه"'),
                               ("myst.search.json", '"A thesis"')]),
                         (3, ["fa/y.json", "myst.search.json"]))

    def test_dates(self):
        self.assertTrue(violation("The 2023 WLF study"))
        self.assertTrue(violation("initial study (2023)"))
        self.assertFalse(violation("The study uses data collected from 2022 to 2023."))

    def test_history_keeps_data_years(self):
        from study_words import graph_history, public_subject
        original = "WLF thesis uses data through April 2023"
        self.assertEqual(public_subject(original), "WLF study uses data through April 2023")
        self.assertFalse(violation(public_subject("the 2023 thesis")))
        graph = [{"id": "osos/I-054", "title": original},
                 {"id": "claim/wlf-slogan-spread", "note": "The 2023 master's thesis"},
                 {"id": "other", "summary": ALLOWLIST[0]}]
        clean = graph_history(graph)
        self.assertFalse(violation(json.dumps(clean)))
        self.assertEqual(clean[-1]["summary"], ALLOWLIST[0])
        self.assertIn("April 2023", clean[0]["title"])

    def test_public_boundary(self):
        from public_appendices import public_chapter

        def lines():
            yield "## Appendix C: Methods\n"
            yield "## Appendix D: Withheld\n"
            self.fail("read beyond the boundary")

        self.assertEqual(public_chapter(lines()), "## Appendix C: Methods\n")
        with self.assertRaises(ValueError):
            public_chapter(["## Appendices"])

    def test_quoted_words_stay_in_source_only(self):
        import discussions
        from unittest.mock import patch
        step = dict(type="message", quote="The study", said_in_full="The thesis")
        source = {"discussions": [{"steps": [step]}]}
        public = discussions.public_trail(source)
        self.assertNotIn("said_in_full", public["discussions"][0]["steps"][0])
        self.assertEqual(step["said_in_full"], "The thesis")
        log = "**2026-01-01T01:02:03**\n\n> Keep the original\n> thesis\n"
        with patch.object(discussions, "read", return_value=log):
            self.assertNotIn("Keep the original", discussions.public_log())
            self.assertFalse(violation(discussions.log_page()))


if __name__ == "__main__":
    if len(sys.argv) == 2 and not sys.argv[1].startswith("-"):
        # Final build gate, after search, top bar and snapshot injection.
        from build_hooks import internal_links
        root = Path(sys.argv[1])
        from test_brand import scan as brand_scan
        labels = brand_scan(root, labels_only=True)
        for route, _ in labels:
            print(route)
        sys.exit(check_build(root) or bool(labels) or internal_links.check_build(root))
    dist = Path(os.environ.get("OSOS_DIST", ROOT / "site/_build/staging/html"))
    if os.environ.get("OSOS_DIST") or dist.exists():
        if check_build(dist):
            sys.exit(1)
    unittest.main()
