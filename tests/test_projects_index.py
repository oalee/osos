"""The projects finder (tools/project_pages.py index): ten rows at any size, parts folded, states derived, page small."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import project_pages as pp


def row(i, parent=None, **k):
    r = {"s": f"p{i}", "t": f"Project {i}", "u": f"/en/projects/p{i}/", "st": "Idea", "p": parent, "d": f"2026-01-{i % 28 + 1:02d}",
         "k": "project", "a": None, "ar": None, "m": [], "tp": [], "n": [], "ok": False, "x": f"project {i}"}
    r.update(k)
    return r


class T(unittest.TestCase):
    def test_states(self):
        it = lambda s: {"status": s}
        self.assertEqual(pp.state_of("active", False, [], False), "Idea")
        self.assertEqual(pp.state_of("active", True, [], False), "Proposal")
        self.assertEqual(pp.state_of("active", True, [it("ready"), it("planned")], False), "Ready to check")
        self.assertEqual(pp.state_of("active", True, [it("sent_back")], False), "Changes requested")
        self.assertEqual(pp.state_of("active", True, [it("approved"), it("building")], False), "In delivery, 1 of 2 approved")
        self.assertEqual(pp.state_of("done", True, [it("approved")], False), "Done")
        self.assertEqual(pp.state_of("paused", True, [], False), "Paused")

    def test_needs_reuse_counts(self):
        n = pp.needs_of("Ready to check", [{"status": "ready"}, {"status": "ready"}, {"status": "sent_back"}], True)
        self.assertEqual([x["t"] for x in n], ["2 ready to test", "1 change requested", "your view"])
        self.assertEqual(pp.needs_of("Idea", [], False), [])

    def test_scale_ten_rows_small_page(self):
        rows = [row(i) for i in range(2000)] + [row(5000 + i, parent="p1") for i in range(9)]
        html = pp.index_page(rows, [], [])
        self.assertEqual(html.count('<li class="pr">'), pp.PAGE + 0)
        self.assertLess(len(html.encode()), 100_000)

    def test_parts_folded_and_not_rows(self):
        rows = [row(1, d="2026-02-01")] + [row(10 + i, parent="p1") for i in range(9)] + [row(2)]
        top, kids = pp.default_rows(rows)
        self.assertEqual([r["s"] for r in top][0], "p1")
        self.assertEqual(len(kids["p1"]), 9)
        html = pp.index_page(rows, [], [])
        self.assertIn("9 parts", html)
        self.assertNotIn('class="pr"><a class="pt" href="/en/projects/p10/"', html)   # a part has no row of its own
        self.assertIn("problem not written yet", html)

    def test_view_fields_one_lead_and_families(self):
        rows, _, _ = pp.build_rows()
        self.assertLessEqual(sum(1 for r in rows if r["lead"]), 1)
        for r in rows:
            if r["k"] == "project" and not r["p"]:
                self.assertIn(r["f"], pp.FAMILIES, r["s"])
            if r["k"] == "project" and r["p"]:
                self.assertIn(r["f"], (None,) + pp.FAMILIES)
            if r["k"] == "project":
                self.assertEqual(set(r["mo"]), {"s", "a", "f"})
        lead = pp.lead_card(rows)
        self.assertTrue(lead and lead["title"] and lead["figure"] and lead["data"])
        self.assertNotIn("1,006", str(lead))   # round numbers only on the lead card

    def test_no_hand_typed_instances(self):
        src = open(pp.__file__, encoding="utf-8").read().split("# ---- the finder")[1]
        for bad in ("taiwan", "wlf", "video-explanations", "propaganda"):
            self.assertNotIn(bad, src)


if __name__ == "__main__":
    unittest.main()
