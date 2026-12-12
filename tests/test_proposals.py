"""tools/proposals.py: the check, the drawn pages, and the numbers (docs/DESIGN-2026-12-12-CONTRIBUTE.md W9). Run: python3 -m unittest tests.test_proposals"""
import copy, os, re, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import proposals  # noqa: E402

SLUG = "digital-democracy-iran"
NUM = re.compile(r"\d[\d,.]*\d|\d")


def numbers(text):
    text = re.sub(r"\(https?://[^)]*\)|https?://\S+|\]\([^)]*\)|\(\.\./[^)]*\)|\(digital-democracy[^)]*\)|`[^`]*`|\[@[^\]]*\]", " ", text)   # links and citation keys carry digits that are not figures
    text = re.sub(r"^---.*?---", "", text, flags=re.S)
    return set(NUM.findall(text))


class T(unittest.TestCase):
    def setUp(self):
        self.p = proposals.load_all()[SLUG]

    def test_record_passes(self):
        self.assertEqual(proposals.check(SLUG, self.p), [])

    def test_check_fails(self):
        for edit, word in ((lambda p: p["answers"].update(idea=None), "answers.idea"),
                           (lambda p: p["deliverables"][0].pop("criterion"), "criterion"),
                           (lambda p: p["cost"]["money"][0].update(source=""), "no source"),
                           (lambda p: p["safety"].pop("needed"), "safety.needed"),
                           (lambda p: p.update(opened="2026-12-20"), "Draft")):
            q = copy.deepcopy(self.p); edit(q)
            self.assertTrue(any(word in e for e in proposals.check(SLUG, q)), word)

    def test_pages_are_what_is_on_disk(self):
        for name, text in proposals.pages(SLUG, self.p).items():
            self.assertEqual(open(os.path.join(proposals.DIR, name), encoding="utf-8").read(), text, name)

    def test_numbers_are_the_old_pages_numbers(self):
        for name, text in proposals.pages(SLUG, self.p).items():
            old = open(os.path.join(ROOT, "tests", "fixtures", "proposals", name + ".orig"), encoding="utf-8").read()
            self.assertEqual(numbers(text), numbers(old), name)

    def test_unestimated_shown_beside_total(self):
        o = proposals.pages(SLUG, self.p)[SLUG + ".md"]
        self.assertIn("security review, ethics review and researcher time not estimated", o)
        self.assertEqual(proposals.total_line(proposals.totals(self.p["cost"]), 0), "€1,270 + $1,200")

    def test_total_must_match_rows(self):
        q = copy.deepcopy(self.p); q["cost"]["money"][0]["low"] = 55
        self.assertTrue(any("rows give" in e for e in proposals.check(SLUG, q)))


if __name__ == "__main__":
    unittest.main()
