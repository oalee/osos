"""Tests of tools/life_strip.py, the data of the life strip (docs/SYSTEM-REDESIGN-2026-12-17.md slice 4). AI draft, not reviewed by a person."""
import os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import life_strip as ls  # noqa: E402


def graph():
    by = {x["id"]: x for x in [
        {"id": "person/a", "kind": "person", "title": "Pen Name", "file": "site/people/maintainer.yml"},
        {"id": "osos/I-1", "kind": "idea", "title": "Idea one", "stage": "underway", "history": [{"date": "2026-12-11", "text": "proposed"}, {"date": "2026-12-09", "text": "first"}],
         "answers_proposed": [{"problem": "p1", "why": "because", "state": "proposed", "problem_title": "Problem one"}]},
        {"id": "osos/I-2", "kind": "idea", "title": "Idea two", "history": [{"date": "2026-12-17", "text": "raised by AI (claude-x), not checked by a person"}]},
        {"id": "osos/I-0", "kind": "idea", "title": "Older idea"}, {"id": "osos/I-3", "kind": "idea", "title": "Later idea"},
        {"id": "osos/Q-1", "kind": "question", "title": "Open?", "stage": "open"}, {"id": "osos/Q-2", "kind": "question", "title": "Settled?", "stage": "decided"},
        {"id": "osos/D-1", "kind": "decision", "title": "Decision", "stage": "proposed"}, {"id": "feature/F-1", "kind": "feature", "title": "A feature"},
        {"id": "osos/E-1", "kind": "exploration", "title": "A trial", "stage": "built"}, {"id": "research/r", "kind": "research", "title": "Research note"},
    ]}
    edges = [["osos/I-1", "by", "person/a"], ["osos/I-0", "led-to", "osos/I-1"], ["osos/I-1", "led-to", "osos/I-3"], ["osos/I-1", "relates-to", "osos/Q-1"],
             ["osos/Q-2", "relates-to", "osos/I-1"], ["osos/D-1", "relates-to", "osos/I-1"], ["feature/F-1", "implements", "osos/I-1"],
             ["osos/E-1", "tested", "osos/I-1"], ["osos/I-1", "about", "research/r"]]
    return by, edges


