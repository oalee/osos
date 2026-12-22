"""Private English suggestions. No write operation, admission, or automatic repair.

Enrolment can bind an owner to a placement_id (the exact ORG-01 key).
Both ends of a proposed link must be enrolled. A new problem is just a title.
Other offline AI drafts in cfg["record_tidy_suggestions"] carry record, version,
action, reason, model and optionally target. No client supplies these fields.
"""
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from hashlib import sha256
from html import escape
import json
import re

import accounts
import auth
import contributions
import features
import idea_map
import project_join
import record_edit
import record_intake
import record_links
import record_maintain as care
import record_merge
import record_merge_ui
import record_reshape
import tidy_queue as tidy
from say import record_maintenance, record_pages as pages, record_structure

URL = pages.ROUTE + "?tidy"
QUERY = re.compile(r"tidy(?:=([a-z-]+)(?:&after=([1-9][0-9]{0,9}))?"
                   r"(?:&dismiss=([0-9a-f]{12}(?:,[0-9a-f]{12}){0,63}))?)?")
PAGE = 20
ACTIONS = {"move": "Find a wider item", "link": "Check for a link", "split": "Consider a split",
           "merge": "Compare for a merge", "retype": "Consider changing the kind to idea"}


def trusted(db, cfg, user):
    return care.steward(cfg, user) or care.accepted(db, user["id"])


def panel(store, actor):
    if not record_edit.enabled(store) or not isinstance(actor, auth.PersonSession) or not contributions.member(actor):
        return ""
    with accounts.connect() as db:
        user = care.person(db, actor["id"], "")
        if user and trusted(db, store.cfg, user):
            return f'<p><a href="{URL}">Tidy up records by area</a></p>'
    return ""


@lru_cache(maxsize=1)
def released_links():
    return json.loads((pages.ROOT / "site/record-links.json").read_text())


def drafts(cfg, items, bindings):
    if bindings:
        graph = tidy.graph_items()
        for s in tidy.proposed_links(graph):
            source, target = bindings.get(s.key), bindings.get(s.other)
            if s.relation:
                # The enrolled record may already have acquired a subject,
                # even if the offline graph still has none.
                if (not source or items[source]["kind"] != graph[s.key]["kind"]
                        or items[source].get(s.relation) or not record_maintenance.public(s.reason)):
                    continue
                if s.new_problem:
                    if record_maintenance.public(s.new_problem):
                        yield replace(s, key=source)
                elif target and items[target]["kind"] == "problem":
                    yield replace(s, key=source, other=target)
                continue
            if (source and target and items[source]["kind"] == "idea" and items[target]["kind"] == "problem"
                    and target not in items[source].get("addresses", ())
                    and record_maintenance.public(s.reason) and re.fullmatch(r"[a-zA-Z0-9._-]{1,60}", s.model)):
                yield tidy.Suggestion(source, "link", s.reason, target, s.model)
    for row in cfg.get("record_tidy_suggestions", ()):
        if not isinstance(row, dict):
            continue
        key, other = row.get("record"), row.get("target", "")
        action, reason, model = row.get("action"), row.get("reason"), row.get("model")
        if (not all(isinstance(v, str) for v in (key, other, action, reason, model))
                or key not in items or other and (other not in items or other == key)
                or action not in ACTIONS or type(row.get("version")) is not int
                or row["version"] != len(pages.catalogue()[key]["versions"])
                or not record_maintenance.public(reason) or len(reason) > 600
                or not re.fullmatch(r"[a-zA-Z0-9._-]{1,60}", model)):
            continue
        if action == "merge" and (not other or items[key]["kind"] != items[other]["kind"]):
            continue
        if action == "link" and other and not any(
                source == items[key]["kind"] and items[other]["kind"] in targets
                for source, targets, *_ in record_links.RELATIONS.values()):
            continue
        if action == "retype" and items[key]["kind"] != "problem":
            continue
        yield tidy.Suggestion(key, action, reason, other, model)


