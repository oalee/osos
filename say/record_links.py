"""Public English addresses and the shared More menu. No account DB in builds."""
from functools import lru_cache
import re

from say import record_pages as pages, record_maintenance
from say.request_guard import public_record

ROUTE = "/account/links/"
# Source, possible targets, forward, reverse, unconfirmed wording.
RELATIONS = {
    "addresses": ("idea", ("problem",), "Addresses", "Addressed by", "Says it addresses"),
    "partly-addresses": ("idea", ("problem",), "Partly addresses", "Partly addressed by", "Says it partly addresses"),
    "works-on": ("project", ("problem", "idea"), "Works on", "Worked on by", "Says it works on"),
    "asked-about": ("question", ("paper", "problem", "idea"), "Asked about", "Questions about this", "Says it asks about"),
    "reports-on": ("paper", ("project",), "Reports on", "Reported on by", "Says it reports on"),
}


def safe(key, title, url):
    return (re.fullmatch(pages.SLUG, key) and record_maintenance.public(key)
            and record_maintenance.public(title) and not record_maintenance.INTERNAL.search(url)
            and not re.search(r"woman[\W_]*life[\W_]*freedom", key + " " + title + " " + url, re.I))


def enrolled(cfg, key):
    entry = pages.catalogue().get(key)
    owner = cfg.get("record_owners", {}).get(key)
    if (not entry or not owner or not owner.get("author") or key.startswith("paper-")
            or any(not public_record(x) or x.get("wlf_text") or x.get("discussion_excluded")
                   for x in (owner, entry)) or not pages.valid(key, entry)):
        return
    if safe(key, entry["versions"][-1]["parts"]["title"], entry["url"]):
        return entry, owner


def address(key):
    return ROUTE + "?record=" + key


@lru_cache(maxsize=1)
def addresses():
    cfg = pages.settings()
    if cfg["features"].get("record_links") is not True:
        return {}
    result = {}
    for key in cfg.get("record_owners", {}):
        pair = enrolled(cfg, key)
        if pair:
            entry, _ = pair
            result[entry["url"]] = (key, entry["kind"])
    return result


def panel(key, kind, t, more=""):
    """Keep reading and proposing usable without scripts."""
    url = address(key)
    body = ('<script defer src="/en/_app/record-links.js"></script>'
            '<div data-record-links lang="en" dir="ltr" data-search-ignore>'
            f'<a href="{url}">{t("Links and history")}</a></div>')
    if kind != "problem":
        action = f'<a href="{url}&amp;new">{t("Propose a link")}</a>'
        more = (more.replace("</details>", " " + action + "</details>") if more else
                '<details data-search-ignore><summary>' + t("More") + '</summary>' + action + '</details>')
    return body + more


def more(url, t):
    care = record_maintenance.more(url, t)
    pair = addresses().get(url)
    return panel(*pair, t, care) if pair else care


def paper(slug, row, allowed):
    key = "paper-" + slug
    url = f"/en/papers/{slug}/"
    if (slug in allowed and row.get("url") == url and public_record(row)
            and not row.get("wlf_text") and not row.get("discussion_excluded")
            and safe(key, row.get("title"), url)):
        return key, url, row["title"]


def reviewed(links, papers, t, anchor):
    """Build both sides from the same reviewed rows, even with intake closed."""
    from collections import defaultdict
    from html import escape
    groups = defaultdict(list)

    def endpoint(key):
        if key in papers:
            return ("paper", *papers[key])
        item = pages.catalogue().get(key)
        if item and not key.startswith("paper-") and public_record(item) and pages.valid(key, item) and not item.get("discussion_excluded"):
            title = item["versions"][-1]["parts"]["title"]
            if safe(key, title, item["url"]):
                return item["kind"], item["url"], title
        raise ValueError("Missing or withheld record in reviewed links")

    for link in links:
        a, b = link["source"], link["target"]
        source, target = endpoint(a), endpoint(b)
        rel = link["relation"]
        rule = RELATIONS.get(rel)
        if (not rule or source[0] != rule[0] or target[0] not in rule[1]
                or set(link) != {"source","target","relation","why","location","accepted"}
                or type(link["accepted"]) not in (int, float) or not 0 < link["accepted"] < 10**11
                or not record_maintenance.public(link["why"]) or len(link["why"]) > 600
                or len(re.findall(r"[^\W\d_]+", link["why"])) < 2
                or not record_maintenance.public(link["location"]) or len(link["location"]) > 240):
            raise ValueError("Check reviewed link evidence and direction")
        for key, here, other, direction in ((a,source,target,2), (b,target,source,3)):
            groups[key, here, rel, direction].append((link["accepted"], other, link))
    panels = defaultdict(str)
    routes = {}
    for (key, here, rel, direction), rows in groups.items():
        rows.sort(key=lambda r:r[0], reverse=True)
        base = f"/en/links/{key}/{rel}/"
        label = f"{t(RELATIONS[rel][direction])} ({len(rows)})"
        examples = " · ".join(anchor(x[1], x[2]) for _, x, _ in rows[:3])
        panels[here[1]] += "<p>" + anchor(base, label) + " · " + examples + "</p>"
        for start in range(0, len(rows), 25):
            number = start // 25 + 1
            url = base if number == 1 else f"{base}{number}/"
            body = anchor(here[1], here[2]) + "<h1>" + escape(label) + "</h1><p>" + t("Sorted by newest acceptance first") + "</p>"
            for _, other, link in rows[start:start+25]:
                body += ("<h2>" + anchor(other[1], other[2]) + "</h2><p>" + t("Why") +
                         " <bdi>" + escape(link["why"]) + "</bdi></p><p>" + t("Where to look") +
                         " <bdi>" + escape(link["location"]) + "</bdi></p>")
            if number > 1:
                body += anchor(base if number == 2 else f"{base}{number-1}/", t("Previous page"))
            if start + 25 < len(rows):
                body += anchor(f"{base}{number+1}/", t("Next page"))
            routes[url] = label, body
    return panels, routes