class IdeaStrip(unittest.TestCase):
    def setUp(self):
        self.by, self.edges = graph()

    def steps(self, i):
        return {s["id"]: s for s in ls.idea_strip(self.by[i], self.by, self.edges)["steps"]}

    def test_four_steps_in_order(self):
        self.assertEqual([s["id"] for s in ls.idea_strip(self.by["osos/I-1"], self.by, self.edges)["steps"]], ["brought", "evidence", "doubted", "carried"])

    def test_brought_person_date_origin_and_proposed_problem(self):
        b = self.steps("osos/I-1")["brought"]["items"]
        self.assertEqual((b[0]["rel"], b[0]["title"], b[0]["date"], b[0]["href"]), ("raised_by", "Pen Name", "2026-12-09", "/{lang}/people/maintainer/"))
        self.assertEqual(b[1]["rel"], "came_from")
        p = b[2]
        self.assertEqual((p["rel"], p["title"], p["proposed"]), ("for_problem", "Problem one", True))

    def test_accepted_problem_link_is_not_marked_proposed(self):
        self.by["osos/I-1"]["answers_proposed"][0]["state"] = "accepted"
        p = self.steps("osos/I-1")["brought"]["items"][-1]
        self.assertNotIn("proposed", p)

    def test_rejected_problem_link_is_left_out(self):
        self.by["osos/I-1"]["answers_proposed"][0]["state"] = "rejected"
        self.assertEqual([i["rel"] for i in self.steps("osos/I-1")["brought"]["items"]], ["raised_by", "came_from"])

    def test_ai_raised_idea_says_so_and_names_the_model(self):
        b = self.steps("osos/I-2")["brought"]["items"][0]
        self.assertEqual((b["rel"], b["model"], b["date"]), ("raised_ai", "claude-x", "2026-12-17"))

    def test_explicit_ai_origin_beats_a_person_edge(self):   # BUGHUNT-01 item 12
        self.edges.append(["osos/I-2", "by", "person/a"])
        b = self.steps("osos/I-2")["brought"]["items"]
        self.assertEqual(b[0]["rel"], "raised_ai")
        self.assertNotIn("raised_by", [i["rel"] for i in b])

    def test_short_hard_cuts_one_long_word(self):   # BUGHUNT-01 item 15
        for n in (120, 10, 2):
            out = ls._short("a" * 300, n)
            self.assertLessEqual(len(out), n)
            self.assertTrue(out.endswith("\u2026"))
        self.assertEqual(ls._short("a b c", 120), "a b c")

    def test_empty_steps_stay_empty(self):
        s = self.steps("osos/I-2")
        for k in ("evidence", "doubted", "carried"):
            self.assertEqual(s[k]["items"], [])

    def test_evidence_is_research_and_trials_only(self):
        self.assertEqual([(i["rel"], i["title"]) for i in self.steps("osos/I-1")["evidence"]["items"]], [("research", "Research note"), ("tried", "A trial")])

    def test_doubted_open_questions_challenges_not_settled_ones(self):
        self.by["osos/I-1"]["challenges"] = [{"by": "Reader", "date": "2026-12-12", "text": "Why?", "answer": {"state": "x"}}]
        d = self.steps("osos/I-1")["doubted"]["items"]
        self.assertEqual([i["rel"] for i in d], ["challenge_answered", "open_question"])
        self.assertEqual(d[0]["by"], "Reader")
        self.assertNotIn("Settled?", [i.get("title") for i in d])

    def test_carried_on_marks_proposed_decision_and_state(self):
        c = self.steps("osos/I-1")["carried"]["items"]
        self.assertEqual([i["rel"] for i in c], ["stage_underway", "led_to", "implemented", "decision"])
        self.assertTrue(c[3]["proposed"])

    def test_no_record_numbers_in_items(self):
        for s in ls.idea_strip(self.by["osos/I-1"], self.by, self.edges)["steps"]:
            for i in s["items"]:
                self.assertNotRegex(i.get("title") or "", r"\b[A-Z]-\d+\b")

    def test_cap_counts_the_rest(self):
        for k in range(9):
            self.by["feature/F-x%d" % k] = {"id": "feature/F-x%d" % k, "kind": "feature", "title": "f%d" % k}
            self.edges.append(["feature/F-x%d" % k, "implements", "osos/I-1"])
        c = self.steps("osos/I-1")["carried"]
        self.assertEqual((len(c["items"]), c["more"]), (ls.CAP, 13 - ls.CAP))

class ProblemStrip(unittest.TestCase):
    D = {"raised_by": "The author, 2026-12-16", "facts": [{"text": "A fact. " * 30, "source": {"url": "https://x"}}, {"text": "No source"}],
         "statements": [{"text": "View A", "against": [{"text": "no"}]}, {"text": "View B", "against": []}], "proposals": [{"slug": "prop-1"}]}

    def test_problem_strip(self):
        s = {x["id"]: x for x in ls.problem_strip(self.D, [{"title": "An idea", "href": "/x", "state": "proposed"}], {"prop-1": "Proposal one"})["steps"]}
        self.assertEqual(s["brought"]["items"][0]["title"], "The author, 2026-12-16")
        self.assertEqual(len(s["evidence"]["items"]), 1)
        self.assertTrue(s["evidence"]["items"][0]["title"].endswith("…"))
        self.assertEqual([i["title"] for i in s["doubted"]["items"]], ["View A"])
        self.assertEqual([(i["rel"], i["title"], i.get("proposed")) for i in s["carried"]["items"]], [("proposal", "Proposal one", None), ("idea_for", "An idea", True)])

    def test_empty_problem_steps(self):
        s = ls.problem_strip({"raised_by": "x"})["steps"]
        self.assertTrue(all(not x["items"] for x in s[1:]))

    def test_html_has_four_steps_and_the_invitation(self):
        h = ls.render_html(ls.problem_strip({"raised_by": "x"}), "en", problem=True)
        self.assertEqual(h.count('<li class="life-step'), 4)
        self.assertIn("No one has doubted this on record yet", h)


class Words(unittest.TestCase):
    def test_every_rel_has_farsi(self):
        w = ls.words()
        self.assertEqual(set(w["en"]["rel"]), set(w["fa"]["rel"]))
        self.assertEqual(set(w["en"]["steps"]), set(w["fa"]["steps"]))

if __name__ == "__main__":
    unittest.main()