class Index:
    """Candidate rows per immutable release, never private proposal content or grants."""
    def __init__(self, store, release, owners):
        self.release, self.owners = release, owners
        areas = record_intake.areas()
        topics = {t: area for area, a in areas.items() for t in a["topics"]}
        items, bindings = {}, {}
        for key, owner in owners.items():
            pair = record_links.pages.enrolled(store.cfg, key)
            if not pair or not record_merge.source(store, key):
                continue
            entry = pair[0]
            latest = entry["versions"][-1]
            if latest.get("redirect") or record_structure.children(entry):
                continue
            area = entry.get("area") or owner.get("area") or topics.get(owner.get("topic"))
            row = dict(latest["parts"], kind=entry["kind"], level=entry.get("level", "world"),
                       area=area if area in areas else tidy.OTHER, created=datetime.fromisoformat(entry["created"]))
            for field in ("parent", "project", "related", *idea_map.PLACEMENT_LINKS):
                value = entry.get(field)
                if value:
                    if field in ("parent", "project"):
                        row[field] = value
                    else:
                        row[field] = list(value) if isinstance(value, list) else [value]
            items[key] = row
            placement = owner.get("placement_id")
            if isinstance(placement, str) and placement:
                # Ambiguous bindings cannot identify an endpoint.
                bindings[placement] = None if placement in bindings else key

        edges = []
        for link in released_links():
            key, target = link["source"], link["target"]
            edges.append((key, target))
            field = link["relation"].replace("-", "_")
            if key in items and field in idea_map.PLACEMENT_LINKS:
                items[key].setdefault(field, []).append(target)
        # Include future age candidates once. Check the exact cutoff when opening a page.
        self.areas = tidy.checks(items, None, links=edges, suggestions=drafts(store.cfg, items, bindings))


def available(db, store, user, key):
    pair = record_links.pages.enrolled(store.cfg, key)
    if (not pair or not record_merge.source(store, key) or not record_merge.linkable(db, key)
            or pair[0]["versions"][-1].get("redirect") or record_structure.children(pair[0])):
        return False
    entry = pair[0]
    slug = entry["url"].split("/")[-2]
    if set(user["blocked_papers"]).intersection((key, "record:" + key, "project:" + key, "project:" + slug)):
        return False
    if entry["kind"] == "project" and not project_join.active(db, store, slug, user["id"]):
        return False
    if entry.get("project"):
        project = record_merge.source(store, entry["project"])
        if (not project or project[0]["kind"] != "project"
                or not record_links.pages.enrolled(store.cfg, entry["project"])
                or not record_merge.linkable(db, entry["project"])
                or not project_join.active(db, store, project[0]["url"].split("/")[-2], user["id"])):
            return False
    # An acceptance waiting for publication invalidates the release suggestion.
    return not db.execute("SELECT 1 FROM record_versions WHERE record=? AND number>?",
                          (key, len(entry["versions"]))).fetchone()


def visible(db, store, user, row):
    if not available(db, store, user, row.key) or row.other and not available(db, store, user, row.other):
        return False
    entry = pages.catalogue()[row.key]
    if row.action in ("move", "retype") and record_reshape.fixed(entry):
        return False
    if row.relation:
        # Recheck the cached suggestion even if a different target won.
        return not db.execute("""SELECT 1 FROM record_links WHERE source=? AND
                              ((state='accepted' AND (relation=? OR target=?))
                               OR (uid=? AND target=? AND state IN ('held','open'))) LIMIT 1""",
                              (row.key, row.relation.replace("_", "-"), row.other,
                               user["id"], row.other)).fetchone()
    if row.action == "link" and not row.model:
        return not db.execute("""SELECT 1 FROM record_links WHERE state='accepted'
                              AND (source=? OR target=?) LIMIT 1""", (row.key, row.key)).fetchone()
    if row.action == "move" or row.action == "link" and row.other:
        return not db.execute("""SELECT 1 FROM record_links WHERE state='accepted'
                              AND source=? AND (?='' OR target=?) LIMIT 1""",
                              (row.key, row.other, row.other)).fetchone()
    return True


