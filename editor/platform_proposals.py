"""Private account proposals for platform code. No host execution."""
from html import escape
from datetime import datetime
import base64
import hmac
import json
from pathlib import Path
import secrets
import time
import re
from urllib.parse import parse_qs

import account_ui
import accounts
import auth
import contributions
import decisions
import features
import patch_box
import patch_mail
from patch_mail import LIMIT, author, diff_only, prepare
import proposal_page
import identity
from say import join_requests, notes, receipts, request_guard, status_page
from tools import privacy_scan

# Per-process confirmation only. Cookie holders cannot sign arbitrary file lists.
PREVIEW_KEY = secrets.token_bytes(32)


def sign(nonce, session, payload, user):
    message = json.dumps([nonce, session, payload, user['id'], author(user)]).encode()
    return hmac.digest(PREVIEW_KEY, message, 'sha256').hex()


def upload(request):
    headers = request.headers
    size = headers.get('Content-Length', '')
    if (headers.get('Transfer-Encoding') or len(headers.get_all('Content-Length', [])) != 1
            or len(headers.get_all('Content-Type', [])) != 1
            or len(headers.get_all('Origin', [])) != 1
            or headers.get('Origin') != 'https://' + headers['Host']
            or not size.isdecimal() or len(size) > 6 or not 0 < int(size) <= 2 * LIMIT
            or headers.get_content_type() != 'multipart/form-data'):
        raise ValueError()
    body = request.rfile.read(int(size))
    content_type = headers['Content-Type']
    if b'\x00' in body or '\n' in content_type or '\r' in content_type or len(body) != int(size):
        raise ValueError()
    data = {}
    for key, filename, value in request_guard.form_parts(headers, body, 5):
        if (key in data or (filename is not None) != (key == 'patch')
                or key == 'patch' and (not filename or len(value) > LIMIT)):
            raise ValueError()
        data[key] = value.decode('utf-8')
    if set(data) not in ({'csrf', 'title', 'why', 'patch', 'credit'}, {'csrf', 'preview'}):
        raise ValueError()
    return data


def screen(user, csrf, lang):
    fa = lang == 'fa'

    def t(en, persian):
        return persian if fa else en

    title = t('Propose a platform change', 'پیشنهاد تغییر در سکو')
    body = f'<a href="/{lang}/contribute/tasks/send/">{t("Prepare a patch", "آماده‌سازی پچ")}</a>'
    form = (f'<form method="post" enctype="multipart/form-data" autocomplete="off">'
            f'<input type="hidden" name="csrf" value="{csrf}">')
    identity_line = escape(f'{user["name"]} <{user["account"]}@users.osos.invalid> · 00:00 UTC')
    body += form + f'''<label>{t("Task and proposal title", "کار و عنوان پیشنهاد")}<input name="title" dir="auto" required maxlength="120"></label>
<label>{t("What did you fix and how did you test it?", "چه چیزی را اصلاح کردید و چگونه آزمودید؟")}<textarea name="why" dir="auto" required maxlength="2000"></textarea></label>
<label>{t("Text patch up to 200 KB", "فایل پچ متنی تا ۲۰۰ کیلوبایت")}<input type="file" name="patch" required accept=".patch,text/plain"></label>
<p>{t("Your file may include a name, email and time zone. We remove the Git header. Check the changes themselves for private details before sending. We save the file under this name and time.", "فایل ممکن است نام، ایمیل و منطقهٔ زمانی داشته باشد. سربرگ ثبت‌ها حذف می‌شود. اطلاعات خصوصی را از تغییرها پاک کنید. مشخصات ثبت‌شده")}</p>
<bdi dir="ltr">{identity_line}</bdi>
<label><input required name="credit" type="checkbox" value="yes">{t("Credit my pen name if accepted", "در صورت پذیرش، نام قلمی مرا ثبت کنید")}</label>
<button type="submit">{t("Review before sending","بررسی پیش از ارسال")}</button></form>'''
    return f'''<!doctype html><html lang="{lang}" dir="{'rtl' if fa else 'ltr'}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>{title}</title>
<link rel="stylesheet" href="/account/style.css"></head><body><main><h1>{title}</h1>{body}</main></body></html>'''



def eligible(user):
    return contributions.member(user) and not features.identity(user).test


def enabled(cfg):
    return (features.enabled(cfg, 'platform_proposals') and accounts.enabled()
            and notes.platform_enabled(cfg, notes.settings(None)))


def url(lang, number):
    return f'/account/propose/{number}/?lang={lang}'


def limit_submission(user):
    with accounts.connect(write=True) as db:
        allowed = (identity.throttle(db, 'code:' + user['id'], 10)
                   and identity.throttle(db, 'code:all', 60))
    if not allowed:
        raise OverflowError()


def submit(values, branch, lang):
    """All code transports share the private page, history and decision queue."""
    values['tests'] = patch_box.check(values['changes'])
    values.update(branch=branch, date=patch_mail.STAMP)
    with accounts.connect(write=True) as db:
        receipt = notes.append_private(join_requests.DEFAULT_PENDING, lang, 'code',
                                       f'/{lang}/contribute/tasks/', values, pages=db)
    return dict(url=url(lang, values['number']), round=values['round'], receipt=receipt,
                author=values['author'], tests=values['tests'])


