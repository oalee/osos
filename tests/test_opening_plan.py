"""Offline inventory check. Read declarations without loading editor services."""
import ast
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]


def declared(path, name):
    tree = ast.parse((ROOT / path).read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == name for target in node.targets
        ):
            return set(ast.literal_eval(node.value))
    raise AssertionError(f"Missing declaration {name} in {path}")


class OpeningPlan(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        doc = (ROOT / "docs/design/opening-plan.md").read_text(encoding="utf-8")
        cls.rows = dict(re.findall(r"^\| `([\w.]+)` \| ([^|\n]+?) \|", doc, re.M))

    def test_editor_switches(self):
        config = json.loads((ROOT / "editor/config.json").read_text(encoding="utf-8"))
        switches = dict(config["features"])
        switches["proposals.wlf_text"] = config["proposals"]["wlf_text"]
        expected = set(switches) | declared("editor/features.py", "NAMES") | {"signup", "join"}
        self.assertEqual(expected - self.rows.keys(), set(), "Missing editor rows")
        self.assertEqual(self.rows["signup"], config["signup"])
        for name, value in switches.items():
            with self.subTest(switch=name):
                self.assertIn("on" if value else "off", self.rows[name].split(", "))

    def test_note_kinds(self):
        kinds = declared("say/notes.py", "KINDS") | {"ask", "check", "reproduce", "code"}
        self.assertEqual(kinds - self.rows.keys(), set(), "Missing note rows")


if __name__ == "__main__":
    unittest.main()
