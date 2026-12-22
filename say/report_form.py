"""Plain HTML adapter for the existing, switch-gated paper report store."""
from contextlib import closing
from datetime import date, datetime, timezone
import json
import os
from pathlib import Path
import re
import sqlite3
from urllib.parse import parse_qsl, urlsplit

from . import notes, note_form, join_requests, reader_reports, receipts, status_page


def intake_days(error):
    """Stop both paper intakes on a pause. Existing receipts remain accessible."""
    try:
        settings = notes.settings(None)
        until = settings.get("paused_until")
        if "error" not in notes.meter.pauses(settings) and (not until or date.fromisoformat(str(until)) <= date.today()):
            days = notes.promise(settings)
            if days:
                return days
    except (AttributeError, OSError, TypeError, KeyError, ValueError):
        pass
    raise error(503, "New reports are paused. You can still check existing reports.")


def release(space, *, require_proposal=False):
    """Resolve the public tree once for the activity pin and the reading page."""
    public = os.environ.get("OSOS_NOTE_PUBLIC")
    if not public:
        raise ValueError
    root = Path(public).resolve(strict=True)
    metadata = root / "api/papers" / reader_reports.PAPER / "activity.json"
    if metadata.resolve() != metadata or metadata.stat().st_size > 100_000:
        raise ValueError
    data = json.loads(metadata.read_text(), object_pairs_hook=join_requests.unique)
    version = data["version"]["number"]
    if (space["slug"] != reader_reports.PAPER or data["slug"] != reader_reports.PAPER
            or type(version) is not int or version != space["released_version"]
            or data["tab_urls"]["read"] != notes.PAPER or require_proposal and not data.get("propose_url")):
        raise ValueError
    return version, note_form.Reading(notes.PAPER, root=root)


def paragraphs(store):
    space = store.proposals["spaces"][store.report_label]
    version, reading = release(space, require_proposal=True)
    if reading.duplicates - {""}:
        raise ValueError
    return version, [k for k in reading.parts if k]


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
        slug = reader_reports.PAPER
        version, anchors = paragraphs(store)
        if not anchors:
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
    except reader_reports.Full:
        return status_page.send(handler, status_page.page(lang, days, {'state': 'unavailable'}, report=True), 429)
    except (ValueError, KeyError, TypeError, OSError, sqlite3.Error):
        return status_page.send(handler, status_page.page(lang, days, {'state': 'unavailable'}, report=True), 400)
