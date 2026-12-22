"""Private English intake. Only reviewed titles can be matched or chosen as a place."""
from bisect import bisect_left
from collections import defaultdict
from contextlib import closing
from functools import lru_cache
from html import escape as esc
from itertools import chain, islice
import json
import re
import sqlite3
import time
from urllib.parse import urlencode

import yaml

import accounts
import auth
import contributions
import features
import project_join
import project_start
import record_edit as edit
import record_links as links
import record_maintain as care
import record_merge as changes
import record_reshape as shape
from say import record_pages as pages, record_writing as writing, server as say
import scale_live

from tidy_queue import SOLUTION

KINDS = {"problem": "Problem · Something wrong", "idea": "Idea · A way to fix something",
         "question": "Question · Something nobody knows yet"}
RELATIONS = {"parent": "Wider item", "project": "Project", "addresses": "Addresses",
             "asked-about": "Asked about"}
REVIEW = re.compile(r"submission=([1-9][0-9]{0,17})")
STALE = "This item changed. Choose where it belongs again."
MISSING = "Submission unavailable."


def opened(store):
    return writing.kinds(store.cfg, say)


def destination(store, url):
    return any(url == writing.address(kind) for kind in opened(store))


def panel(store):
    allowed = opened(store)
    lines = ''.join(f'<li><a href="{writing.address(k)}">{label}</a></li>'
                    for k, label in writing.LABELS.items() if k in allowed)
    return '<h2>Start a new item</h2><ul>' + lines + '</ul>' if lines else ''


@lru_cache(maxsize=1)
def areas():
    data = yaml.safe_load((pages.ROOT / "site/map/areas.yml").read_text())
    return {row["id"]: row for row in data["areas"]}


def lookup(title):
    """Reuse the read-only title lookup. Releases without a browse index use enrolled titles."""
    if not scale_live.LIVE.is_file() or not scale_live.READERS.acquire(blocking=False):
        return None
    try:
        uri = scale_live.LIVE.resolve(strict=True).as_uri() + '?mode=ro&immutable=1'
        with closing(sqlite3.connect(uri, uri=True)) as db:
            deadline = time.monotonic() + 0.3
            db.set_progress_handler(lambda: time.monotonic() > deadline, 1000)
            return {row["url"] for kind in KINDS
                    for row in scale_live.similar(db, kind, title)["rows"]}
    except (OSError, sqlite3.Error):
        return None
    finally:
        scale_live.READERS.release()


class Index:
    """Candidate keys only. Recheck every result against current grants and redirects."""
    def __init__(self, release, owners):
        self.release = release
        self.owners = owners
        self.roots = []
        self.projects = {}
        self.urls = {}
        self.by_word = defaultdict(list)
        self.by_title = defaultdict(list)
        self.by_area = defaultdict(list)
        topics = {topic: k for k, area in areas().items() for topic in area["topics"]}
        for key, owner in owners.items():
            row = release.get(key)
            if not row:
                continue
            if shape.fixed(row):
                self.roots.append(key)
            if row["kind"] == "project":
                self.projects[row["url"].split("/")[-2]] = key
            self.urls[row["url"]] = key
            words = scale_live.words(row["versions"][-1]["parts"]["title"])
            self.by_title[" ".join(words)].append(key)
            for word in set(words):
                self.by_word[word].append(key)
            area = row.get("area") or owner.get("area") or topics.get(owner.get("topic"))
            if area:
                self.by_area[area].append(key)
        self.words = sorted(self.by_word)

    def filter(self, query, area):
        words = scale_live.words(query)
        if not words:
            return self.by_area.get(area, ()) if area else self.owners
        prefix = words[-1]
        def candidates():
            for n in range(bisect_left(self.words, prefix), len(self.words)):
                word = self.words[n]
                if not word.startswith(prefix):
                    break
                yield from self.by_word[word]
        return candidates()


