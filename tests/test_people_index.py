"""PEOPLE-01 acceptance fixtures. Run offline with python3 -B tests/test_people_index.py."""
from datetime import date
import gzip
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import warnings

from bs4 import BeautifulSoup
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"tools"))
import people
import people_pages
import site_search


def fixture(repo):
    """1,000 listed human profiles plus controls which must not enter any human count."""
    site = repo/"site"
    profiles = site/"people"
    profiles.mkdir(parents=True)
    (site/"map").mkdir()
    projects = [dict(slug="river", title="River study", title_fa="پژوهش رود"),
                dict(slug="lake", title="Lake study", title_fa="پژوهش دریاچه"),
                dict(slug="sealed", title="Blind manuscript", blind=True)]
    (site/"map/graph.yml").write_text(yaml.safe_dump(dict(projects=projects)))
    for p in projects:
        path = site/"projects"/p["slug"]
        path.mkdir(parents=True)
        (path/"paper.yml").write_text(yaml.safe_dump(dict(title=p["title"], title_fa=p.get("title_fa"))))
    today = str(date.today())
    def profile(handle, name, **data):
        (profiles/(handle+".yml")).write_text(yaml.safe_dump(dict(
            id=handle, platform_account=True, display_name=name, **data), allow_unicode=True))

    for i in range(1000):
        profile(f"reader{i:04}", "Saba" if i<2 else f"Pen {i:04}",
                languages=["fa" if i%2 == 0 else "en"], role="Reviewer" if i%2 == 0 else "Contributor",
                about_fa="كِيان ۱۲۳" if i == 0 else "", about="A line <with> & words /tmp/private-name I-999 uab123abc" if i == 1 else "",
                projects=["river" if i%2 == 0 else "lake"], joined=today[:7] if i<40 else "2020-03")
    profile("sample", "Synthetic Pen", test=True, projects=["river"])
    profile("secret", "Unlisted Pen", listed=False, projects=["river"], role="Reviewer")
    profile("robot", "Draft Helper", ai=True, run_by="The owner", model="Example model")
    profile("former", "Past Pen", former=True)
    profile("blind", "Hidden reviewer", projects=["sealed"], roles={"sealed": "reviewer"}, listed=False)
    def git(*args):
        subprocess.run(["git", "-c", "user.name=Example", "-c", "user.email=example@invalid",
                        "-c", "commit.gpgsign=false", *args], cwd=repo, check=True)
    git("init", "-q")
    for project, change, pen in [("river", "accept", "reader0000"), ("sealed", "accept", "blind"),
                                  ("sealed", "comment", "reader0000"), ("river", "decline", "reader0000")]:
        path = site/"projects"/project/"manuscript.md"
        path.write_text(change)
        git("add", str(path))
        git("commit", "-qm", "Secret subject /tmp/not-public\n\nChange: "+change+
            "\nAccount-credit: "+pen+"\nThread: I-999\n\nAI draft, not reviewed by a person.")
    def comment(handle, slug="river", **data):
        return dict(kind="comment", date=today, scope=slug, fields={"Contributor": handle},
                    id="C-456", body="Private thread", **data)
    records = [comment("reader0000") for _ in range(5000)]
    records.extend(comment(f"reader{i:04}", "lake" if i%2 else "river") for i in range(1, 101))
    records.extend([comment("reader0000", private=True), comment("reader0000", visibility="blind"),
                    comment("blind", "sealed"), comment("secret"), comment("sample")])
    dist = repo/"out"
    (dist/"api").mkdir(parents=True)
    (dist/"api/records.json").write_text(json.dumps(dict(records=records)))
    with patch.object(people, "ROOT", str(repo)):
        people.main([dist])
    people_pages.build(dist)
    return dist


