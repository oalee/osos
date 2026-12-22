"""Read-only English tidy-up checks for ORG-04.

python3 -B tools/tidy_queue.py prints an offline report grouped by area. The
account view uses the same checks on its reviewed, enrolled release only.
Neither input is an intake ticket. Missing dates never imply an old item.
"""
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re
import unicodedata

import idea_map

SOLUTION = re.compile(r'^\s*(?:we\s+need|a\s+platform\s+for|an\s+ai\s+that)\b', re.I)
AI_LABEL = "AI suggestion, not checked by a person"
OTHER = "unassigned"
FIELDS = {kind: name for name, (kind, _) in idea_map.PLACEMENT_LINKS.items()
          if kind in ("idea", "question", "project")}


@dataclass(frozen=True)
class Suggestion:
    key: str
    action: str
    reason: str
    other: str = ""
    model: str = ""
    relation: str = ""
    new_problem: str = ""


def sentence(text):
    """Match the intake sentence exactly, allowing cosmetic differences only."""
    return " ".join(unicodedata.normalize("NFC", text).casefold().split()).rstrip(".?!")


def checks(items, now, *, links=(), suggestions=()):
    """Group once across areas. Do not compare every pair in a duplicate set.

    A parent and a typed link answer different questions. A top-level item
    already placed through a project or link need not acquire a second place.
    """
    children = {r["parent"] for r in items.values() if r.get("parent")}
    flat = Counter(r["parent"] for k, r in items.items() if r.get("parent") and k not in children)
    linked = set()
    for a, b in links:
        if a != b:
            linked.update((a, b))
    for k, r in items.items():
        for rel in (*idea_map.PLACEMENT_LINKS, "related"):
            for target in r.get(rel, ()):
                if target != k:
                    linked.update((k, target))

    queues = defaultdict(list)

    def add(s):
        queues[items[s.key].get("area") or OTHER].append(s)

    for missing in idea_map.unplaced(items):
        key = missing["id"]
        if not items[key].get("parent"):
            add(Suggestion(key, "move", missing["reason"] + "."))

    seen = {}
    aging = defaultdict(list)
    cutoff = now and now - timedelta(days=30)
    for k, r in items.items():
        if k not in linked and r.get("created") and (cutoff is None or r["created"] <= cutoff):
            aging[r.get("area") or OTHER].append((r["created"], k))
        if flat[k] > 20:
            add(Suggestion(k, "split", f"{flat[k]} children sit directly here without a smaller group."))
        title = sentence(r["title"])
        if title:
            other = seen.setdefault((r["kind"], title), k)
            if other != k:
                add(Suggestion(k, "merge", "Another item of the same kind has the same opening sentence.", other))
        if r["kind"] == "problem":
            for field in ("title", "summary", "body"):
                match = SOLUTION.match(r.get(field, ""))
                if match:
                    add(Suggestion(k, "retype", f'“{match[0].strip()}” sounds like a way to solve a problem.'))
                    break
    drafted = set()
    for s in suggestions:
        if s.key in items and (not s.other or s.other in items):
            add(s)
            if s.relation:
                drafted.add(s.key)
    # Put age candidates last, oldest first. A cached index can stop at the
    # first young record even if the area has millions of recent additions.
    for group in aging.values():
        for _, key in sorted(group):
            if key not in drafted:
                add(Suggestion(key, "link", "At least 30 days old with no incoming or outgoing links."))
    return dict(queues)


def link_drafts(items, decisions):
    """Read queue-only drafts. Drop stale quotations, links and ambiguous rows."""
    import ideas
    data = ideas.load("site/map/link-suggestions.yml")
    if not isinstance(data, dict) or data.get("label") != AI_LABEL:
        return
    rows, model = data.get("suggestions"), data.get("model")
    if not isinstance(rows, list) or not isinstance(model, str) or not re.fullmatch(r"[a-zA-Z0-9._-]{1,60}", model):
        return
    sources = Counter(r["source"] for r in rows if isinstance(r, dict) and isinstance(r.get("source"), str))
    for draft in rows:
        if not isinstance(draft, dict) or not all(isinstance(v, str) for v in draft.values()):
            continue
        key, field = draft.get("source"), draft.get("relation")
        row = items.get(key)
        if (not row or sources[key] != 1 or row.get("excluded") or not field
                or field != FIELDS.get(row["kind"]) or (key, draft.get("target")) in decisions):
            continue
        # A screened subject (e.g. a paper excluded from collaboration)
        # does not place its source in the English preview.
        if any(not items.get(t, {}).get("excluded") for t in row.get(field, ())):
            continue
        target, title = draft.get("target", ""), draft.get("new_problem", "")
        if bool(target) == bool(title) or title != title.strip() or len(title) > 90:
            continue
        if target and (items.get(target, {}).get("kind") != "problem" or items[target].get("excluded")):
            continue
        reason = draft.get("reason", "")
        quotes = re.findall("“([^”]+)”", reason)
        if (len(reason) > 600 or len(quotes) != 1 or not quotes[0].strip()
                or not any(quotes[0] in text for text in row.get("wording", ()))):
            continue
        yield Suggestion(key, "link", reason, target, model, field, title)