class Places(links.Catalogue):
    def __init__(self, store, db, user):
        super().__init__(store)
        self.db = db
        self.user = user
        self.projects = {s for s, in db.execute("SELECT project FROM project_members WHERE uid=?", (user["id"],))}
        self.projects.update(k[8:] for k in user["roles"] if k.startswith("project:") and project_join.is_lead(user, k[8:]))

    def eligible(self, key):
        item = self.get(key)
        if not item or not links.usable(self.user, item) or not links.linkable(self.db, item):
            return
        if item.kind != "paper":
            row = pages.catalogue()[key]
            if (row["versions"][-1].get("redirect") or row.get("level", "world") not in shape.LEVELS
                    or changes.current_url(self.db, item.url) != item.url):
                return
            if item.kind != "project" and row.get("level") == "project":
                scope = row.get("project")
                if not scope or pages.catalogue().get(scope, {}).get("kind") != "project" or not self.eligible(scope):
                    return
            if item.kind == "project" and not project_join.active(
                    self.db, self.store, item.url.split("/")[-2], self.user["id"]):
                return
        return item

    def index(self):
        # The reviewed catalogue and owner map are release snapshots. Never cache a user or draft.
        release = pages.catalogue()
        owners = self.cfg.get("record_owners", {})
        current = getattr(self.store, "intake_index", None)
        if current is None or current.release is not release or current.owners is not owners:
            current = self.store.intake_index = Index(release, owners)
        return current

    def matches(self, title):
        index = self.index()
        urls = lookup(title) or set()
        words = scale_live.words(title)
        terms = {w for w in words if len(w) > 2} - {
            "the", "and", "can", "for", "with", "how", "are", "what", "from", "this", "need", "that"}
        # SCALE-LIVE supplies three per kind. Supplement with projects, released
        # papers and a bounded fallback when the browse release is unavailable.
        keys = dict.fromkeys(islice(index.by_title.get(" ".join(words), ()), 12))
        keys.update(dict.fromkeys(index.urls[url] for url in sorted(urls) if url in index.urls))
        for word in sorted(terms, key=lambda w: (len(index.by_word.get(w, ())), w))[:8]:
            keys.update(dict.fromkeys(islice(index.by_word.get(word, ()), 16)))
        ranked = []
        papers = dict(contributions.copy_spaces(self.store, self.user)) if self.papers else {}
        for key in chain(keys, self.papers):
            item = self.eligible(key)
            if not item:
                continue
            if item.kind == "paper" and item.label not in papers:
                continue
            tokens = scale_live.words(item.title)
            exact = words == tokens
            overlap = len(terms.intersection(tokens))
            if exact or overlap or item.url in urls:
                ranked.append((exact, overlap, item))
        return [item for _, _, item in sorted(ranked, key=lambda x: x[:2], reverse=True)[:3]]

    def groups(self, kind, query, area):
        index = self.index()
        seen = set()
        def choices(keys):
            for key in keys:
                if key in seen:
                    continue
                seen.add(key)
                row = index.release.get(key, {})
                owner = index.owners.get(key, {})
                if area and row.get("area", owner.get("area")) != area and owner.get("topic") not in areas()[area]["topics"]:
                    continue
                if row and not relation(kind, row["kind"]):
                    continue
                if row and query.casefold() not in row["versions"][-1]["parts"]["title"].casefold():
                    continue
                item = self.eligible(key)
                if item and relation(kind, item.kind) and query.casefold() in item.title.casefold():
                    yield item
        own = (index.projects[slug] for slug in sorted(self.projects) if slug in index.projects)
        rest = chain(self.papers, index.filter(query, area))
        return {"Open science": list(islice(choices(index.roots), 4)),
                "Your projects": list(islice(choices(own), 20)),
                "Search results" if query or area else "Other items": list(islice(choices(rest), 20))}

    def placement(self, kind, key, error):
        item = self.eligible(key)
        field = item and relation(kind, item.kind)
        if not field:
            raise error(400, "Choose an item this belongs to.")
        row = pages.catalogue().get(key, {})
        level = "project" if item.kind in ("project", "paper") else row.get("level", "world")
        result = dict(kind=kind, level=level, part_of=key, relation=field, target_title=item.title,
                      target_url=item.url)
        result[field] = [key] if field in ("addresses", "asked-about") else key
        if level == "project" and item.kind not in ("project", "paper"):
            result["project"] = row["project"]
        return result


