"""Private, receipt-only notes. The public builder never reads the queue."""
from contextlib import contextmanager
from datetime import date, datetime, timezone
import fcntl
import json
import os
from pathlib import Path
import re
import secrets
import tempfile
from urllib.parse import unquote, urlsplit

import yaml

if __package__:
    from . import join_requests, receipts, meter, request_guard
else:
    import join_requests, receipts, meter, request_guard

QUEUE_BYTES = 32 << 20
ROOT = Path(__file__).resolve().parents[1]
EDITOR = ROOT / 'editor/config.json'
KINDS = ('wording', 'error', 'source', 'unclear', 'fault', 'preference')
PAPER = '/en/papers/open-science-civic-tech/'


def platform_enabled(config, settings):
    try:
        pause = settings.get('paused_until')
        return (all(config['features'].get(k) is True for k in ('platform_proposals','inbox','inbox_decisions'))
                and settings.get('receipt_withdraw') is True and promise(settings) > 0
                and 'code' not in meter.pauses(settings)
                and (not pause or date.fromisoformat(str(pause)) <= date.today()))
    except (AttributeError, TypeError, KeyError, ValueError):
        return False


def editor_journeys():
    try:
        config = json.loads(EDITOR.read_text(), object_pairs_hook=join_requests.unique)
        return config["features"].get("journeys") is True
    except (AttributeError, OSError, TypeError, KeyError, ValueError):
        return False


def enabled(settings, site='live'):
    try:
        config = json.loads(EDITOR.read_text(), object_pairs_hook=join_requests.unique)
        if site == 'live' and settings.get('receipt_lookup') is not True:
            return set()
        kinds = settings['note_kinds'][site]
        pause = settings.get('paused_until')
        if (config.get('features', config).get('reader_reports') is True and promise(settings) > 0
                and settings.get('receipt_withdraw') is True and isinstance(kinds, list)
                and (not pause or date.fromisoformat(str(pause)) <= date.today())):
            allowed = set(KINDS)
            if settings.get("journeys") is True and config.get("features", {}).get("journeys") is True:
                allowed.update(("ask", "check"))
                if settings.get("receipt_lookup") is True and all(
                        config["features"].get(k) is True for k in ("inbox", "inbox_decisions")):
                    allowed.update(("support", "data", "resources", "mediated"))
                if settings.get("paper_reports") is True and config["features"].get("paper_reports") is True:
                    allowed.add("reproduce")
            return allowed.intersection(kinds).difference(meter.pauses(settings))
    except (AttributeError, OSError, TypeError, KeyError, ValueError):
        pass
    return set()


def settings(path):
    try:
        return meter.snapshot(yaml.safe_load(Path(path or ROOT / 'site/chipin.yml').read_text()))
    except yaml.YAMLError as exc:
        raise ValueError('Invalid settings') from exc


def promise(config):
    return meter.promise(config)


def target(value, lang, host):
    """Only public reader routes. Never fetch a submitted URL."""
    if value.startswith('//') or re.search(r'[\\\s\x00-\x1f\x7f]', value):
        raise ValueError()
    url = urlsplit(value)
    if (url.scheme and url.scheme != 'https' or url.netloc and url.netloc != host
            or url.query or 'wlf' in value.lower() or len(value) > 400
            or not re.fullmatch(r'/(?:en|fa)/(?:[a-z0-9][a-z0-9-]*/)*', url.path)
            or not url.path.startswith('/' + lang + '/')
            or url.fragment and not re.fullmatch(r'p-[a-z0-9-]{1,140}', url.fragment)):
        raise ValueError()
    return url.path + ('#' + url.fragment if url.fragment else '')


class Private(ValueError):
    pass


def validate(data):
    if (set(data) - {'text','source','credit','pen','ai','model','website','metoo'}
            or data.get('website') or data.get('ai', '') not in ('', 'yes')
            or data.get('credit', 'reader') not in ('reader', 'pen')):
        raise ValueError()
    if data.get('metoo') == 'yes' and len(data) == 1:
        return dict(text='', source='', credit='', ai_model='', metoo=True)
    text = join_requests.field(data['text'].replace('\r\n', '\n'), 2000, True)
    source = join_requests.field(data.get('source', ''), 1000)
    pen = join_requests.field(data.get('pen', ''), 48)
    model = join_requests.field(data.get('model', ''), 80)
    if (len(text) < 2 or 'metoo' in data or bool(model) != bool(data.get('ai'))
            or bool(pen) != (data.get('credit') == 'pen')
            or pen and not all(c.isalpha() or c in ' -‌' for c in pen)):
        raise ValueError()
    return dict(text=text, source=source, credit=pen, ai_model=model, metoo=False)


