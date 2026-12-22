"""Private structural proposals. All writes, including consent, share the accounts lock."""
from datetime import datetime, timezone
import hashlib
import json
import re

import contributions
import features
import project_join
import record_edit as edit
import record_reshape as shape
import record_maintain as care
from say import record_pages as pages

STALE = "The record or proposal changed. Reload and check both records."
MISSING = "Record unavailable."
DENIED = "Only a current reviewer for this record can decide."


def upgrade(db):
    db.execute("""CREATE TABLE IF NOT EXISTS record_changes(
        number INTEGER PRIMARY KEY, ticket TEXT UNIQUE NOT NULL REFERENCES intake,
        source TEXT NOT NULL, keeper TEXT, state TEXT NOT NULL, revision INTEGER NOT NULL,
        plan TEXT NOT NULL)""")
    for field in ("source", "keeper"):
        db.execute(f"CREATE INDEX IF NOT EXISTS changes_{field} ON record_changes({field},state)")
    db.execute("""CREATE TABLE IF NOT EXISTS record_routes(
        record TEXT PRIMARY KEY, url TEXT UNIQUE NOT NULL, destination TEXT, target_url TEXT)""")
    db.execute("""CREATE TABLE IF NOT EXISTS moved_follows(
        uid TEXT REFERENCES accounts ON DELETE CASCADE, url TEXT, PRIMARY KEY(uid,url))""")
    db.execute("""CREATE TRIGGER IF NOT EXISTS clear_moved_follows AFTER UPDATE OF deleted ON accounts
        WHEN NEW.deleted=1 BEGIN DELETE FROM moved_follows WHERE uid=NEW.id; END""")


def table(db, name):
    return db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)).fetchone()


def canonical(db, key):
    if not table(db, "record_routes"):
        return key
    row = db.execute("SELECT destination FROM record_routes WHERE record=?", (key,)).fetchone()
    return row[0] if row and row[0] else key


def linkable(db, key):
    return not db.execute("SELECT 1 FROM record_routes WHERE record=?", (key,)).fetchone()


def current_url(db, url):
    if table(db, "record_routes"):
        row = db.execute("SELECT target_url FROM record_routes WHERE url=?", (url,)).fetchone()
        if row and row[0]:
            return row[0]
    return url


def source(store, key):
    pair = edit.source(store, key)
    if pair and all(not row.get(flag) for row in pair for flag in ("private", "discussion_excluded")):
        entry = pair[0]
        if (not pages.INTERNAL.search(entry["url"]) and
                (entry["kind"] != "project" or project_join.allowed_project(store, entry["url"].split("/")[-2]))):
            return pair


def record(db, store, key, error):
    pair = source(store, key)
    if not pair:
        raise error(404, MISSING)
    entry, owner = pair
    history = edit.versions(db, key, entry, error)
    entry = shape.current(entry, history)
    if entry["kind"] == "project":
        slug = entry["url"].split("/")[-2]
        if not project_join.allowed_project(store, slug):
            raise error(404, MISSING)
        leads = project_join.lead_ids(db, store, slug)
    elif features.enabled(store.cfg, "record_adopt"):
        leads = care.maintainers(db, store.cfg, key, error)
    else:
        leads = {u for u in edit.maintainers(db, entry, owner) if care.person(db, u, key)}
    return dict(entry=entry, leads=leads, version=len(history), parts=history[-1]["parts"])


def sentences(parts):
    return [s.strip() for field in ("summary", "body", "needs")
            for s in re.split(r"(?<=[.!?])\s+|\n+", parts[field]) if s.strip()]


