"""Offline v2 projection checks. For actual PostgreSQL and HTTP run core/tests/benchmark.py --postgres."""
import csv
from io import StringIO
import json
from pathlib import Path
import re
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import v2_import as v2


class Import(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = v2.snapshot()
        cls.cards = {r["id"]: r for r in cls.data["items"]}
        cls.people = {r["id"]: r for r in cls.data["people"]}

    def test_graph_and_per_kind(self):
        self.assertGreater(len(self.cards), 700)
        self.assertEqual(len(self.cards), len(self.data["items"]))
        self.assertEqual(self.cards["osos/I-003"]["level"], "world")
        self.assertEqual(self.cards["qa/what-is-osos"]["kind"], "question")
        problem = self.cards["problem/science-language"]
        self.assertEqual(problem["made_by"], "codex")
        self.assertNotIn("checked_by", problem)
        self.assertEqual([r["lang"] for r in problem["texts"]], ["en", "fa"])

    def test_references(self):
        seen = set()
        for edge in self.data["links"]:
            key = edge["source"], edge["relation"], edge["target"]
            self.assertNotIn(key, seen)
            seen.add(key)
            self.assertIn(edge["source"], self.cards)
            self.assertIn(edge["target"], self.cards)
            if edge["made_by"]:
                self.assertIn(edge["made_by"], self.people)
        self.assertIn(("project/osos", "works-on", "problem/ideas-get-lost"), seen)
        self.assertIn(("paper/open-science-civic-tech", "reports-on", "project/open-science-civic-tech"), seen)
        self.assertTrue(any(e["state"] == "proposed" and e["relation"] == "addresses"
                            and e["made_by"] == "claude" for e in self.data["links"]))

    def test_scope_and_people(self):
        self.assertNotRegex(json.dumps(self.data, ensure_ascii=False), r"(?i)wlf|woman life freedom|Q-022|/home/")
        self.assertEqual(self.people["maintainer"]["kind"], "human")
        self.assertEqual(self.people["codex"]["kind"], "ai")
        self.assertFalse(any(c["kind"] in ("issue", "person") for c in self.cards.values()))
        for person in self.people.values():
            self.assertEqual(set(person), {"id", "kind", "display_name", "model"})

    def test_tags_are_peeled_only_for_allowed_papers(self):
        with patch.object(v2.subprocess, "check_output", side_effect=[
            "paper/sample/v1\npaper/sample/v2-rc\npaper/else/v3\n", "a" * 40 + "\n"
        ]) as git, patch.object(Path, "exists", return_value=True):
            self.assertEqual(list(v2.versions(ROOT, "sample")), [
                dict(paper_id="paper/sample", tag="paper/sample/v1", git_commit="a"*40)])
            self.assertEqual(git.call_args.args[0][-1], "refs/tags/paper/sample/v1^{commit}")
        for version in self.data["versions"]:
            self.assertIn(version["paper_id"], self.cards)
            self.assertRegex(version["git_commit"], "^[a-f0-9]{40}$")

    def test_local_drafts_fail_closed(self):
        for dirty, extra in [(1, b""), (0, b"site/people/ignored.yml")]:
            with patch.object(v2.subprocess, "run") as diff, patch.object(
                    v2.subprocess, "check_output", return_value=extra):
                diff.return_value.returncode = dirty
                with self.assertRaises(ValueError):
                    v2.check_sources(ROOT)

    def test_bad_rows(self):
        for hidden in [dict(private=True), dict(public=False), dict(blind=True), dict(visibility="team"),
                       dict(hidden=True), dict(listed=False), dict(former=True), dict(test=True),
                       dict(state="held"), dict(status="draft"), dict(audience="internal"),
                       dict(title="Contact someone@example.org"), dict(title="/home/test/notes"),
                       dict(project="wlf-propaganda")]:
            row = {"title": "test", **hidden}
            self.assertIsNone(v2.card("test", "problem", row, {}))
        self.assertEqual(v2.credit({"made_by":"unknown","checked_by":"codex"}, self.people), {})

    def test_withdrawal_and_link_privacy(self):
        original = v2.PublicLoader.yml
        def overlay(loader, name):
            doc = original(loader, name)
            if name == "site/map/graph.yml":
                next(p for p in doc["projects"] if p["slug"] == "open-science-civic-tech")["private"] = True
                doc["links"].append({"from":"osos/I-003", "type":"hidden-edge", "to":"osos/I-001",
                                     "visibility":"private"})
                next(r for r in doc["records"] if r["id"] == "I-003")["private"] = True
                doc["links"].append({"from":"osos/I-002", "type":"private-edge", "to":"osos/I-001",
                                     "private":True})
            return doc

        with patch.object(v2.PublicLoader, "yml", overlay):
            data = v2.snapshot()
        self.assertNotRegex(json.dumps(data), r'open-science-civic-tech|osos[./]I-003"|hidden-edge|private-edge')

    def test_copy_round_trip(self):
        data = {"items": [{"title": "a,'\\.\n\\quit\n\" فارسی"}]}
        out = StringIO()
        v2.emit(data, out)
        csv_line = out.getvalue().split("FORMAT csv);\n")[1].split("\n\\.\n")[0]
        self.assertEqual(json.loads(next(csv.reader([csv_line]))[0]), data)

    def test_repeatable(self):
        self.assertEqual(self.data, v2.snapshot())

    def test_rls_coverage(self):
        sql = (ROOT / "core/migrations/0001_core.sql").read_text()
        tables = set(re.findall(r'CREATE TABLE "?([a-z_]+)', sql))
        enabled = sql.split("FOREACH t IN ARRAY ARRAY[")[1].split("]")[0]
        self.assertEqual(tables, set(re.findall("'([a-z_]+)'", enabled)))
        self.assertEqual(len(tables), 17)


if __name__ == "__main__":
    unittest.main()
