"""Reviewed English snapshots. Public builds never open the accounts database."""
from datetime import datetime
from functools import lru_cache
from html import escape
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
ROUTE = "/account/records/"
SLUG = r"[a-z][a-z0-9-]{0,79}"
PARTS = {"title": "Title", "summary": "Summary", "body": "Body", "needs": "Needs"}
LIMITS = {"title": 90, "summary": 600, "body": 6000, "needs": 600}
INTERNAL = re.compile(r"\b(?:[a-z]+-\d+|[ucsx][0-9a-f]{6,}|[cs](?=[a-z0-9]*\d)[a-z0-9]{4,8}|[0-9a-f]{7,64})\b", re.I)


def safe(text):
    return (isinstance(text, str) and not INTERNAL.search(text)
            and not re.search(r"[\\/@\x00-\x09\x0b-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069]|file:|wlf", text, re.I))


def valid(key, entry):
    kind = entry["kind"]
    if (kind not in ("idea", "problem", "question", "project") or not re.fullmatch(SLUG, key)
            or not safe(key) or entry.get("blind") or entry.get("wlf_text")
            or not re.fullmatch(fr'/en/{kind}s/(?:[a-z0-9-]+/)+', entry["url"])
            or "wlf" in entry["url"] or not safe(entry["writer"]) or not entry["writer"].strip()
            or datetime.fromisoformat(entry["created"]).tzinfo is None or not entry["versions"]):
        return False
    for v in entry["versions"]:
        if set(v["parts"]) != PARTS.keys() or not v["parts"]["title"].strip():
            return False
        for part, text in v["parts"].items():
            if not safe(text) or len(text) > LIMITS[part]:
                return False
        if not all(safe(v.get(k, "")) for k in ("by", "accepted", "why", "reason", "day", "summary")):
            return False
    return True


@lru_cache(maxsize=1)
def catalogue():
    data = json.loads((ROOT / "site/record-versions.json").read_text())
    if not all(valid(k, v) for k, v in data.items()) or len({v["url"] for v in data.values()}) != len(data):
        raise ValueError("Check reviewed record versions.")
    return data


def credit(entry, versions, t):
    improved = dict.fromkeys(v["by"] for v in versions if v.get("accepted"))
    body = t("Written by") + " <bdi>" + escape(entry["writer"]) + "</bdi>"
    if improved:
        body += " · " + t("Improved by") + " " + ", ".join("<bdi>" + escape(n) + "</bdi>" for n in improved)
    return "<p>" + body + "</p>"


def note(v, t):
    if not v.get("by"):
        return ""
    line = t("Proposed by") if v.get("accepted") else t("Edited by")
    line += ' <bdi>' + escape(v["by"]) + '</bdi> · ' + escape(v["day"])
    if v.get("accepted"):
        self_only = v.get("self") and not (v.get("merged") or v.get("redirect") or v.get("action"))
        line += ' · ' + (t("Accepted by the proposer") if self_only else
                         t("Accepted by") + ' <bdi>' + escape(v["accepted"]) + '</bdi>')
    if v.get("action") and v.get("summary"):
        line = '<strong>' + escape(v["summary"]) + '</strong> · ' + line
    return '<p>' + line + '</p>' + ''.join('<p dir="auto">' + escape(v[k]) + '</p>'
                                            for k in ("why", "reason") if v.get(k))


@lru_cache(maxsize=1)
def settings():
    return json.loads((ROOT / "editor/config.json").read_text())


def released(url, kind, t):
    """Match canonical addresses only. The human-readable slug travels through sign-in."""
    for key, entry in catalogue().items():
        if entry["url"] != url or entry["kind"] != kind or not valid(key, entry):
            continue
        versions = entry["versions"]
        n = len(versions)
        from say import record_structure, record_watch
        watch = record_watch.enabled(settings())
        body = (f'<div hidden data-record-version="{n}" data-search-ignore></div>' if watch else "")
        body += credit(entry, versions, t) + record_structure.panel(key, entry, t)
        cfg = settings()
        owner = cfg.get("record_owners", {}).get(key, {})
        if (cfg["features"].get("record_proposals") is True and owner.get("author")
                and not owner.get("blind") and not owner.get("wlf_text")):
            body += f'<a href="{ROUTE}?record={key}&amp;new">{t("Propose a change")}</a>'
            if (not record_structure.children(entry) and not versions[-1].get("redirect")
                    and not INTERNAL.search(url)
                    and not any(obj.get(k) for obj in (owner, entry) for k in ("private", "discussion_excluded"))):
                body += f' <a href="/account/record-merge/?record={key}">{t("Move, retype or relevel")}</a>'
        anchor = ' id="record-history"' if watch else ""
        body += f'<details{anchor}><summary>{t("History")} ({n})</summary>'
        for i in reversed(range(n)):
            v = versions[i]
            body += f'<h3>{t("Version")} {i+1}</h3>' + note(v, t)
            if i:
                body += '<details><summary>' + t("Compare with version") + f' {i}</summary>'
                if v.get("action"):
                    body += '<p>' + escape(v["summary"]) + '</p>'
                for part, label in PARTS.items():
                    old, new = versions[i-1]["parts"][part], v["parts"][part]
                    if old != new:
                        body += (f'<p><strong>{t(label)}</strong></p><p dir="auto"><del>{escape(old)}</del></p>'
                                 f'<p dir="auto"><ins>{escape(new)}</ins></p>')
                body += '</details>'
        return versions[-1]["parts"], '<section lang="en" dir="ltr">' + body + '</details></section>'
    return None, ""
