"""Rebuild the public projection without reading a private account or review store."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import warnings
from unittest.mock import patch

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import people
import people_pages
import paper_history


class Pages(unittest.TestCase):
    def setUp(self):
        self.enterContext(warnings.catch_warnings())
        warnings.filterwarnings("ignore", category=ResourceWarning, module="people.*")
        self.repo = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(people, "ROOT", str(self.repo)))
        self.dist = self.repo / "out"
        (self.dist / "api").mkdir(parents=True)
        self.members = self.repo / "site/people"
        self.members.mkdir(parents=True)
        self.git("init", "-q")
        self.profile = self.members / "example-pen.yml"
        self.profile.write_text(yaml.safe_dump(dict(
            id="example-pen", display_name="Example Pen", platform_account=True, test=False, role="Contributor",
            about="Writing & reading", about_fa="مطالعه", projects=["osos"],
            show=dict(commits=True, pages=False, records=False, hours=False, finances=False))))
        for i, change in enumerate(("accept", "comment", "decline", "suggest", "accept")):
            project = "wlf" if i == 4 else "osos"
            path = self.repo / "site/projects" / project / "example.md"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(str(i))
            self.git("add", "site")
            self.git("commit", "-qm", f"Example\n\nChange: {change}\nAccount-credit: example-pen\n\nAI draft, not reviewed by a person.")
        records = [dict(kind="decision", scope="osos", fields={"Contributor": "example-pen"},
                        id="D-472", title="Never expose internal fields"),
                   dict(kind="idea", scope="osos", fields={"Contributor": "somebody-else"}),
                   dict(kind="idea", scope="wlf", fields={"Contributor": "example-pen"})]
        (self.dist / "api/records.json").write_text(json.dumps({"records": records}))
        (self.dist / "api/graph-views.json").write_text(json.dumps({"nodes": [
            dict(kind="person", file="site/people/example-pen.yml", id="person/example-pen")]}))

    def git(self, *args):
        subprocess.run(["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@invalid",
                        "-c", "commit.gpgsign=false", *args], cwd=self.repo, check=True)

    def inject(self):
        subprocess.run([sys.executable, "-B", ROOT/"tools/inject_topbar.py", self.dist], check=True)

    def test_stable_credit(self):
        def credit(extra=""):
            names = paper_history.profiles(self.repo)
            message = "A change\n\nChange: accept\nSuggested-by: Old Pen\nAccount-credit: example-pen" + extra
            event = paper_history.metadata("Owner", "2026-01-01", message, names, {}, set(), False)
            return event["people"]
        self.assertEqual(credit(), ["Example Pen"])
        self.profile.write_text(self.profile.read_text().replace("Example Pen", "New Pen"))
        self.assertEqual(credit(), ["New Pen"])
        self.profile.unlink()
        self.assertEqual(credit(), ["a former contributor"])
        self.assertEqual(credit("\nTest-account: TEST"), [])

    def test_build(self):
        people.main([str(self.dist)])
        result = json.loads((self.dist/"api/people.json").read_text())["people"][0]
        self.assertEqual(result["contributions"], dict(accepted=1, comments=1, records=1))
        self.assertNotIn("commits", result["projects"][0])
        people_pages.build(self.dist)
        self.inject()
        self.inject()
        for lang in ("en", "fa"):
            base = self.dist / lang / "people"
            index = (base / "index.html").read_text()
            self.assertIn(f'/{lang}/people/example-pen/', index)
            if lang == 'fa':
                self.assertIn('account-badge', index)
            else:
                self.assertIn('people-one', index)
            page = (base / "example-pen/index.html").read_text()
            self.assertNotIn("<strong lang=\"en\" dir=\"ltr\">TEST", page)
            self.assertIn("Writing &amp; reading" if lang == "en" else "مطالعه", page)
            self.assertNotIn("Test account" if lang == "en" else "حساب آزمایشی", page)
            self.assertIn(f'/{lang}/projects/osos/', page)
            self.assertEqual(page.count('id="account-noscript"'), 1)
            for hidden in ("http-equiv", "D-472", "Never expose", str(self.repo), "site/people", "somebody-else"):
                self.assertNotIn(hidden, page)
        self.profile.write_text(self.profile.read_text().replace("test: false", "test: true"))
        people.main([str(self.dist)])
        people_pages.build(self.dist)
        self.assertFalse((self.dist / "fa/people/example-pen/index.html").exists())
        self.assertTrue((self.dist / "en/people/ibn-sina/index.html").exists())

    def test_escape(self):
        page = people_pages.member_profile("fa", {"members_h": "افراد"}, dict(
            id="example-pen", display_name="<script>", about_fa="<img src=x>", projects=[]))
        self.assertNotIn("<img", page)
        self.assertIn("&lt;script&gt;", page)

    def test_unlisted(self):
        self.profile.write_text(self.profile.read_text() + "listed: false\n")
        people.main([str(self.dist)])
        people_pages.build(self.dist)
        for lang in ("en", "fa"):
            base = self.dist / lang / "people"
            self.assertNotIn("example-pen", (base / "index.html").read_text())
            self.assertTrue((base / "example-pen/index.html").is_file())


if __name__ == "__main__":
    unittest.main()
