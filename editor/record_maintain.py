"""Record stewardship. Call inside the same BEGIN IMMEDIATE as the proposal operation."""
import json
import os
import time

import accounts
import auth
import contributions
import features
import identity

DAY = contributions.DAY
WEEK = 7 * DAY
SMALL = ("typo", "dead-link")
MISSING = "Record unavailable."
DENIED = "You cannot take this action."
STALE = "The record changed. Open it again."


def upgrade(db):
    # The clock stores references, never proposal text or decisions on parts.
    for sql in (
        """CREATE TABLE IF NOT EXISTS record_care(
            record TEXT PRIMARY KEY, author TEXT NOT NULL REFERENCES accounts,
            leads TEXT NOT NULL, former TEXT NOT NULL, since REAL NOT NULL, revision INTEGER NOT NULL)""",
        """CREATE TABLE IF NOT EXISTS record_adoptions(
            record TEXT PRIMARY KEY, applicant TEXT NOT NULL REFERENCES accounts,
            requested REAL NOT NULL, reason TEXT NOT NULL, objection TEXT, objector TEXT REFERENCES accounts)""",
        """CREATE TABLE IF NOT EXISTS record_care_history(
            record TEXT NOT NULL, created REAL NOT NULL, actor TEXT, action TEXT NOT NULL,
            target TEXT, reason TEXT NOT NULL)""",
        "CREATE INDEX IF NOT EXISTS care_history ON record_care_history(record,created)",
        """CREATE TABLE IF NOT EXISTS record_wait(
            record TEXT NOT NULL, number INTEGER NOT NULL, topic TEXT NOT NULL,
            ticket TEXT NOT NULL REFERENCES intake, touched REAL NOT NULL,
            state TEXT NOT NULL, fix TEXT, PRIMARY KEY(record,number))""",
        "CREATE INDEX IF NOT EXISTS care_topic ON record_wait(topic,state,touched) WHERE fix IS NOT NULL OR state='held'",
        "CREATE INDEX IF NOT EXISTS care_clock ON record_wait(record,state,touched)",
        """CREATE TABLE IF NOT EXISTS record_requests(
            ticket TEXT PRIMARY KEY REFERENCES intake, contested INTEGER NOT NULL DEFAULT 0)""",
        "CREATE TABLE IF NOT EXISTS proposal_credit(uid TEXT PRIMARY KEY REFERENCES accounts)",
    ):
        db.execute(sql)


def accepted(db, uid):
    """First-look admission and comments never qualify. Paper decisions can supply credit too."""
    return bool(db.execute("""SELECT 1 FROM proposal_credit WHERE uid=?
        UNION ALL SELECT 1 FROM intake WHERE uid=? AND kind='record' AND state='credited'
        LIMIT 1""", (uid, uid)).fetchone())


def paper_credit(db, cfg, key, threads):
    """Import completed account decisions from eligible papers, never a request payload."""
    if not features.enabled(cfg, "record_adopt") or "wlf" in key.lower():
        return
    for part in threads.values():
        change = threads.get(part.get("change"), {})
        uid = part.get("uid")
        if (part.get("kind") == "suggestion" and part.get("account_credit") is True
                and part.get("status") in ("accepted", "partial") and change.get("kind") == "change"
                and change.get("status") in ("open", "decided")
                and change.get("uid") == uid and identity.person(db, uid)):
            db.execute("INSERT OR IGNORE INTO proposal_credit VALUES(?)", (uid,))


def sync_credit(store, user):
    """Only import from canonical, open, non-blind paper journals. Acquire store lock first."""
    if not contributions.member(user) or not features.enabled(store.cfg, "record_adopt"):
        return
    with accounts.connect() as db:
        if accepted(db, user["id"]):
            return
    with store.lock:
        for label, paper in contributions.papers(store, user):
            threads = store.threads.load(label + "/" + paper["doc"])
            if any(row.get("uid") == user["id"] and row.get("status") in ("accepted", "partial")
                   for row in threads.values()):
                with accounts.connect(write=True) as db:
                    paper_credit(db, store.cfg, label, threads)
                    if accepted(db, user["id"]):
                        break