def issue(session):
    user = auth.user_for_cookie(session)
    if not eligible(user):
        return None
    with accounts.connect(write=True) as db:
        if (not identity.throttle(db, 'patch-code:' + user['id'], 12)
                or not identity.throttle(db, 'patch-code:all', 120)):
            return None
        code = identity.secret()
        db.execute('DELETE FROM patch_codes WHERE expires<=?', (time.time(),))
        db.execute('INSERT OR REPLACE INTO patch_codes VALUES(?,?,?)',
                   (identity.digest(code), auth.h(session), time.time()+600))
        return code


def redeem(code):
    if not re.fullmatch(r'[a-zA-Z0-9_-]{43}', code):
        return None
    # Commit the delete before checking the patch, including on an invalid submission.
    with accounts.connect(write=True) as db:
        row = db.execute('DELETE FROM patch_codes WHERE digest=? AND expires>? RETURNING session',
                         (identity.digest(code), time.time())).fetchone()
    return accounts.session(row[0]) if row else None


def cli_data(request):
    headers = request.headers
    size = headers.get('Content-Length', '')
    if (headers.get('Transfer-Encoding') or len(headers.get_all('Content-Length', [])) != 1
            or len(headers.get_all('Content-Type', [])) != 1
            or 'Cookie' in headers or 'Origin' in headers
            or not re.fullmatch('[1-9][0-9]{0,5}', size) or int(size) > LIMIT*2+12000):
        raise ValueError()
    body = request.rfile.read(int(size))
    if len(body) != int(size):
        raise ValueError()
    data = json.loads(body.decode(), object_pairs_hook=join_requests.unique)
    if (not isinstance(data, dict) or set(data) != {'title', 'why', 'patch', 'code', 'credit', 'branch'}
            or not all(isinstance(v, str) for v in data.values())
            or not re.fullmatch('[0-9a-f]{64}', data['branch'])):
        raise ValueError()
    return data


def preview(values, found, lang, nonce, session, user):
    def t(en, persian):
        return persian if lang == 'fa' else en

    # Stateless confirmation. Only the sanitized submission goes back to the browser.
    payload = base64.b64encode(json.dumps([values['title'], values['text'], values['changes']],
                                          ensure_ascii=False).encode()).decode()
    signature = sign(nonce, session, payload, user)
    original = '<br>'.join(escape(s) for s in found)
    tests = t('Offline tests passed', 'آزمون‌ها موفق بود') if values['tests'] else t(
        'Offline tests failed', 'آزمون‌ها ناموفق بود')
    return f'''<!doctype html><html lang="{lang}" dir="{t("ltr","rtl")}"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>{escape(values["title"])}</title>
<link rel="stylesheet" href="/account/style.css"><main><h1 dir="auto">{escape(values["title"])}</h1>
<p dir="auto">{escape(values["text"])}</p><p>{tests}</p>
<h2>{t("Found in your patch","در پچ شما")}</h2><p dir="ltr">{original}</p>
<h2>{t("Stored as","ذخیره می‌شود")}</h2><p dir="ltr">{escape(values["author"])} · 00:00 UTC</p>
<pre dir="ltr">{escape(values["new"])}</pre>
<form method="post" enctype="multipart/form-data" autocomplete="off">
<input type="hidden" name="csrf" value="{signature}"><input type="hidden" name="preview" value="{payload}">
<button>{t("Send the proposal","پیشنهاد را بفرستید")}</button></form></main></html>'''


def confirm(data, user, nonce, session):
    payload = data['preview']
    expected = sign(nonce, session, payload, user)
    if not hmac.compare_digest(data['csrf'], expected):
        raise PermissionError()
    title, why, changes = json.loads(base64.b64decode(payload, validate=True))
    return patch_mail.values(user, title, why, changes)


def release_label(cfg, outcome):
    """Only the owner can pin a delivered code decision to a promoted release."""
    if outcome.get('kind') != 'code' or outcome.get('state') not in ('accepted', 'published'):
        return ''
    pins = cfg.get('code_releases')
    key = outcome.get('id')
    stamp = pins.get(key) if isinstance(pins, dict) and isinstance(key, str) else None
    if isinstance(stamp, str) and re.fullmatch(r'[0-9]{8}-[0-9]{6}', stamp):
        try:
            released = datetime.strptime(stamp, '%Y%m%d-%H%M%S')
            decided = datetime.strptime(outcome['date'], '%Y-%m-%d')
            if decided <= released <= datetime.now():
                return 'Live since release ' + stamp
        except (KeyError, TypeError, ValueError):
            pass
    return 'Release unconfirmed'


def account_statuses(cfg, pages):
    """One locked snapshot for the signed-in person's latest code rounds."""
    if not pages or not features.enabled(cfg, 'release_status'):
        return {}
    path = Path(join_requests.DEFAULT_PENDING)
    keys = {key for _, key in pages}
    try:
        with notes.locked(path) as rows:
            # A returned or reopened patch takes precedence over any older decision.
            keys.difference_update(r.get('receipt_hash') for r in rows)
            outcomes = receipts.latest_outcomes(path, keys)
        return {key: release_label(cfg, outcome) for key, outcome in outcomes.items()}
    except (OSError, ValueError, TypeError, AttributeError):
        # A missing or unreadable queue must not block account access.
        return {}