def relation(kind, target):
    if target == kind:
        return "parent"
    if target == "project":
        return "project"
    for field in ("addresses", "asked-about"):
        source, targets, *_ = links.RELATIONS[field]
        if source == kind and target in targets:
            return field


def match_list(catalog, title):
    body = '<h2>Is it one of these?</h2>'
    rows = ""
    for item in catalog.matches(title):
        if item.kind == "paper":
            url = "/account/?" + urlencode(dict(lang="en", next=f"/edit/?do=copy&paper={item.key[6:]}&lang=en"))
        else:
            url = edit.address(item.key) + "&new"
        rows += (f'<li>{item.kind.title()} · <a href="{esc(item.url)}">{esc(item.title)}</a> '
                 f'<a href="{esc(url)}" aria-label="Add to it · {esc(item.title)}">Add to it</a></li>')
    return body + ('<ul>' + rows + '</ul>' if rows else '<p>No close matches found.</p>')


def summary(place):
    return (f'<p>Kind · {place["kind"].title()}</p><p>Level · {shape.LEVELS[place["level"]]}</p>'
            f'<p>Part of · {RELATIONS[place["relation"]]} · '
            f'<a href="{esc(place["target_url"])}">{esc(place["target_title"])}</a></p>')


def options(values, selected):
    return ''.join(f'<option value="{esc(k)}"{" selected" if k == selected else ""}>{esc(v)}</option>'
                   for k, v in values.items())


def choose(catalog, form, allowed, wrap, error):
    kind, title = form["kind"], form["title"]
    query = project_start.clean(form.get("search", ""), 90, error)
    area = form.get("area", "")
    if area and area not in areas():
        raise error(400, "Choose an area from the list.")
    body = match_list(catalog, title)
    body += '<h2>Is this something wrong, a way to fix something, something nobody knows yet, or work you are doing?</h2>'
    if kind == "problem" and SOLUTION.match(title):
        body += '<p role="status">This sounds like an idea. Which problem does it address?</p>'
    if features.enabled(catalog.cfg, "project_start"):
        body += '<p>Already doing the work? <a href="/account/projects/">Start a project</a></p>'
    else:
        body += '<p>Work you are doing belongs in a project. <a href="/en/projects/">Browse projects</a></p>'
    fields = edit.hidden(title=title, op="place", previous_kind=kind)
    kinds = {k: v for k, v in KINDS.items() if k in allowed}
    fields += '<label>Kind<select name="kind">' + options(kinds, kind) + '</select></label>'
    if len(kinds) < len(KINDS):
        closed = ", ".join(k + "s" for k in KINDS if k not in allowed)
        fields += f'<p>New {closed} are closed for now.</p>'
    fields += ('<fieldset><legend>What is it part of?</legend><label>Filter by area<select name="area">'
               '<option value="">All areas</option>' + options({k:r["title"] for k,r in areas().items()}, area) +
               f'</select></label><label>Search by title<input name="search" maxlength="90" value="{esc(query)}"></label>'
               '<button name="refresh" value="yes" formnovalidate>Update choices</button>')
    groups = catalog.groups(kind, query, area)
    if not any(groups.values()):
        fields += '<p>No items found. Try another title or area.</p>'
    if any(len(group) == 20 for group in groups.values()):
        fields += '<p>Showing up to 20 items per group. Search for a more specific title to narrow the list.</p>'
    for group, items in groups.items():
        if items:
            fields += f'<h3>{group}</h3>'
            for item in items:
                fields += (f'<label><input type="radio" name="part_of" value="{esc(item.key)}" required>'
                           f'{item.kind.title()} · {esc(item.title)}</label>')
    fields += '</fieldset><p>Choosing a project makes this a project item.</p>'
    return body + wrap("records", fields, "Continue to description")


def address(number):
    return pages.ROUTE + "?submission=" + str(number)


