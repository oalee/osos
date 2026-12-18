"""The first-visit pen-name card never shows a literal "null" line. AI draft, not reviewed by a person."""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "editor"))
import auth


class PenCard(unittest.TestCase):
    def test_empty_questions_are_none(self):
        for q in (None, "", "  ", "null", "None", " undefined "):
            self.assertIsNone(auth.clean_question(q), q)
        self.assertEqual(auth.clean_question(" Is  section 2 clear? "), "Is section 2 clear?")

    def test_card_hides_empty_question(self):
        src = (ROOT / "editor/src/main.js").read_text()
        self.assertIn("askText()", src)
        self.assertNotIn("S.me.question ?", src)
        self.assertRegex(src, r"/\^\(null\|none\|undefined\|nan\)\?\$/i")


if __name__ == "__main__":
    unittest.main()