def split_plan(store, parts, data, error):
    lines = sentences(parts)
    used, children = [], {}
    for i in range(1, 6):
        title = edit.checked(store, data.get(f"title{i}", ""), 90, error)
        numbers = data.get(f"lines{i}", "").strip()
        if not title and not numbers:
            continue
        if not title or "\n" in title or not re.fullmatch(r"[1-9]\d{0,3}(?:[ ,]+[1-9]\d{0,3})*", numbers):
            raise error(400, "Give each part a title and sentence numbers.")
        indices = list(map(int, re.split("[ ,]+", numbers)))
        if any(n > len(lines) for n in indices):
            raise error(400, "Check the sentence numbers.")
        used.extend(indices)
        key = re.sub("[^a-z0-9]+", "-", title.lower()).strip("-")
        if (not re.fullmatch(pages.SLUG, key) or not pages.safe(key)
                or key in pages.catalogue() or key in children or key in ("browse", "page", "entry", "raise")):
            raise error(400, "Choose a distinct title with an available English address.")
        body = edit.checked(store, " ".join(lines[n-1] for n in indices), pages.LIMITS["body"], error)
        children[key] = dict(title=title, summary="", body=body, needs="")
    if not 2 <= len(children) <= 5 or sorted(used) != list(range(1, len(lines)+1)):
        raise error(400, "Use every sentence once across two to five parts.")
    return children


def enabled(cfg, op):
    if op in shape.ACTIONS:
        return features.enabled(cfg, "record_proposals")
    return op in ("merge", "split") and features.enabled(cfg, "record_merge")


def reshape(db, store, uid, key, first, data, error):
    records = {key: first}

    def lookup(other):
        if other not in records:
            if not care.person(db, uid, other) or not linkable(db, other):
                raise error(404, MISSING)
            records[other] = record(db, store, other, error)
        return records[other]

    change = shape.plan(db, key, first, data, lookup, error)
    after = change["updates"][key]
    if after["kind"] == "project" and not project_join.allowed_project(store, after["url"].split("/")[-2]):
        raise error(404, MISSING)
    return dict(change, bases={k:r["version"] for k,r in records.items()},
                parts={k:r["parts"] for k,r in records.items()},
                urls={k:r["entry"]["url"] for k,r in records.items()})


def send(db, store, user, key, data, error):
    op = data.get("op")
    if not enabled(store.cfg, op):
        raise error(404, MISSING)
    first = record(db, store, key, error)
    if not linkable(db, key) or str(first["version"]) != data.get("version"):
        raise error(409, STALE)
    plan = dict(by=edit.checked(store, user["name"], 100, error),
                why=edit.checked(store, data.get("why", ""), 600, error, sentence=True),
                bases={key:first["version"]}, parts={key:first["parts"]}, votes={})
    keeper = None
    if op in shape.ACTIONS:
        fields = {"move": ("parent",), "retype": ("kind", "addresses"), "relevel": ("level", "project")}
        request = dict(op=op, **{k:data.get(k, "") for k in fields[op]})
        plan.update(reshape(db, store, user["id"], key, first, request, error), request=request)
    elif op == "merge":
        keeper = data.get("keeper", "")
        second = record(db, store, keeper, error)
        if (keeper == key or first["entry"]["kind"] != second["entry"]["kind"]
                or not linkable(db, keeper) or not care.person(db, user["id"], keeper)):
            raise error(400, "Choose another available record of the same kind.")
        plan["bases"][keeper] = second["version"]
        plan["parts"][keeper] = second["parts"]
    else:
        plan["children"] = split_plan(store, first["parts"], data, error)
    if op in ("merge", "split"):
        plan["urls"] = {key:first["entry"]["url"]}
        if keeper:
            plan["urls"][keeper] = second["entry"]["url"]
    if db.execute("""SELECT 1 FROM record_changes JOIN intake USING(ticket)
            WHERE uid=? AND source=? AND record_changes.state='open' AND intake.state!='removed'""",
                  (user["id"], key)).fetchone():
        raise error(409, "Finish your open proposal on this record first.")
    ticket, _ = contributions.admit(db, user, "record:"+key, op,
                                     plan, error, record_cfg=store.cfg)
    return db.execute("""INSERT INTO record_changes(ticket,source,keeper,state,revision,plan)
        VALUES(?,?,?,'open',1,?)""", (ticket, key, keeper, json.dumps(plan))).lastrowid


