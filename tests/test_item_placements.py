"""Offline placement and report checks. Run python3 -B tests/test_item_placements.py."""
import copy
import io
import json
from pathlib import Path
import sys
import unittest
from contextlib import redirect_stdout
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import idea_links
import idea_map as im
import ideas
import problems


class Placements(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.graph = im.load_graph()
        cls.qa = im.load_qa()
        errors = []
        cls.items = im.placement_graph(cls.graph, errors, cls.qa[0])
        if errors:
            raise AssertionError(errors)

    def errors(self, changes):
        items = dict(self.items)
        for key, fields in changes.items():
            items[key] = dict(items[key], **fields)
        errors = []
        im.check_placements(items, errors, problems.LEVELS)
        return "\n".join(errors)

    def test_existing_branches_and_fixed_roots(self):
        items = self.items
        roots = {key for key, r in items.items() if r["kind"] == "problem"
                 and r["level"] == "open-science" and "parent" not in r}
        self.assertEqual(roots, {"problem/" + slug for slug in problems.ROOTS})
        for key in ("problem/propaganda", "problem/taking-part-between-elections"):
            self.assertNotIn("parent", items[key])
        self.assertEqual(items["problem/truth-about-iran-online"]["parent"], "problem/propaganda")
        self.assertEqual(items["osos/I-073"]["kind"], "idea")
        self.assertIn("problem/science-hard-to-understand", items["osos/I-073"]["addresses"])
        self.assertEqual(items["osos/I-073"]["parent"], "osos/I-016")
        self.assertEqual(items["osos/Q-006"]["parent"], "osos/Q-007")
        self.assertEqual(items["qa/how-is-osos-reviewed"]["parent"], "osos/Q-011")
        self.assertEqual(items["collaborative-editor"]["parent"], "osos")
        self.assertTrue(all("qa/" + q in items for q in self.qa[0]))
        self.assertTrue(all(p["slug"] in items for p in self.graph["projects"]))
        for r in self.graph["records"]:
            if r["kind"] in ("idea", "question"):
                self.assertIn(r["scope"] + "/" + r["id"], items)

    def test_cross_kind_routes(self):
        items = self.items
        self.assertEqual(items["paper/wlf-propaganda"]["reports_on"], ["wlf-propaganda"])
        self.assertEqual(items["wlf-propaganda/P-001"]["serves"], ["problem/propaganda"])
        self.assertIn("problem/science-hard-to-check", items["wlf-propaganda"]["works_on"])
        self.assertIn("problem/propaganda", items["wlf-propaganda"]["works_on"])
        self.assertIn("paper/osos", items["qa/what-is-osos"]["asked_about"])

    def test_questions_from_the_item_index(self):
        items = self.items
        self.assertEqual(set(items["research/civic-technology"]["asked_about"]),
                         {"paper/osos", "paper/open-science-civic-tech"})
        for project in ("osos", "open-science-civic-tech"):
            q = items["reader/paper/" + project + "/civic-technology"]
            self.assertEqual(q["parent"], "research/civic-technology")
            self.assertEqual(q["asked_about"], ["paper/" + project])
        for key in ("case/taiwan-digital-democracy", "proposal/digital-democracy-iran/RQ1",
                    "proposal/wlf-research-methodology/2", "reader/faq/contribute"):
            self.assertEqual(items[items[key]["parent"]]["kind"], "question")

    def test_kind_and_qa_mismatch_fail_in_both_source_readers(self):
        graph = copy.deepcopy(self.graph)
        graph["projects"][0]["kind"] = "idea"
        next(r for r in graph["records"] if r["id"] == "I-050")["kind"] = "question"
        graph["question_placements"].pop()
        errors = im.check(graph, im.load_decisions(), self.qa)
        for message in ("kind must be project", "kind must be idea", "missing question placement"):
            self.assertTrue(any(message in e for e in errors), errors)
        load = ideas.load
        with mock.patch.object(ideas, "load", lambda p: graph if p == "site/map/graph.yml" else load(p)):
            errors = []
            ideas.Graph(errors).build()
        self.assertTrue(any("kind must be idea" in e for e in errors))

    def test_single_wider_item_of_same_kind(self):
        for key in ("osos/I-073", "osos/Q-011", "qa/what-is-osos", "qa"):
            for parent in (["osos/I-016", "osos/I-017"], None, 1, {}, "area/science",
                           "topic/science", "missing", "problem/science-hard-to-check", key):
                with self.subTest(key=key, parent=parent):
                    self.assertIn("parent", self.errors({key: dict(parent=parent)}))
        self.assertIn("existing question", self.errors({"osos/Q-011": dict(parent="osos/I-005")}))

    def test_level_and_project_checks(self):
        for key in ("osos/I-073", "osos/Q-011", "osos"):
            for level in ("platform", 3, None, []):
                self.assertIn("level", self.errors({key: dict(level=level)}))
        self.assertIn("existing project", self.errors({"osos/I-073": dict(level="project")}))
        self.assertIn("existing project", self.errors({"osos/Q-011": dict(project="osos/I-073")}))
        self.assertIn("unexpected project", self.errors({"osos/I-073": dict(project="osos")}))
        self.assertIn("nested_in", self.errors({"qa": dict(parent="video-explanations")}))
        self.assertIn("parent level", self.errors({"osos/I-073": dict(parent="osos/I-007")}))

    def test_invalid_typed_links(self):
        for key, field, target in (("osos/I-073", "addresses", "osos/Q-011"),
                                   ("problem/propaganda", "related", "problem/science-language"),
                                   ("problem/propaganda", "related", "problem/taking-part-between-elections"),
                                   ("problem/science-language", "related", "problem/science-hard-to-check"),
                                   ("osos/Q-011", "asked_about", "osos"),
                                   ("qa", "works_on", "paper/osos"),
                                   ("qa", "asked_about", "osos/I-005"),
                                   ("paper/osos", "reports_on", "missing"),
                                   ("wlf-propaganda/P-001", "serves", "problem/ideas-get-lost")):
            with self.subTest(key=key, field=field):
                self.assertIn(field, self.errors({key: {field: [target]}}))

    def test_parent_cycle_even_with_valid_typed_links(self):
        for first, second in (("osos/I-016", "osos/I-073"), ("osos/Q-007", "osos/Q-006"),
                              ("qa/what-is-osos", "osos/Q-011"), ("osos", "qa")):
            self.assertIn("parent cycle", self.errors({first: dict(parent=second)}))

    def test_deep_tree_and_loose_branch(self):
        items = {str(i): dict(kind="idea", level="world", parent=str(i+1)) for i in range(5000)}
        items["5000"] = dict(kind="idea", level="world", addresses=["problem/wide"])
        items["problem/wide"] = dict(kind="problem", level="world")
        items["loose"] = dict(kind="idea", level="world", area="science", topics=["science"])
        items["follow"] = dict(kind="question", level="world", asked_about=["loose"])
        items["child"] = dict(kind="question", level="world", parent="follow")
        errors = []
        im.check_placements(items, errors, problems.LEVELS)
        self.assertEqual(errors, [])
        self.assertEqual([r["id"] for r in im.unplaced(items)], ["child", "follow", "loose"])
        items["loose"]["addresses"] = ["problem/wide"]
        self.assertEqual(im.unplaced(items), [])

    def test_rejected_link_overrides_draft(self):
        links = idea_links.load() + [dict(idea="I-066", problem="ideas-get-lost", state="rejected")]
        with mock.patch.object(idea_links, "load", return_value=links):
            errors = []
            items = im.placement_graph(self.graph, errors, self.qa[0])
        self.assertEqual(errors, [])
        self.assertNotIn("addresses", items["osos/I-066"])

    def test_project_membership_needs_an_anchored_project(self):
        items = {"child": dict(kind="idea", level="project", project="team"),
                 "team": dict(kind="project", level="world", works_on=["child"])}
        self.assertEqual(len(im.unplaced(items)), 2)
        items["wide"] = dict(kind="problem", level="world")
        items["team"]["works_on"].append("wide")
        self.assertEqual(im.unplaced(items), [])

    def test_report_is_read_only(self):
        for command, args in ((im.main, []), (ideas.main, [["--unplaced"]])):
            with mock.patch.object(sys, "argv", ["tool", "--unplaced"]), redirect_stdout(io.StringIO()) as out:
                command(*args)
            self.assertEqual(json.loads(out.getvalue()), im.unplaced(self.items))
            self.assertNotIn("/home/", out.getvalue())

    def test_switch_and_numeric_zoom(self):
        nodes, _ = im.build_model(self.graph, self.qa)
        before = copy.deepcopy(nodes)
        for value in (False, 1, "true", None):
            with mock.patch.object(Path, "read_text", return_value=json.dumps({"features": {"record_proposals": value}})):
                im.attach_placements(nodes, self.items)
            self.assertEqual(nodes, before)
        with mock.patch.object(Path, "read_text", return_value='{"features":{"record_proposals":true}}'):
            im.attach_placements(nodes, self.items)
        self.assertEqual(nodes["osos/I-073"]["placement"]["level"], "open-science")
        self.assertEqual(nodes["osos/I-073"]["placement"]["state"], "proposed")
        self.assertIn("asked-about", nodes["osos/Q-011"]["placement"])
        self.assertIn("works-on", nodes["osos"]["placement"])
        self.assertEqual(nodes["osos/I-073"]["level"], 3)
        self.assertEqual(nodes["osos"]["level"], 2)
        self.assertNotIn("placement", nodes["topic/science"])
        self.assertEqual(nodes.keys(), before.keys())


if __name__ == "__main__":
    unittest.main()
