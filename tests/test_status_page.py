"""Offline platform Overview. Run python3 -B tests/test_status_page.py."""
import json
import re
import sys
import unittest
from unittest.mock import patch

from bs4 import BeautifulSoup
import yaml

from test_internal_links import Build, project_pages
from tools import brand, how_page, status_page
from tools.build_hooks import roadmap

ROOT = status_page.ROOT


def parse(text):
    return BeautifulSoup(text, "html.parser")


def pages():
    """Render the project shell with synthetic links and no board or editor service."""
    root = Build("/fixture")
    tpl = (ROOT / "shell/project.html").read_text().replace(
        "</head>", '<link rel="stylesheet" href="/en/_app/roadmap.css"></head>')
    entry = dict(title=brand.EN + " platform", doors=[dict(id="history", url="/git/changes", state="ok")])
    row = dict(s="osos", src="/git/osos/osos", problems=[], n=[], st="In progress", f="platform",
               q="How can people check science together?")
    with patch.object(project_pages, "work_views", return_value={}):
        nav = project_pages.project_work(root, tpl, "osos", entry, row, {"osos": {}})
    body = project_pages.overview(row, entry, nav=nav)
    en = tpl.replace("{{TITLE}}", entry["title"]).replace("{{DESC}}", "").replace("{{SLUG}}", "osos")
    return {"en": brand.expand(en.replace("{{BODY}}", body)),
            "fa": (root / "fa/projects/osos/index.html").read_text()}


class StatusPage(unittest.TestCase):
    def setUp(self):
        self.addCleanup(Build.files.clear)
        self.words = yaml.safe_load((ROOT / "site/projects/osos/status.yml").read_text())
        self.cfg = json.loads((ROOT / "editor/config.json").read_text())
        self.plan = yaml.safe_load((ROOT / "docs/board/roadmap.yml").read_text())
        self.gates = [i for i in self.plan["items"] if i.get("gate")]

    def render(self, lang="en", visits=None):
        return parse(status_page.blocks(lang, self.words[lang], self.cfg, self.gates, visits))

    def test_project_entry_in_both_languages(self):
        for lang, page in pages().items():
            doc = parse(page)
            self.assertEqual(doc.html["dir"], "rtl" if lang == "fa" else "ltr")
            self.assertFalse(doc.select('meta[http-equiv="refresh"]'))
            url = f"/{lang}/projects/osos/"
            self.assertTrue(doc.select_one("link[rel=canonical]")["href"].endswith(url))
            self.assertEqual(doc.select_one(".pw-tabs [aria-current]")["href"], url)
            sections = doc.select(".pw-tabs + .platform-status > section")
            self.assertEqual([s.h2.text for s in sections],
                             [self.words[lang][k] for k in ("works", "testing", "needed")])
            self.assertEqual(len(sections[-1].select("li")), 4)
            self.assertIn(f'/{lang}/roadmap/', [a["href"] for a in sections[1].select("a")])
            self.assertNotRegex(doc.get_text(), r"/home/|STATUS-PAGE|open_copies|five-readers|BrandName")
            how = parse(how_page.page(how_page.config(), lang))
            self.assertTrue(how.find("a", href=url))
            if lang == "en":
                self.assertEqual(doc.select_one(".summary-help a")["href"], "#ways-to-help")
                self.assertIsNotNone(doc.find(id="ways-to-help"))
        self.assertIn('href="/en/projects/osos/"', roadmap.overview(self.plan, 2027))

    def test_farsi_roadmap_keeps_reader_content_on_rebuild(self):
        root = Build("/fixture")
        page = root / "fa/roadmap/index.html"
        page.write_text('<h1 dir="rtl">نقشهٔ راه</h1><article>متن</article>')
        roadmap.build(root)
        roadmap.build(root)
        doc = parse(page.read_text())
        self.assertEqual(len(doc.find_all("a", href="/fa/projects/osos/")), 1)
        self.assertEqual(doc.article.text, "متن")

    def test_audited_actions_and_version_follow_config(self):
        audit = (ROOT / "docs/design/access-audit.md").read_text()
        names = set(re.findall(r"^\| `([a-z_]+)` \|", audit, re.M))
        self.assertTrue({"open_copies", "error_pilot", "following"} <= names)
        msg = self.render().section.text
        for phrase in ("pen name", "private copy", "report errors", "follow updates"):
            self.assertIn(phrase, msg)
        paper = next(p for p in self.cfg["proposals"]["papers"].values() if p["slug"] == status_page.PAPER)
        paper["released_version"] = 37
        self.assertIn("version 37", self.render().text)
        self.assertIn("۳۷", self.render("fa").text)
        self.cfg["features"]["open_copies"] = False
        self.assertIn("report errors", self.render().text)
        self.assertNotIn("propose", self.render().text)
        self.cfg.update(signup="closed", features={"paper_release": True})
        self.assertEqual(self.render().section.p.text, self.words["en"]["read"])

    def test_private_paper_or_missing_catalogue(self):
        self.cfg["proposals"]["allow"] = []
        self.cfg.pop("follow_release_api")
        text = self.render().section.text
        for key in ("follow", "report", "report_only"):
            self.assertNotIn(self.words["en"][key], text)
        self.assertNotIn("private copy", text)

    def test_gate_advances_and_missing_measurements_are_distinct(self):
        first, second = self.gates[:2]
        first["result"].update(count=0, goal=8)
        self.assertIn("0 of 8 outside readers", self.render().text)
        first["result"]["count"] = 3
        self.assertIn("۳ از ۸", self.render("fa").text)
        first["state"] = "done"
        second["result"]["count"] = 1
        self.assertIn("1 of 2 outside contributors", self.render().text)
        self.assertIn(second["test"]["fa"], self.render("fa").text)
        for missing in ({}, {"count": False, "goal": 3, "en": "people"}, None):
            second["result"] = missing
            self.assertEqual(self.render().select_one("section:nth-child(2) strong").text, "not measured yet")

    def test_views_are_aggregated_and_never_used_as_test_results(self):
        rows = [dict(day="2026-12-24", page="/en/", count=7), dict(day="2026-12-23", page="/fa/", count=4)]
        before = self.render()
        after = self.render(visits=rows)
        self.assertIn("not measured yet", before.section.text)
        self.assertIn("11 · 2026-12-23 – 2026-12-24", after.section.text)
        self.assertEqual(before.select("section")[1], after.select("section")[1])
        for bad in ([], [{}], [dict(count=True, day="2026-12-23")], [dict(count=3, day="invalid")]):
            self.assertIn(self.words["fa"]["unknown"], self.render("fa", bad).section.text)

    def test_optional_ledger_is_read_at_build_time(self):
        root = Build("/fixture")
        for path in ("editor/config.json", "docs/board/roadmap.yml", "site/projects/osos/status.yml"):
            (root / path).write_text((ROOT / path).read_text())
        with patch.object(status_page, "ROOT", root):
            self.assertIn("not measured yet", status_page.render()["en"])
            ledger = root / "site/finances/visits.yml"
            ledger.write_text("[]")
            self.assertIn(self.words["fa"]["unknown"], status_page.render()["fa"])
            ledger.write_text("- {day: '2026-12-23', page: /fa/example/, count: 48}")
            html = status_page.render()
            self.assertIn("48 ·", html["en"])
            self.assertIn("۴۸ ·", html["fa"])
            self.assertNotIn("/fa/example/", html["en"])


if __name__ == "__main__":
    if sys.argv[1:] == ["--pages"]:
        print(json.dumps(pages()))
    else:
        unittest.main()