def view(request, user, lang, number, query, cfg):
    with accounts.connect() as db:
        info = db.execute('SELECT uid,receipt_hash,round FROM patch_pages WHERE number=?', (number,)).fetchone()
    if not info or (info[0] != user['id'] and not (decisions.global_author(user) and decisions.human_session(user))):
        return request.send(404, {})
    path = Path(join_requests.DEFAULT_PENDING)
    with notes.locked(path) as rows:
        row = next((r for r in rows if r.get('kind') == 'code' and r.get('private')
                    and r.get('number') == number and r.get('receipt_hash') == info[1]), None)
    result = None
    if not row:
        result = receipts.queue_row(path, info[1], False)
        if not result or result['state'] not in ('accepted', 'declined'):
            return request.send(404, {})
        row = dict(number=number, round=info[2], title='کد' if lang == 'fa' else 'Code',
                   credit=result.get('credit') or '', time=result['sent'])
    if query.get('download') == ['1'] and not result:
        return request.send(200, patch_mail.download(row).encode(), 'application/octet-stream',
                            [('Content-Disposition', 'attachment; filename="change.patch"')])
    release = ''
    if lang == 'en' and result and features.enabled(cfg, 'release_status'):
        release = release_label(cfg, result['outcome'])
    body = proposal_page.render_code(lang, row, query.get('tab', ['changes'])[0], result, release)
    return request.send(200, body.encode(), 'text/html; charset=utf-8', [
        ('Content-Security-Policy', "default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'")])


def page(request, route, cfg):
    if 'Authorization' in request.headers or not enabled(cfg):
        return request.send(404, {})
    query = parse_qs(route.query)
    lang = 'fa' if query.get('lang') == ['fa'] else 'en'
    session = account_ui.cookie(request, account_ui.SESSION)
    nonce = account_ui.cookie(request, account_ui.CSRF)
    headers = [('Content-Security-Policy', "default-src 'none'; style-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'")]
    cli = request.command == 'POST' and request.headers.get_content_type() == 'application/json'
    try:
        if cli:
            data = cli_data(request)
            user = redeem(data['code'])
        else:
            user = auth.user_for_cookie(session)
        if not eligible(user):
            if not user and request.command == 'GET':
                return account_ui.redirect(request, f'/account/login/?lang={lang}&next=/{lang}/contribute/tasks/send/')
            return request.send(403, {})
        if request.command == 'GET':
            match = re.fullmatch('/account/propose/([1-9][0-9]{0,9})/', route.path)
            if match:
                return view(request, user, lang, int(match[1]), query, cfg)
            if route.path != '/account/propose/':
                return request.send(404, {})
            if not re.fullmatch(r'[a-zA-Z0-9_-]{43}', nonce):
                nonce = identity.secret()
                headers.append(account_ui.set_cookie(account_ui.CSRF, nonce, 3600))
            html = screen(user, account_ui.csrf(nonce, session, 'code'), lang)
            return request.send(200, html.encode(), 'text/html; charset=utf-8', headers)
        limit_submission(user)
        if not cli:
            if not re.fullmatch(r'[a-zA-Z0-9_-]{43}', nonce):
                raise PermissionError()
            data = upload(request)
            if 'preview' in data:
                values = confirm(data, user, nonce, session)
            elif not hmac.compare_digest(data['csrf'], account_ui.csrf(nonce, session, 'code')):
                raise PermissionError()
        if 'preview' not in data:
            values, found = prepare(data, user)
        if not cli and 'preview' not in data:
            values['tests'] = patch_box.check(values['changes'])
            html = preview(values, found, lang, nonce, session, user)
            return request.send(200, html.encode(), 'text/html; charset=utf-8', headers)
        result = submit(values, data['branch'] if cli else 'upload', lang)
        if cli:
            return request.send(201, result)
        html = status_page.page(lang, notes.promise(notes.settings(None)), code=result['receipt'], issued=True)
        label = 'مشاهدهٔ پیشنهاد' if lang == 'fa' else 'View proposal'
        html = html.replace('</main>', f'<p><a href="{result["url"]}">{label}</a></p></main>')
        return request.send(201, html.encode(), 'text/html; charset=utf-8', headers)
    except PermissionError:
        return request.send(403, {})
    except OverflowError:
        return request.send(429, {})
    except (ValueError, KeyError, TypeError, IndexError, AttributeError, RecursionError):
        message = ('عنوان، دلیل و فایل پچ متنی تا ۲۰۰ کیلوبایت را بررسی کنید. اطلاعات خصوصی را حذف کنید.'
                   if lang == 'fa' else 'Check the title, reason and text patch up to 200 KB. Remove private details.')
        return request.send(400, message.encode(), 'text/plain; charset=utf-8')
    except (OSError, RuntimeError):
        return request.send(503, {})
