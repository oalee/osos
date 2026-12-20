"""Private, opt-in SQLite editor accounts. Never fall back to stale JSON on error."""
import identity
import copy
import json
import os
import sqlite3
import time
import threading
from collections import deque
from contextlib import closing, contextmanager
from pathlib import Path

DB = os.environ.get("OSOS_EDITOR_DB")


@contextmanager
def connect(path=None, write=False):
    uri = Path(path or DB).resolve().as_uri() + "?mode=rw"
    with closing(sqlite3.connect(uri, uri=True)) as db, db:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        yield db


# Bound memory-hard password work per editor process (about 128 MiB per
# scrypt verification). Waiting threads must not own a SQLite transaction.
_logins = deque()
_turn = threading.Condition()
_LOGIN_WORKERS = 4


class LoginBusy(Exception):
    pass


@contextmanager
def login_slot():
    serial = os.getenv("OSOS_LOGIN_QUEUE") == "1"
    workers = 1 if serial else _LOGIN_WORKERS
    ticket = object()
    with _turn:
        if serial and len(_logins) >= 16:
            raise LoginBusy
        _logins.append(ticket)
    try:
        with _turn:
            # Keep the optional serial queue's original patience. Otherwise
            # bound admission wait to SQLite's former five-second timeout.
            if not _turn.wait_for(lambda: _logins.index(ticket) < workers,
                                  timeout=None if serial else 5):
                raise LoginBusy
        yield
    finally:
        with _turn:
            _logins.remove(ticket)
            _turn.notify_all()


def login(form, cookie, ip):
    with login_slot():
        return identity.login(lambda: connect(write=True), form, cookie, ip)


def insert(db, u):
    db.execute("INSERT INTO grants VALUES(?,?,?)", (u["id"], u["token_hash"], json.dumps(u)))


def initialize(db):
    db.execute("CREATE TABLE grants(uid TEXT PRIMARY KEY, invite TEXT UNIQUE NOT NULL, profile TEXT NOT NULL)")
    db.execute("""CREATE TABLE sessions(digest TEXT PRIMARY KEY,
               uid TEXT REFERENCES grants ON DELETE CASCADE, expires REAL NOT NULL)""")
    db.execute("""CREATE TABLE agents(id TEXT PRIMARY KEY, digest TEXT UNIQUE NOT NULL,
               project TEXT, model TEXT, expires REAL, remaining INTEGER, revoked INTEGER DEFAULT 0)""")
    db.execute("CREATE TABLE drafts(agent TEXT REFERENCES agents, created REAL, draft TEXT)")


def migrate(source, target, *, platform_accounts=False):
    """Import a stopped store's snapshot once. Sessions deliberately need renewal."""
    data = json.loads(Path(source).read_text())
    used = {s["uid"] for s in data["sessions"].values()}
    os.close(os.open(target, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))
    try:
        with connect(target, write=True) as db:
            initialize(db)
            for uid, u in data["users"].items():
                if uid != u["id"] or u["role"] not in ("author", "reviewer"):
                    raise ValueError("Invalid grant")
                # JSON links are reusable until explicitly spent or revoked. An upgrade
                # directly to platform accounts gives those links one final setup use.
                if not platform_accounts:
                    u["spent"] = bool(u.get("last_seen") or uid in used or u.get("spent"))
                insert(db, u)
            if platform_accounts:
                identity.upgrade(db)
    except Exception:
        Path(target).unlink()
        raise


def snapshot(db):
    return {"users": {k: json.loads(v) for k, v in db.execute("SELECT uid,profile FROM grants")},
            "sessions": {k: {"uid": uid, "exp": exp} for k, uid, exp in db.execute("SELECT digest,uid,expires FROM sessions")}}


