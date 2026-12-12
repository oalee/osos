"""A link waits for its keeper until answered (docs/DESIGN-2026-12-12-CONTRIBUTE.md 5.2, ticket W6). Run: python3 -m unittest tests.test_waiting"""
import os, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import ideas  # noqa: E402

REAL = ideas.load


def build(rows, link_answers=None):
    def load(p):
        d = REAL(p)
        if p == "site/map/contributions.yml":
            return {"records": rows, "link_answers": link_answers or []}
        return d
    ideas.load = load
    try:
        errs = []
        return ideas.Graph(errs).build(), errs
    finally:
        ideas.load = REAL


def idea(i, answer=None):
    r = {"id": i, "kind": "idea", "title": "A reader's idea " + i, "text": "x", "by": "Quiet Heron 4821", "date": "2026-11-20", "parent": "osos/I-012", "link": "builds-on", "area": "participation"}
    if answer:
        r["answer"] = answer
    return r


class T(unittest.TestCase):
    def test_states(self):
        data, errs = build([idea("o-1"), idea("o-2", {"state": "linked", "date": "2026-12-02"}), idea("o-3", {"state": "not-linked", "reason": "no fit", "date": "2026-12-02"})])
        self.assertEqual(errs, [])
        w = data["waiting_links"]
        self.assertEqual(w["osos/I-012|open/o-1"]["state"], "proposed")
        self.assertTrue(w["osos/I-012|open/o-1"]["overdue"])              # sent on 20 Nov: past the 14 days, the steward may answer
        self.assertNotIn("osos/I-012|open/o-2", w)                         # Linked: solid
        self.assertEqual(w["osos/I-012|open/o-3"]["reason"], "no fit")
        self.assertTrue(any(e[:2] == ["osos/I-012", "led-to"] and e[2] == "open/o-3" for e in data["edges"]))   # the edge stays; the page folds it

    def test_same_person_is_never_waiting(self):
        data, _ = build([])
        self.assertEqual(data["waiting_links"], {})

    def test_answer_by_a_pen_on_a_link_of_the_graph(self):
        data, _ = build([idea("o-9")], [{"parent": "osos/I-012", "child": "open/o-9", "state": "linked", "by": "x", "date": "2026-12-03", "reason": ""}])
        self.assertNotIn("osos/I-012|open/o-9", data["waiting_links"])


if __name__ == "__main__":
    unittest.main()
