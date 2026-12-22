"""Small public projections of reviewed history. No account or event store access."""
from collections import Counter, defaultdict
from datetime import date, datetime, timezone, timedelta
from hashlib import sha256
import json
import math
import re

from say import record_pages as pages
from say.request_guard import public_record


def enabled(cfg):
    return cfg.get("features", {}).get("record_watch") is True


def eligible(key, entry):
    return (public_record(entry) and pages.valid(key, entry) and not entry.get("discussion_excluded")
            and not entry["versions"][-1].get("redirect") and not pages.INTERNAL.search(entry["url"])
            and not re.search(r"woman[\W_]*life[\W_]*freedom", key + " " + entry["url"], re.I))


def links(dist):
    """Count only reviewed RECORD-LINK edges between released endpoints, once per relation."""
    counts, addresses = Counter(), defaultdict(list)
    file = pages.ROOT / "site/record-links.json"
    if not file.is_file():
        return counts, addresses
    records = {key: (e["kind"], e["url"]) for key, e in pages.catalogue().items()
               if eligible(key, e)
               and (dist / e["url"].strip("/") / "index.html").is_file()}
    papers = dist / "api/papers.json"
    if papers.is_file():
        for slug, row in json.loads(papers.read_text())["papers"].items():
            if (pages.safe(slug) and re.fullmatch(pages.SLUG, slug) and public_record(row)
                    and not row.get("wlf_text") and not row.get("discussion_excluded")
                    and row.get("url") == f"/en/papers/{slug}/"):
                records["paper-"+slug] = ("paper", row["url"])
    allowed = {"addresses": ("idea", ("problem",)), "partly-addresses": ("idea", ("problem",)),
               "works-on": ("project", ("problem", "idea")), "asked-about": ("question", ("paper", "problem", "idea")),
               "reports-on": ("paper", ("project",))}
    seen = set()
    for edge in json.loads(file.read_text()):
        a, b, relation = edge["source"], edge["target"], edge["relation"]
        when = edge.get("accepted")
        if (a not in records or b not in records or relation not in allowed or (a,b,relation) in seen
                or not public_record(edge) or edge.get("state", "accepted") != "accepted"
                or type(when) not in (int, float) or not math.isfinite(when) or when <= 0
                or not all(isinstance(edge.get(k), str) and edge[k].strip() for k in ("why", "location"))):
            continue
        source, target = records[a], records[b]
        if source[0] != allowed[relation][0] or target[0] not in allowed[relation][1]:
            continue
        seen.add((a,b,relation))
        counts.update((source[1], target[1]))
        if relation == "addresses":
            addresses[target[1]].append(when)
    return counts, addresses


def histories(dist, addresses):
    """Emit only changes already on an English History page in this build."""
    result = {}
    for key, entry in pages.catalogue().items():
        url = entry["url"]
        if not eligible(key, entry):
            continue
        page = dist / url.strip("/") / "index.html"
        versions = entry["versions"]
        if not page.is_file() or f'data-record-version="{len(versions)}"' not in page.read_text():
            continue
        changes = []
        for before, after in zip(versions, versions[1:]):
            change = dict(parts=[k for k in pages.PARTS if before["parts"][k] != after["parts"][k]])
            for field in ("day", "by", "accepted", "merged"):
                if after.get(field):
                    if not pages.safe(after[field]):
                        raise ValueError("Check public history.")
                    change[field] = after[field]
            date.fromisoformat(change["day"])
            changes.append(change)
        result[url] = dict(changes=changes, addresses=sorted(addresses.get(url, [])))
    return result


def signals(item, entry, now, reserve=False, evidenced=0):
    """Fields for the browse index. The consumer owns sorting and pagination."""
    versions = entry.get("versions", [])
    days = [date.fromisoformat(v["day"]).isoformat() for v in versions if v.get("accepted") and v.get("day")]
    answered = entry.get("maintainer_answered") is True or any(
        v.get("accepted") and not v.get("self") and v.get("accepted") != v.get("by") for v in versions)
    needs = bool(versions[-1]["parts"]["needs"].strip()) if versions else item["needs"]
    created = entry.get("created") or item["created"]
    candidate = False
    if reserve and created and entry.get("first_look") is True:
        start = datetime.fromisoformat(created)
        candidate = timedelta() <= now - start < timedelta(days=14)
    rotation = None
    if candidate:
        seed = now.date().isoformat() + "|" + item["url"]
        rotation = int.from_bytes(sha256(seed.encode()).digest()[:4])
    return dict(last_accepted=max(days, default=""), open_need=needs and item["state"] in ("open", "active"),
                evidenced_links=evidenced, answering_maintainer=answered, reserved_new=candidate,
                reserved_share=0.2 if reserve else 0, rotation=rotation)


def ranking(cfg, dist):
    if not enabled(cfg):
        return None
    entries = {e["url"]: e for key, e in pages.catalogue().items() if eligible(key, e)}
    now = datetime.now(timezone.utc)
    reserve = cfg["features"].get("record_new_slots") is True
    counts, _ = links(dist)
    return lambda item: signals(item, entries.get(item["url"], {}), now, reserve, counts[item["url"]])
