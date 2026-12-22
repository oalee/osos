"""Reader-facing English. Run offline with python3 -B tests/test_copy_pass.py."""
import ast
import json
from pathlib import Path
import re
import sys
import unittest
from unittest.mock import patch

from bs4 import BeautifulSoup
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import about_page
import contribute_page
import how_page
import landing_home
import vision_page

# Check displayed words, leaving route names, templates and workflow keys alone.
INTERNAL = re.compile(
    r"(?i)\b(?:stewards?|merg(?:e[ds]?|ing)|commits?|slugs?|fixtures?|intake|held|change requests?)\b"
    r"|/(?:home|tmp|var/lib)/|file://|\b[A-Z]+-\d{3}\b"
)


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


class ReaderWords(unittest.TestCase):
    def test_public_pages(self):
        cfg = yaml.safe_load(read("site/landing.yml"))
        home = dict(cfg["home"], provenance=cfg["home_provenance"], _langs=["en"])
        with patch.object(about_page.field, "profile_name", return_value="Robin"):
            pages = {
                "about": about_page.page(yaml.safe_load(read("site/about.yml"))["en"], "en"),
                "home": landing_home.page(home, "en", "<video></video>", None, None),
                "how": how_page.page(how_page.config(), "en"),
                "vision": vision_page.page(vision_page.config(), "en"),
                "contribute": contribute_page.page(contribute_page.read("contribute.yml"), "en", 7, True, True),
            }
        for name, html in pages.items():
            with self.subTest(page=name):
                doc = BeautifulSoup(html, "html.parser")
                self.assertEqual(doc.html["lang"], "en")
                for text in doc.stripped_strings:
                    self.assertNotRegex(text, INTERNAL)
                if name in {"home", "how", "contribute"}:
                    text = doc.get_text(" ", strip=True)
                    self.assertIn("private copy", text)
                    self.assertIn("send a proposal", text.lower())
                    self.assertNotRegex(text, r"(?i)invitation[^.!?]{0,40}private copy|private copy requires an invitation")

    def test_first_look_precedes_the_author_decision(self):
        cfg = contribute_page.read("contribute.yml")
        with patch.dict("os.environ", OSOS_SIGNUP="open"):
            page = BeautifulSoup(contribute_page.page(cfg, "en", 7, True, True), "html.parser")
        self.assertRegex(page.header.get_text(" ", strip=True),
                         r"private copy.*send a proposal.*moderator takes a first look.*author decides")
        study = page.select_one("[data-paper=wlf-propaganda]")
        self.assertIn("not open for contributions", study.text)
        self.assertNotRegex(study.text, r"(?i)thesis|\b(?:19|20)\d\d\b")
        self.assertFalse(study.select("form, [data-copy], [href*='/edit/']"))

    def test_saving_a_copy_is_separate_from_sending(self):
        words = json.loads(read("editor/writer.yml"))["en"]
        self.assertIn("saved, not sent", words["saved"])
        self.assertIn("copy", words["copyOnly"])
        statuses = json.loads(read("editor/decision.json"))["status"]
        self.assertEqual(statuses["held"], "Held for a first look")
        self.assertEqual(statuses["open"], "Sent, waiting")
        self.assertIn("spec.status.held", read("editor/src/inbox.mjs"))
        self.assertIn("decision.status.open", read("editor/src/main.js"))
        for label in words.values():
            self.assertNotRegex(label, INTERNAL)

    def test_account_and_editor_labels(self):
        for name in ("account_ui", "proposal_page", "public_copies", "for_you", "project_start"):
            for node in ast.walk(ast.parse(read(f"editor/{name}.py"))):
                if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                        and node.func.id == "t" and node.args and isinstance(node.args[0], ast.Constant)):
                    with self.subTest(module=name, line=node.lineno):
                        self.assertNotRegex(node.args[0].value, INTERNAL)
        for file in (ROOT / "editor/src").glob("*js"):
            for _, label in re.findall(r"""\bui\((['"])((?:\\.|(?!\1).)*)\1\)""", file.read_text()):
                self.assertNotRegex(label, INTERNAL)


if __name__ == "__main__":
    unittest.main()