def queue_size(db):
    return db.execute("""SELECT
        (SELECT count(*) FROM record_adoptions WHERE objection IS NOT NULL) +
        (SELECT count(*) FROM record_requests WHERE contested) +
        (SELECT count(*) FROM safety_cases WHERE phase!='closed') +
        (SELECT count(*) FROM intake WHERE kind='report' AND state='held')""").fetchone()[0]


def person(db, uid, key):
    user = identity.person(db, uid)
    if (contributions.member(user) and not {key, "record:" + key, "project:" + key}.intersection(user["blocked_papers"])
            and db.execute("SELECT 1 FROM accounts WHERE id=? AND NOT pending", (uid,)).fetchone()):
        return user


def actor(db, user, key, session, error):
    if (not isinstance(user, auth.PersonSession) or not contributions.member(user)
            or os.getenv("OSOS_MADE_BY", "person") != "person" or not session
            or not db.execute("SELECT 1 FROM sessions WHERE uid=? AND digest=? AND expires>?",
                              (user["id"], identity.digest(session), time.time())).fetchone()):
        raise error(403, DENIED)
    fresh = person(db, user["id"], key)
    if not fresh:
        raise error(403, DENIED)
    return fresh


def intake_policy(db, cfg, uid, kind, error):
    """Run before contributions.admit. Return (daily cap, requires first look)."""
    if not (features.enabled(cfg, "record_adopt") or
            kind == "record-link" and features.enabled(cfg, "record_links") or
            kind in ("new-record", "move", "retype", "relevel") and features.enabled(cfg, "record_proposals") or
            kind in ("merge", "split") and features.enabled(cfg, "record_merge")):
        raise error(404, MISSING)
    row = db.execute("SELECT created FROM accounts WHERE id=?", (uid,)).fetchone()
    if not row or not person(db, uid, ""):
        raise error(403, DENIED)
    new = time.time() - row[0] < WEEK and not accepted(db, uid)
    cap = contributions.NEW_DAILY if new else contributions.DAILY
    if new and queue_size(db) > cfg.get("record_steward_limit", contributions.QUEUE):
        cap = max(1, cap // 2)
    if kind in ("split", "move", "retype", "relevel"):
        return cap, False
    if kind in ("merge", "adoption"):
        if new and (db.execute("SELECT 1 FROM record_adoptions WHERE applicant=?", (uid,)).fetchone()
                    or db.execute("""SELECT 1 FROM record_requests JOIN intake USING(ticket)
                                   WHERE uid=?""", (uid,)).fetchone()):
            raise error(429, "You can have one open merge or adoption request in your first week.")
        return cap, False
    if kind not in ("new-record", "record", "record-link"):
        raise error(400, MISSING)
    sent, screened = db.execute("""SELECT count(*), max(state IN ('screened','credited','resolved'))
        FROM intake WHERE uid=? AND kind=?""", (uid, kind)).fetchone()
    if not screened and kind == "record-link" and features.enabled(cfg, "record_links"):
        # A subsequent decline or withdrawal does not undo a completed first look.
        screened = db.execute("""SELECT 1 FROM record_links l JOIN intake i USING(ticket)
            WHERE l.uid=? AND l.screened IS NOT NULL AND i.state!='removed' LIMIT 1""", (uid,)).fetchone()
    maximum = min(cap, 3) if kind == "new-record" else cap
    if new and sent >= maximum:
        raise error(429, "First week limit reached. You can send %d until a proposal is accepted." % maximum)
    return cap, not screened


def merge_status(db, ticket, *, contested=False, closed=False):
    """Update an existing pending merge alongside its own decision, without deciding it here."""
    if closed:
        db.execute("DELETE FROM record_requests WHERE ticket=?", (ticket,))
    else:
        db.execute("UPDATE record_requests SET contested=? WHERE ticket=?", (int(contested), ticket))


def event(db, key, uid, action, reason, target=None):
    db.execute("INSERT INTO record_care_history VALUES(?,?,?,?,?,?)",
               (key, time.time(), uid, action, target, reason))
    db.execute("UPDATE record_care SET revision=revision+1 WHERE record=?", (key,))


def source(cfg, key, error):
    from say import record_maintenance as pages
    pair = pages.source(cfg, key)
    if not pair:
        raise error(404, MISSING)
    return pair


def track(db, cfg, key, number, ticket, state, error, *, fix=None, touched=None):
    """Trusted RECORD-EDIT callback on send, first look, part decision, return or withdrawal.
    A fix classification is for this exact screened revision, never a sender's checkbox.
    """
    _, owner = source(cfg, key, error)
    row = db.execute("""SELECT state,created FROM intake WHERE ticket=? AND kind='record'
            AND project=?""", (ticket, "record:" + key)).fetchone()
    if (not row or type(number) is not int or number < 1
            or state == "held" and row[0] != "held"
            or state == "open" and row[0] not in ("screened", "credited")):
        raise error(409, STALE)
    if state not in ("open", "held"):
        db.execute("DELETE FROM record_wait WHERE record=? AND number=?", (key, number))
        return
    if fix is not None and (fix not in SMALL or state != "open"):
        raise error(400, DENIED)
    now = time.time()
    if touched is not None and not row[1] <= touched <= now:
        raise error(409, STALE)
    db.execute("INSERT OR REPLACE INTO record_wait VALUES(?,?,?,?,?,?,?)",
               (key, number, owner["topic"], ticket, now if touched is None else touched, state, fix))


def project_leads(db, scope):
    return {uid for uid, in db.execute("""SELECT uid FROM roles WHERE project=?
        AND role IN ('maintainer','author')""", (scope,))}


def replace_leads(db, key, scope, leads, former, *, adopted=None):
    if scope:
        old = project_leads(db, scope)
        for uid in old - leads:
            db.execute("DELETE FROM roles WHERE project=? AND uid=?", (scope, uid))
        for uid in leads - old:
            db.execute("INSERT OR REPLACE INTO roles VALUES(?,?,'maintainer')", (uid, scope))
    db.execute("UPDATE record_care SET leads=?,former=?,since=coalesce(?,since) WHERE record=?",
               (json.dumps(sorted(leads)), json.dumps(sorted(former)), adopted, key))


def refresh(db, cfg, key, error):
    """Apply deadlines lazily under the write lock. No timer or scheduled approvals."""
    entry, owner = source(cfg, key, error)
    scope = "project:" + entry["url"].split("/")[-2] if entry["kind"] == "project" else None
    now = time.time()
    row = db.execute("SELECT author,leads,former,since FROM record_care WHERE record=?", (key,)).fetchone()
    if not row:
        initial = project_leads(db, scope) if scope else {owner["author"], *owner.get("maintainers", [])}
        if len(initial) > 3 or not db.execute("SELECT 1 FROM accounts WHERE id=?", (owner["author"],)).fetchone():
            raise error(409, MISSING)
        row = owner["author"], json.dumps(sorted(initial)), "[]", 0
        db.execute("INSERT INTO record_care VALUES(?,?,?,?,?,1)", (key, *row))
    author, raw, former, since = row
    if author != owner["author"]:
        raise error(409, STALE)
    leads, former = set(json.loads(raw)), set(json.loads(former))
    current = project_leads(db, scope) if scope else leads
    current = {u for u in current if person(db, u, key)}
    if len(current) > 3:
        raise error(409, STALE)
    if current != leads:
        former |= leads - current
        replace_leads(db, key, scope, current, former)
        event(db, key, None, "grants", "Maintainer access changed.")
        leads = current
    request = db.execute("""SELECT applicant,requested,reason,objection,objector
                            FROM record_adoptions WHERE record=?""", (key,)).fetchone()
    if request:
        applicant, started, reason, objection, _ = request
        if leads or not person(db, applicant, key) or not accepted(db, applicant):
            event(db, key, None, "lapsed", "Adoption is no longer available.", applicant)
        elif not objection and now >= started + WEEK:
            leads = {applicant}
            former = set()
            since = started + WEEK
            expire(db, key, since)
            replace_leads(db, key, scope, leads, former, adopted=since)
            event(db, key, None, "adopted", "Seven days passed without an objection.", applicant)
        else:
            return finish(db, key, scope, leads, former, request, now)
        db.execute("DELETE FROM record_adoptions WHERE record=?", (key,))
    if leads and now >= since + 30 * DAY and db.execute("""SELECT 1 FROM record_wait w
            JOIN intake i USING(ticket) WHERE record=? AND w.state IN ('open','held')
            AND i.state!='removed' AND touched<=? LIMIT 1""", (key, now-30*DAY)).fetchone():
        former |= leads
        leads = set()
        replace_leads(db, key, scope, leads, former)
        event(db, key, None, "timeout", "A proposal waited 30 days.")
    return finish(db, key, scope, leads, former, None, now)


def expire(db, key, now):
    # A dormant first look no longer occupies a slot in the shared moderation queue.
    db.execute("""UPDATE intake SET state='dormant' WHERE state='held' AND ticket IN
        (SELECT ticket FROM record_wait WHERE record=? AND state='held' AND touched<=?)""",
               (key, now-90*DAY))
    db.execute("""UPDATE record_wait SET state='undecided',fix=NULL
        WHERE record=? AND state IN ('open','held') AND touched<=?""", (key, now-90*DAY))


def finish(db, key, scope, leads, former, request, now):
    if not leads:
        expire(db, key, now)
    revision, = db.execute("SELECT revision FROM record_care WHERE record=?", (key,)).fetchone()
    return dict(leads=leads, former=former, request=request, revision=revision, scope=scope)


def maintainers(db, cfg, key, error):
    return refresh(db, cfg, key, error)["leads"]


def projection(db, cfg, key, error):
    return {"maintained": bool(maintainers(db, cfg, key, error))}


def steward(cfg, user):
    named = cfg.get("record_stewards")
    return user["roles"].get("*") == "author" if named is None else user["id"] in named


def status(db, key, number):
    row = db.execute("SELECT state FROM record_wait WHERE record=? AND number=?", (key, number)).fetchone()
    return row and row[0]


def reopen(db, cfg, key, number, user, session, error):
    uid = actor(db, user, key, session, error)["id"]
    refresh(db, cfg, key, error)
    row = db.execute("""SELECT i.ticket,i.state FROM record_wait w JOIN intake i USING(ticket)
            WHERE w.record=? AND w.number=? AND w.state='undecided' AND i.uid=?
            AND i.state IN ('screened','credited','dormant')""", (key, number, uid)).fetchone()
    if not row:
        raise error(409, STALE)
    ticket, prior = row
    if prior == "dormant":
        if db.execute("SELECT count(*) FROM intake WHERE state='held'").fetchone()[0] >= contributions.QUEUE:
            raise error(503, "Review inbox full. Try again later.")
        db.execute("UPDATE intake SET state='held' WHERE ticket=?", (ticket,))
    track(db, cfg, key, number, ticket, "held" if prior == "dormant" else "open", error)
    event(db, key, uid, "reopen", "The proposer reopened the proposal.")


def authorize(db, cfg, key, number, user, session, error, *, first_look=False):
    """Call before displaying a queue item and again immediately before a decision."""
    uid = actor(db, user, key, session, error)["id"]
    leads = maintainers(db, cfg, key, error)
    row = db.execute("""SELECT i.uid,w.state,w.fix FROM record_wait w JOIN intake i USING(ticket)
            WHERE w.record=? AND w.number=? AND i.state!='removed'""", (key, number)).fetchone()
    if not row or row[1] != ("held" if first_look else "open"):
        raise error(409, STALE)
    proposer, _, fix = row
    if leads:
        if uid in leads and (uid != proposer or len(leads) == 1):
            return
    elif uid != proposer and accepted(db, uid) and (first_look or fix in SMALL):
        return
    raise error(403, DENIED)


def topic_queue(db, cfg, topic, user, session, error, *, first_look=False):
    """Oldest first. Return private proposal references only to eligible people."""
    uid = actor(db, user, "", session, error)["id"]
    if not features.enabled(cfg, "record_adopt") or not accepted(db, uid):
        raise error(403, DENIED)
    from say import record_maintenance as pages
    rows = db.execute("""SELECT w.record,w.number,w.fix FROM record_wait w
        JOIN intake i USING(ticket) LEFT JOIN record_care c ON c.record=w.record
        WHERE w.topic=? AND w.state=? AND (w.state='held' OR w.fix IS NOT NULL)
        AND (c.leads='[]' OR (w.touched<=? AND coalesce(c.since,0)<=?))
        AND i.state!='removed' AND i.uid!=? ORDER BY w.touched,w.record,w.number""",
                      (topic, "held" if first_look else "open", time.time()-30*DAY, time.time()-30*DAY, uid))
    for key, number, fix in rows:
        pair = pages.source(cfg, key)
        if (pair and pair[1]["topic"] == topic and person(db, uid, key)
                and not maintainers(db, cfg, key, error) and status(db, key, number) == ("held" if first_look else "open")):
            yield key, number, fix


def change(db, store, key, user, state, form, error):
    from say import record_maintenance as pages
    uid = user["id"]
    cfg = store.cfg
    leads, former, request = state["leads"], state["former"], state["request"]
    if form.get("revision") != str(state["revision"]):
        raise error(409, STALE)
    op = form.get("op")
    reason = form.get("reason", "").strip()
    if (not pages.public(reason) or len(reason) > 400 or len(reason.split()) < 2
            or not store.privacy_ready() or store.privacy_warn(reason)):
        raise error(400, "Give a short reason without private details.")
    target = None
    if op == "name" and uid in leads and len(leads) < 3:
        row = db.execute("SELECT id FROM accounts WHERE handle=?", (form.get("handle"),)).fetchone()
        if not row or row[0] in leads or not person(db, row[0], key):
            raise error(400, "Check the profile address.")
        target = row[0]
        replace_leads(db, key, state["scope"], leads | {target}, former - {target})
    elif op == "step" and uid in leads:
        replace_leads(db, key, state["scope"], leads - {uid}, former | {uid})
    elif op == "ask" and not leads and not request and accepted(db, uid):
        intake_policy(db, cfg, uid, "adoption", error)
        db.execute("INSERT INTO record_adoptions VALUES(?,?,?,?,NULL,NULL)", (key, uid, time.time(), reason))
    elif request and op in ("answer", "object") and uid in former and uid != request[0]:
        if time.time() >= request[1] + WEEK or request[3]:
            raise error(409, STALE)
        if op == "object":
            db.execute("UPDATE record_adoptions SET objection=?,objector=? WHERE record=?", (reason, uid, key))
        target = request[0]
    elif (request and request[3] and op in ("grant", "return", "decline") and steward(cfg, user)
          and uid != request[0] and uid not in former and time.time() >= request[1] + WEEK):
        target = request[0]
        if op == "grant":
            replace_leads(db, key, state["scope"], {target}, set(), adopted=time.time())
        db.execute("DELETE FROM record_adoptions WHERE record=?", (key,))
    else:
        raise error(403, DENIED)
    event(db, key, uid, op, reason, target)


def inbox(store, actor):
    """Project pending requests without invoking refresh or granting stewardship."""
    from say import record_maintenance as pages
    if not features.enabled(store.cfg, "record_adopt") or not contributions.member(actor):
        return []
    uid, now = actor["id"], time.time()
    result = []
    with accounts.connect() as db:
        viewer = person(db, uid, "")
        if not viewer:
            return []
        rows = db.execute("""SELECT record, applicant, requested, objection IS NOT NULL,
                author, former, leads FROM record_adoptions JOIN record_care USING(record)
                WHERE applicant=? OR EXISTS (SELECT 1 FROM json_each(former) WHERE value=?)
                   OR (? AND objection IS NOT NULL AND requested<=?)
                ORDER BY requested""", (uid, uid, steward(store.cfg, viewer), now - WEEK))
        for key, applicant, start, contested, author, former, leads in rows:
            pair = pages.source(store.cfg, key)
            if not pair or pair[1]["author"] != author:
                continue
            user = person(db, uid, key)
            if not user or not person(db, applicant, key) or not accepted(db, applicant):
                continue
            entry = pair[0]
            current = (project_leads(db, "project:" + entry["url"].split("/")[-2])
                       if entry["kind"] == "project" else json.loads(leads))
            if any(person(db, lead, key) for lead in current):
                continue
            past = uid in json.loads(former)
            if not contested and now >= start + WEEK:
                continue
            if uid == applicant:
                state = "contested" if contested else "open"
            elif contested and not past and now >= start + WEEK and steward(store.cfg, user):
                state = "decide"
            elif past and not contested:
                if db.execute("""SELECT 1 FROM record_care_history WHERE record=? AND actor=?
                        AND action='answer' AND target=? AND created>=?""",
                              (key, uid, applicant, start)).fetchone():
                    continue
                state = "answer"
            else:
                continue
            result.append((state in ("answer", "decide"), pages.address(key),
                           entry["versions"][-1]["parts"]["title"], state))
    return result