def render(store, row):
    entry = pages.catalogue()[row.key]

    def reference(item):
        title = item["versions"][-1]["parts"]["title"]
        return f'<a href="{escape(item["url"])}"><bdi>{escape(title)}</bdi></a>'

    body = f'<h3>{ACTIONS[row.action]}</h3>'
    if row.model:
        body += f'<p><strong>{tidy.AI_LABEL}</strong> · {escape(row.model)}</p>'
    body += f'<p>{entry["kind"].title()} · {reference(entry)}</p><p>{escape(row.reason)}</p>'
    if row.new_problem:
        body += f'<p>Suggested narrower problem</p><p><bdi>{escape(row.new_problem)}</bdi></p>'
        if "problem" in record_intake.opened(store):
            url = record_intake.writing.address("problem")
            return body + f'<a href="{escape(url)}">Propose a new problem</a>'
        return body + '<p>New problem proposals are closed.</p>'
    if row.relation:
        label = record_links.RELATIONS[row.relation.replace("_", "-")][2]
        body += f'<p>{label} {reference(pages.catalogue()[row.other])}</p>'
    elif row.other:
        body += '<p>Compare with ' + reference(pages.catalogue()[row.other]) + '</p>'
    url = record_merge_ui.ROUTE + "?record=" + row.key
    if row.action == "link":
        if not features.enabled(store.cfg, "record_links"):
            return body + '<p>Link proposals are closed.</p>'
        url = record_links.pages.address(row.key)
        if entry["kind"] == "problem":
            return body + f'<a href="{url}">Review links</a><p>Propose a link from the item that addresses this problem.</p>'
        url += "&new"
        if row.other:
            url += "&target=" + row.other
    elif row.action in ("merge", "split"):
        if not features.enabled(store.cfg, "record_merge"):
            return body + '<p>Merge and split proposals are closed.</p>'
        if row.action == "split":
            url += "&split"
    action = "Propose this link" if row.relation else "Start a proposal"
    return body + f'<a href="{escape(url)}">{action}</a>'


def screen(store, actor, session, query, error):
    match = QUERY.fullmatch(query)
    areas = {k: a["title"] for k, a in record_intake.areas().items()}
    areas[tidy.OTHER] = "No area yet"
    if not record_edit.enabled(store) or not match or match[1] and match[1] not in areas:
        raise error(404, care.MISSING)
    with accounts.connect() as db:
        user = care.actor(db, actor, "", session, error)
        if not trusted(db, store.cfg, user):
            raise error(403, care.DENIED)
        area, offset = match[1], int(match[2] or 0)
        body = '<p>Suggestions only. Check the record and give your own reason if you propose a change.</p>'
        body += '<nav aria-label="Area"><ul>' + ''.join(
            f'<li><a href="{URL}={k}">{escape(title)}</a></li>' for k, title in areas.items()) + '</ul></nav>'
        if not area:
            return "Tidy up records by area", body
        release, owners = pages.catalogue(), store.cfg.get("record_owners", {})
        index = getattr(store, "tidy_index", None)
        if index is None or index.release is not release or index.owners is not owners:
            index = store.tidy_index = Index(store, release, owners)
        rows = index.areas.get(area, ())
        cutoff = datetime.now(timezone.utc) - timedelta(days=30)
        count = 0
        body += f'<h2>{escape(areas[area])}</h2>'
        # Dismissal is a reversible filter on this read-only view. Keep it
        # out of the shared release index, account data and intake quotas.
        dismissed = match[3].split(",") if match[3] else []

        def view(start, hidden):
            url = URL + "=" + area
            if start:
                url += f"&after={start}"
            if hidden:
                url += "&dismiss=" + ",".join(hidden)
            return escape(url)

        if dismissed:
            body += f'<p><a href="{view(0, [])}">Show dismissed suggestions</a></p>'
        for i in range(offset, len(rows)):
            row = rows[i]
            if (row.action == "link" and not row.model and
                    datetime.fromisoformat(release[row.key]["created"]) > cutoff):
                break
            token = sha256(repr(row).encode()).hexdigest()[:12] if row.relation else ""
            if token in dismissed or not visible(db, store, user, row):
                continue
            if count == PAGE:
                body += f'<p><a rel="next" href="{view(i, dismissed)}">Next suggestions</a></p>'
                break
            body += '<article>' + render(store, row)
            if token:
                href = view(offset, dismissed[-63:] + [token])
                body += f'<p><a href="{href}">Dismiss from this view</a></p>'
            body += '</article>'
            count += 1
        if not count:
            body += '<p>No suggestions here.</p>'
        return "Tidy up records by area", body + '<p><a href="/account/for-you/">For you</a></p>'