def scan(values):
    from tools import privacy_scan
    words = privacy_scan.words()
    if not words:
        raise PermissionError()
    for key in ("text", "source", "credit", "ai_model", "target", "location", "old"):
        if key not in values:
            continue
        value = privacy_scan.norm(unquote(values[key]))
        if (request_guard.PRIVATE_DETAIL.search(unquote(values[key]))
                or any(word in value for word in words) or re.search(
                r'[@<>]|(?:twitter|x|instagram|facebook)\.com/|t\.(?:me|co)/|(?:\d{1,3}\.){3}\d{1,3}', value)
                or key != 'source' and re.search(r'://|www\.|//|\b[\w-]+\.[^\W\d_]{2,}\b', value)
                or key == 'source' and '://' in value and not re.fullmatch(r'https?://[^\s]+', value)):
            raise Private()


def checked(path):
    p = Path(path).absolute()
    in_git = any((parent / '.git').is_file() or (parent / '.git/HEAD').exists() for parent in p.parents)
    if (p.resolve() != p or in_git
            or p.is_symlink() or p.exists() and (not p.is_file() or p.stat().st_nlink != 1 or p.stat().st_mode & 0o077)):
        raise PermissionError()
    return p


@contextmanager
def locked(path, write=False):
    p = checked(path)
    with os.fdopen(os.open(str(p)+'.lock', os.O_CREAT | os.O_WRONLY | os.O_NOFOLLOW, 0o600), 'a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX if write else fcntl.LOCK_SH)
        checked(p)
        if p.exists() and p.stat().st_size > QUEUE_BYTES:
            raise PermissionError()
        yield [json.loads(line) for line in p.read_text().splitlines() if line.strip()] if p.exists() else []


def matches(rows, kind, place, mode=None):
    return [r for r in rows if r.get('project') == 'note' and r.get('private') is True
            and r.get('finding', 'fault') == (mode or 'fault')
            and not r.get('member_error') and r['kind'] == kind and r['target'] == place
            and r.get('status', 'sent') in ('sent','seen','review') and not r.get('returned')]


def submit(path, lang, kind, place, values):
    scan(dict(values, target=place))
    return append_private(path, lang, kind, place, values)


def append_private(path, lang, kind, place, values, *, pages=None, receipt_hash=None):
    """Write a private note after its form-specific validation and privacy check."""
    with locked(path, True) as rows:
        previous = matches(rows, kind, place, values.get("finding"))
        if values.get("member_error"):
            # Never group with anonymous notes or reveal other members' submissions.
            previous = []
            if any(r.get("member_error") and r.get("submitted_by") == values["submitted_by"]
                   and r["target"] == place and r["status"] == "sent" for r in rows):
                raise ValueError("Already reported")
        code = receipts.issue()
        prior = None
        if kind == 'code':
            prior = next((r for r in rows if r.get('kind') == 'code' and r.get('number')
                          and r.get('submitted_by') == values['submitted_by']), None)
            if not pages:
                raise PermissionError()
            if prior:
                if prior['branch'] != values['branch'] or prior['round'] >= 10:
                    raise OverflowError()
                number = prior['number']
                history = prior['history'] + [{k: prior[k] for k in
                    ('round', 'time', 'title', 'new', 'text', 'returned', 'tests') if k in prior}]
                if not pages.execute("""UPDATE patch_pages SET receipt_hash=?, round=round+1
                        WHERE number=? AND uid=? AND receipt_hash=?""",
                        (receipts.digest(code), number, values['submitted_by'], prior['receipt_hash'])).rowcount:
                    raise PermissionError()
            else:
                history = []
                number = pages.execute("INSERT INTO patch_pages(uid,receipt_hash,round) VALUES(?,?,1)",
                                       (values['submitted_by'], receipts.digest(code))).lastrowid
            values.update(number=number, round=len(history)+1, history=history)
            previous = []
        if not prior and len(rows) >= 500:
            raise OverflowError()
        if values['metoo'] and not previous:
            raise ValueError()
        row = dict(project='note', private=True, id='n-' + secrets.token_hex(12),
                   group=previous[0]['group'] if previous else secrets.token_hex(12),
                   receipt_hash=receipt_hash or receipts.digest(code), lang=lang, kind=kind, part=place, target=place,
                   time=datetime.now(timezone.utc).date().isoformat(), **values)
        persist(path, rows, row, prior)
        return None if receipt_hash else code


def persist(path, rows, row, prior):
    # Bound the encoded queue, including the history of replacement rounds.
    line = json.dumps(row) + '\n'
    if prior:
        size = sum(len(json.dumps(item)) + 1 for item in rows if item is not prior)
    else:
        size = Path(path).stat().st_size if Path(path).exists() else 0
    if size + len(line) > QUEUE_BYTES:
        raise OverflowError()
    if prior:
        # A stale decision cannot match a new round's id or digest.
        rows[rows.index(prior)] = row
        replace_rows(path, rows)
        return
    append_line(path, line)


def replace_rows(path, rows):
    with tempfile.NamedTemporaryFile('w', dir=Path(path).parent, delete=False) as out:
        try:
            for item in rows:
                out.write(json.dumps(item) + '\n')
            out.close()
            os.replace(out.name, path)
        finally:
            Path(out.name).unlink(missing_ok=True)


def append_line(path, line):
    fd = os.open(path, os.O_APPEND | os.O_CREAT | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'a') as stream:
        stream.write(line)
