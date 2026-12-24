"""One-way paper activity mirror. No network client, credentials or editor writes.

Call sync with an approved release directory and an injected Forgejo Contents
API transport. See docs/system/forge-bridge.md for the repository boundary.
"""
import brand
import base64
from datetime import datetime
import hashlib
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

import feeds
from versions_lib import tr

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "editor"))
import features
import proposals

ATOM = "{" + feeds.ATOM + "}"
REPOSITORY = "/api/v1/repos/osos/paper-activity/contents/"
WORDS = {
    "heading": {"en": "Paper activity"},
    "notice": {"en": f"Read-only copy from {brand.EN}."},
    "change": {"en": "Change accepted"},
    "error": {"en": "Error report made public"},
}


def _paper(config, slug):
    """Require one unambiguous public manuscript, even with every switch on."""
    settings = config.get("proposals") or {}
    papers = settings.get("papers", {})
    labels = [key for key, paper in papers.items() if paper.get("slug") == slug]
    if len(labels) != 1 or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
        raise ValueError("Unknown paper")
    label = labels[0]
    paper = papers[label]
    roots = [r for r in config.get("roots", []) if r["label"] == label]
    if (len(roots) != 1 or label not in settings.get("allow", [])
            or label in config.get("private_roots", []) or label in config.get("blind_roots", [])
            or label == (config.get("sandbox") or {}).get("root") or paper.get("wlf_text")
            or not re.fullmatch(r"[\w.-]+\.md", paper.get("doc", ""))
            or proposals.forbidden(slug, label, roots[0]["path"], roots[0].get("bib"),
                                   paper["doc"], Path(roots[0]["path"]) / paper["doc"],
                                   config.get("projects", {}).get(label))):
        raise ValueError("Unavailable paper")
    return feeds.ORIGIN + f"/en/papers/{slug}/"


def _render(raw, slug, paper):
    """Project only fixed event labels, UTC times and a canonical reader link."""
    feed = ET.fromstring(raw)
    if (feed.tag != ATOM + "feed"
            or feed.findtext(ATOM + "id") != feeds.ORIGIN + f"/en/feeds/{slug}.atom"):
        raise ValueError("Wrong public feed")

    words = {key: tr(value, "en") for key, value in WORDS.items()}
    lines = [f"# [{words['heading']}]({paper})", "", words["notice"], ""]
    seen = set()
    for entry in feed.findall(ATOM + "entry"):
        # feeds.paper_events adds optional public pen credit after this separator.
        # Neither credit nor any other free text travels to the forge.
        title = entry.findtext(ATOM + "title", "")
        if title.partition(" · ")[0] == words["change"]:
            label = words["change"]
        elif title == words["error"]:
            label = words["error"]
        else:
            continue
        key = entry.findtext(ATOM + "id")
        link = entry.find(ATOM + "link")
        if not key or key in seen or link is None or link.get("href") != paper:
            raise ValueError("Invalid public event")
        seen.add(key)
        when = datetime.strptime(entry.findtext(ATOM + "updated", ""), "%Y-%m-%dT%H:%M:%SZ")
        lines.append(f"- {when:%Y-%m-%d %H:%M:%S} UTC · [{label}]({paper})")
    return ("\n".join(lines) + "\n").encode(), len(seen)


def sync(config, release, slug, request):
    """Return off, unchanged or updated. request(method, path, body) -> (status, dict)."""
    if not features.enabled(config, "forge_bridge"):
        return "off"
    paper = _paper(config, slug)
    source = Path(release) / "en/feeds" / (slug + ".atom")
    if not source.resolve().is_relative_to(Path(release).resolve()):
        raise ValueError("Feed outside release")
    content, count = _render(source.read_bytes(), slug, paper)

    # Replace the whole projection atomically. The only remote input is the
    # blob version for an idempotent retry and conditional update.
    path = REPOSITORY + slug + ".md"
    status, meta = request("GET", path, None)
    body = {"message": "Refresh public paper activity",
            "content": base64.b64encode(content).decode("ascii")}
    if status == 200:
        sha = meta.get("sha", "")
        if meta.get("type") != "file" or not re.fullmatch("[0-9a-f]{40}", sha):
            raise ValueError("Unexpected forge entry")
        blob = b"blob %d\0" % len(content) + content
        if hashlib.sha1(blob, usedforsecurity=False).hexdigest() == sha:
            return "unchanged"
        body["sha"] = sha
        method = "PUT"
    elif status == 404:
        if not count:
            return "unchanged"
        method = "POST"
    else:
        raise RuntimeError("Cannot check forge entry")
    status, _ = request(method, path, body)
    if status not in (200, 201):
        raise RuntimeError("Cannot update forge entry")
    return "updated"
