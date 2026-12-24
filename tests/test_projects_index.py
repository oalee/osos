"""The projects finder (tools/project_pages.py index): ten rows at any size, parts folded, states derived, page small."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import project_pages as pp


def row(i, parent=None, **k):
    r = {"s": f"p{i}", "t": f"Project {i}", "u": f"/en/projects/p{i}/", "st": "Idea", "p": parent, "d": f"2026-01-{i % 28 + 1:02d}",
         "k": "project", "a": None, "ar": None, "m": [], "tp": [], "n": [], "ok": False, "x": f"project {i}", "g": "One sentence.",
         "f": "research", "lead": False, "dl": [0, 0], "mo": {"s": None, "a": None, "f": 0}, "by": "A person", "src": f"/git/osos/p{i}"}
    r.update(k)
    return r


class T(unittest.TestCase):
    def test_states(self):
        it = lambda s: {"status": s}
        self.assertEqual(pp.state_of("idea", False, [], False), "Idea")
        self.assertEqual(pp.state_of("active", False, [], False), "In progress")
        self.assertEqual(pp.state_of("active", True, [it("ready"), it("planned")], False), "Ready to check")
        self.assertEqual(pp.state_of("active", True, [it("sent_back")], False), "Changes requested")
        self.assertEqual(pp.state_of("active", True, [it("approved"), it("building")], False), "In delivery, 1 of 2 approved")
        self.assertEqual(pp.state_of("done", True, [it("approved")], False), "Done")
        self.assertEqual(pp.state_of("paused", True, [], False), "Paused")

    def test_needs_reuse_counts(self):
        n = pp.needs_of("Ready to check", [{"status": "ready"}, {"status": "ready"}, {"status": "sent_back"}], True)
        self.assertEqual([x["t"] for x in n], ["2 ready to test", "1 change requested", "your view"])
        self.assertEqual(pp.needs_of("Idea", [], False), [])

    def test_scale_group_rule_small_page(self):
        rows = [row(i, f="research" if i % 2 else "platform") for i in range(2000)] + [row(5000 + i, parent="p1") for i in range(9)]
        for group in pp.GROUPS:
            html = pp.index_page(rows, None, group, "", "en", {})
            self.assertLessEqual(html.count('<li class="pcard"'), 2 * pp.CAP + 8 * 2, group)   # a group shows CAP cards; the rest is found by search
            self.assertLess(len(html.encode()), 150_000, group)

    def test_parts_inside_parent_not_cards(self):
        rows = [row(1, d="2026-02-01")] + [row(10 + i, parent="p1") for i in range(9)] + [row(2)]
        html = pp.index_page(rows, None, "kind", "", "en", {})
        self.assertIn("9 parts", html)
        self.assertEqual(html.count('class="pcard pcard-s"'), 9)
        self.assertNotIn('<li class="pcard" data-x="project 10', html)   # a part has no card of its own in a group
        self.assertEqual(html.count("Source</a>"), 2 + 0)               # one Source on each top-level card

    def test_no_count_no_id_on_page(self):
        rows = [row(i) for i in range(30)]
        html = pp.index_page(rows, None, "kind", "", "en", {})
        import re
        self.assertIsNone(re.search(r"\b\d+ projects?\b", html))
        self.assertIsNone(re.search(r"\b(?:I|F|D|P|Q|U|FL|A)-\d{2,3}\b", html))
        self.assertNotIn("problem not written yet", html.lower().replace("problem not written yet", "") )

    def test_needs_filter_and_problem_groups(self):
        rows = [row(1, n=[{"k": "funding", "t": "funding"}]), row(2, ar="problem/x", a="A problem"), row(3)]
        html = pp.index_page(rows, None, "kind", "funding", "en", {})
        self.assertIn("Project 1", html); self.assertNotIn("Project 2", html)
        html = pp.index_page(rows, None, "problem", "", "en", {"problem/x": "A problem"})
        self.assertIn('<a href="/en/problems/x/">A problem</a>', html)
        self.assertIn("Problem not written yet", html)   # the gap shows

    def test_problem_page_uses_the_same_card(self):
        import problems
        from unittest.mock import patch
        ds = [d for _, d in problems.problems()]
        d = next(d for d in ds if d.get("case") and d.get("proposals"))
        rows = [row(1, s=d["case"], ar="problem/" + d["id"], a="A problem"), row(2)]
        with patch.object(problems, "messages", return_value=[]):
            h = problems.page(d, *problems.graph(), rows, ds)
        results = h.split('id="results"', 1)[1]
        self.assertIn(pp.card_html(rows[0], pp.STR["en"]), results)
        self.assertNotIn("Project 2", results)
        self.assertIn(f'href="/en/problems/{d["id"]}/"', results)
        for proposal in d["proposals"]:
            self.assertIn(f'href="/en/{proposal["slug"]}/"', h)

    def test_farsi_mirrors(self):
        html = pp.index_page([row(1)], None, "kind", "", "fa", {})
        self.assertIn('<html lang="fa" dir="rtl">', html)
        self.assertNotIn("Find a project", html)

    def test_track_reads_without_colour(self):
        h = pp.track_html("In progress, 1 of 2 approved", pp.STR["en"])
        self.assertEqual(h.count("<li"), 5); self.assertIn('class="now"', h); self.assertIn("In progress", h)
        self.assertIn("paused", pp.track_html("Paused", pp.STR["en"]))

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

    def test_groups_from_data(self):
        rows, ptitle, _ = pp.build_rows()
        html = pp.index_page(rows, pp.lead_card(rows), "kind", "", "en", ptitle)
        gs = pp.view_groups()
        self.assertTrue(gs)
        self.assertEqual(html.count('class="pgrp pgroup"'), len(gs))
        for gr in gs:
            self.assertIn(f'id="pg-{gr["id"]}"', html)
        self.assertIn("9 case studies", html)
        self.assertIn(">fork<", html)
        fa = pp.index_page(rows, pp.lead_card(rows, "fa"), "kind", "", "fa", ptitle)
        self.assertIn(f"پلتفرم {pp.brand.FA}", fa)
        by = {r["s"]: r for r in rows}
        self.assertEqual(by["localization-farsi"]["p"], "video-explanations")
        # the filter views still render
        self.assertIn("pl-steps", pp.index_page(rows, pp.lead_card(rows), "problem", "", "en", ptitle))
        self.assertIn("pgroup", pp.index_page(rows, pp.lead_card(rows), "kind", "check", "en", ptitle))

    def test_part_of_line(self):
        gr = [{"main": "a", "parts": [("c", None)]}]
        self.assertTrue(pp.main_of("c", gr))
        self.assertIsNone(pp.main_of("a", gr))
        self.assertTrue(pp.main_of("b", gr, {"b": "a"}))

    def test_no_hand_typed_instances(self):
        src = open(pp.__file__, encoding="utf-8").read().split("# ---- the finder")[1]
        for bad in ("taiwan", "wlf", "video-explanations", "propaganda"):
            self.assertNotIn(bad, src)


if __name__ == "__main__":
    unittest.main()