def proposed_links(items):
    """Keep the original reason and model. I4 decisions override draft addresses."""
    import idea_links
    decisions = {("osos/" + link["idea"], "problem/" + link["problem"]): link
                 for link in idea_links.load()}
    yield from link_drafts(items, decisions)
    for key, row in items.items():
        for target in row.get("addresses", ()):
            if row.get("excluded") or items.get(target, {}).get("excluded"):
                continue
            link = decisions.get((key, target))
            if not link:
                yield Suggestion(key, "link", "The idea bank suggests this idea addresses the problem.",
                                 target, "AI")
            elif link["state"] == "proposed" and link["made_by"].startswith("ai:"):
                yield Suggestion(key, "link", link["why"], target, link["made_by"][3:])


def graph_items():
    """Add English wording and area to the validated placement projection."""
    import field
    import ideas
    import problems
    errors = []
    graph = idea_map.load_graph()
    items = idea_map.placement_graph(graph, errors)
    if errors:
        raise ValueError("\n".join(errors))
    wording = ideas.load("site/map/ideas.yml")
    bank = wording["ideas"]
    sections = field.parse_sections()
    projects = {p["slug"]: p for p in graph["projects"]}
    areas = ideas.load("site/map/areas.yml")["areas"]
    by_topic = {topic: a["id"] for a in areas for topic in a["topics"]}
    topics = {p["slug"]: list(p.get("topics") or []) for p in graph["projects"]}
    for edge in graph["links"]:
        if edge["type"] == "about" and edge["to"].startswith("topic/"):
            topics.setdefault(edge["from"], []).append(edge["to"][6:])
        # Older relationships count as contact but do not place a record.
        if edge["from"] in items and edge["to"] in items and edge.get("by") != "ai":
            items[edge["from"]].setdefault("related", []).append(edge["to"])
    history, _ = ideas.status_history()
    for key, row in items.items():
        texts = [row["title"]]
        if "wlf" in key or "wlf" in row.get("project", "") or projects.get(key, {}).get("blind"):
            row["excluded"] = True
        if key in projects:
            texts.append(projects[key].get("goal", ""))
        if key.startswith("problem/"):
            source = problems.load(Path(idea_map.SITE, "problems", key[8:] + ".yml"))
            row.update(area=source.get("area"), summary=source.get("summary", ""))
            if "wlf" in source.get("case", ""):
                row["excluded"] = True
        if key.startswith("osos/"):
            local = key[5:]
            override = bank.get(local, {})
            if local in wording.get("hidden", ()):
                row["excluded"] = True
            section = sections.get(local, {})
            texts.extend((override.get("title", ""), override.get("sentence", ""), section.get("sentence", "")))
            texts.extend(section.get("fields", {}).get(k, "") for k in ("Idea", "Problem addressed"))
            row.update({k: override[k] for k in ("area", "title") if k in override})
            if history.get(local):
                day = min(d for d, _ in history[local])
                row["created"] = datetime.fromisoformat(day).replace(tzinfo=timezone.utc)
        row["wording"] = texts
        counts = Counter(by_topic[t] for t in topics.get(key, ()) if t in by_topic)
        if not row.get("area") and counts:
            row["area"] = max((a["id"] for a in areas), key=counts.__getitem__)
    return items


def report():
    items = graph_items()
    queues = checks(items, datetime.now(timezone.utc), suggestions=proposed_links(items))
    # The full graph can identify missing subjects even for children of
    # placed items. A partial account catalogue cannot establish that.
    pending = {s.key for rows in queues.values() for s in rows if s.action == "link"}
    for key, row in items.items():
        field = FIELDS.get(row["kind"])
        if field and not row.get(field) and key not in pending:
            area = row.get("area") or OTHER
            queues.setdefault(area, []).append(Suggestion(
                key, "link", f'No “{field.replace("_", " ")}” link yet.'))

    def describe(s):
        result = dict(asdict(s), title=items[s.key]["title"], label=AI_LABEL if s.model else "")
        if s.relation:
            # Report consumers use an empty 'other' for a missing subject.
            # Keep the draft target distinct from an existing counterpart.
            result.update(other="", target=s.other, target_title=items[s.other]["title"] if s.other else "")
        return result

    return dict(checked=len(items), areas={area: list(map(describe, rows)) for area, rows in queues.items()})


if __name__ == "__main__":
    print(json.dumps(report(), ensure_ascii=False, indent=2))
