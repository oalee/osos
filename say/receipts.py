"""One capability per message. Never use a public id, a pen or the raw receipt as a lookup key."""
import base64
from contextlib import closing
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import sqlite3
import tempfile

ALPHABET = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'
UNKNOWN = {'state': 'unknown'}


def issue():
    return '-'.join(''.join(secrets.choice(ALPHABET) for _ in range(4)) for _ in range(3))


def digest(code):
    value = code.strip().replace('-', '').replace(' ', '').upper()
    if not re.fullmatch('[A-Z0-9]{12}', value, re.ASCII):
        return None
    raw = hashlib.sha256(('receipt:' + value).encode()).digest()
    # Fits the existing join moderation key without a schema change.
    return base64.urlsafe_b64encode(raw[:24]).decode()


def join_row(pending, key, undo):
    dbfile = pending.parent / 'join-private/requests.sqlite'
    if not dbfile.is_file() or dbfile.resolve() != dbfile:
        return None
    mode = 'rw' if undo else 'ro'
    with closing(sqlite3.connect(f'{dbfile.as_uri()}?mode={mode}', uri=True)) as db, db:
        if undo:
            db.execute('BEGIN IMMEDIATE')
        row = db.execute('SELECT state,created,reason FROM requests WHERE receipt=?', (key,)).fetchone()
        if not row:
            return None
        state, created, reason = row
        if undo and state == 'waiting':
            db.execute("DELETE FROM requests WHERE receipt=? AND state='waiting'", (key,))
            return {'state': 'withdrawn'}
        day, invitation = None, False
        if state != 'waiting' and db.execute("SELECT 1 FROM sqlite_master WHERE name='answers'").fetchone():
            day, invitation = db.execute('SELECT day,invitation FROM answers WHERE receipt=?',
                                         (key,)).fetchone() or (None, False)
        return dict(kind='join', invitation=bool(invitation), sent=datetime.fromtimestamp(created, timezone.utc).date().isoformat(),
                    state={'waiting': 'sent', 'invited': 'answered', 'not now': 'declined'}.get(state, state),
                    outcome={'note': reason, 'date': day}, withdraw=state == 'waiting')


def latest_outcomes(pending, keys):
    """Read the selected receipts in one pass under the caller's queue lock."""
    outcomes = pending.with_name('outcomes.jsonl')
    latest = {}
    if keys and outcomes.exists():
        with outcomes.open() as stream:
            for line in stream:
                if not line.strip():
                    continue
                item = json.loads(line)
                key = item.get('receipt_hash')
                if key and key in keys:
                    latest[key] = item
    return latest


def queue_row(pending, key, undo):
    # Same lock as open_queue. Re-check the decision under the lock before deleting.
    outcomes = pending.with_name('outcomes.jsonl')
    if not (pending.exists() or outcomes.exists()):
        return None
    with open(str(pending) + '.lock', 'a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX if undo else fcntl.LOCK_SH)
        last = latest_outcomes(pending, {key}).get(key)
        if last:
            state = last['state']
            return dict(state={'published': 'accepted', 'not-published': 'declined'}.get(state, state),
                        sent=last.get('sent', last['date']), outcome=last, credit=last.get('credit'))
        if not pending.exists():
            return None
        lines = pending.read_bytes().splitlines(keepends=True)
        for i, line in enumerate(lines):
            if not line.strip():
                continue
            item = json.loads(line)
            if item.get('member_error') or item.get('receipt_hash') != key:
                continue
            state = item.get('status') or ('seen' if item.get('seen') else 'sent')
            waiting = state in ('sent', 'seen', 'review') and not item.get('returned')
            if undo and waiting:
                with tempfile.NamedTemporaryFile(dir=pending.parent, delete=False) as tmp:
                    tmp.writelines(lines[:i] + lines[i+1:])
                try:
                    os.replace(tmp.name, pending)
                finally:
                    Path(tmp.name).unlink(missing_ok=True)
                return {'state': 'withdrawn'}
            return dict(state=state, sent=item['time'][:10], withdraw=waiting, kind=item['kind'],
                        outcome=item.get('outcome'), credit=item.get('credit'))


def lookup(pending, code, *, undo=False, can_withdraw=False):
    key = digest(code)
    if not key:
        return UNKNOWN
    for find in (join_row, queue_row):
        row = find(Path(pending).absolute(), key, undo and can_withdraw)
        if row:
            row['withdraw'] = can_withdraw and row.get('withdraw', False)
            return row
    return UNKNOWN