class People(unittest.TestCase):
    def setUp(self):
        self.enterContext(warnings.catch_warnings())
        warnings.filterwarnings("ignore", category=ResourceWarning, module="people.*")

    def test_grant_projection(self):
        import sqlite3
        sys.path.insert(0, str(ROOT/"editor"))
        import identity
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.execute("CREATE TABLE roles(uid, project, role)")
        db.executemany("INSERT INTO roles VALUES(?,?,?)", [
            ("pen", "Public", "reviewer"), ("pen", "Closed", "author"),
            ("pen", "Other", "maintainer"), ("pen", "Site", "reader")])
        with patch.object(identity, "PUBLIC_PROJECTS", {"Public": "open-science-civic-tech",
                                                       "Closed": "wlf-propaganda", "Site": "osos"}):
            self.assertEqual(identity.public_roles(db, "pen"), {"open-science-civic-tech": "reviewer"})
            self.assertEqual(identity.public_projects(db, "pen"), ["open-science-civic-tech"])

    def test_scale_and_visibility(self):
        repo = Path(self.enterContext(tempfile.TemporaryDirectory()))
        dist = fixture(repo)
        node = os.environ.get("NODE") or shutil.which("node")
        if node:
            subprocess.run([node, ROOT/"tests/people_client.cjs", dist], check=True)
        profiles = {p["id"]: p for p in json.loads((dist/"api/people.json").read_text())["people"]}
        self.assertEqual(profiles["blind"]["work"], [])
        self.assertEqual(profiles["blind"]["projects"], [])
        self.assertFalse(profiles["blind"]["roles"])
        self.assertEqual(profiles["reader0000"]["contributions"], dict(comments=5000, accepted=1, records=0))
        for lang in ("en", "fa"):
            base = dist/lang/"people"
            def html(route=""):
                return BeautifulSoup((base/route/"index.html").read_text(), "html.parser")
            page = html()
            self.assertEqual(page.html["dir"], "rtl" if lang == "fa" else "ltr")
            if lang == "en":
                self.assertEqual(len(page.select(".people-one ol li")), 20)
                self.assertEqual(len(html("page/50").select("ol li")), 20)
                self.assertEqual(len(json.loads((base/"rows.json").read_text())),
                                 1001 + len(people_pages.pos.load()["people"]))
                self.assertIn("type=agents", str(html("browse/agents")))
                self.assertNotIn("Unlisted Pen", html("secret").text)
            else:
                self.assertEqual(page.select_one("[data-tab][aria-current]")["data-tab"], "active")
                self.assertEqual(len(page.select(".item-row")), 50)
                self.assertEqual(len(page.select("#science .prow")), len(people_pages.flat(people_pages.pos.load())))
            self.assertNotIn("Synthetic Pen", str(page))
            self.assertNotIn("Unlisted Pen", page.text)
            self.assertTrue(html("secret").select_one('meta[content=noindex]'))
            self.assertNotIn("sample", profiles)
            self.assertFalse((base/"sample/index.html").exists())
            self.assertTrue(html("robot").select_one(".initial.ai"))
            self.assertIn("Example model", html("robot").text)
            if lang == "fa":
                self.assertIn("Draft Helper", html("browse/agents").select_one(".item-list").text)
                self.assertNotIn("Draft Helper", page.select_one(".item-list").text)
            self.assertNotIn("Synthetic Pen", str(site_search.page(base/"index.html", f"/{lang}/people/", lang)))
            for key in ("secret", "former", "blind"):
                if lang == "en" and key == "former":
                    self.assertFalse((base/key/"index.html").exists())
                else:
                    self.assertIsNone(site_search.page(base/key/"index.html", f"/{lang}/people/{key}/", lang))
            if lang == "fa":
                config = json.loads((base/"labels.json").read_text())
                self.assertEqual(config["totals"], dict(active=101, all=1000, reviewers=500, new=40))
                self.assertEqual(set(config["sort"]), {"active", "new", "name"})
                self.assertEqual(config["facets"]["all"]["lang"], dict(en=500, fa=500))
                self.assertEqual(len(html("browse/tab/all/page/20").select(".item-row")), 50)
                self.assertEqual(len(html("browse/lang/fa/all/page/10").select(".item-row")), 50)
                self.assertEqual(len(html("browse/role/reviewer/all").select(".item-row")), 50)
                self.assertTrue(html("browse/filters").select_one('a[href*="/project/lake/"]'))
            pen = base/"reader0000"
            self.assertEqual(len(html("reader0000").select(".item-row")), 10)
            totals = json.loads((pen/"labels.json").read_text())["totals"]
            self.assertEqual(totals, dict(overview=10, comments=5000, accepted=1, projects=1, papers=1))
            for key, route in (("papers", "papers"), ("projects", "projects"), ("accepted", "papers")):
                self.assertEqual(html(f"reader0000/browse/tab/{key}").select_one(".item-row a")["href"],
                                 f"/{lang}/{route}/river/")
            last = html("reader0000/browse/tab/comments/page/100")
            self.assertEqual(len(last.select(".item-row")), 50)
            self.assertEqual(last.select_one(".item-list")["start"], "4951")
            self.assertFalse((pen/"browse/tab/comments/page/101").exists())
            self.assertLess(len(gzip.compress((base/"index.html").read_bytes())), 200000)
            for path in (base/"rows.json", pen/"rows.json", base/"blind/index.html", base/"labels.json"):
                if lang == "en" and path == base/"labels.json":
                    self.assertFalse(path.exists())
                    continue
                self.assertNotRegex(path.read_text(), r"sealed|Blind manuscript|Unlisted Pen|Synthetic Pen|"
                                                      r"Secret subject|I-999|C-456|/tmp/|uab123abc|Private thread|/home/")
        # Reuse the same DIST. Remove a profile and unlist another, retiring its previous filters/pages.
        keep = [dict(profiles["reader0001"], listed=False), profiles["reader0002"]]
        (dist/"api/people.json").write_text(json.dumps(dict(people=keep)))
        people_pages.build(dist)
        for lang in ("en", "fa"):
            base = dist/lang/"people"
            self.assertFalse(list((base/"reader0000").rglob("*.*")))
            self.assertTrue((base/"reader0001/index.html").exists())
            self.assertNotIn("reader0001", (base/"rows.json").read_text())
            self.assertNotIn("reader0001", (base/"index.html").read_text())
            self.assertFalse((base/"browse/tab/all/page/20/index.html").exists())
            if lang == "en":
                self.assertFalse((base/"page/50/index.html").exists())
                continue
            self.assertEqual(json.loads((base/"labels.json").read_text())["defaultTab"], "all")


if __name__ == "__main__":
    unittest.main()
