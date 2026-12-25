"""Public work surfaces. Run python3 -B tests/test_project_work.py offline."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

from bs4 import BeautifulSoup
import yaml

from test_internal_links import Build, internal_links, project_pages as pages
from tools import board_sync as board


class Work(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = board.public_projects()
        cls.tpl = (board.ROOT / "shell/project.html").read_text()
        cls.root = Build("/fixture")

    def setUp(self):
        Build.files.clear()
        # Synthetic screening words only. No local privacy sources in this suite.
        privacy = patch.object(board.privacy_scan, "LISTS", [board.ROOT / "LICENSE-MIT.txt"])
        privacy.start()
        self.addCleanup(privacy.stop)
        env = patch.dict("os.environ", OSOS_PRIVACY_LISTS="LICENSE-MIT.txt")
        env.start()
        self.addCleanup(env.stop)

    def render(self, slug, **flags):
        base = f"en/projects/{slug}"
        entry = dict(title="A <project>", doors=[dict(id="history", url="/git/changes", state="ok")], **flags)
        row = dict(paper={"url": f"/en/papers/{slug}/"})
        nav = pages.project_work(self.root, self.tpl, slug, entry, row, self.catalog)
        if nav:
            (self.root / base / "index.html").write_text(nav)
        return nav

    def page(self, slug, tab):
        path = self.root / "en/projects" / slug / tab / "index.html"
        return BeautifulSoup(path.read_text(), "html.parser")

    def test_public_layout_and_empty_default(self):
        for lang in ("en", "fa"):
            (self.root / lang / "dead-ends/index.html").write_text("")
        for slug in self.catalog:
            nav = self.render(slug)
            self.assertIn('aria-current="page">Overview', nav)
            page = BeautifulSoup(nav, "html.parser")
            repo = "/git/" + self.catalog[slug]["repo"]
            self.assertEqual(page.select_one("[data-tab=source]")["href"], repo)
            self.assertEqual(page.select_one("[data-tab=history]")["href"], repo + "/commits/branch/main")
            for tab in ("work", "plan", "issues"):
                doc = self.page(slug, tab)
                self.assertEqual(doc.h1.text, "A <project>")
                self.assertEqual([a.text for a in doc.select(".pw-tabs a")][:-1],
                                 ["Overview", "Work", "Plan", "Issues", "Source", "History"])
                self.assertEqual(doc.select(".pw-tabs a")[-1]["href"], f"/en/dead-ends/?project={slug}")
                self.assertEqual(doc.select_one(".pw-tabs [aria-current]").text.lower(), tab)
                self.assertTrue(doc.select_one('link[rel=canonical]')["href"].endswith(
                    f"/en/projects/{slug}/{tab}/"))
                self.assertNotIn("/home/", str(doc))
        for path in ["about/index.html", "problems/index.html", "finances/index.html",
                     "projects/index.html", "papers/open-science-civic-tech/index.html",
                     "roadmap/index.html", "roadmap/work/index.html"]:
            (self.root / "en" / path).write_text("")
        for path in ["en/", "fa/", "fa/projects/", "fa/finances/", "fa/roadmap/", "fa/how-it-works/"]:
            (self.root / path / "index.html").write_text("")
        for css in ("shell", "project", "pcards", "roadmap"):
            (self.root / "en/_app" / (css + ".css")).write_text("")
        self.assertEqual(internal_links.missing_links(self.root), {})
        self.assertIn("No work", self.page("qa", "work").text)
        self.assertEqual(board.inventory("qa", catalog=self.catalog), [])
        self.assertTrue(board.INVENTORY.samefile(board.ROOT / "docs/board/inventory.yml"))
        self.assertTrue(self.page("osos", "plan").select(".rm-track"))

    def test_no_private_views_or_sync(self):
        with patch.object(board, "inventory", side_effect=AssertionError), patch.object(board, "Forge") as api:
            for slug in ("wlf-propaganda", "unlisted", "../osos"):
                self.assertFalse(self.render(slug))
                with patch.object(sys, "argv", ["board_sync.py", "apply", "--project", slug]), \
                        self.assertRaises(board.BoardError):
                    board.main()
            api.assert_not_called()
            for flags in (dict(blind=True), dict(private=True), dict(visibility="internal"), dict(public=False)):
                self.assertFalse(self.render("qa", **flags))
        self.assertFalse(Build.files)

    def test_hidden_graph_entries_and_editor_roots_are_not_public(self):
        entries = [dict(slug=s, repo="osos/osos", **f) for s, f in
                   [("hidden", dict(private=True)), ("blind", dict(blind=True)),
                    ("unknown", dict(visibility="unlisted")), ("paper", {}), ("wlf-copy", {})]]
        config = dict(blind_roots=["A"], proposals=dict(papers={"A": dict(slug="paper")}))
        with patch.object(Path, "read_text", side_effect=[
                yaml.safe_dump(dict(projects=entries)), "{}", json.dumps(config)]):
            self.assertEqual(board.public_projects(), {})

    def test_seed_dates_iteration_and_research_terms(self):
        slug = "taiwan-digital-democracy"
        rows = board.inventory(slug)
        self.assertTrue(all(r["ai_draft"] for r in rows))
        self.render(slug)
        work = self.page(slug, "work")
        self.assertEqual(len(work.select(".rm-lane")), len(board.COLUMNS))
        self.assertIn("2026-W53 · 28 Dec – 3 Jan", work.text)
        self.assertEqual(len(self.page(slug, "plan").select(".rm-track")), 2)
        issues = self.page(slug, "issues")
        self.assertIn("Errors", issues.text)
        self.assertNotIn("bug", issues.text.lower())
        for r in rows:
            self.assertNotIn(r["id"], issues.text)
        self.assertNotIn("pw-reports", str(issues))

    def test_paper_and_study_sources(self):
        slug = "open-science-civic-tech"
        self.render(slug)
        doc = self.page(slug, "issues")
        self.assertEqual(doc.select_one("[data-paper-issues]")["data-paper-issues"], slug)
        self.assertIn("unsupported claims?", doc.text)
        self.assertIsNone(doc.find("h2", string="Errors"))
        self.assertNotIn("pw-reports", str(doc))
        self.assertNotIn("threads", str(doc))
        with patch.object(Path, "is_file", return_value=True), patch.object(
                Path, "read_text", return_value="steps: [{title: Collect examples, state: now}]"):
            self.assertIn("Collect examples", pages.study_stages("example"))


if __name__ == "__main__":
    unittest.main()
