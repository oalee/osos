"""Public record relationships from reviewed snapshots only. No account or intake reads."""
from html import escape
import re

from say import record_pages as pages


def provenance(t):
    """Use the same attribution on discussions, follows, links and history."""
    return t("From the merged record")


def related(data, key, kind=None):
    entry = data.get(key)
    if (not entry or (kind and entry["kind"] != kind) or not pages.valid(key, entry) or entry.get("private")
            or entry.get("discussion_excluded") or pages.INTERNAL.search(entry["url"])):
        raise ValueError("Check the related record.")
    return entry


def kind_at(entry, index):
    """A later retype cannot invalidate an earlier same-kind merge or split."""
    for version in entry["versions"][index+1:]:
        if version.get("action") == "retype" and version.get("previous_url"):
            return version["previous_url"].split("/")[2][:-1]
    return entry["kind"]


def target(data, key):
    kind = data[key]["kind"]
    seen = set()
    while True:
        if key in seen:
            raise ValueError("Circular record redirect.")
        seen.add(key)
        entry = related(data, key, kind)
        redirect = entry["versions"][-1].get("redirect")
        if not redirect:
            return key
        dest = related(data, redirect)
        if not any(v.get("origin") == key and kind_at(dest, i) == kind
                   for i, v in enumerate(dest["versions"])):
            raise ValueError("Both merge histories must be released together.")
        kind = dest["kind"]
        key = redirect


def aliases(entry):
    for version in entry["versions"]:
        if "previous_url" in version:
            url = version["previous_url"]
            if (not re.fullmatch(r"/en/(?:ideas|problems|questions|projects)/(?:[a-z0-9-]+/)+", url)
                    or pages.INTERNAL.search(url) or "wlf" in url):
                raise ValueError("Check the old record address.")
            yield url


def redirects(kind=None):
    data = pages.catalogue()
    taken = {e["url"] for e in data.values()}
    result = {}
    for key, entry in data.items():
        old = list(aliases(entry))
        if not old and not entry["versions"][-1].get("redirect"):
            continue
        url = data[target(data, key)]["url"]
        if entry["url"] != url:
            result[entry["url"]] = url
        for address in old:
            if address in taken or address in result:
                raise ValueError("Duplicate record address.")
            result[address] = url
    return {old:new for old,new in result.items() if not kind or old.startswith(f"/en/{kind}s/")}


def children(entry):
    return next((v["children"] for v in entry["versions"] if "children" in v), [])


def panel(key, entry, t):
    data = pages.catalogue()
    kind = entry["kind"]
    body = ""
    for field, label in (("parent", "Part of"), ("project", "In project"),
                         ("addresses", "Addresses"), ("related", "Related")):
        values = entry.get(field)
        if not values:
            continue
        for other in values if isinstance(values, list) else [values]:
            dest = data[target(data, other)]
            title = escape(dest["versions"][-1]["parts"]["title"])
            body += f'<p>{t(label)} <a href="{dest["url"]}">{title}</a></p>'
    if entry.get("evidence"):
        body += '<h3>' + t("Evidence") + '</h3>'
        for fact in entry["evidence"]:
            if not isinstance(fact, (dict, str)):
                continue
            text = fact if isinstance(fact, str) else fact.get("text", fact.get("en", ""))
            if isinstance(text, dict):
                text = text.get("en", "")
            if text and pages.safe(text):
                body += f'<p>{escape(text)}</p>'
                if isinstance(fact, dict):
                    source = fact.get("source")
                    if source and pages.safe(source):
                        body += f'<p>{t("Source")} · {escape(source)}</p>'
                    if fact.get("checked") is False:
                        body += f'<p>{t("Not checked")}</p>'
    parent = entry["versions"][0].get("parent")
    if parent:
        original = related(data, parent, kind_at(entry, 0))
        if key not in children(original):
            raise ValueError("Missing split parent.")
        title = escape(original["versions"][-1]["parts"]["title"])
        label = "Split from" if "parent" in entry else "Part of"
        body += f'<p>{t(label)} <a href="{original["url"]}">{title}</a></p>'
    parts = children(entry)
    if parts:
        if not 2 <= len(set(parts)) == len(parts) <= 5:
            raise ValueError("Invalid split.")
        body += f'<h3>{t("Split into")} {len(parts)} {t(kind+"s")}</h3><ul>'
        for child in parts:
            part = related(data, child)
            if part["versions"][0].get("parent") != key or kind_at(part, 0) != kind:
                raise ValueError("Missing split child.")
            title = escape(part["versions"][-1]["parts"]["title"])
            body += f'<li><a href="{part["url"]}">{title}</a></li>'
        body += '</ul><p>' + t("Closed to new links") + '</p>'
    origins = [(key, entry)]
    seen = {key}
    for owner, current in origins:
        for i, version in enumerate(current["versions"]):
            if "origin" not in version:
                continue
            slug = version["origin"]
            old = related(data, slug, kind_at(current, i))
            last = old["versions"][-1]
            if (slug in seen or last.get("redirect") != owner or
                    last["parts"]["title"] != version.get("merged")):
                raise ValueError("Check the merged record history.")
            seen.add(slug)
            origins.append((slug, old))
            body += '<h3>' + t("Also asked as") + ' <bdi>' + escape(version["merged"]) + '</bdi></h3>'
            body += pages.credit(old, old["versions"], t)
            body += '<details><summary>' + t("History") + ' · ' + provenance(t) + '</summary>'
            for n, v in reversed(list(enumerate(old["versions"], 1))):
                body += f'<h4>{t("Version")} {n}</h4>' + pages.note(v, t)
                body += ''.join('<p dir="auto">' + escape(text) + '</p>' for text in v["parts"].values() if text)
            body += '</details>'
    return body


