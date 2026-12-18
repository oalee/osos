"""Offline credit, history and source checks. Run with python3 -B tests/test_invited_collab.py."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "editor"))
scratch = tempfile.TemporaryDirectory()
root = Path(scratch.name)
os.environ.update(OSOS_EDITOR_USERS=str(root / "users.json"), OSOS_PRIVACY_LISTS=str(root / "words.txt"))
(root / "words.txt").write_text("privatefixture\n")
import proposals
import server


class InvitedCollab(unittest.TestCase):
    def form(self, second):
        claims = [{"source": source, "statement": "A claim", "evidence": "source", "paragraphs": [key]}
                  for key, source in zip(["one", "two"], ["DOAJ 2023", second])]
        return proposals.check_form({"summary": "Two changes", "claims": claims},
                                    ["one", "two"], lambda text: "privatefixture" in text)["claims"]

    def test_two_references(self):
        a, b = self.form("HTTPS://example.org/study")
        self.assertEqual((a["paragraphs"], a["source"], a["source_url"]), (["one"], "DOAJ 2023", ""))
        self.assertEqual((b["paragraphs"], b["source_url"]), (["two"], "HTTPS://example.org/study"))
        for ref in ("link ; DOAJ 2023", "DOI: 10.1234/567", "گزارش سالانه"):
            self.assertEqual(self.form(ref)[1]["source"], ref)

    def test_source_field_errors(self):
        for ref in ("", "http://", "https://bad link", "ftp://example.org", "www.example.org",
                    "https://example.org:bad", "privatefixture"):
            with self.subTest(ref=ref), self.assertRaises(proposals.Refused) as exc:
                self.form(ref)
            self.assertEqual(exc.exception.source_index, 1)

    def test_history(self):
        repo = root / "paper"
        repo.mkdir()
        def git(*args):
            subprocess.run(["git", "-c", "user.name=Maint", "-c", "user.email=m@example.org",
                            "-c", "commit.gpgsign=false", *args], cwd=repo, check=True)

        git("init", "-q", "-b", "main")
        for version in ("First", "Second"):
            (repo / "a.md").write_text(f"---\ntitle: {version}\noptions:\n  provenance: privatefixture\n---\n\n{version} paragraph.\n")
            git("add", "a.md")
            git("commit", "-qm", "The paper")
        store = server.Store({"roots": [{"label": "Paper", "path": str(repo)}], "review_dir": str(root / "review")})
        user = {"role": "reviewer", "id": "reader", "name": "Dana", "roots": ["Paper"]}
        commits = store.history("Paper/a.md", user)["commits"]
        self.assertEqual(len(commits), 2)
        for commit in commits:
            detail = store.diff("Paper/a.md", commit["hash"], user)
            for key in ("changes", "patch"):
                self.assertIn("paragraph", str(detail[key]))
                self.assertNotIn("privatefixture", str(detail[key]))
                self.assertNotIn("title:", str(detail[key]))


if __name__ == "__main__":
    unittest.main()
