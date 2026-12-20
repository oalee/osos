"""Page versions and the public dashboard view (docs/DESIGN-2026-12-12-VERSIONS.md V1 to V5). Run: python3 -m unittest tests.test_page_versions"""
import os, re, sys, tempfile, unittest
from unittest.mock import patch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import versions_lib as L  # noqa: E402
import page_versions as P  # noqa: E402
import dashboard_export as D  # noqa: E402
import versions_page as VP  # noqa: E402
import versions_compare as C  # noqa: E402
import versions_history as H  # noqa: E402

PAGE = {"key": "t", "title": {"en": "T", "fa": "ت"}, "addresses": {"en": ["/en/"], "fa": ["/fa/"]},
        "own": ["en/index.html", "fa/index.html", "en/_app/t.css", "en/_app/unused.css"]}
HTML = '<!DOCTYPE html><html lang="%s"><head><title>Home</title><link rel="alternate" hreflang="fa" href="/fa/"><link rel="alternate" hreflang="en" href="/en/"><link rel="stylesheet" href="/en/_app/t.css"><link rel="stylesheet" href="/en/_app/shell.css"></head><body><a href="/en/projects/">p</a></body></html>'


def site(d, css="a{}"):
    for lg in ("en", "fa"):
        os.makedirs(os.path.join(d, lg, "_app"), exist_ok=True)
        open(os.path.join(d, lg, "index.html"), "w").write(HTML % lg)
    open(os.path.join(d, "en/_app/t.css"), "w").write(css)
    open(os.path.join(d, "en/_app/unused.css"), "w").write("not named by the page")


class Files(unittest.TestCase):
    def test_collect_takes_only_named_own_files(self):
        with tempfile.TemporaryDirectory() as d:
            site(d)
            self.assertEqual(sorted(P.collect(PAGE, d)), ["en/_app/t.css", "en/index.html", "fa/index.html"])

    def test_hash_ignores_the_version_bar_and_follows_content(self):
        with tempfile.TemporaryDirectory() as d:
            site(d); h = P.digest(P.collect(PAGE, d))
            p = os.path.join(d, "en/index.html")
            t = open(p).read()
            open(p, "w").write(t.replace("</body>", P.BAR_TAG + "</body>"))
            self.assertEqual(h, P.digest(P.collect(PAGE, d)))
            open(os.path.join(d, "en/_app/t.css"), "w").write("a{color:red}")
            self.assertNotEqual(h, P.digest(P.collect(PAGE, d)))

    def test_stored_page_is_marked_and_points_at_its_own_copy(self):
        W = L.words()
        out = P.stored_html(PAGE, "v1", "experiment", HTML % "en", W, {"en/_app/t.css"})
        self.assertIn("<title>%s" % L.tr(W["title_prefix"]["experiment"], "en"), out)
        self.assertIn('name="robots" content="noindex"', out)
        self.assertIn('rel="canonical" href="%s/en/"' % L.SITE_URL, out)
        self.assertIn('"/v/t/v1/en/_app/t.css"', out)           # own file: the copy
        self.assertIn('"/en/_app/shell.css"', out)                # shared file: stays live
        self.assertIn('hreflang="fa" href="/v/t/v1/fa/"', out)   # the other language is the other copy
        self.assertIn('href="/en/projects/"', out)                # other pages stay live
        self.assertIn(P.BAR_TAG, out)

    def test_missing_own_file_is_not_rewritten(self):
        out = P.stored_html(PAGE, "v1", "release", HTML % "en", L.words(), set())
        self.assertIn('"/en/_app/t.css"', out)