def items(rows, detail):
    """Expand released children and reuse the ordinary duplicate and alias pipeline."""
    data = pages.catalogue()
    by_url = {r["url"]:r for r in rows.values()}
    excluded = {r["url"] for k, r in rows.items() if detail[k].get("discussion_excluded")}
    # Resolve a moved split parent before expanding any of its children.
    for entry in data.values():
        for old in aliases(entry):
            if old in by_url:
                by_url.setdefault(entry["url"], by_url[old])
    for key, entry in data.items():
        parent = entry["versions"][0].get("parent")
        if not parent or entry["kind"] == "project":
            continue
        base = related(data, parent, kind_at(entry, 0))
        seen = set()
        while base["versions"][0].get("parent"):
            if base["url"] in seen:
                raise ValueError("Circular split.")
            seen.add(base["url"])
            base = related(data, base["versions"][0]["parent"], kind_at(base, 0))
        original = by_url[base["url"]]
        if entry["url"] in by_url or key in rows or original.get("discussion_excluded"):
            raise ValueError("Split address unavailable.")
        parts = entry["versions"][-1]["parts"]
        day = entry["created"][:10]
        child = dict(id=key, kind=entry["kind"], title=parts["title"], title_fa=parts["title"],
                     summary=parts["summary"] or parts["body"][:200], summary_fa="", url=entry["url"],
                     area=original["area"], topic=original["topic"], topics=original["topics"],
                     state="open", status="open", needs=[], pinned=False, review="reviewed",
                     project=[], projects=[], people=[], writer="", origin=original["origin"],
                     counts=dict.fromkeys(original["counts"], 0), languages=["en"], created=day,
                     updated=entry["versions"][-1]["day"])
        rows[key] = by_url[child["url"]] = child
        detail[key] = dict(original=parts["title"], people=[], record={}, links=[], days=[day],
                           body="", proposed=set())
    for key, entry in data.items():
        parts = children(entry)
        if parts and entry["kind"] != "project":
            parent = by_url[entry["url"]]
            parent["split_into"] = []
            for part in parts:
                child = related(data, part)
                if kind_at(child, 0) != entry["kind"]:
                    raise ValueError("Check the original split.")
                parent["split_into"].append([child["url"], child["versions"][-1]["parts"]["title"]])
    # Give the ordinary duplicate pass an English stub for each former URL.
    # This produces both static redirects and the live reader's alias index.
    redirects_by_url = redirects()
    for entry in data.values():
        old = list(aliases(entry))
        if not old or entry["kind"] == "project":
            continue
        current = entry["url"]
        row = by_url.get(current)
        if not row or row.get("discussion_excluded") or row["url"] in excluded:
            raise ValueError("Missing or unavailable record to reorganize.")
        row.update(url=current, kind=entry["kind"], title=entry["versions"][-1]["parts"]["title"])
        for field in ("level", "parent"):
            if field in entry:
                row[field] = entry[field]
        if "project" in entry:
            project = entry["project"]
            row["project"] = [project] if project else []
            row["projects"] = [related(data, project, "project")["versions"][-1]["parts"]["title"]] if project else []
        by_url[current] = row
        for address in old:
            if address in by_url and by_url[address] is not row:
                raise ValueError("Record address in use.")
            alias = "alias:" + address
            rows[alias] = dict(row, id=alias, url=address, languages=["en"], counts=dict.fromkeys(row["counts"], 0))
            detail[alias] = dict(links=[], proposed=set())
            by_url[address] = rows[alias]
    for key, row in rows.items():
        if row["url"] in redirects_by_url:
            dest = by_url[redirects_by_url[row["url"]]]
            if row.get("discussion_excluded") or dest.get("discussion_excluded"):
                raise ValueError("Unavailable merge.")
            row["kind"] = dest["kind"]
            detail[key].update(same_as=dest["id"], merged_record=True)
