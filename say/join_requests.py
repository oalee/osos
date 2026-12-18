"""Private intake only. No account, outgoing message or publication queue."""
from contextlib import closing
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import secrets
import sqlite3

CONFIG = Path(__file__).with_name("join.json")
DEFAULT_PENDING = "/home/al/claude/osos-say/pending.jsonl"
LIMITS = {"pen": 60, "area": 160, "text": 1000, "contact": 254, "website": 200}


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError()
    return result


def enabled():
    try:
        config = json.loads(CONFIG.read_text(), object_pairs_hook=unique)
        return isinstance(config, dict) and config.get("enabled") is True
    except (OSError, ValueError, RecursionError):
        return False


def field(value, limit, multiline=False):
    if (type(value) is not str or len(value) > limit or
            re.search(r'[\x00-\x08\x0b-\x1f\x7f-\x9f\ud800-\udfff\u202a-\u202e\u2066-\u2069]', value)
            or (not multiline and ('\n' in value or '\t' in value))):
        raise ValueError()
    return value.strip()


def validate(data):
    required = {"kind", "pen", "track", "area", "text"}
    if (not required <= data.keys() <= required | {"contact", "website"}
            or data["kind"] != "join" or data["track"] not in ("paper", "platform")):
        raise ValueError()
    values = {k: field(data.get(k, ""), limit, k == "text") for k, limit in LIMITS.items()}
    if not all(values[k] for k in ("pen", "area", "text")):
        raise ValueError()
    return values, data["track"]


class Inbox:
    def __init__(self, pending):
        directory = Path(pending).absolute().parent / "join-private"
        markers = (p / ".git" for p in (directory, *directory.parents))
        if directory.resolve() != directory or any(m.is_file() or (m / "HEAD").exists() for m in markers):
            raise PermissionError()
        directory.mkdir(mode=0o700, exist_ok=True)
        info = directory.stat()
        self.path = directory / "requests.sqlite"
        if info.st_uid != os.getuid() or info.st_mode & 0o077 or self.path.is_symlink():
            raise PermissionError()
        with closing(sqlite3.connect(self.path)) as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS requests (
                    receipt TEXT PRIMARY KEY, created INTEGER, week TEXT,
                    pen TEXT, track TEXT, area TEXT, text TEXT, contact TEXT,
                    state TEXT DEFAULT 'waiting', reason TEXT);
                CREATE INDEX IF NOT EXISTS recent ON requests(created);
                CREATE INDEX IF NOT EXISTS pending ON requests(state);
            """)

    def submit(self, values, track, receipt_hash=None):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            now = datetime.now(timezone.utc)
            if (db.execute("SELECT count(*) FROM requests WHERE created>?",
                           (now.timestamp() - 3600,)).fetchone()[0] >= 120 or
                    db.execute("SELECT count(*) FROM requests WHERE state='waiting'").fetchone()[0] >= 500):
                return False
            db.execute("""INSERT INTO requests(receipt,created,week,pen,track,area,text,contact)
                          VALUES(?,?,?,?,?,?,?,?)""",
                       (receipt_hash or secrets.token_urlsafe(24), int(now.timestamp()), now.strftime("%G-W%V"),
                        values["pen"], track, values["area"], values["text"], values["contact"]))
            return True

    def public(self):
        with closing(sqlite3.connect(self.path)) as db:
            return dict(db.execute("SELECT week,count(*) FROM requests GROUP BY week ORDER BY week"))

    def listing(self):
        with closing(sqlite3.connect(self.path)) as db:
            db.row_factory = sqlite3.Row
            return [dict(row) for row in db.execute(
                "SELECT * FROM requests ORDER BY state='waiting' DESC, created DESC LIMIT 500")]

    def decide(self, data, *, day=None, invite=None):
        if (type(data) is not dict or set(data) != {"receipt", "state", "reason"}
                or type(data["receipt"]) is not str or not re.fullmatch(r'[A-Za-z0-9_-]{32}', data["receipt"])
                or data["state"] not in ("invited", "not now")):
            raise ValueError()
        reason = field(data["reason"], 1000, True)
        if not reason:
            raise ValueError()
        with closing(sqlite3.connect(self.path)) as db, db:
            if not db.execute("UPDATE requests SET state=?,reason=? WHERE receipt=? AND state='waiting'",
                              (data["state"], reason, data["receipt"])).rowcount:
                raise ValueError()
            if day:
                db.execute("CREATE TABLE IF NOT EXISTS answers(receipt TEXT PRIMARY KEY, day TEXT, invitation INTEGER)")
                if invite:
                    invite(db.execute("SELECT pen FROM requests WHERE receipt=?", (data["receipt"],)).fetchone()[0])
                db.execute("INSERT INTO answers VALUES(?,?,?)", (data["receipt"], day, int(bool(invite))))


def pending_metadata(*, detail=False):
    """Private editor projection. A read must never provision the join database."""
    path = Path(DEFAULT_PENDING).absolute().parent / "join-private" / "requests.sqlite"
    if path.resolve() != path or path.parent.stat().st_mode & 0o077 or path.parent.stat().st_uid != os.getuid():
        raise PermissionError
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        if detail:
            db.row_factory = sqlite3.Row
            return [dict(row) for row in db.execute(
                "SELECT receipt,created,pen,track,area,text FROM requests WHERE state='waiting'")]
        return db.execute("SELECT receipt,created FROM requests WHERE state='waiting'").fetchall()
