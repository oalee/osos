"""Private receipt extensions shared by the editor and /say. No raw receipt codes."""
from contextlib import closing, contextmanager
from datetime import date
import json
import os
from pathlib import Path
import re
import secrets
import sqlite3

if __package__:
    from . import notes, receipts, status_page
else:
    import notes, receipts, status_page


@contextmanager
def ledger(pending):
    path = notes.checked(Path(pending).with_name("journeys.sqlite"))
    os.close(os.open(path, os.O_CREAT | os.O_WRONLY | os.O_NOFOLLOW, 0o600))
    with closing(sqlite3.connect(path)) as db, db:
        initialize(db)
        db.execute("BEGIN IMMEDIATE")
        yield db


def initialize(db):
    db.row_factory = sqlite3.Row
    db.executescript("""
            CREATE TABLE IF NOT EXISTS support(key TEXT PRIMARY KEY, sent TEXT, resource TEXT,
                text TEXT, contact TEXT, credit TEXT, name TEXT, action TEXT, reply TEXT, answered TEXT);
            CREATE TABLE IF NOT EXISTS checks(key TEXT PRIMARY KEY, target TEXT, day TEXT, verdict TEXT);
            CREATE TABLE IF NOT EXISTS claims(key TEXT PRIMARY KEY, uid TEXT, name TEXT);
            CREATE TABLE IF NOT EXISTS decisions(key TEXT PRIMARY KEY, actor TEXT, day TEXT,
                action TEXT, scope TEXT, original TEXT, delegated INTEGER, reopened INTEGER DEFAULT 0);
            CREATE TABLE IF NOT EXISTS requests(ticket TEXT PRIMARY KEY, key TEXT, kind TEXT,
                day TEXT, text TEXT, actor TEXT, result TEXT, finished TEXT, UNIQUE(key,kind));
            CREATE TABLE IF NOT EXISTS asks(ticket TEXT PRIMARY KEY, uid TEXT, sender TEXT,
                text TEXT, day TEXT, state TEXT DEFAULT 'waiting');
    """)


def receipt(pending, key):
    if not key:
        raise ValueError
    row = receipts.queue_row(Path(pending), key, False)
    if not row or (row.get("outcome") or {}).get("kind") == "report":
        raise ValueError
    return row


def claim(db, pending, key, uid, name):
    if not uid or not status_page.public_text(name):
        raise ValueError
    row = receipt(pending, key)
    if row.get("kind") == "report":
        raise ValueError
    previous = db.execute("SELECT uid FROM claims WHERE key=?", (key,)).fetchone()
    if previous and previous[0] != uid:
        raise PermissionError
    db.execute("INSERT OR IGNORE INTO claims VALUES(?,?,?)", (key, uid, name))


def ask(db, key, actor, text):
    row = db.execute("""SELECT uid FROM claims JOIN decisions USING(key)
        WHERE key=? AND action IN ('accept','publish','merge','answer')""", (key,)).fetchone()
    if not row or actor == row[0] or not status_page.public_text(text) or len(text) > 300:
        raise ValueError
    db.execute("INSERT INTO asks(ticket,uid,sender,text,day) VALUES(?,?,?,?,?)",
               (secrets.token_hex(16), row[0], actor, text, date.today().isoformat()))


def reply(db, ticket, uid, state):
    if state not in ("declined", "accepted") or not db.execute(
            "UPDATE asks SET state=? WHERE ticket=? AND uid=? AND state='waiting'",
            (state, ticket, uid)).rowcount:
        raise ValueError


def extend(db, key, row, action="show", text=""):
    decision = db.execute("SELECT * FROM decisions WHERE key=?", (key,)).fetchone()
    owner = db.execute("SELECT name FROM claims WHERE key=?", (key,)).fetchone()
    row = dict(row)
    if owner:
        row["credit"] = owner[0]
    if not decision:
        if action in ("appeal", "remove-name"):
            raise ValueError
        return row
    allowed = ("appeal" if row["state"] == "declined" else "remove-name"
               if row["state"] in ("accepted", "answered") and row.get("credit") not in (None, "", "a reader") else None)
    if action == "appeal":
        notes.scan(dict(text=text, source="", credit="", ai_model="", target=""))
    if action in ("appeal", "remove-name"):
        if allowed != action or not status_page.public_text(text) or len(text) > 300:
            raise ValueError
        if action == "remove-name" and text != row["credit"]:
            raise ValueError
        if not db.execute("INSERT OR IGNORE INTO requests(ticket,key,kind,day,text) VALUES(?,?,?,?,?)",
                          (secrets.token_hex(16), key, action, date.today().isoformat(), text)).rowcount:
            raise ValueError
    req = db.execute("SELECT * FROM requests WHERE key=? AND kind=?", (key, allowed)).fetchone()
    if req:
        row.update(followup=allowed, result=req["result"], finished=req["finished"])
        if allowed == "remove-name" and req["finished"]:
            row["credit"] = ""
    elif allowed:
        row["request"] = allowed
    return row


def pages(value):
    links = value.split()
    if not links or any(not re.fullmatch(r"/(?:en|fa)/(?:[a-z0-9][a-z0-9-]*/)+(?:#[a-z0-9-]+)?", p)
                        or "wlf" in p for p in links):
        raise ValueError
    return links


def followups(db):
    for row in db.execute("""SELECT requests.*, decisions.actor AS first, decisions.original FROM requests JOIN decisions USING(key)
                             WHERE finished IS NULL"""):
        original = json.loads(row["original"])
        yield dict(original, id=row["ticket"], project="request", original_kind=original["kind"],
                   original_text=original.get("text", ""), kind=row["kind"], time=row["day"], text=row["text"], first=row["first"])


def finish(db, row, actor, result, day):
    if row["kind"] == "remove-name":
        pages(result)
    elif actor == row["first"] or not status_page.public_text(result):
        raise ValueError
    if not db.execute("""UPDATE requests SET actor=?,result=?,finished=?
            WHERE ticket=? AND finished IS NULL""", (actor, result, day, row["id"])).rowcount:
        raise LookupError


def check(pending, place, values):
    """Affirmations are counts, never approvals. Failures to open are separate."""
    notes.scan(dict(values, target=place))
    code = receipts.issue()
    with ledger(pending) as db:
        db.execute("INSERT INTO checks VALUES(?,?,?,?)", (receipts.digest(code), place,
                   date.today().isoformat(), values["verdict"]))
    return code


def check_result(db, key):
    row = db.execute("SELECT * FROM checks WHERE key=?", (key,)).fetchone()
    if not row:
        return None
    count = db.execute("SELECT count(*) FROM checks WHERE target=? AND verdict='yes'",
                       (row["target"],)).fetchone()[0]
    return dict(state="answered", kind="check", sent=row["day"],
                outcome=dict(date=row["day"], note="Checks in agreement · " + str(count)))


def accepted_credits(db):
    """For a human reviewing the next release. Project no keys or account metadata."""
    for row in db.execute("""SELECT d.original, c.name, r.finished FROM decisions d
            LEFT JOIN claims c ON d.key=c.key
            LEFT JOIN requests r ON d.key=r.key AND r.kind='remove-name'
            WHERE NOT d.reopened AND d.action IN ('publish','accept','answer','merge')"""):
        item = json.loads(row["original"])
        name = row["name"] or item.get("credit") or item.get("pseudonym")
        if row["finished"] or not status_page.public_text(name):
            name = "a reader"
        yield item, name
