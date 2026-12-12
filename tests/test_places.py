"""Who decides is data (docs/DESIGN-2026-12-12-CONTRIBUTE.md section 8, ticket W11). Run: python3 -m unittest tests.test_places"""
import copy, os, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import ideas  # noqa: E402

REAL = ideas.load


def build(change=None):
    def load(p):
        d = REAL(p)
        if p == "site/map/places.yml" and change:
            d = copy.deepcopy(d); change(d)
        return d
    ideas.load = load
    try:
        errs = []
        data = ideas.Graph(errs).build()
        return data, errs
    finally:
        ideas.load = REAL


class T(unittest.TestCase):
    def test_every_decision_says_who_decides(self):
        data, errs = build()
        self.assertEqual(errs, [])
        dec = [n for n in data["nodes"] if n["kind"] == "decision"]
        self.assertTrue(dec)
        for n in dec:
            self.assertEqual(n["decider"]["line"], "Decided by: the OSOS steward, for now", n["id"])
            self.assertEqual(n["decider"]["link"], "osos/I-051")

    def test_role_change_changes_every_line_and_old_decisions_keep_theirs(self):
        def go_consent(d):
            d["places"][0]["decides"].update(role="consent", since="2026-12-12")
            d["places"][0]["before"][0]["role"] = "steward"
        data, errs = build(go_consent)
        self.assertEqual(errs, [])
        N = {n["id"]: n for n in data["nodes"]}
        self.assertTrue(N["osos/D-040"]["decider"]["line"].startswith("Decided by consent"))           # made under the new rule (2026-12-12)
        self.assertEqual(N["osos/D-001"]["decider"]["line"], "Decided by: the OSOS steward, for now")  # made on 2026-12-09, under the period before
        self.assertEqual(N["osos/D-001"]["decider"]["role"], "steward")

    def test_place_without_rule_fails(self):
        _, errs = build(lambda d: d["places"][0]["decides"].pop("rule"))
        self.assertTrue(any("decides.rule" in e for e in errs))


if __name__ == "__main__":
    unittest.main()