def rows(db, clause, args):
    return db.execute("""SELECT number,ticket,uid,state,payload,reason FROM record_submissions
        JOIN intake USING(ticket) WHERE kind='new-record' AND state!='removed' AND """ + clause, args)


def reviewer(catalog, uid, place, error):
    user = catalog.user
    target = catalog.eligible(place["part_of"])
    if user["id"] == uid or not target or target.url != place["target_url"]:
        return False
    leads = catalog.leads(catalog.db, target, error) - {uid}
    return user["id"] in leads if leads else care.steward(catalog.cfg, user)


def queue_state(state):
    return {"screened": "open", "credited": "accepted"}.get(state, state)


def inbox(store, actor):
    """Only current maintainers and stewards see another person's waiting item."""
    uid = actor["id"]
    result = []
    with accounts.connect(write=features.enabled(store.cfg, "record_adopt")) as db:
        user = care.person(db, uid, "")
        if not user:
            return []
        catalog = Places(store, db, user)
        for n, _, sender, state, raw, _ in rows(db, "state IN ('held','screened') AND uid!=?", (uid,)):
            data = json.loads(raw)
            try:
                if reviewer(catalog, sender, data["placement"], ValueError):
                    result.append((True, address(n), data["title"], queue_state(state)))
            except ValueError:
                continue
        for n, _, _, state, raw, _ in rows(db, "uid=? ORDER BY number DESC LIMIT 25", (uid,)):
            result.append((False, address(n), json.loads(raw)["title"], queue_state(state)))
    return result


def review(catalog, number, form, wrap, error):
    db, user = catalog.db, catalog.user
    row = rows(db, "number=?", (number,)).fetchone()
    if not row:
        raise error(404, MISSING)
    _, ticket, sender, state, raw, reason = row
    data = json.loads(raw)
    place = data["placement"]
    mine = user["id"] == sender
    if not mine and (state not in ("held", "screened") or not reviewer(catalog, sender, place, error)):
        raise error(404, MISSING)
    if form is not None:
        op = form.get("op")
        if state not in ("held", "screened") or form.get("stage") != state:
            raise error(409, STALE)
        reason = ""
        if mine and op == "withdraw-item":
            state = "withdrawn"
        elif not mine and op == "dismiss-item":
            reason = edit.checked(catalog.store, form.get("reason", ""), 600, error, sentence=True)
            state = "declined"
        elif not mine and op == ("admit-item" if state == "held" else "accept-item"):
            if state == "held":
                if any(form.get(k) != "yes" for k in ("safe", "kind", "level", "parent")):
                    raise error(400, "Check safety, kind, level and where this belongs.")
                db.execute("UPDATE record_submissions SET checked_by=? WHERE ticket=?", (user["id"], ticket))
            else:
                reason = edit.checked(catalog.store, form.get("reason", ""), 600, error, sentence=True)
            author = care.person(db, sender, place["part_of"])
            if not author or Places(catalog.store, db, author).placement(
                    place["kind"], place["part_of"], error) != place:
                raise error(409, STALE)
            for k in ("title", "body", "by"):
                edit.checked(catalog.store, data[k], 6000, error)
            state = "screened" if state == "held" else "credited"
        else:
            raise error(403, care.DENIED)
        db.execute("UPDATE intake SET state=?,actor=?,reason=? WHERE ticket=?", (state, user["id"], reason, ticket))
        return address(number) if mine else "/account/for-you/"
    status = {"held": "Held for a first look", "screened": "Sent for review", "declined": "Declined",
              "withdrawn": "Taken back", "credited": "Accepted. Publication is a separate step."}[state]
    body = (f'<p>{status} · {esc(data["by"])}</p>' + summary(place) +
            f'<p dir="auto">{esc(data["body"])}</p><p>{esc(reason or "")}</p>')
    if state in ("held", "screened"):
        base = edit.hidden(submission=number, stage=state)
        if mine:
            body += wrap("records", base + edit.hidden(op="withdraw-item"), "Take this item back")
        elif state == "held":
            checks = ''.join(f'<label><input type="checkbox" name="{key}" value="yes" required>{label}</label>'
                             for key, label in (("safe", "Safe to review"), ("kind", "The kind fits"),
                                                ("level", "The level fits"), ("parent", "The parent or link fits")))
            body += '<h2>First look</h2>' + wrap("records", base + edit.hidden(op="admit-item") + checks, "Send to review")
        if not mine:
            reason = '<label>Reason<textarea name="reason" maxlength="600" required></textarea></label>'
            if state == "screened":
                body += '<p>Publication is a separate step.</p>'
                body += wrap("records", base + edit.hidden(op="accept-item") + reason, "Accept")
            body += wrap("records", base + edit.hidden(op="dismiss-item") + reason, "Decline")
    return esc(data["title"]), body