@contextmanager
def edit():
    """Adapt the legacy admin and sandbox mutations to one writer transaction."""
    with connect(write=True) as db:
        before = snapshot(db)
        data = copy.deepcopy(before)
        yield data
        for key in before["sessions"].keys() - data["sessions"].keys():
            db.execute("DELETE FROM sessions WHERE digest=?", (key,))
        for uid in before["users"].keys() - data["users"].keys():
            db.execute("DELETE FROM grants WHERE uid=?", (uid,))
        for uid, u in data["users"].items():
            if uid not in before["users"]:
                insert(db, u)
                if platform(db) and not u.get("sandbox"):
                    identity.enroll(db, u)
            elif u != before["users"][uid]:
                if platform(db) and u.get("revoked"):
                    db.execute("UPDATE accounts SET disabled=1 WHERE id=?", (uid,))
                    db.execute("DELETE FROM invites WHERE uid=?", (uid,))
                if platform(db) and not u.get("sandbox") and u["token_hash"] != before["users"][uid]["token_hash"]:
                    if db.execute("SELECT 1 FROM credentials WHERE uid=?", (uid,)).fetchone():
                        raise ValueError("Use account recovery")
                    db.execute("DELETE FROM invites WHERE uid=?", (uid,))
                    db.execute("INSERT INTO invites VALUES(?,?,?)", (u["token_hash"], uid, u.get("expires")))
                db.execute("UPDATE grants SET invite=?, profile=? WHERE uid=?", (u["token_hash"], json.dumps(u), uid))


def invite_contributor(code, paper=None):
    """Same one-day setup as tools/accounts.py. No project means no grants."""
    key = identity.digest(code)
    with connect(write=True) as db:
        if not platform(db):
            raise ValueError("Platform accounts are off")
        if db.execute("SELECT 1 FROM invites WHERE digest=?", (key,)).fetchone():
            return
        uid = identity.grant(db, "reviewer", [paper]) if paper else None
        db.execute("INSERT INTO invites VALUES(?,?,?)", (key, uid, time.time() + 86400))


def redeem(invite, digest, lifetime):
    """Serialize spent check and cookie creation across editor processes."""
    with connect(write=True) as db:
        row = db.execute("SELECT profile FROM grants WHERE invite=?", (invite,)).fetchone()
        if not row:
            return None, "invalid"
        u = json.loads(row[0])
        if platform(db) and not u.get("sandbox"):
            return None, "invalid"
        now = time.time()
        expiry = min(now + lifetime, u.get("expires") or float("inf"))
        if u["revoked"]:
            return None, "revoked"
        if expiry <= now:
            return None, "expired"
        if u.get("spent"):
            return None, "used"
        u.update(spent=True, last_seen=time.strftime("%Y-%m-%dT%H:%M:%S%z"))
        db.execute("UPDATE grants SET profile=? WHERE invite=?", (json.dumps(u), invite))
        db.execute("DELETE FROM sessions WHERE expires<=?", (now,))
        db.execute("INSERT INTO sessions(digest,uid,expires) VALUES(?,?,?)", (digest, u["id"], expiry))
        return u, None


def session(digest):
    with connect() as db:
        row = db.execute("""SELECT profile,uid FROM sessions JOIN grants USING(uid)
                            WHERE digest=? AND expires>?""", (digest, time.time())).fetchone()
        u = json.loads(row[0]) if row else None
        if u and u.get("id") != row[1]:
            return None
        if u and platform(db) and not u.get("sandbox"):
            account = db.execute("SELECT pending FROM accounts WHERE id=?", (row[1],)).fetchone()
            if not account or account[0]:
                return None
            return identity.person(db, row[1])
        return u


def draft(digest, project, text):
    """A write-only inbox. Neither document access nor a human session."""
    with connect(write=True) as db:
        now = time.time()
        row = db.execute("""UPDATE agents SET remaining=remaining-1 WHERE digest=? AND project=?
                            AND expires>? AND NOT revoked AND remaining>0 RETURNING id""",
                         (digest, project, now)).fetchone()
        if not row:
            return False
        db.execute("INSERT INTO drafts VALUES(?,?,?)", (row[0], now, text))
        return True


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=migrate.__doc__)
    parser.add_argument("source")
    parser.add_argument("target")
    args = parser.parse_args()
    migrate(args.source, args.target)


def platform(db):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE name='accounts'").fetchone())


def enabled():
    if not DB:
        return False
    with connect() as db:
        return platform(db)
