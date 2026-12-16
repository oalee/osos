"""Problems pages (tools/problems.py): check rules (parent, order, wide problems, facts), list order, five station ids."""
import contextlib, io, os, shutil, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import yaml
import problems as pr

BASE = {"title": "A problem title", "plain": "Plain words about it.", "made_by": "AI: test", "human_reviewed": False,
        "stage": "raised", "outcomes": pr.OUTCOMES, "owner": {"role": "the owner", "named": False}, "answer_by": "not set yet",
        "raised_by": "someone", "area": "education", "summary": "A short card text for the list.", "facts": [{"text": "A fact.", "source": {"label": "s", "url": "/x/"}}],
        "proposals": [{"slug": "wlf-labelling", "cost": "c", "needs": "n"}]}


def prob(pid, **kw):
    d = dict(BASE, id=pid); d.update(kw)
    return d


class T(unittest.TestCase):
    def run_check(self, *ds):
        tmp = tempfile.mkdtemp()
        old = pr.PDIR
        try:
            for d in ds:
                with open(os.path.join(tmp, d["id"] + ".yml"), "w") as f:
                    yaml.safe_dump(d, f)
            pr.PDIR = tmp
            err = io.StringIO()
            with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
                ok = pr.check()
            return ok, err.getvalue()
        finally:
            pr.PDIR = old; shutil.rmtree(tmp)

    def test_real_files_pass(self):
        self.assertTrue(self.run_check(*[d for _, d in pr.problems()])[0])

    def test_parent_must_exist(self):
        ok, err = self.run_check(prob("a-one", parent="nope"))
        self.assertFalse(ok); self.assertIn("parent is not a problem", err)

    def test_no_parent_loop(self):
        ok, err = self.run_check(prob("a-one", parent="b-two"), prob("b-two", parent="a-one"))
        self.assertFalse(ok); self.assertIn("parent loop", err)
        self.assertFalse(self.run_check(prob("c-self", parent="c-self"))[0])

    def test_parent_and_child_pass(self):
        wide = prob("wide-one", order=1)
        for k in ("proposals", "owner", "outcomes", "answer_by"):
            wide.pop(k)
        self.assertTrue(self.run_check(wide, prob("narrow-one", parent="wide-one"))[0])

    def test_wide_problem_has_no_date_of_its_own(self):
        ok, err = self.run_check(prob("wide-one", answer_by="2027-01-31"), prob("narrow-one", parent="wide-one"))
        self.assertFalse(ok); self.assertIn("no answer date", err)

    def test_narrow_problem_needs_owner_but_not_a_proposal(self):
        d = prob("alone-one"); d.pop("proposals")
        self.assertTrue(self.run_check(d)[0])
        d.pop("owner")
        self.assertFalse(self.run_check(d)[0])

    def test_area_and_knowledge_rules(self):
        d = prob("area-one"); d.pop("area")
        ok, err = self.run_check(d); self.assertFalse(ok); self.assertIn("area must be one of", err)
        self.assertFalse(self.run_check(prob("area-two", area="nope"))[0])
        child = prob("kid-one", parent="area-three"); child.pop("area")
        self.assertTrue(self.run_check(prob("area-three"), child)[0])      # a child takes its parent's place
        ok, err = self.run_check(prob("kn-one", knowledge=["not-a-topic"]))
        self.assertFalse(ok); self.assertIn("not a topic", err)
        self.assertTrue(self.run_check(prob("kn-two", knowledge=["open-science", "wiki-democracy", "/en/wiki-propaganda/"]))[0])

    def build_with(self, *extra):
        tmp, src = tempfile.mkdtemp(), tempfile.mkdtemp()
        old = pr.PDIR
        try:
            for _, d in pr.problems():
                yaml.safe_dump(d, open(os.path.join(src, d["id"] + ".yml"), "w"))
            for d in extra:
                yaml.safe_dump(d, open(os.path.join(src, d["id"] + ".yml"), "w"))
            pr.PDIR = src
            os.makedirs(os.path.join(tmp, "en/_app"))
            with contextlib.redirect_stdout(io.StringIO()):
                pr.build(tmp)
            return tmp
        finally:
            pr.PDIR = old; shutil.rmtree(src)

    def test_grouping_no_positions_layman_knowledge(self):
        d = prob("open-one", area="science", title="An open science problem", layman="Plain words anyone can read first.", layman_fa="متن ساده‌ای که همه می‌توانند اول بخوانند.",
                 knowledge=["open-science"], title_fa="مسئلهٔ علم باز")
        d.pop("proposals")
        tmp = self.build_with(d)
        try:
            for lang in ("en", "fa"):
                idx = open(os.path.join(tmp, lang, "problems/index.html"), encoding="utf-8").read()
                ids = ["area-%s" % a for a in ("education", "science", "platform", "digital-democracy", "computational-propaganda")]
                pos = [idx.index('id="%s"' % i) for i in ids]
                self.assertEqual(pos, sorted(pos))                                 # areas.yml order: education, science, platform, digital democracy, propaganda (all five have a problem now)
                self.assertIn("/explore/#/osos/open-problems", idx)
                kid = idx.index('href="/%s/problems/truth-about-iran-online/"' % lang)
                self.assertGreater(kid, idx.index('href="/%s/problems/propaganda/"' % lang))
                pg = open(os.path.join(tmp, lang, "problems/open-one/index.html"), encoding="utf-8").read()
                self.assertIn('class="layman"', pg); self.assertIn('/%s/wiki-open-science/' % lang, pg)
                self.assertLess(pg.index('class="layman"'), pg.index('class="plainp"', pg.index('class="layman"') + 20))
                self.assertNotIn('class="poslist"', pg)                            # no positions: no cards, no invented ones
                self.assertIn('id="views"', pg); self.assertIn('id="proposals"', pg)
        finally:
            shutil.rmtree(tmp)

    def test_order_is_a_whole_number(self):
        self.assertFalse(self.run_check(prob("a-one", order="first"))[0])
        self.assertTrue(self.run_check(prob("a-one", order=2))[0])

    def test_fact_fields(self):
        f = {"text": "A fact.", "source": {"label": "s", "url": "/x/"}}
        self.assertFalse(self.run_check(prob("a-one", facts=[dict(f, checked="yes")]))[0])
        self.assertTrue(self.run_check(prob("a-one", facts=[dict(f, checked=True, detail="More.")], unknown=["Q?"]))[0])
        self.assertFalse(self.run_check(prob("a-one", unknown="not a list"))[0])

    def test_sort_by_order_then_title_never_by_count(self):
        ds = [prob("b-two", title="B", order=2), prob("a-one", title="A"), prob("c-three", title="C", order=1)]
        self.assertEqual([d["id"] for d in sorted(ds, key=pr.sort_key)], ["c-three", "b-two", "a-one"])

    def test_marks_from_data(self):
        d = prob("a-one", unknown=["Q?"], facts=[{"text": "t", "source": {"label": "s", "url": "/x"}, "checked": True}])
        m = pr.marks(d, [d])
        self.assertEqual(m["known"][0], "full"); self.assertEqual(m["views"][0], "empty"); self.assertEqual(m["proposals"][0], "part")
        self.assertEqual(pr.marks(d, [d])["results"][0], "empty")
        d["statements"] = [self.stmt()]
        self.assertEqual(pr.marks(d, [d])["views"][0], "empty")      # written positions, nobody answered
        self.assertIn("nobody has answered yet", pr.marks(d, [d])["views"][1])
        d["round"] = {"state": "invited", "invited": 7, "answered": 5}
        self.assertEqual(pr.marks(d, [d])["views"][0], "part")
        d["facts"][0]["checked"] = False
        self.assertEqual(pr.marks(d, [d])["known"][0], "part")

    def test_page_has_five_stations_and_no_writing_control(self):
        tmp = tempfile.mkdtemp()
        try:
            os.makedirs(os.path.join(tmp, "en/_app"))
            with contextlib.redirect_stdout(io.StringIO()):
                pr.build(tmp)
            html = open(os.path.join(tmp, "en/problems/truth-about-iran-online/index.html"), encoding="utf-8").read()
            for sid in ("problem", "known", "views", "proposals", "results"):
                self.assertIn('<section class="st" id="%s"' % sid, html)
                self.assertIn('href="#%s"' % sid, html)
            self.assertNotIn("<button", html)             # controls come only when /say answers
            self.assertNotIn("opens soon", html.lower())
            idx = open(os.path.join(tmp, "en/problems/index.html"), encoding="utf-8").read()
            self.assertLess(idx.index('href="/en/problems/propaganda/"'), idx.index('href="/en/problems/truth-about-iran-online/"'))
            self.assertNotIn("<button", idx)
        finally:
            shutil.rmtree(tmp)

    # ---- slice 2 ----
    def stmt(self, **kw):
        r = {"text": "A reason.", "source": {"label": "s", "url": "/x/"}}
        d = {"id": "s1", "text": "A position.", "source": {"label": "s", "url": "/x/"}, "for": [r], "against": [r]}
        d.update(kw); return d

    def test_statements_rules(self):
        self.assertTrue(self.run_check(prob("a-one", statements=[self.stmt()]))[0])
        self.assertFalse(self.run_check(prob("a-one", statements=[self.stmt(against=[])]))[0])           # both sides needed
        bad = self.stmt(); bad["for"] = [{"text": "No source."}]
        self.assertFalse(self.run_check(prob("a-one", statements=[bad]))[0])                           # every reason has a source
        self.assertFalse(self.run_check(prob("a-one", statements=[self.stmt(), self.stmt()]))[0])      # unique ids

    def test_round_and_answers(self):
        rnd = {"state": "invited", "invited": 7, "answered": 5, "facilitator": "Fay", "date": "2027-01-20"}
        ok = prob("a-one", round=rnd, statements=[self.stmt(answers={"agree": 3, "disagree": 1, "unsure": 1})])
        self.assertTrue(self.run_check(ok)[0])
        self.assertFalse(self.run_check(prob("a-one", round=rnd, statements=[self.stmt(answers={"agree": 6})]))[0])   # more than answered
        self.assertFalse(self.run_check(prob("a-one", statements=[self.stmt(answers={"agree": 1})]))[0])             # answers need a round
        self.assertFalse(self.run_check(prob("a-one", round=dict(rnd, answered=9), statements=[self.stmt()]))[0])

    def test_proposal_cost_and_answers(self):
        pr_ = {"slug": "wlf-labelling", "cost": "c", "needs": "n", "cost_min": 100, "cost_max": 50}
        self.assertFalse(self.run_check(prob("a-one", proposals=[pr_]))[0])
        pr_ = dict(pr_, cost_max=500, answers=["s9"])
        self.assertFalse(self.run_check(prob("a-one", proposals=[pr_]))[0])                            # no such position
        self.assertTrue(self.run_check(prob("a-one", statements=[self.stmt(id="s9")], proposals=[pr_]))[0])

    def test_real_positions_and_farsi_fields(self):
        for _, d in pr.problems():
            if d["id"] in ("propaganda", "truth-about-iran-online"):
                self.assertEqual(len(d["statements"]), 6)               # the only problems with a full round of positions
            else:
                self.assertLessEqual(len(d.get("statements") or []), 1)
            self.assertTrue(d.get("unknown_fa"))

    def build_tmp(self):
        tmp = tempfile.mkdtemp()
        os.makedirs(os.path.join(tmp, "en/_app"))
        with contextlib.redirect_stdout(io.StringIO()):
            pr.build(tmp)
        return tmp

    def read(self, tmp, rel):
        with open(os.path.join(tmp, rel), encoding="utf-8") as f:
            return f.read()

    def test_farsi_pages_are_rtl_and_complete(self):
        tmp = self.build_tmp()
        try:
            for pid in ("propaganda", "truth-about-iran-online"):
                h = self.read(tmp, "fa/problems/%s/index.html" % pid)
                self.assertIn('<html lang="fa" dir="rtl">', h)
                self.assertEqual(h.count('class="pos"'), 6)
                self.assertNotIn(pr.words("fa")["not_translated"], h)       # every Farsi field of the two files exists
                for sid in ("problem", "known", "views", "proposals", "results"):
                    self.assertIn('<section class="st" id="%s"' % sid, h)
            self.assertIn('href="/fa/problems/propaganda/"', self.read(tmp, "fa/problems/index.html"))
        finally:
            shutil.rmtree(tmp)

    def test_cost_bar_funded_and_answers_bar(self):
        tmp = self.build_tmp()
        try:
            h = self.read(tmp, "en/problems/truth-about-iran-online/index.html")
            self.assertNotIn('class="cbar"', h)                   # nothing funded: no bar that looks half funded
            self.assertIn("\u20ac0 so far", h); self.assertIn("position 1", h)
            self.assertIn("nobody has answered yet", h); self.assertNotIn("6 views", h)
            for bad in ("put into plain English", "No opinion map", "Needs: your view", 'class="outs"', "osos-doors.js"):
                self.assertNotIn(bad, h)
            self.assertIn("adopt, partly adopt, set aside or reject", h)
            self.assertNotIn('class="abar"', h)                  # no answers yet: no bar is drawn
        finally:
            shutil.rmtree(tmp)
        rnd = {"state": "invited", "invited": 7, "answered": 5, "facilitator": "Fay", "date": "2027-01-20"}
        W = pr.words("en")
        self.assertEqual(pr.cost_bar({"cost_min": 3600, "cost_max": 7500, "funded": 0}, W), "")
        b = pr.cost_bar({"cost_min": 3600, "cost_max": 7500, "funded": 1800}, W)
        self.assertIn("inline-size:50.0%", b)                    # funded of the minimum, not minimum of maximum
        bar = pr.answers_bar(self.stmt(answers={"agree": 3, "disagree": 1, "unsure": 1}), rnd, pr.words("en"))
        self.assertIn("3 of 5 invited researchers agree", bar)

    def test_summary_is_short_and_on_the_list(self):
        for _, d in pr.problems():
            self.assertLessEqual(len(__import__("re").findall(r"[.!?]\s|[.!?]$", d["summary"].strip())), 3)
            self.assertIn("summary_fa", d)
        tmp = self.build_tmp()
        try:
            for lang in ("en", "fa"):
                h = self.read(tmp, lang + "/problems/index.html")
                d = next(x for _, x in pr.problems() if x["id"] == "propaganda")
                self.assertIn(" ".join(d["summary" + ("_fa" if lang == "fa" else "")].split()), h.replace("&#x27;", "'"))
                self.assertNotIn("In software, a bug is something", h)
        finally:
            shutil.rmtree(tmp)

    def test_letter_line(self):
        self.assertIn("/en/problems/propaganda/#views", pr.letter("propaganda"))

    def test_idea_links_file_is_valid_and_never_accepted_by_an_ai(self):
        import idea_links
        self.assertEqual(idea_links.check(), [])
        self.assertTrue(all(l["state"] == "proposed" and l["made_by"].startswith("ai:") for l in idea_links.load()))
        bad = {"idea": "I-003", "problem": "propaganda", "why": "A plain sentence here.", "state": "accepted", "made_by": "ai:x"}
        old = idea_links.load
        idea_links.load = lambda: [bad]
        try:
            self.assertTrue(any("cannot accept" in x for x in idea_links.check()))
        finally:
            idea_links.load = old

    def test_accept_and_reject_refuse_without_person(self):
        import idea_links
        os.environ.pop("OSOS_MADE_BY", None)
        for st in ("accepted", "rejected"):
            with self.assertRaises(SystemExit):
                idea_links.set_state("I-003", "taking-part-between-elections", st, commit=False)

    def test_page_shows_proposed_links_first_and_labelled(self):
        tmp = tempfile.mkdtemp()
        try:
            os.makedirs(os.path.join(tmp, "api"))
            import json
            json.dump({"nodes": [{"id": "osos/I-003", "kind": "idea", "title": "Many people state positions", "area": "digital-democracy"},
                                 {"id": "osos/I-013", "kind": "idea", "title": "Anyone can write a proposal", "area": "digital-democracy"},
                                 {"id": "osos/I-099", "kind": "idea", "title": "Other idea in the area", "area": "digital-democracy"}]},
                      open(os.path.join(tmp, "api/graph-views.json"), "w"))
            d = {"id": "taking-part-between-elections", "area": "digital-democracy"}
            acc, prop = pr.idea_links_of(d, "en", tmp)
            self.assertEqual(acc, [])
            self.assertEqual({r[1] for r in prop}, {"Many people state positions", "Anyone can write a proposal"})
            self.assertIn("Proposed by an AI, not confirmed", pr.words("en")["pl"]["ideas_proposed"] if "pl" in pr.words("en") else open(os.path.join(pr.ROOT, "site/problems-words.yml")).read())
        finally:
            shutil.rmtree(tmp)


if __name__ == "__main__":
    unittest.main()
