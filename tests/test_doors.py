"""tools/doors.py blind-review check and the doors build hook (BUGHUNT-01 items 6 and 10). AI draft, not reviewed by a person.
Run: python3 -m unittest tests.test_doors"""
import os, subprocess, sys, unittest
from unittest import mock

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import doors  # noqa: E402

NAME = "علی رضایی"   # an invented Persian display name


def entry(goal):
    return {"blind": True, "goal": goal, "doors": [{"id": i, "state": "grey", "reason": "blind review"} for i, _ in doors.DOORS]}


class Navigation(unittest.TestCase):
    def test_paper_routes(self):
        with open(os.path.join(ROOT, "site/map/views.yml"), encoding="utf-8") as source:
            nav = yaml.safe_load(source)["doors"]
        self.assertEqual([d["id"] for d in nav], ["learn", "problems", "research", "people", "about"])
        self.assertEqual((nav[2]["label"], nav[2]["label_fa"], nav[2]["target"]), ("Research", "پژوهش", "/en/projects/"))
        for path in ("papers/", "papers/example/versions/", "wlf-paper/", "osos-paper/", "projects/", "questions/", "ideas/", "ideas/entry/example/", "problems/"):
            matches = [d["id"] for d in nav if ("/en/" + path).startswith(tuple(d["match"]))]
            self.assertEqual(matches, ["problems" if path.startswith(("ideas/", "problems/")) else "research"])


class Blind(unittest.TestCase):
    def run_check(self, goal):
        graph = {"projects": [{"slug": "x"}]}
        data = {"projects": {"x": entry(goal)}, "index": {}}
        def jl(p, default=None):
            return {"people": [{"display_name": NAME}]} if p.endswith("people.json") else default
        with mock.patch.object(doors, "load", return_value=graph), mock.patch.object(doors, "jload", side_effect=jl):
            return doors.check("/nonexistent", data)

    def test_persian_name_in_a_blind_project_is_caught(self):
        errs = self.run_check("Written with " + NAME + " in mind")
        self.assertTrue(any("blind but doors.json names" in e for e in errs), errs)

    def test_clean_blind_project_passes(self):
        self.assertEqual(self.run_check("A plain goal"), [])


class Hook(unittest.TestCase):
    def test_hook_does_not_swallow_the_doors_failure(self):
        src = open(os.path.join(ROOT, "tools/build_hooks/zz-doors.sh"), encoding="utf-8").read()
        self.assertNotRegex(src, r"doors\.py[^\n]*\|\|")
        self.assertNotRegex(src, r"inject_doors\.py[^\n]*\|\|")
        self.assertIn("set -e", src)

    def test_failing_check_makes_the_hook_exit_nonzero(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            p = subprocess.run(["sh", os.path.join(ROOT, "tools/build_hooks/zz-doors.sh")], env={**os.environ, "ROOT": ROOT, "DIST": d},
                               capture_output=True, text=True)
            self.assertNotEqual(p.returncode, 0)   # empty build: the check fails first, nothing after it runs
            self.assertIn("doors check: FAILED", p.stdout)


if __name__ == "__main__":
    unittest.main()
