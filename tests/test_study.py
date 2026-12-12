"""study/ of a research project: finding states are computed, a changed step turns exactly its findings to "needs re-checking",
the check refuses what must never be there (docs/DESIGN-2026-12-12-PROJECTS.md 6.2, tickets P5 and P6). Runs on a temp copy; no build needed."""
import copy, os, shutil, subprocess, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import study

SRC = study.study_dir("wlf-propaganda")
HAVE = os.path.isdir(SRC)


@unittest.skipUnless(HAVE, "no study folder (run build-sites.sh once)")
class T(unittest.TestCase):
    def setUp(self):
        self.s = study.load(SRC)

    def states(self, s=None):
        return {k: v[0] for k, v in study.finding_states(s or self.s).items()}

    def test_today_every_finding_is_from_the_thesis(self):
        self.assertEqual(set(self.states().values()), {"thesis"})
        self.assertEqual(study.planned_counts(self.s), (8, 0))

    def test_step_to_v1_marks_exactly_the_findings_resting_on_it(self):
        s = copy.deepcopy(self.s)
        step = study.step_map(s)["follow-phrases"]
        step["version"] = "v1"
        st = self.states(s)
        resting = {f["id"] for f in s["findings"] if "follow-phrases" in f["rests_on"]}
        self.assertTrue(resting and resting != set(st))
        self.assertEqual({k for k, v in st.items() if v == "recheck"}, resting)
        self.assertTrue(all(v == "thesis" for k, v in st.items() if k not in resting))

    def test_a_new_run_marks_the_findings_too_and_updating_the_finding_clears_it(self):
        s = copy.deepcopy(self.s)
        s["runs"]["run-2027"] = {"id": "run-2027", "method": "v0", "date": "2027", "record_kept": True}
        step = study.step_map(s)["place-accounts"]
        step["last_run"] = "run-2027"
        before = self.states(s)
        self.assertEqual({k for k, v in before.items() if v == "recheck"}, {f["id"] for f in s["findings"] if "place-accounts" in f["rests_on"]})
        for f in s["findings"]:   # the author re-runs all the steps of those findings and points the findings at the new run
            if "place-accounts" in f["rests_on"]:
                f["run"] = "run-2027"
                for sid in f["rests_on"]:
                    study.step_map(s)[sid]["last_run"] = "run-2027"
        self.assertNotIn("recheck", self.states(s).values())

    def test_changed_and_withdrawn(self):
        s = copy.deepcopy(self.s)
        s["runs"]["run-2027"] = {"id": "run-2027", "method": "v0", "date": "2027", "record_kept": True}
        f = s["findings"][0]
        f["run"] = "run-2027"
        for sid in f["rests_on"]:
            study.step_map(s)[sid]["last_run"] = "run-2027"
        self.assertEqual(study.finding_state(f, s)[0], "same")
        f["previous_numbers"] = "old numbers"
        self.assertEqual(study.finding_state(f, s)[0], "changed")
        f["withdrawn"] = "the method was wrong"
        self.assertEqual(study.finding_state(f, s)[0], "withdrawn")

    def test_story_part_that_uses_a_finding_is_marked(self):
        s = copy.deepcopy(self.s)
        study.step_map(s)["place-accounts"]["version"] = "v1"
        self.assertEqual(study.part_marks({"uses_findings": ["slogan-source"]}, s), "recheck")
        self.assertIsNone(study.part_marks({"uses_findings": []}, s))

    def test_whose_words_has_three_states(self):
        self.assertEqual(study.whose({"author_check": {"state": "unchecked"}})[1], "AI summary, the author has not checked it")
        self.assertTrue(study.whose({"author_check": {"state": "accurate", "date": "2027-01-02"}})[1].startswith("Checked by the author on 2027-01-02"))
        self.assertIn("not accurate", study.whose({"author_check": {"state": "not_accurate", "note": "x"}})[1])


@unittest.skipUnless(HAVE, "no study folder")
class Check(unittest.TestCase):
    def tmp(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d)
        shutil.copytree(os.path.dirname(SRC), os.path.join(d, "p"), ignore=shutil.ignore_patterns("figures"))
        return os.path.join(d, "p", "study")

    def run_check(self, d):
        return study.check(study.load(d), paras=study.paragraphs())

    def test_the_real_study_passes(self):
        self.assertEqual(self.run_check(self.tmp()), [])

    def edit(self, d, f, a, b):
        p = os.path.join(d, f)
        t = open(p, encoding="utf-8").read()
        self.assertIn(a, t)
        open(p, "w", encoding="utf-8").write(t.replace(a, b, 1))

    def test_refuses_a_handle_persian_text_and_bad_release(self):
        d = self.tmp()
        self.edit(d, "findings.yml", "caveat: \"Twenty posts is a small base.\"", "caveat: \"see @someone\"")
        self.assertTrue(any("@" in x for x in self.run_check(d)))
        d = self.tmp()
        self.edit(d, "findings.yml", "caveat: \"Twenty posts is a small base.\"", "caveat: \"زن زندگی\"")
        self.assertTrue(any("Persian" in x for x in self.run_check(d)))
        d = self.tmp()
        self.edit(d, "method.yml", "release: public_totals}\n    author_check", "release: open}\n    author_check")
        self.assertTrue(any("release class" in x for x in self.run_check(d)))

    def test_refuses_a_quote_that_is_not_the_authors_and_a_number_not_in_the_paragraph(self):
        d = self.tmp()
        self.edit(d, "method.yml", "Tweets were scraped with snscrape", "Tweets were gathered with snscrape")
        self.assertTrue(any("word for word" in x for x in self.run_check(d)))
        if study.paragraphs():
            d = self.tmp()
            self.edit(d, "findings.yml", "Monarchy 3.5%", "Monarchy 9.5%")
            self.assertTrue(any("9.5" in x for x in self.run_check(d)))

    def test_refuses_a_private_output_with_a_path(self):
        d = self.tmp()
        self.edit(d, "runs/thesis-2023.yml", "outputs: []", "outputs: [{path: data/accounts.csv, release: private}]")
        self.assertTrue(any("private output" in x for x in self.run_check(d)))

    def test_case_check_fails_a_number_with_no_finding(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d)
        shutil.copytree(os.path.dirname(SRC), os.path.join(d, "wlf-propaganda"), ignore=shutil.ignore_patterns("figures"))
        c = os.path.join(d, "wlf-propaganda", "case.yml")
        t = open(c, encoding="utf-8").read()
        open(c, "w", encoding="utf-8").write(t.replace("    uses_findings: [three-small-groups, slogan-source, pahlavi-name]\n", ""))
        r = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(study.__file__)), "check_case.py"), c], capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("uses_findings", r.stdout)


if __name__ == "__main__":
    unittest.main()
