"""Private moderation store with explicit, human-written public summaries."""
from contextlib import closing
import json
from pathlib import Path
import re
import secrets
import sqlite3
import time
import unicodedata

if __package__:
    from . import request_guard
else:
    import request_guard

ROOT = Path(__file__).resolve().parents[1]
PAPER = 'open-science-civic-tech'


class Full(ValueError):
    pass


LINK = re.compile(r'@|://|www\.|\b[\w-]+(?:\.[\w-]+)*\.[^\W\d_]{2,}\b|\]\s*\(|//|[<>]', re.I)


def valid_target(slug, lang, version, anchor, pen):
    return (slug == PAPER and lang in ('en', 'fa') and type(version) is int and version > 0
            and isinstance(anchor, str) and re.fullmatch(r'p-[a-z0-9-]{1,120}-[1-9]\d{0,5}', anchor)
            and isinstance(pen, str) and len(pen) <= 48 and all(c.isalpha() or c in ' -‌' for c in pen))


class Queue:
    def __init__(self, directory, secret, scan, config=None, *, enabled=False):
        self.enabled = (json.loads(config.read_text()).get('enabled') if config else enabled) is True
        if not self.enabled:
            return
        directory = Path(directory).resolve()
        if ROOT in directory.parents or directory == ROOT or len(secret) < 32:
            raise ValueError('Use private storage outside the checkout and a server secret')
        directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.path = directory / 'reports.sqlite'
        if directory.stat().st_mode & 0o077 or self.path.is_symlink():
            raise PermissionError('Use a private directory')
        # Short-lived, process-local rate buckets. Never persist an address or its hash.
        self.recent = {}
        self.scan = scan
        with closing(sqlite3.connect(self.path)) as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS reviews (
                    receipt TEXT PRIMARY KEY, summary TEXT, reason TEXT);
                CREATE TABLE IF NOT EXISTS reports (
                    id TEXT PRIMARY KEY, visitor TEXT, paragraph TEXT, created REAL,
                    body TEXT, state TEXT DEFAULT 'waiting');
                CREATE UNIQUE INDEX IF NOT EXISTS one_open ON reports(visitor, paragraph)
                    WHERE state IN ('waiting','approved');
                CREATE INDEX IF NOT EXISTS recent ON reports(created);
                CREATE INDEX IF NOT EXISTS rate ON reports(visitor, created);
            """)

    def check(self):
        if not self.enabled:
            raise PermissionError('Reporting opens soon')

    def validate(self, body):
        for field in ('quote', 'before', 'after', 'problem', 'evidence', 'pen'):
            text = unicodedata.normalize('NFKC', body.get(field, ''))
            if (re.search(r'[\x00-\x08\x0b-\x1f\x7f\ud800-\udfff\u202a-\u202e\u2066-\u2069]', text)
                    or LINK.search(text) or request_guard.PRIVATE_DETAIL.search(text) or self.scan(text)):
                raise ValueError('Leave out links and private words')

    def submit(self, visitor, *, slug, lang, version, anchor, problem, quote='', before='', after='', evidence='', pen='', test_account=False, receipt_hash=None):
        self.check()
        if (any(type(x) is not str for x in (visitor, slug, lang, anchor, problem, evidence, pen, quote, before, after))
                or not visitor or not valid_target(slug, lang, version, anchor, pen)
                or not problem.strip() or max(map(len, (problem, evidence, quote))) > 1500
                or max(len(before), len(after)) > 40):
            raise ValueError('Check the paragraph and report')
        body = dict(slug=slug, lang=lang, version=version, anchor=anchor, quote=quote,
                    before=before, after=after, problem=problem, evidence=evidence, pen=pen.strip())
        if test_account:
            body["test_account"] = True
        self.validate(body)
        receipt = receipt_hash or secrets.token_urlsafe(24)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute('BEGIN IMMEDIATE')
            now = time.time()
            self.recent = {addr: [r for r in rows if r[0] > now - 60]
                           for addr, rows in self.recent.items() if rows[-1][0] > now - 60}
            recent = self.recent.get(visitor, [])
            if len(recent) >= 5:
                raise Full('Try again in a minute')
            if any(previous == anchor for _, previous in recent):
                raise ValueError('This paragraph already has an open report')
            if (db.execute('SELECT count(*) FROM reports WHERE created>?', (now - 60,)).fetchone()[0] >= 60
                    or db.execute("SELECT count(*) FROM reports WHERE state='waiting'").fetchone()[0] >= 500):
                raise Full('Queue busy')
            try:
                db.execute('INSERT INTO reports(id,visitor,paragraph,created,body) VALUES(?,?,?,?,?)',
                           (receipt, None, f'{slug}/{lang}/{anchor}', now, json.dumps(body)))
                self.recent.setdefault(visitor, []).append((now, anchor))
            except sqlite3.IntegrityError:
                raise ValueError('This paragraph already has an open report') from None
        return receipt

    def pending_metadata(self):
        self.check()
        with closing(sqlite3.connect(self.path.as_uri() + "?mode=ro", uri=True)) as db:
            return [(receipt, created, bool(test)) for receipt, created, test in db.execute(
                """SELECT id, created, json_extract(body, '$.test_account')
                   FROM reports WHERE state='waiting'""")]

    def waiting(self):
        self.check()
        with closing(sqlite3.connect(self.path)) as db:
            return [(key, json.loads(body)) for key, body in db.execute(
                "SELECT id,body FROM reports WHERE state='waiting' ORDER BY created")]

    def decide(self, receipt, state):
        """Local moderator only. Approval returns input for a private error thread."""
        import os
        self.check()
        if os.environ.get('OSOS_MADE_BY') != 'person':
            raise PermissionError('Only a person may decide')
        previous = {'approved': 'waiting', 'declined': 'waiting', 'closed': 'approved'}[state]
        with closing(sqlite3.connect(self.path)) as db, db:
            cursor = db.execute('UPDATE reports SET state=? WHERE id=? AND state=?', (state, receipt, previous))
            if not cursor.rowcount:
                raise ValueError('No matching report in that state')
            if state == 'approved':
                body = json.loads(db.execute('SELECT body FROM reports WHERE id=?', (receipt,)).fetchone()[0])
                self.validate(body)
                return dict(type='error', **body)

    def moderate(self, receipt, action, text, *, day=None):
        # One exact-target group, one transaction. A stale member rolls it all back.
        self.check()
        keys = receipt if isinstance(receipt, list) and day else [receipt]
        if not keys:
            raise ValueError('Empty group')
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute('BEGIN IMMEDIATE')
            if day:
                db.execute('CREATE TABLE IF NOT EXISTS answers(receipt TEXT PRIMARY KEY, day TEXT)')
            for key in keys:
                self._moderate(db, key, action, text)
                if day:
                    db.execute('INSERT INTO answers VALUES(?,?)', (key, day))

    def _moderate(self, db, receipt, action, text):
        """Called only after the editor checks author access. Never promote raw input."""
        self.check()
        states = {'accept': 'approved', 'decline': 'declined', 'spam': 'spam'}
        if (not all(type(v) is str for v in (receipt, action, text)) or action not in states
                or not re.fullmatch(r'[A-Za-z0-9_-]{32}', receipt) or re.search(r'[\ud800-\udfff]', text)
                or len(text) > 1000 or (action == 'spam' and text)
                or (action != 'spam' and not text.strip())):
            raise ValueError('Check decision')
        changed = db.execute("UPDATE reports SET state=? WHERE id=? AND state='waiting'",
                             (states[action], receipt))
        if not changed.rowcount:
            raise ValueError('Already reviewed or unknown')
        if action == 'accept':
            body = json.loads(db.execute('SELECT body FROM reports WHERE id=?', (receipt,)).fetchone()[0])
            self.validate(body)
            self.validate_public(body, text)
        db.execute('INSERT INTO reviews VALUES(?,?,?)',
                   (receipt, text if action == 'accept' else None, text if action == 'decline' else None))

    def validate_public(self, body, summary):
        pen = body.get('pen', '')
        if (not valid_target(body.get('slug'), body.get('lang'), body.get('version'), body.get('anchor'), pen)
                or not isinstance(summary, str) or not summary.strip() or len(summary) > 1000):
            raise ValueError('Check the paragraph and summary')
        self.validate({'problem': summary, 'pen': pen})
        normalized = unicodedata.normalize('NFKC', summary)
        if '/' in normalized or '\\' in normalized or re.search(r'[A-Za-z0-9_-]{32,}', normalized):
            raise ValueError('Leave out paths and receipts')

    def public(self, include_resolved=False):
        self.check()
        with closing(sqlite3.connect(self.path)) as db:
            rows = db.execute("""SELECT body, summary, state FROM reports JOIN reviews ON reports.id=reviews.receipt
                                 WHERE state IN ('approved','closed') AND summary IS NOT NULL ORDER BY created DESC""")
            result = []
            for raw, summary, state in rows:
                if state == 'closed' and not include_resolved:
                    continue
                # Closed reports may predate the current disclosure rules.
                try:
                    body = json.loads(raw)
                    if not isinstance(body, dict) or not request_guard.public_record(body):
                        continue
                    self.validate_public(body, summary)
                except ValueError:
                    continue
                item = dict(anchor=body['anchor'], version=body['version'], summary=summary)
                if state == 'closed':
                    item['state'] = 'resolved'
                if body.get('pen'):
                    item['pen'] = body['pen']
                result.append(item)
            return result