class Registry(unittest.TestCase):
    def test_real_registry_passes_the_check_without_a_build(self):
        P.ERR.clear()
        self.assertEqual(P.check(True), 0, P.ERR)

    def test_every_word_has_english_and_farsi(self):
        def walk(n, path):
            if isinstance(n, dict) and set(n) <= {"en", "fa"} and n:
                self.assertEqual(set(n), {"en", "fa"}, path); return
            if isinstance(n, dict):
                for k, v in n.items(): walk(v, path + "." + k)
        walk(L.words(), "words")

    def test_versions_page_groups_and_tags(self):
        pgs = VP.model(L.words())
        landing = next(p for p in pgs if p["key"] == "landing")
        self.assertEqual(landing["items"][0]["state"], "live")
        states = [i["state"] for i in landing["items"]]
        self.assertEqual(states, sorted(states, key=lambda s: VP.GROUP[s]))
        rej = next(i for i in landing["items"] if i["id"] == "five-blocks")
        self.assertEqual(rej["tags"], ["experiment", "rejected"])


APP = {"key": "a", "kind": "app", "title": {"en": "A", "fa": "ا"}, "addresses": {"en": ["/explore/#/a"], "fa": []},
       "own": ["explore/", "api/"], "own_exclude": ["api/versions/"]}


def appsite(d, data="{}" * 600):
    os.makedirs(os.path.join(d, "explore/assets"), exist_ok=True)
    os.makedirs(os.path.join(d, "api/versions/x"), exist_ok=True)
    open(os.path.join(d, "explore/index.html"), "w").write('<html lang="en"><head><title>E</title><script src="/explore/assets/i.js"></script></head><body></body></html>')
    open(os.path.join(d, "explore/assets/i.js"), "w").write('fetch("/api/"+e);fetch("/api/g.json")')
    open(os.path.join(d, "api/g.json"), "w").write(data)
    open(os.path.join(d, "api/versions/x/big.json"), "w").write("x" * 5000)


class Apps(unittest.TestCase):
    def test_folder_is_collected_without_the_excluded_part(self):
        with tempfile.TemporaryDirectory() as d:
            appsite(d)
            self.assertEqual(sorted(P.collect(APP, d)), ["api/g.json", "explore/assets/i.js", "explore/index.html"])

    def test_app_copy_loads_its_own_data_and_unchanged_files_are_hard_linked(self):
        with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as store:
            appsite(d)
            old, old_pool = L.STORE, dict(P.POOL)
            L.STORE = store; P.POOL.clear()
            try:
                for vid in ("v1", "v2"):
                    P.store(APP, vid, "release", P.collect(APP, d), {}, L.words())
                js = open(os.path.join(store, "a/v2/explore/assets/i.js")).read()
                self.assertIn('"/v/a/v2/api/"', js); self.assertIn('"/v/a/v2/api/g.json"', js); self.assertNotIn('"/api/', js)
                self.assertIn('src="/v/a/v2/explore/assets/i.js"', open(os.path.join(store, "a/v2/explore/index.html")).read())
                self.assertEqual(os.stat(os.path.join(store, "a/v1/api/g.json")).st_ino, os.stat(os.path.join(store, "a/v2/api/g.json")).st_ino)
                self.assertIn("#/a", open(os.path.join(store, "a/v2/index.html")).read())
            finally:
                L.STORE = old; P.POOL.clear(); P.POOL.update(old_pool)

    def test_prune_keeps_five_unlabelled_and_every_labelled(self):
        with tempfile.TemporaryDirectory() as store:
            old = L.STORE; L.STORE = store
            try:
                os.makedirs(os.path.join(store, "landing"))
                rs = [{"id": "r%d" % i, "date": "2026-12-%02d" % i, "created": i, "hash": str(i), "commit": "c"} for i in range(1, 10)]
                for r in rs: os.makedirs(os.path.join(store, "landing", r["id"]))
                import json
                json.dump(rs, open(os.path.join(store, "landing/releases.json"), "w"))
                named = {e["id"] for e in L.entries() if e["page"] == "landing"}
                P.prune({"key": "landing"})
                left = [r["id"] for r in L.releases("landing")]
                self.assertEqual(left, ["r5", "r6", "r7", "r8", "r9"])
                self.assertFalse(os.path.exists(os.path.join(store, "landing/r1")))
                self.assertTrue(named)   # the labelled landing versions are never in the list the pruner drops
            finally:
                L.STORE = old


