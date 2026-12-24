"""Problems pages (tools/problems.py): check rules (parent, order, wide problems, facts), list order, five station ids."""
import contextlib, io, os, shutil, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import yaml
import problems as pr

BASE = {"level": "open-science", "title": "A problem title", "plain": "Plain words about it.", "made_by": "AI: test", "human_reviewed": False,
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

    def test_levels_and_project_links(self):
        root = prob("root")
        world = prob("world", level="world", parent="root")
        block = prob("block", level="project", parent="root", serves="world",
                     project="wlf-propaganda", blocks="wlf-propaganda")
        self.assertTrue(self.run_check(root, world, block)[0])
        for bad in (dict(world, level="idea"), dict(world, parent=None), dict(world, parent=["root"]),
                    dict(world, project="wlf-propaganda"), dict(world, aliases=["root"])):
            self.assertFalse(self.run_check(root, bad)[0], bad)
        for changes in (dict(parent="world"), dict(serves="root"), dict(project="unknown"),
                        dict(project=None), dict(blocks="osos"), dict(blocks="missing")):
            self.assertFalse(self.run_check(root, world, dict(block, **changes))[0], changes)

    def test_migration_preserves_evidence(self):
        import hashlib, json
        ds = [d for _, d in pr.problems()]
        tree = pr.Tree(ds, [])
        teacher = tree.bank["ideas"]["I-073"]
        self.assertNotIn("personal-learning-at-scale", tree.by_id)
        self.assertEqual(len(teacher["facts"]), 5)
        self.assertIn("UNESCO", tree.by_id["science-language"]["facts"][0]["source"]["label"])
        # Digest of the sorted, complete bilingual fact objects at c366c803.
        facts = sorted(json.dumps(f, sort_keys=True) for d in ds + [teacher] for f in d["facts"])
        self.assertEqual(hashlib.sha256("\n".join(facts).encode()).hexdigest(),
                         "278ab468943b8f1afad3a178e009ad5df9d5c931620b8f877609ad8b83ae4614")
        for lang in ("en", "fa"):
            html = pr.idea_evidence(teacher, lang)
            self.assertEqual(html.count('data-checked="no"'), 5)
            self.assertIn("https://doi.org/10.3386/w27476", html)

    def test_tree_and_project_boundary(self):
        ds = [d for _, d in pr.problems()]
        tree = pr.Tree(ds, [])
        self.assertEqual(set(pr.ROOTS), {d["id"] for d in ds if d["level"] == "open-science" and not d.get("parent")})
        parent = "science-hard-to-understand"
        self.assertEqual(len(tree.kids[parent]), 3)
        for d in [tree.by_id[parent], *tree.kids[parent]]:
            self.assertEqual(tree.answers[d["id"]]["I-073"], "proposed")
            self.assertTrue(d["title_fa"] and d["summary_fa"] and not d["human_reviewed"])
        self.assertTrue({"I-016", "I-017", "I-018"} <= tree.answers[parent].keys())
        self.assertIn("I-059", tree.answers["science-hard-to-check"])
        block = next(b for b in tree.blockers if b["project"] == "wlf-propaganda")
        self.assertEqual((block["level"], block["blocks"], block["serves"]), ("project", "wlf-propaganda", "propaganda"))
        self.assertNotEqual(block["parent"], block["serves"])
        tmp = tempfile.mkdtemp()
        try:
            path = pr.Path(tmp, "en/projects/wlf-propaganda/index.html")
            path.parent.mkdir(parents=True)
            path.write_text('<header class="project-summary"></header>')
            pr.project_needs(tmp, tree)
            pr.project_needs(tmp, tree)
            page = path.read_text()
            self.assertEqual(page.count("What this needs"), 1)
            self.assertIn(block["title"], page)
            self.assertIn("/en/problems/propaganda/", page)
            self.assertIn("/en/wlf-paper/", page)
            self.assertNotIn("P-001", page)
            self.assertNotIn("/edit", page)
        finally:
            shutil.rmtree(tmp)

    def test_ai_problem_in_both_languages(self):
        from bs4 import BeautifulSoup
        import fa_check
        ds = [d for _, d in pr.problems()]
        tree = pr.Tree(ds, [])
        world, root = "ai-open-science", "science-hard-to-check"
        self.assertEqual(tree.by_id[world]["raised_by"], "The author, 2026-12-22")
        self.assertEqual(set(tree.answers[world]), {"I-074", "I-075", "I-076"})
        self.assertFalse(tree.answers[world].keys() & tree.answers[root].keys())
        for lang in ("en", "fa"):
            for pid, target in ((world, root), (root, world)):
                html = pr.page(tree.by_id[pid], *pr.graph(), ds=ds, lang=lang, tree=tree, organized=True)
                doc = BeautifulSoup(html, "html.parser")
                link = f'a[href="/{lang}/problems/{target}/"]'
                self.assertIsNotNone(doc.select_one(".pmeta " + link))
                self.assertIsNone(doc.select_one(".crumb " + link))
            for pid in (world, "ai-claims", "ai-failures"):
                d = tree.by_id[pid]
                self.assertIs(d["human_reviewed"], False)
                html = pr.page(d, *pr.graph(), ds=ds, lang=lang, tree=tree)
                self.assertIn(pr.words(lang)["ai_note"].format(who=d["made_by"].removeprefix("AI: ")), html)
                self.assertNotIn(pr.words(lang)["not_translated"], html)
                self.assertEqual(len(d["unknown"]), len(d["unknown_fa"]))
                self.assertTrue(d["unknown"])
                if lang == "fa":
                    self.assertFalse(fa_check.check(html)["counts"])

    def test_large_area_has_only_the_three_latest_and_a_browse_link(self):
        ds = [d for _, d in pr.problems()]
        extra = [prob("sample-%02d" % i, title="Example %02d" % i, level="world",
                      parent="science-hard-to-check", updated="2026-12-%02d" % i)
                 for i in range(1, 22)]
        html = pr.problem_list(pr.Tree(ds + extra, []), {}, "en")
        self.assertIn('href="/en/problems/browse/area/education/">All 21', html)
        self.assertLess(html.index("Example 21"), html.index("Example 20"))
        self.assertLess(html.index("Example 20"), html.index("Example 19"))
        self.assertNotIn("Example 18", html)
        self.assertNotIn("Example 01", html)

    def test_live_directories_count_teacher_once_during_comparison(self):
        rows = [{"url": "/en/problems/personal-learning-at-scale/"},
                {"url": "/en/ideas/i-073/"}, {"url": "/en/ideas/i-017/"}]
        self.assertEqual(pr.live_items(rows), [rows[0], rows[2]])
        self.assertEqual(pr.live_items(rows[1:]), rows[1:])
        self.assertEqual(pr.live_target("osos/I-017", "science-hard-to-understand"),
                         "personal-learning-at-scale")

    def test_problem_detail_is_compact_and_labels_suggestions(self):
        from bs4 import BeautifulSoup
        ds = [d for _,d in pr.problems()]
        tree = pr.Tree(ds, [])
        graph = pr.graph()
        for lang in ('en','fa'):
            for d in ds:
                with self.subTest(problem=d["id"],lang=lang):
                    doc = BeautifulSoup(pr.page(d,*graph,ds=ds,lang=lang,tree=tree),'html.parser')
                    self.assertEqual(len(doc.select('main h1')), 1)
                    self.assertEqual(len(doc.select('.problem-intro')), 1)
                    self.assertFalse(doc.select('details[open], .st-n'))
                    self.assertEqual(len(doc.select('#known .fact')), len(d['facts']))
                    links = doc.select('#proposals .ai-suggestions a')
                    expected = {pr.idea_url(key,lang) for key,state in tree.answers[d["id"]].items()
                                if state=='proposed'}
                    self.assertEqual({a['href'] for a in links}, expected)
                    if expected:
                        self.assertIn('AI suggestions' if lang=='en' else 'هوش مصنوعی',
                                      doc.select_one('.ai-suggestions summary').text)
                    if not d.get('statements') and not pr.messages(d['id']):
                        self.assertFalse(doc.select('#views .roundstate'))

    def test_redirect_and_legacy_membership(self):
        tmp = self.build_tmp()
        try:
            preview = self.read(tmp, "en/problems-preview/index.html")
            self.assertIn('name="robots" content="noindex"', preview)
            self.assertIn('http-equiv="refresh" content="0; url=/en/problems/"', preview)
            self.assertIn('rel="canonical" href="/en/problems/"', preview)
            for forbidden in ("The WLF tweet data", "P-001", "I-073", "personal-learning-at-scale", "/home/"):
                self.assertNotIn(forbidden, preview)
            for lang in ("en", "fa"):
                live = self.read(tmp, lang + "/problems/index.html")
                self.assertNotIn("problems-preview", live)
                self.assertNotIn("science-hard-to-understand", live)
                for old, new in (("personal-learning-at-scale", "ideas/i-073"),
                                 ("research-behind-paywalls", "problems/science-out-of-reach")):
                    self.assertIn(f"/{lang}/problems/{old}/", live)
                    self.assertIn(f'content="0;url=/{lang}/{new}/"', self.read(tmp, f"{lang}/problems/{old}/index.html"))
            page = self.read(tmp, "en/problems/science-hard-to-understand/index.html")
            proposals = page.split('<section class="st" id="proposals"')[1].split("</section>")[0]
            self.assertEqual(proposals.count("/en/ideas/i-073/"), 1)
            self.assertIn("Proposed", proposals)
            child = self.read(tmp, "en/problems/truth-about-iran-online/index.html")
            crumb = child.split('class="crumb">')[1].split("</p>")[0]
            self.assertLess(crumb.index("science-hard-to-check"), crumb.index("propaganda/"))
        finally:
            shutil.rmtree(tmp)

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
