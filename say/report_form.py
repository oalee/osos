"""Plain HTML adapter for the existing, switch-gated paper report store."""
from contextlib import closing
from datetime import datetime, timezone
import json
import re
import sqlite3
from urllib.parse import parse_qsl, urlsplit

from . import notes, join_requests, reader_reports, receipts, status_page


def status(queue, code):
    # Older JSON reports already issued a random 32-character receipt.
    key = receipts.digest(code) or code
    if not re.fullmatch('[a-zA-Z0-9_-]{32}', key):
        return receipts.UNKNOWN
    with closing(sqlite3.connect(queue.path)) as db:
        row = db.execute("""SELECT state,created,summary,reason FROM reports
                            LEFT JOIN reviews ON reports.id=reviews.receipt WHERE reports.id=?""", (key,)).fetchone()
        day = None
        if row and db.execute("SELECT 1 FROM sqlite_master WHERE name='answers'").fetchone():
            day = (db.execute('SELECT day FROM answers WHERE receipt=?', (key,)).fetchone() or [None])[0]
    if not row or row[0] == 'spam':
        return receipts.UNKNOWN
    state, created, summary, reason = row
    state = {'waiting': 'sent', 'approved': 'accepted', 'closed': 'answered'}.get(state, state)
    return dict(state=state, sent=datetime.fromtimestamp(created, timezone.utc).date().isoformat(),
                kind='report', outcome={'note': summary or reason, 'date': day})


def respond(handler, store, path, test_account):
    queue = store.reports
    days = notes.promise(notes.settings(None))
    lang = 'en'
    try:
        if handler.command == 'POST':
            length = handler.headers.get('Content-Length', '')
            if (handler.headers.get_content_type() != 'application/x-www-form-urlencoded'
                    or urlsplit(handler.headers.get('Origin', '')).netloc != handler.headers.get('Host')
                    or handler.headers.get('Transfer-Encoding') or len(handler.headers.get_all('Content-Length', [])) != 1
                    or not length.isdecimal() or int(length) > 32768):
                raise ValueError()
            raw = handler.rfile.read(int(length))
            if len(raw) != int(length):
                raise ValueError()
            data = join_requests.unique(parse_qsl(raw.decode(), keep_blank_values=True,
                                                  max_num_fields=8, strict_parsing=True, errors="strict"))
            lang = data.pop('lang')
            if lang not in ('en', 'fa'):
                raise ValueError()
            if path.endswith('/status') and set(data) == {'code'}:
                return status_page.send(handler, status_page.page(lang, days, status(queue, data['code']), report=True))
        if not path.endswith('/form') or not store.privacy_ready():
            raise ValueError()
        root = store.osos_root / 'site/_build/html'
        slug = reader_reports.PAPER
        activity = json.loads((root / 'api/papers' / slug / 'activity.json').read_text())
        page = (root / 'en/papers' / slug / 'index.html').read_text()
        anchors = re.findall(r'<p id="(p-[a-z0-9-]+)">', page)
        version = activity['version']['number']
        if not anchors or not activity.get('propose_url'):
            raise ValueError()
        if handler.command == 'GET':
            return status_page.send(handler, status_page.intake(lang, days, anchors=anchors, version=version))
        if set(data) != {'paragraph', 'version', 'problem', 'evidence', 'pen'} or data.pop('version') != str(version):
            raise ValueError()
        index = int(data.pop('paragraph')) - 1
        if not 0 <= index < len(anchors):
            raise ValueError()
        code = receipts.issue()
        queue.submit(handler.client(), slug=slug, lang=lang, anchor=anchors[index], version=version,
                     test_account=test_account, receipt_hash=receipts.digest(code), **data)
        return status_page.send(handler, status_page.page(lang, days, code=code, issued=True, report=True), 201)
    except (ValueError, KeyError, OSError, sqlite3.Error):
        return status_page.send(handler, status_page.page(lang, days, {'state': 'unavailable'}, report=True), 400)