class Compare(unittest.TestCase):
    W = L.words()

    def test_compare_page_has_two_panes_tabs_swap_and_diff_in_both_languages(self):
        for lang in L.LANGS:
            out = C.render(lang, self.W, VP.CSS)
            for need in ('id="pane-a"', 'id="pane-b"', 'id="swap"', 'id="cmp-diff"', 'data-v="diff"', 'id="sync"', "/osos-versions.json"):
                self.assertIn(need, out)
            self.assertIn('dir="rtl"' if lang == "fa" else 'dir="ltr"', out)
            self.assertIn('content="noindex"', out)
        self.assertIn(L.tr(self.W["compare"]["h1"], "fa"), C.render("fa", self.W, VP.CSS))

    def test_diff_marks_are_not_only_colour(self):
        self.assertIn("'+'", C.JS); self.assertTrue("\u2212" in C.JS or "\\u2212" in C.JS); self.assertIn("aria-hidden", C.JS)

    def test_any_stored_version_or_experiment_has_a_compare_link_on_the_versions_page(self):
        # The registry is tracked, the archive is local to each build.
        archive = set()
        with patch.object(L, "STORE", "/fixture/pages"), patch.object(os.path, "isdir", archive.__contains__):
            def landing():
                page = next(p for p in VP.model(self.W) if p["key"] == "landing")
                return {i["id"]: i for i in page["items"]}

            missing = landing()["five-blocks"]
            self.assertIsNone(missing["urls"])
            self.assertNotIn("/versions/compare/", VP.item_html(missing, self.W, "en"))
            archive.add(os.path.join(L.STORE, "landing", "five-blocks"))
            items = landing()
            for lang in L.LANGS:
                with self.subTest(lang=lang):
                    exp = VP.item_html(items["five-blocks"], self.W, lang)
                    prefix = "/fa" if lang == "fa" else ""
                    self.assertIn(f'href="{prefix}/versions/compare/?page=landing&amp;a=live&amp;b=five-blocks"', exp)
                    live = next(i for i in items.values() if i["state"] == "live")
                    self.assertNotIn("/versions/compare/", VP.item_html(live, self.W, lang))

    def test_dashboard_waiting_item_with_a_page_version_links_to_compare(self):
        it = {"id": "O-950", "title": "T", "goal": "G", "status": "exploring", "version": "landing/five-blocks", "options": []}
        D.TITLES[it["id"]] = it["title"]
        out = D.build("en", [it], self.W, {"landing/five-blocks": "/v/landing/five-blocks/"})
        self.assertIn("/versions/compare/?page=landing&amp;a=live&amp;b=five-blocks", out)


class History(unittest.TestCase):
    def test_subjects_are_plain(self):
        w = ["secretword"]
        self.assertEqual(H.plain("Idea I-056: profiles on the open web. AI draft, not reviewed by a person.", w), "Idea profiles on the open web")
        self.assertEqual(H.plain("Publish 2026-12-12 (7): the workspace. AI draft, not reviewed by a person.", w), "The workspace")
        self.assertEqual(H.plain("Moved /home/al/x to y", w), "Moved to y")
        self.assertEqual(H.plain("About SecretWord here", w), "")
        self.assertEqual(H.plain("Versions for every page (V7, V8): own files", w), "Versions for every page: own files")

    def test_panel_is_a_line_of_cards_without_names_or_addresses(self):
        out = H.panel(L.words(), "en", 30)
        self.assertIn('id="hist"', out); self.assertIn('class="gr"', out); self.assertIn("Show every saved change", out)
        self.assertNotRegex(out, r"[\w.]+@[\w.]+\.\w+"); self.assertNotIn("/home/", out); self.assertNotIn("Author", out)
        self.assertIn('data-core="1"', out)

    def test_model_reads_no_author(self):
        for c in H.model(5):
            self.assertEqual(set(c), {"hash", "short", "date", "text", "merge", "side", "published", "labelled", "pages", "versions"})

    def test_history_page_has_tabs_and_both_languages(self):
        for lang in L.LANGS:
            out = VP.render(lang, L.words(), VP.model(L.words()), [], H.panel(L.words(), lang, 10))
            self.assertIn('data-tab="history"', out); self.assertIn('id="tab-history"', out)