def permitted(db, cfg, uid, key, rec, sender, fallback):
    user = care.person(db, uid, key)
    if not user:
        return False
    if rec["leads"]:
        return edit.can_review(uid, rec["leads"], sender)
    return fallback and uid != sender and care.steward(cfg, user)


def branch_notice(db, store, uid, key, rec, error):
    """The current parent's maintainer sees only the action and released child."""
    from say import record_links
    parent = rec["entry"].get("parent")
    if (not parent or not care.person(db, uid, parent)
            or not linkable(db, parent) or not linkable(db, key)
            or not record_links.enrolled(store.cfg, key) or not record_links.enrolled(store.cfg, parent)):
        return
    wider = record(db, store, parent, error)
    if uid in wider["leads"] and wider["entry"]["kind"] == rec["entry"]["kind"]:
        public = pages.catalogue()[key]
        return public["url"], public["versions"][-1]["parts"]["title"]


def read(db, store, uid, number, error, *, inbox=False):
    row = db.execute("""SELECT ticket,source,keeper,c.state,revision,plan,uid
        FROM record_changes c JOIN intake i USING(ticket)
        WHERE number=? AND i.state!='removed'""", (number,)).fetchone()
    if not row:
        raise error(404, MISSING)
    ticket, key, keeper, state, revision, raw, sender = row
    plan = json.loads(raw)
    op = plan.get("request", {}).get("op", "merge" if keeper else "split")
    if not enabled(store.cfg, op):
        raise error(404, MISSING)
    records = {k:record(db, store, k, error) for k in plan["bases"]}
    sides = plan.get("sides", list(records))
    allowed = [k for k, rec in records.items()
               if k in sides and permitted(db, store.cfg, uid, k, rec, sender, op != "split")]
    if not all(care.person(db, uid, k) for k in records):
        raise error(404, MISSING)
    if not allowed and uid != sender:
        if inbox and state == "open" and op in ("move", "retype"):
            notice = branch_notice(db, store, uid, key, records[key], error)
            if notice:
                return dict(notice=notice, op=op)
        raise error(404, MISSING)
    return dict(ticket=ticket, key=key, keeper=keeper, state=state, revision=revision, number=number,
                sender=sender, records=records, allowed=allowed, plan=plan, op=op, sides=sides)


def links(db, key):
    if not table(db, "record_links"):
        return []
    return db.execute("""SELECT number,source,target,relation,revision FROM record_links
        WHERE state='accepted' AND (source=? OR target=?) ORDER BY number""", (key, key)).fetchall()


def link_version(rows):
    return hashlib.sha256(json.dumps([tuple(r) for r in rows]).encode()).hexdigest()


def move(db, key, keeper, old, new, kept_version):
    # Flatten earlier redirects so a second merge always takes one hop.
    db.execute("UPDATE record_routes SET destination=?,target_url=? WHERE destination=?", (keeper, new, key))
    # An address alias leaves the stable key open to further proposals and links.
    alias = key == keeper
    route = "alias:" + old if alias else key
    db.execute("INSERT INTO record_routes VALUES(?,?,?,?)", (route, old, keeper, new))
    if table(db, "following"):
        origin = "moved_follows" if alias else "following"
        db.execute(f"INSERT OR IGNORE INTO moved_follows SELECT uid,? FROM {origin} WHERE url=?", (new, old))
        if not alias and table(db, "record_watch"):
            # Version numbers belong to a record. Existing keeper subscriptions win collisions.
            db.execute("UPDATE record_watch SET version=? WHERE url=?", (kept_version, old))
        db.execute("UPDATE OR IGNORE following SET url=? WHERE url=?", (new, old))
        db.execute("DELETE FROM following WHERE url=?", (old,))
        db.execute("DELETE FROM moved_follows WHERE url=?", (old,))
    if not alias and table(db, "record_links"):
        db.execute("""UPDATE record_links SET source=CASE WHEN source=? THEN ? ELSE source END,
            target=CASE WHEN target=? THEN ? ELSE target END,revision=revision+1
            WHERE (source=? OR target=?) AND state IN ('held','open','accepted')""",
                   (key, keeper, key, keeper, key, key))
    if table(db, "discussion_posts"):
        marker = "" if alias else ",'$.merged',1"
        db.execute(f"""UPDATE intake SET payload=json_set(payload,'$.url',?{marker})
            WHERE kind IN ('discussion','discussion-reply','discussion-edit')
            AND json_extract(payload,'$.url')=?""", (new, old))
        db.execute("UPDATE discussion_posts SET url=? WHERE url=?", (new, old))