def screen(store, actor, session, query, form, wrap, error):
    if not edit.enabled(store) or form is not None and query:
        raise error(404, MISSING)
    if not isinstance(actor, auth.PersonSession) or not contributions.member(actor):
        raise error(403, care.DENIED)
    op = form.get("op") if form is not None else None
    submission = REVIEW.fullmatch("submission=" + form.get("submission", "") if form is not None else query)
    if form is not None and ("submission" in form) != bool(submission):
        raise error(400, MISSING)
    write = op == "submit-item" or submission and (form is not None or features.enabled(store.cfg, "record_adopt"))
    with accounts.connect(write=bool(write)) as db:
        user = care.actor(db, actor, "", session, error)
        catalog = Places(store, db, user)
        if submission:
            if op == "place":
                raise error(400, MISSING)
            return review(catalog, submission[1], form, wrap, error)
        allowed = opened(store)
        kind = form.get("kind") if form is not None else query.removeprefix("raise=")
        if kind not in allowed or form is None and query != "raise=" + kind:
            raise error(404, MISSING)
        if form is None:
            fields = (edit.hidden(op="place", kind=kind) +
                      '<label>One sentence<input name="title" dir="auto" maxlength="90" autocomplete="off" required></label>'
                      '<p>Leave out private details. Nothing is sent for review until you choose to send it.</p>')
            return writing.LABELS[kind], wrap("records", fields, "Check for similar items")
        title = edit.checked(store, form.get("title", ""), 90, error)
        if not title or "\n" in title or not scale_live.words(title):
            raise error(400, "Write one sentence.")
        if op == "place" and (form.get("refresh") == "yes" or "previous_kind" not in form):
            return esc(title), choose(catalog, dict(form, title=title), allowed, wrap, error)
        if op == "place" and kind != form["previous_kind"]:
            target = catalog.eligible(form.get("part_of", ""))
            if not target or not relation(kind, target.kind):
                return esc(title), choose(catalog, dict(form, title=title), allowed, wrap, error)
        place = catalog.placement(kind, form.get("part_of", ""), error)
        stamp = scale_live.fingerprint(json.dumps(place, sort_keys=True))
        if op == "place":
            fields = (edit.hidden(op="submit-item", title=title, kind=kind, part_of=place["part_of"], placement=stamp)
                      + '<label>Description<textarea name="body" dir="auto" rows="6" maxlength="6000" required></textarea></label>'
                      + '<p>A person checks your first item. Your pen name may appear with it. Publication is a separate step.</p>')
            change = edit.hidden(op="place", title=title, kind=kind)
            return esc(title), (summary(place) + wrap("records", change, "Change kind or placement")
                                + wrap("records", fields, "Send for review"))
        if op != "submit-item" or set(form) != {"op", "title", "kind", "part_of", "placement", "body"}:
            raise error(400, MISSING)
        if form["placement"] != stamp:
            raise error(409, STALE)
        body = edit.checked(store, form["body"], 6000, error)
        if not body:
            raise error(400, "Describe your item.")
        data = dict(title=title, body=body, by=edit.checked(store, user["name"], 100, error), placement=place)
        ticket, _ = contributions.admit(db, user, "record:" + place["part_of"], "new-record", data,
                                        error, record_cfg=store.cfg)
        number = db.execute("INSERT INTO record_submissions(ticket) VALUES(?)", (ticket,)).lastrowid
        return address(number)