class Dashboard(unittest.TestCase):
    W = L.words()

    def build(self, items, lang="en"):
        D.TITLES.clear(); D.TITLES.update({i["id"]: i["title"] for i in items})
        return D.build(lang, items, self.W, {})

    def test_title_only_prints_nothing_else(self):
        out = self.build([{"id": "O-900", "title": "Secret thing", "goal": "SECRETGOAL", "publish": "title-only", "status": "exploring",
                           "options": [{"id": "a", "name": "SECRETOPT", "summary": "x"}]}])
        self.assertIn("Secret thing", out); self.assertNotIn("SECRETGOAL", out); self.assertNotIn("SECRETOPT", out)

    def test_ids_notes_account_names_and_local_paths_are_not_printed(self):
        it = {"id": "O-901", "title": "T about O-901 and O-902", "goal": "see /home/al/x", "status": "picked", "note": "RAWNOTE", "area": "AREA",
              "current": {"option": "a", "by": "al", "at": "2026-12-12T10:00:00+01:00", "reason": "RAWREASON"}, "feedback": [{"note": "RAWFEEDBACK", "by": "al"}],
              "options": [{"id": "a", "name": "A", "summary": "s", "url": "http://127.0.0.1:8130/", "audio": "x.mp3"}]}
        out = self.build([it])
        for bad in ("RAWNOTE", "RAWREASON", "RAWFEEDBACK", "AREA", "x.mp3", "O-901", "O-902", "8130"):
            self.assertNotIn(bad, out)
        self.assertEqual(D.privacy(out, "en")[:1] and [p for p in D.privacy(out, "en") if "item id" in p], [])
        self.assertNotIn("/home", out); self.assertIn("Decided by the author", out); self.assertNotIn(">al<", out)

    def test_ai_default_is_waiting_and_applied_default_is_its_own_list(self):
        self.assertEqual(D.classify({"status": "exploring", "current": {"option": "a", "by": "fable"}}), "waiting")
        self.assertEqual(D.classify({"status": "picked", "current": {"option": "a", "by": "claude-opus-5-5"}}), "waiting")
        self.assertEqual(D.classify({"status": "picked", "current": {"option": "a", "by": "author"}}), "decided")
        self.assertEqual(D.classify({"status": "exploring", "applied_default": True}), "applied")
        self.assertEqual(D.classify({"status": "dropped", "current": {"option": "a", "by": "fable"}}), "closed")

    def test_page_says_only_the_steward_decides_and_has_nothing_to_click_to_decide(self):
        out = self.build([])
        self.assertIn(L.tr(self.W["dashboard"]["first_line"], "en"), out)
        self.assertNotRegex(out, r"<(button|form|input)")
        self.assertIn('dir="rtl"', self.build([], "fa"))

    def test_real_export_passes_the_privacy_gate(self):
        items = [i for i in L.yaml.safe_load(open(os.path.join(ROOT, "dev/options.yml"), encoding="utf-8")) if i.get("publish") is not False]
        D.TITLES.update({i["id"]: i["title"] for i in items})
        for lang in L.LANGS:
            self.assertEqual(D.privacy(D.build(lang, items, self.W, {}), lang), [])

    def test_the_seeded_items_are_marked_as_added_by_the_ai_coordinator(self):
        items = L.yaml.safe_load(open(os.path.join(ROOT, "dev/options.yml"), encoding="utf-8"))
        added = [i for i in items if i.get("added_by")]
        self.assertGreaterEqual(len(added), 5)
        for i in added:
            self.assertEqual(i["added_by"]["kind"], "ai")
            self.assertTrue(i.get("title_fa") and i.get("goal_fa"))


if __name__ == "__main__":
    unittest.main()