def apply(db, item, data, error):
    key, keeper, plan = item["key"], item["keeper"], item["plan"]
    records = item["records"]
    now = datetime.now(timezone.utc)
    votes = list(plan["votes"].values())
    note = dict(day=now.date().isoformat(), by=plan["by"], why=plan["why"],
                accepted=" and ".join(v["name"] for v in votes),
                reason=" ".join(v["reason"] for v in votes),
                self=any(v["uid"] == item["sender"] for v in votes))

    def append(k, **fields):
        rec = records[k]
        edit.versions(db, k, rec["entry"], error, write=True)
        snapshot = dict(note, parts=rec["parts"], **fields)
        db.execute("INSERT INTO record_versions VALUES(?,?,?)", (k, rec["version"]+1, json.dumps(snapshot)))

    parent = records[key]["entry"]
    if item["op"] in shape.ACTIONS:
        move(db, key, key, parent["url"], plan["updates"][key]["url"], None)
        for k, placement in plan["updates"].items():
            fields = dict(placement=placement, action=item["op"], summary=plan["summary"])
            if k == key:
                fields["previous_url"] = parent["url"]
            else:
                fields["summary"] = "Linked to " + records[key]["parts"]["title"] + " after retyping"
            append(k, **fields)
    elif keeper:
        move(db, key, keeper, parent["url"], records[keeper]["entry"]["url"], records[keeper]["version"])
        append(keeper, merged=records[key]["parts"]["title"], origin=key)
        append(key, redirect=keeper)
    else:
        rows = links(db, key)
        if data.get("links") != link_version(rows):
            raise error(409, STALE)
        children = plan["children"]
        db.execute("INSERT INTO record_routes VALUES(?,?,NULL,NULL)", (key, parent["url"]))
        for i, (n, src, dst, _, _) in enumerate(rows):
            choice = data.get(f"link{i}", "")
            if not choice:
                continue
            if choice not in children:
                raise error(400, "Choose a part or leave the link on the parent.")
            field = "source" if src == key else "target"
            db.execute(f"UPDATE record_links SET {field}=?,revision=revision+1 WHERE number=?", (choice, n))
        for child, parts in children.items():
            url = f'/en/{parent["kind"]}s/{child}/'
            if (child in pages.catalogue() or any(v["url"] == url for v in pages.catalogue().values())
                    or db.execute("SELECT 1 FROM record_routes WHERE url=? OR target_url=?", (url, url)).fetchone()
                    or db.execute("SELECT 1 FROM record_versions WHERE record=?", (child,)).fetchone()):
                raise error(409, STALE)
            snap = dict(note, parts=parts, parent=key, created=now.isoformat())
            db.execute("INSERT INTO record_versions VALUES(?,1,?)", (child, json.dumps(snap)))
        append(key, children=list(children))
    db.execute("INSERT OR IGNORE INTO proposal_credit VALUES(?)", (item["sender"],))


