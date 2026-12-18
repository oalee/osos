"""Private moderation store. No HTTP handler, public export or build dependency."""
from contextlib import closing
import hmac
import json
from pathlib import Path
import re
import secrets
import sqlite3
import time
import unicodedata

CONFIG = Path(__file__).with_suffix('.json')
ROOT = CONFIG.parent.parent.resolve()
LINK = re.compile(r'@|://|www\.|\b[\w-]+(?:\.[\w-]+)*\.[^\W\d_]{2,}\b|\]\s*\(|//|[<>]', re.I)


class Queue:
    def __init__(self, directory, secret, scan, config=CONFIG):
        self.enabled = json.loads(config.read_text()).get('enabled') is True
        if not self.enabled:
            return
        directory = Path(directory).resolve()
        if ROOT in directory.parents or directory == ROOT or len(secret) < 32:
            raise ValueError('Use private storage outside the checkout and a server secret')
        directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.path = directory / 'reports.sqlite'
        if directory.stat().st_mode & 0o077 or self.path.is_symlink():
            raise PermissionError('Use a private directory')
        self.secret, self.scan = secret, scan
        with closing(sqlite3.connect(self.path)) as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS reports (
                    id TEXT PRIMARY KEY, visitor TEXT, paragraph TEXT, created REAL,
                    body TEXT, state TEXT DEFAULT 'waiting');
                CREATE UNIQUE INDEX IF NOT EXISTS one_open ON reports(visitor, paragraph)
                    WHERE state IN ('waiting','approved');
                CREATE INDEX IF NOT EXISTS rate ON reports(visitor, created);
            """)

    def check(self):
        if not self.enabled:
            raise PermissionError('Reporting opens soon')

    def validate(self, body):
        for field in ('quote', 'before', 'after', 'problem', 'evidence'):
            text = unicodedata.normalize('NFKC', body[field])
            if LINK.search(text) or self.scan(text):
                raise ValueError('Leave out links and private words')

    def submit(self, visitor, *, slug, lang, version, anchor, problem, quote='', before='', after='', evidence=''):
        self.check()
        if (not visitor or slug != 'open-science-civic-tech' or lang not in ('en', 'fa')
                or type(version) is not int or version < 1 or not re.fullmatch(r'p-[a-z0-9-]{1,120}-[1-9]\d{0,5}', anchor)
                or not problem.strip() or max(map(len, (problem, evidence, quote))) > 1500
                or max(len(before), len(after)) > 40):
            raise ValueError('Check the paragraph and report')
        body = dict(slug=slug, lang=lang, version=version, anchor=anchor, quote=quote,
                    before=before, after=after, problem=problem, evidence=evidence)
        self.validate(body)
        token = hmac.new(self.secret, visitor.encode(), 'sha256').hexdigest()
        receipt = secrets.token_urlsafe(24)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute('BEGIN IMMEDIATE')
            now = time.time()
            if db.execute('SELECT count(*) FROM reports WHERE visitor=? AND created>?',
                          (token, now - 60)).fetchone()[0] >= 5:
                raise ValueError('Try again in a minute')
            try:
                db.execute('INSERT INTO reports(id,visitor,paragraph,created,body) VALUES(?,?,?,?,?)',
                           (receipt, token, f'{slug}/{lang}/{anchor}', now, json.dumps(body)))
            except sqlite3.IntegrityError:
                raise ValueError('This paragraph already has an open report') from None
        return receipt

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
