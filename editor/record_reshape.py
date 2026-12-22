"""Plan changes of place for the structural proposal journal.

Keys stay stable. The catalogue is a released prefix, so use the latest accepted
placement even if a wording edit has been accepted since or publication is pending.
"""
import re

from say import record_pages as pages

ACTIONS = {"move": "Move", "retype": "Retype", "relevel": "Relevel"}
KINDS = ("problem", "idea", "question", "project")
LEVELS = {"world": "In the world", "project": "In a project", "open-science": "Open science"}
FIELDS = ("kind", "url", "level", "parent", "project", "addresses", "related", "facts", "evidence")


def current(entry, history):
    latest = next((v["placement"] for v in reversed(history) if "placement" in v), {})
    return {**entry, **latest}


def children(db, key):
    # A released parent may have changed since the last build.
    found = {k for k, entry in pages.catalogue().items() if entry.get("parent") == key}
    for child, parent in db.execute("""WITH latest AS (
            SELECT record,max(number) AS number FROM record_versions
            WHERE json_type(snapshot,'$.placement') IS NOT NULL GROUP BY record)
            SELECT record,json_extract(snapshot,'$.placement.parent')
            FROM record_versions JOIN latest USING(record,number)"""):
        if parent == key:
            found.add(child)
        else:
            found.discard(child)
    return sorted(found)


def placement(entry):
    return {k: entry[k] for k in FIELDS if k in entry}


def valid(entry):
    """Placement is included in release candidates. Keep the public fields narrow."""
    if (set(entry) - set(FIELDS) or entry.get("kind") not in KINDS
            or entry.get("level", "world") not in LEVELS
            or not re.fullmatch(fr'/en/{entry["kind"]}s/(?:[a-z0-9-]+/)+', entry.get("url", ""))
            or pages.INTERNAL.search(entry["url"]) or "wlf" in entry["url"]):
        return False
    for field in ("parent", "project", "addresses", "related"):
        value = entry.get(field)
        if value is None:
            continue
        keys = [value] if field in ("parent", "project") else value
        if not isinstance(keys, list) or not all(pages.safe(k) and re.fullmatch(pages.SLUG, k) for k in keys):
            return False
    return all(isinstance(entry.get(k, []), list) and safe_evidence(entry.get(k, []))
               for k in ("facts", "evidence"))


def safe_evidence(value):
    # Preserve the reviewed translations, provenance and checked flags together.
    if isinstance(value, dict):
        return all(k not in ("private", "uid", "ticket", "token", "wlf_text", "blind")
                   and pages.safe(k) and safe_evidence(v) for k, v in value.items())
    if isinstance(value, list):
        return all(safe_evidence(v) for v in value)
    if isinstance(value, str):
        return bool(pages.safe(value) or re.fullmatch(r"https://[a-zA-Z0-9.-]+/[^\\\s@]*", value))
    return value is None or isinstance(value, (int, float))


def fixed(entry):
    return entry["kind"] == "problem" and entry.get("level") == "open-science" and not entry.get("parent")


def add_link(entry, field, target):
    entry[field] = list(dict.fromkeys([*entry.get(field, []), target]))


def plan(db, key, first, data, lookup, error):
    """Only lookup resolves related records. Never accept client URLs, roles or snapshots."""
    op = data["op"]
    entry = first["entry"]
    kind = entry["kind"]
    level = entry.get("level", "world")
    if not valid(placement(entry)):
        raise error(409, "Check the released record first.")
    if fixed(entry):
        raise error(400, "The four open science problems are fixed.")
    after = placement(entry)
    after["level"] = level
    updates = {key: after}
    sides = [key]
    path = []
    summary = ACTIONS[op]
    if op == "move":
        parent = data.get("parent", "")
        if not parent or parent == entry.get("parent"):
            raise error(400, "Choose a new parent.")
        seen = {key}
        ancestor = parent
        while ancestor:
            if ancestor in seen:
                raise error(400, "A record cannot be its own ancestor.")
            seen.add(ancestor)
            wider = lookup(ancestor)
            other = wider["entry"]
            if other["kind"] != kind:
                raise error(400, "Choose a parent of the same kind.")
            if ancestor == parent:
                summary += " under " + wider["parts"]["title"]
            ancestor = other.get("parent")
        sides.append(parent)
        after["parent"] = parent
        path = [parent]
    elif op == "relevel":
        new = data.get("level")
        project = data.get("project") if new == "project" else None
        if new not in LEVELS or new == level or (new == "open-science" and kind == "problem"):
            raise error(400, "Choose a different level. The four open science problems are fixed.")
        project_key = project if new == "project" else entry.get("project")
        summary += " from " + LEVELS[level].lower() + " to " + LEVELS[new].lower()
        if "project" in (level, new):
            if not project_key or project_key == key:
                raise error(400, "Choose the project.")
            rec = lookup(project_key)
            if rec["entry"]["kind"] != "project":
                raise error(400, "Choose a project.")
            sides.append(project_key)
            summary += " · " + rec["parts"]["title"]
        after.update(level=new, project=project)
        path = [new] + ([project] if project else [])
    else:
        new = data.get("kind")
        if new not in KINDS or new == kind:
            raise error(400, "Choose a different kind.")
        after.update(kind=new, parent=None)
        summary += f" from {kind} to {new}"
        if kind == "idea":
            for problem in entry.get("addresses", []):
                add_link(after, "related", problem)
            after["addresses"] = []
        if new == "idea":
            target = data.get("addresses")
            if not target or target == key:
                raise error(400, "Which problem does this idea address?")
            problem = lookup(target)
            if problem["entry"]["kind"] != "problem":
                raise error(400, "Choose a problem this idea addresses.")
            add_link(after, "addresses", target)
            summary += " addressing " + problem["parts"]["title"]
            if kind == "problem":
                after["evidence"] = [*entry.get("evidence", []), *entry.get("facts", [])]
                after["facts"] = []
        if entry.get("parent"):
            add_link(after, "related", entry["parent"])
        for child in children(db, key):
            old = lookup(child)["entry"]
            if old["kind"] != kind or child == key:
                raise error(409, "Check the child records first.")
            updates[child] = dict(placement(old), parent=None)
            add_link(updates[child], "related", key)
            add_link(after, "addresses" if kind == "problem" and new == "idea" else "related", child)

    # A permanent redirect must never point back to a previously used address.
    slug = entry["url"].rstrip("/").split("/")[-1]
    prefix = f'/en/{after["kind"]}s/'
    url = prefix + "/".join([*path, slug]) + "/"
    if url == entry["url"] or db.execute("SELECT 1 FROM record_routes WHERE url=?", (url,)).fetchone():
        url = prefix + f'changes/{first["version"]+1}/{slug}/'
    if (pages.INTERNAL.search(url) or any(row["url"] == url for row in pages.catalogue().values())
            or db.execute("SELECT 1 FROM record_routes WHERE url=? OR target_url=?", (url, url)).fetchone()):
        raise error(409, "The new address is already in use.")
    after["url"] = url
    if any(not valid(change) for change in updates.values()):
        raise error(409, "Check the related records first.")
    return dict(sides=sides, updates=updates, summary=summary)
