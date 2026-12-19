"""Item discussions. Only the local review queue can move words into the public view."""
from contextlib import closing, contextmanager
from html import escape
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import time

if __package__:
    from . import join_requests, notes
else:
    import join_requests, notes

OUTCOMES = {
    "adopted": ("Adopted", "پذیرفته شد"),
    "partly-adopted": ("Partly adopted", "تا حدی پذیرفته شد"),
    "set-aside": ("Set aside", "کنار گذاشته شد"),
    "rejected": ("Rejected", "رد شد"),
}


def enabled(chipin=None, site="preview"):
    try:
        cfg = json.loads(notes.EDITOR.read_text(), object_pairs_hook=join_requests.unique)
        return (site == "preview" and cfg["features"]["public_discussion"] is True
                and notes.settings(chipin)["public_discussion"][site] is True)
    except (OSError, KeyError, TypeError, ValueError):
        return False


def eligible(row):
    return (row["kind"] in ("idea", "problem", "question")
            and "wlf" not in (row["url"] + " ".join(row["project"])).lower())


def marker(item):
    return f'data-item-discussion="{escape(item)}"'


def target(item):
    # Both languages use the canonical public URL of the same item. A stale
    # page, a different section or an arbitrary path cannot start a thread.
    if (not isinstance(item, str) or len(item) > 400 or "wlf" in item.lower()
            or not re.fullmatch(r"/en/(?:[a-z0-9][a-z0-9-]*/)+", item)):
        raise ValueError()
    root = Path(os.environ["OSOS_NOTE_PUBLIC"]).resolve(strict=True)
    page = root / item.strip("/") / "index.html"
    if page.resolve() != page or page.stat().st_size > 4_000_000 or marker(item) not in page.read_text():
        raise ValueError()
    return item


def queue_path(pending):
    path = Path(pending).absolute().with_name("discussion.sqlite")
    if path.parent == Path(join_requests.DEFAULT_PENDING).parent:
        raise PermissionError()
    # say/preview.py makes a fresh, owner-only session under the ignored
    # preview directory. All other queues must live outside Git.
    if path.parent.parent != notes.ROOT / "site/_build/say-preview-private":
        return notes.checked(path)
    if path.resolve() != path or not re.fullmatch("tmp[a-z0-9_]{8}", path.parent.name):
        raise PermissionError()
    for entry in (path.parent, path):
        if entry == path and not entry.exists():
            continue
        info = entry.stat()
        if info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise PermissionError()
        if entry == path and (info.st_nlink != 1 or not stat.S_ISREG(info.st_mode)):
            raise PermissionError()
    return path


@contextmanager
def queue(pending, write=False):
    # Keep approved and pending messages in one transaction. This file is
    # private like the join inbox, never an input to a static build.
    path = queue_path(pending)
    os.close(os.open(path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600))
    with closing(sqlite3.connect(path)) as db, db:
        initialize(db)
        db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        yield db


def initialize(db):
    db.execute("""CREATE TABLE IF NOT EXISTS messages(
        ticket INTEGER PRIMARY KEY, created INTEGER, item TEXT, parent INTEGER,
        subject TEXT, body TEXT, state TEXT DEFAULT 'waiting', number INTEGER,
        outcome TEXT, reason TEXT, UNIQUE(item,number))""")
    db.execute("CREATE INDEX IF NOT EXISTS by_state ON messages(state,created)")


def words(value, size):
    value = join_requests.field(value, size, True)
    if not value or re.search(r'[/\\@<>]|\b[A-Z]+-\d+\b|\bu[0-9a-f]{6,}\b|\b[0-9a-f]{7,40}\b', value, re.I):
        raise ValueError()
    notes.scan(dict(text=value, source="", credit="", ai_model="", target=""))
    return value


def submit(db, item, data):
    if set(data) == {"subject", "text"}:
        subject, parent = words(data["subject"], 120), None
    elif set(data) == {"reply", "text"}:
        subject, parent = None, data["reply"]
        if not isinstance(parent, str) or not re.fullmatch("[1-9][0-9]{0,8}", parent):
            raise ValueError()
        if not db.execute("""SELECT 1 FROM messages WHERE item=? AND number=?
                          AND state='approved' AND outcome IS NULL""", (item, int(parent))).fetchone():
            raise ValueError()
    else:
        raise ValueError()
    now = int(time.time())
    if (db.execute("SELECT count(*) FROM messages WHERE state='waiting'").fetchone()[0] >= 500 or
            db.execute("SELECT count(*) FROM messages WHERE created>?", (now-3600,)).fetchone()[0] >= 120):
        raise OverflowError()
    db.execute("INSERT INTO messages(created,item,parent,subject,body) VALUES(?,?,?,?,?)",
               (now, item, parent, subject, words(data["text"], 2000)))


