"""Offline credit checks. Run python3 -B tests/test_test_accounts.py [--site DIST]."""
from collections import defaultdict
from html import unescape
import json
from pathlib import Path
import re
import sys
import unittest
from unittest.mock import patch

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import credit_labels
import doors
import paper_history
import paper_lists
import people
import people_index
import people_pages
import project_pages
import vision_score
import versions
import versions_history

SITE = ROOT / "site/_build/staging/html"
SLUG = "open-science-civic-tech"


def profiles():
    for path in (ROOT / "site/people").rglob("*.yml"):
        profile = yaml.safe_load(path.read_text())
        if credit_labels.is_test(profile):
            yield profile


def leaks(files):
    # No public test routes are needed today. In particular a closed details
    # element, noindex or a test badge does not exempt a directory or byline.
    names = [p["display_name"].casefold() for p in profiles()]
    for path, text in files:
        text = " ".join(unescape(text).casefold().split())
        if any(name in text for name in names):
            yield path
        elif "<" in text and any(name in re.sub(r"<[^>]*>", "", text) for name in names):
            yield path


def scan(site):
    extensions = {".html", ".htm", ".json", ".jsonl", ".xml", ".rss", ".atom",
                  ".js", ".mjs", ".txt", ".csv", ".md", ".svg"}
    files = (p for p in site.rglob("*") if p.suffix.lower() in extensions
             and not p.is_symlink() and p.is_file())
    return list(leaks((str(p.relative_to(site)), p.read_text()) for p in files))


class Credits(unittest.TestCase):
    def test_public_build(self):
        files = {}
        def save(path, text):
            files[path.name] = text
        with patch.object(people, "contributions", return_value=defaultdict(list)), \
                patch.object(people.fin, "repo_of", return_value=None), \
                patch.object(Path, "mkdir"), patch.object(Path, "write_text", save):
            people.main(["/fixture"])
        data = json.loads(files["people.json"])
        self.assertIn("maintainer", {p["id"] for p in data["people"]})
        science = people_pages.pos.load()
        people_index.directory(files.__setitem__, "en", data["people"], science, "")
        with patch.object(doors, "git_log", return_value=(0, None, None)), \
                patch.object(doors, "exists", return_value=True), \
                patch.object(doors, "jload", return_value=data):
            entry = doors.build("/fixture")["projects"][SLUG]
        files["doors.json"] = json.dumps(entry)
        row = dict(src="", problems=[], n=[], st="In progress", f="research", q="Why?")
        files["project.html"] = project_pages.overview(row, entry)
        self.assertEqual(list(leaks(files.items())), [])
        if SITE.exists():
            self.assertTrue(any(SITE.rglob("*.html")), "Expected a built site")
            self.assertEqual(scan(SITE), [])

    def test_scan_detects_hidden_names(self):
        name = next(profiles())["display_name"]
        files = {"index.html": "<details>" + name.upper().replace(" ", "&nbsp;") + "</details>",
                 "search.json": json.dumps([name])}
        self.assertEqual(list(leaks(files.items())), list(files))

    def test_history_and_fallback(self):
        names = paper_history.profiles(ROOT)
        for profile in profiles():
            pen = profile["display_name"]
            message = f"Change: accept\nSuggested-by: {pen}\nChange-request: sample"
            for extra in ("", "\nAccount-credit: " + profile["id"]):
                event = paper_history.metadata(pen, "2026-01-01", message + extra, names, {}, set(), False)
                self.assertEqual(event["people"], [])
            with patch.object(paper_lists.subprocess, "check_output",
                              return_value=f"2026-01-01\0{message}\0"):
                change, = paper_lists.accepted(ROOT, Path("/fixture"), SLUG, dict(source="paper.md"))
                self.assertEqual(change[2], [])

    def test_public_history_and_reports(self):
        for profile in profiles():
            pen = profile["display_name"]
            self.assertTrue(credit_labels.test_credit(dict(pen=pen)))
            self.assertTrue(credit_labels.test_credit(dict(profile=profile["id"])))
            subject = pen + ": 1 comment"
            self.assertNotIn(pen, versions_history.plain(subject, []))
            with patch.object(versions.subprocess, "run") as log:
                log.return_value.stdout = "sha|short|date|" + subject
                self.assertEqual(versions.history(".", "paper.md")[0][-1], "…: 1 comment")

    def test_flags_and_count(self):
        for flag in (dict(test=True), dict(test_account=True), dict(role="Contributor (Test Account)")):
            self.assertTrue(credit_labels.is_test(flag))
        expected = sum(not credit_labels.is_test(yaml.safe_load(p.read_text()))
                       for p in (ROOT / "site/people").glob("*.yml"))
        with patch.object(vision_score, "backup_status", return_value={}):
            self.assertFalse(vision_score.check_foundation(
                dict(check=f"people {expected + 1}"), "", {}, {}, None)[0])


if __name__ == "__main__":
    if "--site" in sys.argv:
        index = sys.argv.index("--site")
        SITE = Path(sys.argv.pop(index + 1))
        sys.argv.pop(index)
        if not SITE.is_dir():
            raise SystemExit("Expected a built site directory")
    unittest.main()
