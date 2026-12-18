"""Offline checks for OSOS. AI draft by Codex (GPT-6), not reviewed by a person."""
import argparse
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
import json
from pathlib import Path

import yaml


def timestamp(value):
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def backup(path, now):
    """Check evidence written by deploy/backup.sh without opening an archive."""
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        test = data["restore_test"]
        run, restored = timestamp(data["last_run"]), timestamp(test["at"])
        counts = (data["repositories"], test["repositories_checked"], data["size_mb"])
    except (OSError, ValueError, TypeError, KeyError, yaml.YAMLError):
        return ["invalid or missing backup status"]

    problems = []
    if not run <= restored <= now:
        problems.append("restore timestamp inconsistent with backup or clock")
    if now - run > timedelta(hours=36):
        problems.append("backup older than 36 hours")
    if test["repositories_checked"] != data["repositories"] or not all(
            type(n) is int and n > 0 for n in counts):
        problems.append("invalid size or repository counts")
    if test.get("ok") is not True:
        problems.append("restore test unconfirmed")
    for flag in ("encrypted", "offmachine"):
        if data.get(flag) is not True:
            problems.append(f"{flag} unconfirmed")
    return problems


class Landing(HTMLParser):
    def __init__(self):
        super().__init__()
        self.root = None
        self.body = False
        self.closed = False

    def handle_starttag(self, tag, attrs):
        if tag == "html":
            self.root = dict(attrs)
        if tag == "body":
            self.body = True

    def handle_endtag(self, tag):
        if tag == "html":
            self.closed = True


def release(root):
    """Read one staging/html or releases/<id>/html tree."""
    problems = []
    for lang in ("en", "fa"):
        page = Landing()
        try:
            page.feed((root / lang / "index.html").read_text(encoding="utf-8"))
            page.close()
            attrs = page.root or {}
            if (page.body and page.closed and attrs.get("lang") == lang
                    and (lang != "fa" or attrs.get("dir") == "rtl")):
                continue
        except (OSError, ValueError, AssertionError):
            pass
        problems.append(f"invalid or missing {lang} landing page")

    commits = set()
    for name, field in (("graph", "nodes"), ("records", "records"),
                        ("projects", "projects"), ("qa", "questions")):
        try:
            obj = json.loads((root / "api" / f"{name}.json").read_text(encoding="utf-8"))
            if (isinstance(obj, dict) and isinstance(obj.get(field), list) and obj[field]
                    and isinstance(obj.get("commit"), str) and obj["commit"]):
                commits.add(obj["commit"])
                continue
        except (OSError, ValueError, RecursionError):
            pass
        problems.append(f"invalid or missing {name} feed")
    if len(commits) > 1:
        problems.append("mixed feed commits")
    return problems


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    modes.add_parser("backup").add_argument("status", type=Path)
    modes.add_parser("release").add_argument("html", type=Path)
    args = parser.parse_args()
    if args.mode == "backup":
        problems = backup(args.status, datetime.now(timezone.utc))
    else:
        problems = release(args.html.resolve())
    for message in problems:
        print("FAIL", message)
    if not problems:
        print("OK", args.mode)
    return int(bool(problems))


if __name__ == "__main__":
    raise SystemExit(main())
