"""Public repository navigation, offline with no mirror clones or credentials."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import mock_open, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import mirror_projects as mirrors


class Repositories(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.graph = mirrors.load_yaml("site/map/graph.yml")
        cls.repos = mirrors.load_yaml("projects/repos.yml")

    def test_all_readmes(self):
        main = mirrors.PUBLIC + "/git/osos/osos"
        self.check_routes((ROOT / "README.md").read_text(), "CONTRIBUTING.md")
        for slug, spec in self.repos.items():
            with self.subTest(slug=slug):
                info = mirrors.info(slug, self.graph)
                connected = mirrors.connected_section(slug, self.graph, self.repos)
                with patch.object(mirrors, "open", side_effect=self.open_source):
                    page = mirrors.readme(slug, info, "abcdef0", "Private /home/test P-123",
                                          spec.get("fork_of"), connected=connected)
                self.check_routes(page, main + "/src/branch/main/CONTRIBUTING.md")
                self.assertTrue(page.startswith("# " + mirrors.brand.EN + " · " + info["title"]))
                self.assertIn(f"/en/projects/{slug}/", page)
                self.assertIn("/en/questions/" if slug == "qa" else f"/en/{slug}/", page)
                self.assertIn("read-only mirror", page)
                self.assertIn(main + "/commit/abcdef0", page)
                self.assertNotRegex(page, r"/home/|/tmp/|~/|P-123|Private /|revised in the open")
                if spec.get("fork_of"):
                    self.assertIn(main.rsplit("/", 1)[0] + "/" + spec["fork_of"], page)

    @staticmethod
    def open_source(path, *args, **kwargs):
        if str(path).endswith("doors.json"):
            raise FileNotFoundError
        return open(path, *args, **kwargs)

    def check_routes(self, page, rules):
        for target in (rules, mirrors.PUBLIC + "/en/contribute/code/",
                       mirrors.PUBLIC + "/en/contribute/tasks/send/"):
            self.assertIn(f"]({target})", page)
        self.assertIn("git format-patch main --stdout > change.patch", page)
        self.assertIn("Patch upload and push-to-propose are off", page)

    def test_doors(self):
        doors = [{"label": "Read", "state": "ok", "url": "/en/questions/"},
                 {"id": "P-123", "state": "ok", "url": "/en/internal/"}]
        data = {"projects": {"qa": {"doors": doors}}}
        with patch.object(mirrors, "open", mock_open(read_data=json.dumps(data))):
            line = mirrors.doors_line("qa")
        self.assertIn(f"[Read]({mirrors.PUBLIC}/en/questions/)", line)
        self.assertNotIn("P-123", line)

    def test_metadata_and_topics(self):
        for slug in ["osos", *self.repos]:
            with self.subTest(slug=slug):
                info = mirrors.info(slug, self.graph)
                data = mirrors.metadata(slug, info, self.repos.get(slug, {}).get("fork_of"))
                site = "/en/" if slug == "osos" else f"/en/projects/{slug}/"
                self.assertEqual(data["website"], mirrors.PUBLIC + site)
                self.assertIn("/en/contribute/code/", data["description"])
                self.assertLessEqual(len(data["description"]), 250)
                topics = mirrors.topics_of(slug)
                self.assertGreaterEqual(len(topics), 2)
                self.assertEqual(len(set(topics)), len(topics))
                for topic in topics:
                    self.assertRegex(topic, "^[a-z0-9-]+$")

    def test_release_uses_only_the_audited_manuscript_mirror(self):
        script = (ROOT / "publish.sh").read_text()
        preflight = "tools/mirror_projects.py --dry-run wlf-propaganda || exit 1"
        self.assertTrue(preflight in script)
        self.assertLess(script.index(preflight), script.index("tools/mirror_projects.py --run"))
        self.assertFalse(any("push" in line and ("$PAPER" in line or "wlf-propaganda.git" in line)
                             for line in script.splitlines()))

    def test_main_metadata_without_mirroring(self):
        with patch.object(sys, "argv", ["mirror_projects.py", "--run", "osos"]), \
                patch.object(mirrors, "admin_secret", return_value="fixture"), \
                patch.object(mirrors, "sh", return_value="fixture"), \
                patch.object(mirrors, "api", return_value=(204, b"")) as api:
            self.assertEqual(mirrors.main(), 0)
        self.assertEqual([call.args[:2] for call in api.call_args_list],
                         [("PATCH", "/api/v1/repos/osos/osos"),
                          ("PUT", "/api/v1/repos/osos/osos/topics")])

    def test_metadata_failure_is_reported(self):
        with patch.object(mirrors, "api", return_value=(403, b"")) as api:
            with self.assertRaisesRegex(RuntimeError, "403"):
                mirrors.set_metadata("qa", {}, None)
            api.assert_called_once_with("PATCH", "/api/v1/repos/osos/qa", {}, None)


if __name__ == "__main__":
    unittest.main()
