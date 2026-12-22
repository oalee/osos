"""Public record addresses and the English detail hook. No account data in builds."""
from functools import lru_cache
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
ROUTE = "/account/maintain/"
SLUG = re.compile(r"[a-z][a-z0-9-]{0,79}")
INTERNAL = re.compile(r"wlf|\b(?:[a-z]+-\d+|[ucsx][0-9a-f]{6,}|[cs](?=[a-z0-9]*\d)[a-z0-9]{4,8}|[0-9a-f]{7,64})\b", re.I)


def public(value):
    return (isinstance(value, str) and value.strip() and not INTERNAL.search(value)
            and not re.search(r"[\\/@<>\x00-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069]|file:", value, re.I))


@lru_cache(maxsize=1)
def catalogue():
    path = ROOT / "site/record-versions.json"
    return json.loads(path.read_text()) if path.exists() else {}


def source(cfg, key):
    """Match only reviewed English detail addresses, even with every switch on."""
    if (cfg.get("features", {}).get("record_adopt") is not True
            or not SLUG.fullmatch(key) or not public(key)):
        return
    owner = cfg.get("record_owners", {}).get(key)
    entry = catalogue().get(key)
    if not owner or not entry or any(x.get(k) for x in (owner, entry) for k in ("wlf_text", "blind", "private")):
        return
    kind = entry["kind"]
    url = entry["url"]
    topic = owner.get("topic", "")
    if (not owner.get("author") or kind not in ("idea", "problem", "question", "project")
            or not re.fullmatch(fr"/en/{kind}s/(?:[a-z0-9-]+/)+", url) or INTERNAL.search(url)
            or not SLUG.fullmatch(topic) or not public(topic) or not public(entry["writer"])
            or not public(entry["versions"][-1]["parts"]["title"])):
        return
    return entry, owner


def address(key):
    return ROUTE + "?record=" + key


@lru_cache(maxsize=1)
def addresses():
    cfg = json.loads((ROOT / "editor/config.json").read_text())
    result = {}
    for key in cfg.get("record_owners", {}):
        pair = source(cfg, key)
        if pair:
            entry, owner = pair
            result[entry["url"]] = (key, owner.get("maintained"))
    return result


def more(url, t):
    from say import record_pages, record_structure
    notice, links = "", []
    if url in addresses():
        key, maintained = addresses()[url]
        caption = t("Maintainers and adoption")
        if maintained is False:
            notice = '<p>' + t("No maintainer.") + '</p>'
            caption = t("Adopt this record")
        links.append(f'<a href="{address(key)}">{caption}</a>')
    cfg = record_pages.settings()
    if cfg["features"].get("record_merge") is True:
        for key, entry in record_pages.catalogue().items():
            owner = cfg.get("record_owners", {}).get(key, {})
            if (entry["url"] == url and owner.get("author") and not record_structure.children(entry)
                    and not entry["versions"][-1].get("redirect") and not INTERNAL.search(url)
                    and record_pages.valid(key, entry)
                    and not any(obj.get(k) for obj in (owner, entry)
                                for k in ("wlf_text", "blind", "private", "discussion_excluded"))):
                links.append(f'<a href="/account/record-merge/?record={key}">{t("Merge or split")}</a>')
    if not links:
        return ""
    return (notice + '<details data-search-ignore><summary>' + t("More") +
            '</summary>' + " · ".join(links) + '</details>')
