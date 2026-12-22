"""Directed claims. All transitions, including first look, share the accounts write lock."""
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
import re
import sqlite3
import time

import accounts
import auth
import contributions
import features
import following
import for_you
import project_join
import record_edit
import record_maintain as care
from say import record_links as pages
from say.record_links import RELATIONS, ROUTE

MISSING = "Link unavailable."
STALE = "This link changed. Open it again."
DENIED = "Only a current maintainer can make this decision."
LIMIT = "You can have five undecided links. Wait for a decision or take one back."
OPEN = ("held", "open")
PAGE = 25


def upgrade(db):
    db.execute("""CREATE TABLE IF NOT EXISTS record_links(
        number INTEGER PRIMARY KEY, source TEXT NOT NULL, target TEXT NOT NULL,
        origin_source TEXT NOT NULL, origin_target TEXT NOT NULL,
        relation TEXT NOT NULL, uid TEXT NOT NULL REFERENCES accounts,
        ticket TEXT NOT NULL UNIQUE REFERENCES intake, state TEXT NOT NULL,
        revision INTEGER NOT NULL DEFAULT 1, why TEXT NOT NULL, location TEXT NOT NULL,
        sent REAL NOT NULL, proposer TEXT NOT NULL, screened REAL, accepted REAL,
        decided REAL, reviewer TEXT, self_review INTEGER DEFAULT 0, reason TEXT, withdrawn REAL, withdrawn_by TEXT,
        withdrawal TEXT)""")
    for field in ("source", "target", "uid"):
        db.execute(f"CREATE INDEX IF NOT EXISTS links_{field} ON record_links({field},state,relation,number)")
    db.execute("""CREATE INDEX IF NOT EXISTS links_waiting ON record_links(target,number)
        WHERE state IN ('held','open')""")
    db.execute("CREATE INDEX IF NOT EXISTS links_pair ON record_links(source,target,state)")


@dataclass(frozen=True)
class Endpoint:
    key: str
    kind: str
    title: str
    url: str
    label: str = ""


class Catalogue:
    """Resolve both ends again for each request. Never take titles or roles from forms."""
    def __init__(self, store):
        self.store = store
        self.cfg = store.cfg
        self.get = lru_cache(maxsize=256)(self._get)
        self.papers = self._papers()

    def _papers(self):
        directory = Path(self.cfg.get("follow_release_api") or "")
        if not directory.is_absolute():
            return {}
        try:
            rows = following.read_release(directory.resolve(strict=True), "papers")["papers"]
            papers = {}
            for label, sp in contributions.spaces(self.store):
                slug = sp["slug"]
                row = rows.get(slug, {})
                item = pages.paper(slug, row, {slug})
                if item:
                    key, url, title = item
                    papers[key] = Endpoint(key, "paper", title, url, label)
            return papers
        except (OSError, ValueError, AttributeError, TypeError, KeyError):
            return {}

    def _get(self, key):
        if key.startswith("paper-"):
            return self.papers.get(key)
        pair = pages.enrolled(self.cfg, key)
        if pair:
            e, owner = pair
            if e["kind"] == "project" and not project_join.allowed_project(self.store, e["url"].split("/")[-2]):
                return
            return Endpoint(key, e["kind"], e["versions"][-1]["parts"]["title"], e["url"])

    def find(self, source, query):
        kinds = {kind for k, targets, *_ in RELATIONS.values() if k == source.kind for kind in targets}
        query = query.strip().casefold()
        for keys in (self.cfg.get("record_owners", {}), self.papers):
            for key in keys:
                item = self.get(key)
                if (item and item.kind in kinds and
                        (query in item.title.casefold() or query in (item.url, for_you.ORIGIN + item.url))):
                    yield item

    def pair(self, source, target, relation, error):
        a, b = self.get(source), self.get(target)
        rule = RELATIONS.get(relation)
        if not a or not b or not rule or a.kind != rule[0] or b.kind not in rule[1]:
            raise error(404, MISSING)
        return a, b

    def leads(self, db, item, error):
        if item.kind == "paper":
            return {uid for uid, in db.execute("""SELECT uid FROM roles WHERE project=?
                    AND role IN ('author','maintainer')""", (item.label,))
                    if (actor := care.person(db, uid, item.key)) and item.label not in actor["blocked_papers"]}
        if features.enabled(self.cfg, "record_adopt"):
            leads = care.maintainers(db, self.cfg, item.key, error)
            if item.kind == "project":
                return leads & project_join.lead_ids(db, self.store, item.url.split("/")[-2])
            return leads
        if item.kind == "project":
            return project_join.lead_ids(db, self.store, item.url.split("/")[-2])
        return {uid for uid in record_edit.maintainers(db, *pages.enrolled(self.cfg, item.key))
                if care.person(db, uid, item.key)}


