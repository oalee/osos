"""Public idea and problem credit. Inputs are released items and staged public pages only."""
from html import escape, unescape
import json
import os
from pathlib import Path
import re

from say.request_guard import public_record

KEY = re.compile(r"(?:idea|problem)-[a-z0-9][a-z0-9-]{0,111}")
UNSAFE = re.compile(r"[<>@/\\\x00-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069]|"
                    r"\b(?:[a-z]+-\d+|[ucsx][0-9a-f]{6,}|[0-9a-f]{7,})\b|wlf|woman life freedom", re.I)


def safe(value):
    return isinstance(value, str) and 0 < len(value) <= 200 and not UNSAFE.search(value)


def valid(key, source):
    if not KEY.fullmatch(key) or not isinstance(source, dict) or set(source) != {"title", "url", "by"}:
        return False
    kind = key.split("-", 1)[0]
    return (safe(source["title"]) and (source["by"] == "" or safe(source["by"]))
            and isinstance(source["url"], str) and "wlf" not in source["url"]
            and re.fullmatch(r"/en/" + kind + r"s/[a-z0-9][a-z0-9-]*/", source["url"]))


def catalogue(rows, details):
    sources = {}
    for row in rows:
        kind = row["kind"]
        if kind not in ("idea", "problem") or not public_record(row):
            continue
        detail = details[row["url"]]
        if (detail.get("discussion_excluded") or detail.get("same_as") or
                not public_record(detail.get("record") or {}) or
                any("wlf" in project.lower() for project in row.get("project", ()))):
            continue
        title = row["title"]
        key = kind + "-" + re.sub("[^a-z0-9]+", "-", title.lower()).strip("-")[:112].rstrip("-")
        source = dict(title=title, url=row["url"], by=" · ".join(detail.get("people", ())))
        if valid(key, source):
            # A shortened title must never choose between two possible sources.
            sources[key] = None if key in sources else source
    return {key: value for key, value in sources.items() if value}


def released(key):
    """Pin one release, and take no titles, paths or credit from the request."""
    if not KEY.fullmatch(key) or not os.getenv("OSOS_NOTE_PUBLIC"):
        return None
    try:
        root = Path(os.environ["OSOS_NOTE_PUBLIC"]).resolve(strict=True)
        index = root / "api/project-sources.json"
        if index.resolve() != index or index.stat().st_size > 16_000_000:
            return None
        sources = json.loads(index.read_text("utf-8"))
        source = sources.get(key) if isinstance(sources, dict) else None
        if valid(key, source):
            return source
    except (OSError, ValueError, RuntimeError):
        return None


def attribution(source, t):
    credit = ' · <bdi>' + escape(source["by"]) + '</bdi>' if source["by"] else ''
    return ('<p class="built-on">' + t("Built on") + ' <a href="' + escape(source["url"]) + '">' +
            escape(source["title"]) + '</a>' + credit + '</p>')


def backlinks(dist, sources):
    """Only a released standalone project can create a reverse link. Never open private repositories."""
    by_url = {src["url"]: src for src in sources.values()}
    links = {}
    for page in sorted((dist / "en/projects").glob("*/index.html")):
        slug = page.parent.name
        if (not re.fullmatch("[a-z][a-z0-9-]{0,63}", slug) or not safe(slug)
                or page.resolve() != page.absolute() or page.stat().st_size > 200_000):
            continue
        text = page.read_text("utf-8")
        match = re.search(r'<p class="built-on">[^<]*<a href="([^"]+)">([^<]+)</a>', text)
        heading = re.search(r'<h1 dir="auto">([^<]+)</h1>', text)
        lead = re.search(r'<p>Project lead · <bdi>([^<]+)</bdi></p>', text)
        if not (match and heading and lead) or "Test account" in lead[1]:
            continue
        source = by_url.get(match[1])
        title, by = unescape(heading[1]), unescape(lead[1])
        if (source and source["title"] == unescape(match[2]) and safe(title) and safe(by)
                and attribution(source, str) in text):
            links.setdefault(source["url"], []).append((f"/en/projects/{slug}/", title, by))
    return links