def decide(db, ticket, action, outcome="", reason=""):
    if os.environ.get("OSOS_MADE_BY") != "person":
        raise PermissionError("Human decision required")
    row = db.execute("SELECT item,parent,state,number,subject,body FROM messages WHERE ticket=?",
                     (ticket,)).fetchone()
    if not row:
        raise ValueError()
    item, parent, state, number, subject, body = row
    if action == "decline" and state == "waiting":
        db.execute("UPDATE messages SET state='declined',subject=NULL,body=NULL WHERE ticket=?", (ticket,))
        return
    target(item)
    if action == "approve" and state == "waiting":
        words(body, 2000)
        if parent is None:
            words(subject, 120)
            number = db.execute("SELECT coalesce(max(number),0)+1 FROM messages WHERE item=?", (item,)).fetchone()[0]
        elif not db.execute("SELECT 1 FROM messages WHERE item=? AND number=? AND outcome IS NULL",
                            (item, parent)).fetchone():
            raise ValueError()
        db.execute("UPDATE messages SET state='approved',number=? WHERE ticket=?", (number, ticket))
    elif action == "close" and state == "approved" and number and outcome in OUTCOMES:
        if not db.execute("UPDATE messages SET outcome=?,reason=? WHERE ticket=? AND outcome IS NULL",
                          (outcome, words(reason, 1000), ticket)).rowcount:
            raise ValueError()
    else:
        raise ValueError()


def render(db, item, lang):
    def t(en, fa):
        return fa if lang == "fa" else en

    def form(number=None):
        field = (f'<input type="hidden" name="reply" value="{number}">' if number else
                 '<label>' + t("What is this about? A fact, a step, or the whole item?",
                               "موضوع چیست؟ یک واقعیت، یک گام یا کل مطلب؟") +
                 '<input name="subject" required maxlength="120" dir="auto"></label>')
        label = t("Reply", "پاسخ") if number else t("Start a thread", "شروع گفت‌وگو")
        return ('<form method="post" action="/say?discussion">' + field + '<label>' + label +
                '<textarea name="text" required maxlength="2000" dir="auto"></textarea></label>'
                '<button>' + t("Send for review", "ارسال برای بازبینی") +
                '</button><p role="status"></p></form>')

    parts = ['<p>' + t("A person reviews every message before it appears here. Leave out names and private details.",
                      "هر پیام پیش از نمایش به دست یک انسان خوانده می‌شود. نام و اطلاعات خصوصی ننویسید.") + '</p>']
    replies = {}
    for parent, body in db.execute("""SELECT parent,body FROM messages WHERE item=? AND state='approved'
                                     AND parent IS NOT NULL ORDER BY ticket""", (item,)):
        replies.setdefault(parent, []).append('<p dir="auto">' + escape(body) + '</p>')
    for number, subject, body, outcome, reason in db.execute("""
            SELECT number,subject,body,outcome,reason FROM messages
            WHERE item=? AND state='approved' AND parent IS NULL
            ORDER BY outcome IS NOT NULL, number DESC""", (item,)):
        parts.append('<article><h3 dir="auto">' + escape(subject) + '</h3>')
        if outcome:
            parts.append('<strong>' + t(*OUTCOMES[outcome]) + '</strong><p dir="auto">' + escape(reason) + '</p>')
        parts.append('<p dir="auto">' + escape(body) + '</p>')
        if thread := replies.get(number):
            n = len(thread)
            count = t(f'{n} ' + ('reply' if n == 1 else 'replies'), f'{n} پاسخ')
            if outcome:
                count += t(' before this outcome', ' پیش از این نتیجه')
            parts.extend(['<details><summary>', count, '</summary>', *thread, '</details>'])
        if not outcome:
            parts.append(form(number))
        parts.append('</article>')
    return ''.join(parts) + form()