def usable(user, *items):
    return user and not any(set(user["blocked_papers"]).intersection(
        (i.key, "record:" + i.key, "project:" + i.url.split("/")[-2], i.label)) for i in items)


def linkable(db, item):
    # A split or permanent redirect survives closing the structural proposal switch.
    if item.kind != "paper" and db.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='record_routes'").fetchone():
        import record_merge
        return record_merge.linkable(db, item.key)
    return True


def proposal(number):
    return ROUTE + "?proposal=" + str(number)


def rows(db, clause, args):
    cursor = db.cursor()
    cursor.row_factory = sqlite3.Row
    return cursor.execute("""SELECT l.* FROM record_links l JOIN intake i USING(ticket)
        WHERE i.state!='removed' AND """ + clause, args)


def access(db, catalog, user, number, error):
    row = rows(db, "l.number=?", (number,)).fetchone()
    if not row:
        raise error(404, MISSING)
    a, b = catalog.pair(row["source"], row["target"], row["relation"], error)
    uid = user["id"]
    target = catalog.leads(db, b, error)
    sender = uid == row["uid"]
    source = row["screened"] is not None and uid in catalog.leads(db, a, error)
    if not usable(user, a, b) or not (sender or source or uid in target):
        raise error(404, MISSING)
    allowed = set()
    if row["state"] in OPEN:
        if record_edit.can_review(uid, target, row["uid"]):
            allowed.update(("admit", "decline") if row["state"] == "held" else ("accept", "return", "decline"))
        if sender or source:
            allowed.add("withdraw")
    elif row["state"] == "accepted" and (source or uid in target):
        allowed.add("withdraw")
    return row, a, b, allowed


def send(db, catalog, user, form, error):
    source, target, relation = (form.get(k, "") for k in ("source", "target", "relation"))
    a, b = catalog.pair(source, target, relation, error)
    if not usable(user, a, b) or not all(linkable(db, item) for item in (a, b)):
        raise error(403, MISSING)
    uid = user["id"]
    if len(rows(db, "l.uid=? AND l.state IN ('held','open') LIMIT 5", (uid,)).fetchall()) >= 5:
        raise error(429, LIMIT)
    if rows(db, """l.source=? AND l.target=? AND (l.state='accepted'
               OR (l.uid=? AND l.state IN ('held','open')))""", (source, target, uid)).fetchone():
        raise error(409, "This link already exists or is waiting for a decision.")
    check = record_edit.checked
    why = check(catalog.store, form.get("why", ""), 600, error, sentence=True)
    where = check(catalog.store, form.get("location", ""), 240, error)
    if not re.search(r"[^\W_]", where):
        raise error(400, "Say where to look. Give a paragraph, result or version.")
    pen = check(catalog.store, user["name"], 100, error)
    ticket, held = contributions.admit(db, user, "record:" + target, "record-link",
                                       dict(source=source, relation=relation, why=why, location=where),
                                       error, record_cfg=catalog.cfg)
    now = time.time()
    cursor = db.execute("""INSERT INTO record_links(source,target,origin_source,origin_target,
        relation,uid,ticket,state,why,location,sent,proposer,screened)
        VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""", (source, target, source, target, relation, uid, ticket,
        "held" if held else "open", why, where, now, pen, None if held else now))
    return proposal(cursor.lastrowid)


def write(store, actor, session, form, error):
    if not features.enabled(store.cfg, "record_links"):
        raise error(404, MISSING)
    catalog = Catalogue(store)
    op = form.get("op")
    if op == "send" and isinstance(actor, auth.PersonSession):
        care.sync_credit(store, actor)
    with accounts.connect(write=True) as db:
        user = care.actor(db, actor, "", session, error)
        if op == "send":
            return send(db, catalog, user, form, error)
        n = form.get("number", "")
        if not re.fullmatch("[1-9][0-9]{0,14}", n):
            raise error(404, MISSING)
        row, a, b, allowed = access(db, catalog, user, n, error)
        if str(row["revision"]) != form.get("revision"):
            raise error(409, STALE)
        if op not in allowed:
            raise error(403, DENIED)
        now = time.time()
        pen = record_edit.checked(store, user["name"], 100, error)
        reason = "" if op == "admit" else record_edit.checked(store, form.get("reason", ""), 600, error, sentence=True)
        if op in ("admit", "accept"):
            if not usable(care.person(db, row["uid"], a.key), a, b):
                raise error(409, MISSING)
            for field in ("proposer", "why", "location"):
                record_edit.checked(store, row[field], 600, error)
        if op == "admit":
            db.execute("UPDATE record_links SET screened=?,state='open' WHERE number=?", (now, n))
            db.execute("UPDATE intake SET state='screened',actor=? WHERE ticket=?", (user["id"], row["ticket"]))
        elif op == "withdraw":
            db.execute("""UPDATE record_links SET state='withdrawn',withdrawn=?,withdrawn_by=?,
                       withdrawal=? WHERE number=?""", (now, pen, reason, n))
            db.execute("UPDATE intake SET state='withdrawn' WHERE ticket=?", (row["ticket"],))
        else:
            accept = op == "accept"
            outcome = {"accept": "accepted", "return": "returned", "decline": "declined"}[op]
            if accept and not all(linkable(db, item) for item in (a, b)):
                raise error(409, STALE)
            if accept and rows(db, "l.source=? AND l.target=? AND l.state='accepted'", (a.key, b.key)).fetchone():
                raise error(409, "This link was already accepted.")
            db.execute("""UPDATE record_links SET state=?,decided=?,reviewer=?,self_review=?,reason=?,accepted=?
                       WHERE number=?""", (outcome, now, pen, user["id"] == row["uid"], reason,
                                           now if accept else None, n))
            db.execute("UPDATE intake SET state=?,actor=?,reason=? WHERE ticket=?",
                       ("resolved" if accept else outcome, user["id"], reason, row["ticket"]))
        db.execute("UPDATE record_links SET revision=revision+1 WHERE number=?", (n,))
        return proposal(n)