def decide(db, store, actor, item, data, error):
    if item["state"] != "open" or data.get("revision") != str(item["revision"]):
        raise error(409, STALE)
    uid, plan, op = actor["id"], item["plan"], data.get("op")
    state = "open"
    if op == "withdraw" and uid == item["sender"]:
        state = "withdrawn"
    else:
        side = data.get("side")
        if op not in ("accept", "return", "decline") or side not in item["allowed"] or side in plan["votes"]:
            raise error(403, DENIED)
        vote = dict(uid=uid, name=edit.checked(store, actor["name"], 100, error),
                    reason=edit.checked(store, data.get("reason", ""), 600, error, sentence=True))
        if op in ("return", "decline"):
            state = "returned" if op == "return" else "declined"
            plan[op] = vote
        else:
            if item["op"] in shape.ACTIONS:
                fresh = reshape(db, store, item["sender"], item["key"], item["records"][item["key"]],
                                plan["request"], error)
                if (any(plan[field] != value for field, value in fresh.items())
                        or not all(care.person(db, item["sender"], k) for k in item["records"])):
                    raise error(409, STALE)
            plan["votes"][side] = vote
            for key, rec in item["records"].items():
                prev = plan["votes"].get(key)
                if (not linkable(db, key) or rec["version"] != plan["bases"][key]
                        or rec["entry"]["url"] != plan["urls"][key] or rec["parts"] != plan["parts"][key]
                        or prev and not permitted(db, store.cfg, prev["uid"], key, rec,
                                                  item["sender"], item["op"] != "split")):
                    raise error(409, STALE)
            if plan["votes"].keys() == set(item["sides"]):
                apply(db, item, data, error)
                state = "accepted"
    if state != "open":
        care.merge_status(db, item["ticket"], closed=True)
        db.execute("UPDATE intake SET state=? WHERE ticket=?",
                   ("credited" if state == "accepted" else state, item["ticket"]))
    db.execute("UPDATE record_changes SET state=?,revision=revision+1,plan=? WHERE number=?",
               (state, json.dumps(plan), item["number"]))


def release_candidate(db, number):
    """For review on a stopped copy. Return only version prefixes through this acceptance."""
    row = db.execute("""SELECT source,plan FROM record_changes c JOIN intake i USING(ticket)
        WHERE number=? AND c.state='accepted' AND i.state='credited'""", (number,)).fetchone()
    if not row:
        raise ValueError("Choose an accepted proposal.")
    source_key, raw = row
    plan = json.loads(raw)
    parent = pages.catalogue()[source_key]
    result = {}
    through = {k:plan["bases"][k]+1 for k in plan.get("updates", plan["bases"])}
    through.update(dict.fromkeys(plan.get("children", {}), 1))
    for key, end in through.items():
        history = [json.loads(v) for v, in db.execute("""SELECT snapshot FROM record_versions
            WHERE record=? AND number<=? ORDER BY number""", (key, end))]
        if len(history) != end:
            raise ValueError("Missing version.")
        if key in plan.get("updates", {}):
            if (history[-1].get("placement") != plan["updates"][key]
                    or history[-1].get("previous_url") != (plan["urls"][key] if key == source_key else None)):
                raise ValueError("Check the accepted placement.")
        if key in plan["bases"]:
            entry = pages.catalogue()[key]
            if not pages.valid(key, entry) or pages.INTERNAL.search(entry["url"]):
                raise ValueError("Unavailable release source.")
            if (shape.current(entry, history[:-1])["url"] != plan["urls"][key]
                    or history[:len(entry["versions"])] != entry["versions"]
                    or entry.get("private") or entry.get("discussion_excluded")):
                raise ValueError("Check the released version prefix.")
        else:
            entry = dict(kind=parent["kind"], url=f'/en/{parent["kind"]}s/{key}/',
                         created=history[0]["created"], writer=parent["writer"])
        public = dict(shape.placement(shape.current(entry, history)), created=entry["created"], writer=entry["writer"])
        fields = {"parts", "by", "accepted", "why", "reason", "day", "self", "merged", "origin",
                  "redirect", "children", "parent", "created", "placement", "action", "summary", "previous_url"}
        if (not shape.valid(shape.placement(public))
                or any(set(version) - fields or
                       ("placement" in version and not shape.valid(version["placement"])) for version in history)):
            raise ValueError("Check the snapshot fields before release.")
        public["versions"] = history
        if not pages.valid(key, public) or pages.INTERNAL.search(public["url"]):
            raise ValueError("Check the public record.")
        result[key] = public
    return result
