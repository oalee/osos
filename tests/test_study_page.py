"""The built project page of a study never shows a post, an account name or a handle (ticket P8): grep of the built HTML.
Needs a build (./build-sites.sh --only shell); skipped without one."""
import os, re, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import study, study_html

ROOT = study.ROOT
PAGE = os.path.join(os.environ.get("OSOS_DIST") or os.path.join(ROOT, "site/_build/staging/html"), "en/projects/wlf-propaganda/index.html")


def body(path):
    with open(path, encoding="utf-8") as f:
        t = f.read()
    m = re.search(r'<main class="ph".*?</main>', t, re.S)
    t = m.group(0)
    t = re.sub(r"<(script|style)\b.*?</\1>", "", t, flags=re.S)
    return t


class T(unittest.TestCase):
    def check_text(self, t):
        text = re.sub(r"<[^>]+>", " ", t)
        self.assertNotIn("@", text, "a handle or an address")
        self.assertIsNone(re.search("[\u0600-\u06ff]", t), "Persian text (a post or a name)")
        for w in ("screen_name", "user_id", "user" + "name:", "handle:", "twitter.com", "x.com/", "/status/"):
            self.assertNotIn(w, t)
        self.assertIsNone(re.search(r"wlf-paper-8|Appendix D|appendix-d", t, re.I), "Appendix D is not shown or linked")
        self.assertIsNone(re.search(r"\bsample\b|\bdownload\b", text, re.I))

    @unittest.skipUnless(os.path.exists(PAGE), "no build")
    def test_built_page_has_no_post_or_handle(self):
        t = body(PAGE)
        self.check_text(t)
        self.assertIn("Minimum group size: 10", t)
        self.assertIn("not stated yet", t)
        self.assertIn('href="/en/tree/documenting-sensitive-datasets/"', t)

    def test_section_from_the_data_alone(self):
        s = study.load("wlf-propaganda")
        if s is None:
            self.skipTest("no study folder")
        t = study_html.dataset(s, {})
        self.check_text(t)
        self.assertEqual(t.count('<div class="drow">'), 9)
        self.assertEqual(t.count('class="ptile"'), 2)
        s["dataset"]["min_group_size"] = 11   # once the author sets a number the card shows it
        self.assertIn("Minimum group size: 11", study_html.dataset(s, {}))

    def test_small_groups_dropped_and_rounded(self):
        f = study_html.publishable_count
        self.assertIsNone(f(9))
        self.assertEqual(f(10), 10)
        self.assertEqual(f(12), 10)
        self.assertEqual(f(13), 15)
        self.assertEqual(f(19234), 19235)
        self.assertEqual(study.load("wlf-propaganda")["dataset"]["min_group_size"], 10) if study.load("wlf-propaganda") else None

    def test_pipeline_runs_and_shelf(self):
        s = study.load("wlf-propaganda")
        if s is None:
            self.skipTest("no study folder")
        t = study_html.pipeline(s, {}) + study_html.runs(s, {})
        self.check_text(t)
        self.assertEqual(t.count('class="pcard step"'), 8)
        self.assertEqual(t.count('class="ptile shelf"'), 6)
        self.assertEqual(t.count('<li class="unlit">'), 3)
        self.assertNotIn('class="lit"', t)
        self.assertIn("No run record was kept.", t)

    def test_p10_sections(self):
        s = study.load("wlf-propaganda")
        if s is None:
            self.skipTest("no study folder")
        ctx = {"src": "/git/osos/x", "explained": [{"title": "The story", "href": "/en/case/x/", "note": "n", "findings": ["three-small-groups"]}],
               "money": {"spent": "\u20ac4", "asked": "a", "funded": "none"}}
        t = study_html.paper(s, ctx) + study_html.explained(s, ctx) + study_html.help_(s, ctx) + study_html.money(s, ctx) + study_html.sources({}, s, ctx)
        self.check_text(t)
        self.assertEqual(t.count('class="pcard chap"'), 8)
        self.assertEqual(t.count('class="pcard hc"'), 6)
        self.assertEqual(t.count('data-kind="'), 6)
        self.assertIn("Work on the initial study is excluded.", t)
        self.assertIn("AI summary, the author has not checked it", study_html.explained(s, ctx))
        step = study.step_map(s)["place-accounts"]
        step["version"] = "v1"
        self.assertIn("Rests on findings that are being re-checked", study_html.explained(s, ctx))

    @unittest.skipUnless(os.path.exists(PAGE), "no build")
    def test_built_page_money_sentence_and_old_address(self):
        t = body(PAGE)
        self.assertIn("Work on the initial study is excluded.", t)
        self.assertNotIn("Not written yet", t)
        self.assertTrue(os.path.exists(os.path.join(os.path.dirname(PAGE), "../../case/wlf-propaganda/index.html")))

    def test_card_blocks_say_whose_words(self):
        s = study.load("wlf-propaganda")
        if s is None:
            self.skipTest("no study folder")
        self.assertIn("AI summary, the author has not checked it", study_html.dataset(s, {}))


if __name__ == "__main__":
    unittest.main()