def public_page(db, catalog, item, group, page, error):
    """Count only visible rows. Bound the evidence read to one page or three examples."""
    def visible(source, target, relation):
        try:
            catalog.pair(source, target, relation, error)
            return True
        except error:
            return False

    db.create_function("visible_pair", 3, visible)
    groups = {}
    counts = {}
    for side in ("source", "target"):
        states = ("accepted", "open") if side == "source" else ("accepted",)
        for state in states:
            clause = f"""l.{side}=? AND l.state=? AND i.state!='removed'
                         AND visible_pair(source,target,relation)"""
            args = (item.key, state)
            for relation, count in db.execute(f"""SELECT relation,count(*) FROM record_links l
                    JOIN intake i USING(ticket) WHERE {clause} GROUP BY relation""", args):
                direction = "pending" if state == "open" else side
                key = direction + "-" + relation
                groups[key] = (clause + " AND relation=?", (*args, relation))
                counts[key] = count
    history = """(l.source=? AND l.screened IS NOT NULL AND l.state IN ('accepted','withdrawn','declined')
        OR l.target=? AND l.accepted IS NOT NULL) AND i.state!='removed'
        AND visible_pair(source,target,relation)"""
    args = (item.key, item.key)
    counts["history"] = db.execute(f"""SELECT count(*) FROM record_links l JOIN intake i USING(ticket)
                                      WHERE {history}""", args).fetchone()[0]
    groups["history"] = history, args
    if group and (group not in counts or page > max(1, (counts[group] + PAGE - 1) // PAGE)):
        raise error(404, MISSING)
    result = {}
    for key, (clause, args) in groups.items():
        if (group and group != key) or (not group and key == "history"):
            continue
        result[key] = rows(db, "(" + clause + ") ORDER BY l.number DESC LIMIT ? OFFSET ?",
                           (*args, PAGE if group else 3, (page-1)*PAGE)).fetchall()
    return counts, result


def inbox(store, actor):
    class Unavailable(Exception):
        pass

    if not (features.enabled(store.cfg, "record_links") and isinstance(actor, auth.PersonSession)
            and contributions.member(actor)):
        return []
    catalog = Catalogue(store)
    uid = actor["id"]
    result = []
    with accounts.connect(write=features.enabled(store.cfg, "record_adopt")) as db:
        user = care.person(db, uid, "")
        if not user:
            return []
        # Restrict lookups to targets with something pending. Do not initialize care
        # records for all the other entries in a large release.
        targets = db.execute("""SELECT DISTINCT target FROM record_links
                             WHERE state IN ('held','open')""")
        for key, in targets:
            b = catalog.get(key)
            if not b:
                continue
            try:
                leads = catalog.leads(db, b, Unavailable)
            except Unavailable:
                continue
            if uid not in leads:
                continue
            for row in rows(db, "l.target=? AND l.state IN ('held','open') ORDER BY number", (key,)):
                a = catalog.get(row["source"])
                if a and usable(user, a, b) and record_edit.can_review(uid, leads, row["uid"]):
                    result.append((True, proposal(row["number"]), a.title, b.title, row["state"]))
        waiting = {r[1] for r in result}
        for row in rows(db, "l.uid=? ORDER BY number DESC LIMIT 25", (uid,)):
            a, b = catalog.get(row["source"]), catalog.get(row["target"])
            url = proposal(row["number"])
            if a and b and usable(user, a, b) and url not in waiting:
                result.append((False, url, a.title, b.title, row["state"]))
    return result
