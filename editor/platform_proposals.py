"""Private account proposals for platform code. Never apply or run submitted code."""
from email import policy
from email.parser import BytesParser
from html import escape
import hmac
import re
from urllib.parse import parse_qs

import account_ui
import accounts
import auth
import features
import identity
from say import join_requests, notes, status_page
from tools import privacy_scan

LIMIT = 200_000
FILE = re.compile(r'diff --git a/([a-zA-Z0-9_./-]+) b/\1$')


def diff_only(text):
    """Keep only unified text diffs, discarding the mail envelope and commit metadata."""
    if len(text.encode()) > LIMIT:
        raise ValueError()
    text = text.replace('\r\n', '\n')
    join_requests.field(text, LIMIT, True)
    diffs = []
    for mail in re.split(r'(?m)^From [0-9a-f]{40,64} Mon Sep 17 00:00:00 2001$', text):
        if not mail.strip():
            continue
        _, sep, body = mail.partition('\ndiff --git ')
        if not sep:
            raise ValueError()
        body = 'diff --git ' + body.partition('\n-- \n')[0]
        if re.search(r'(?im)^(?:From |Date:|Subject:|GIT binary patch|Binary files |(?:new|old|deleted file) mode 1[26])', body):
            raise ValueError()
        for block in re.split(r'(?m)(?=^diff --git )', body):
            if not block:
                continue
            header = FILE.fullmatch(block.split('\n', 1)[0])
            if not header:
                raise ValueError()
            path = header[1]
            if (any(part.startswith('.') or not part for part in path.split('/'))
                    or re.search(r'(?i)wlf|invites|privacy-words', path)
                    or not re.search(r'(?m)^@@ -[0-9,]+ \+[0-9,]+ @@', block)):
                raise ValueError()
            for mark, side in (('---', 'a'), ('+++', 'b')):
                name = re.search(r'(?m)^' + re.escape(mark) + r' (.+)$', block)
                if not name or name[1] not in ('/dev/null', side + '/' + path):
                    raise ValueError()
            diffs.append(block.rstrip('\n') + '\n')
    if not diffs:
        raise ValueError()
    return ''.join(diffs)


def safe(text):
    words = privacy_scan.words()
    value = privacy_scan.norm(text)
    if (not words or any(word in value for word in words) or re.search(
            r'[\w.+-]+@[\w.-]+|/(?:home|users|tmp|root|var|mnt)/|file://|[a-z]:\\|\bwlf\b', value)):
        raise ValueError()


def upload(request):
    headers = request.headers
    size = headers.get('Content-Length', '')
    if (headers.get('Transfer-Encoding') or len(headers.get_all('Content-Length', [])) != 1
            or len(headers.get_all('Origin', [])) != 1
            or headers.get('Origin') != 'https://' + headers['Host']
            or not size.isdecimal() or len(size) > 6 or not 0 < int(size) <= LIMIT + 12000
            or headers.get_content_type() != 'multipart/form-data'):
        raise ValueError()
    body = request.rfile.read(int(size))
    content_type = headers['Content-Type']
    if b'\x00' in body or '\n' in content_type or '\r' in content_type or len(body) != int(size):
        raise ValueError()
    msg = BytesParser(policy=policy.default).parsebytes(
        ('Content-Type: ' + content_type + '\r\n\r\n').encode() + body)
    data = {}
    for part in msg.iter_parts():
        key = part.get_param('name', header='content-disposition')
        if (part.is_multipart() or part.defects or part.get_content_disposition() != 'form-data'
                or key not in ('csrf', 'title', 'why', 'patch', 'credit')
                or key in data or part.get('Content-Transfer-Encoding')):
            raise ValueError()
        data[key] = part.get_payload(decode=True).decode('utf-8')
    return data


def prepare(data, user):
    title = join_requests.field(data['title'], 120)
    why = join_requests.field(data['why'].replace('\r\n', '\n'), 2000, True)
    diff = diff_only(data['patch'])
    if not title or not why or data.get('credit') != 'yes':
        raise ValueError()
    safe('\n'.join((title, why, diff)))
    author = f'{user["name"]} <{user["account"]}@users.osos.invalid>'
    return dict(title=title, text=why, new=diff, credit=user['name'], pseudonym=user['name'],
                author=author, source='', ai_model='', metoo=False, submitted_by=user['id'])


def screen(user, csrf, lang):
    fa = lang == 'fa'

    def t(en, persian):
        return persian if fa else en

    title = t('Propose a platform change', 'پیشنهاد تغییر در سکو')
    body = f'<a href="/{lang}/contribute/tasks/send/">{t("Prepare a patch", "آماده‌سازی پچ")}</a>'
    form = (f'<form method="post" enctype="multipart/form-data" autocomplete="off">'
            f'<input type="hidden" name="csrf" value="{csrf}">')
    identity_line = escape(f'{user["name"]} <{user["account"]}@users.osos.invalid> · UTC')
    body += form + f'''<label>{t("Task and proposal title", "کار و عنوان پیشنهاد")}<input name="title" dir="auto" required maxlength="120"></label>
<label>{t("What did you fix and how did you test it?", "چه چیزی را اصلاح کردید و چگونه آزمودید؟")}<textarea name="why" dir="auto" required maxlength="2000"></textarea></label>
<label>{t("Text patch up to 200 KB", "فایل پچ متنی تا ۲۰۰ کیلوبایت")}<input type="file" name="patch" required accept=".patch,text/plain"></label>
<p>{t("Your file may include a name, email and time zone. We discard commit headers. Remove private details from the diff. Stored as", "فایل ممکن است نام، ایمیل و منطقهٔ زمانی داشته باشد. سربرگ ثبت‌ها حذف می‌شود. اطلاعات خصوصی را از تغییرها پاک کنید. مشخصات ثبت‌شده")}</p>
<bdi dir="ltr">{identity_line}</bdi>
<label><input required name="credit" type="checkbox" value="yes">{t("Credit my pen name if accepted", "در صورت پذیرش، نام قلمی مرا ثبت کنید")}</label>
<button type="submit">{t("Send the proposal","پیشنهاد را بفرستید")}</button></form>'''
    return f'''<!doctype html><html lang="{lang}" dir="{'rtl' if fa else 'ltr'}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>{title}</title>
<link rel="stylesheet" href="/account/style.css"></head><body><main><h1>{title}</h1>{body}</main></body></html>'''


def page(request, route, cfg):
    if (not all(features.enabled(cfg, key) for key in ('platform_proposals', 'inbox', 'inbox_decisions'))
            or 'Authorization' in request.headers or not accounts.enabled()):
        return request.send(404, {})
    settings = notes.settings(None)
    if not notes.platform_enabled(cfg, settings):
        return request.send(404, {})
    query = parse_qs(route.query)
    lang = 'fa' if query.get('lang') == ['fa'] else 'en'
    session = account_ui.cookie(request, account_ui.SESSION)
    user = auth.user_for_cookie(session)
    if not user or not user.get('account'):
        if request.command == 'GET':
            return account_ui.redirect(request, f'/account/login/?lang={lang}&next=/{lang}/contribute/tasks/send/')
        return request.send(403, {})
    person = features.identity(user)
    if person.ai or person.test or set(query) - {'lang'}:
        return request.send(403, {})
    nonce = account_ui.cookie(request, account_ui.CSRF)
    headers = [('Content-Security-Policy', "default-src 'none'; style-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'")]
    try:
        if request.command == 'POST':
            data = upload(request)
            if not nonce or not hmac.compare_digest(data['csrf'], account_ui.csrf(nonce, session, 'code')):
                raise PermissionError()
            with accounts.connect(write=True) as db:
                if not identity.throttle(db, 'code:' + user['id'], 5):
                    return request.send(429, {})
            values = prepare(data, user)
            receipt = notes.append_private(join_requests.DEFAULT_PENDING, lang, 'code',
                                           f'/{lang}/contribute/tasks/', values)
            html = status_page.page(lang, notes.promise(settings), code=receipt, issued=True)
            return request.send(201, html.encode(), 'text/html; charset=utf-8', headers)
        if not re.fullmatch(r'[a-zA-Z0-9_-]{43}', nonce):
            nonce = identity.secret()
            headers.append(account_ui.set_cookie(account_ui.CSRF, nonce, 3600))
        html = screen(user, account_ui.csrf(nonce, session, 'code'), lang)
        return request.send(200, html.encode(), 'text/html; charset=utf-8', headers)
    except PermissionError:
        return request.send(403, {})
    except OverflowError:
        return request.send(429, {})
    except (ValueError, KeyError, TypeError):
        message = ('عنوان، دلیل و فایل پچ متنی تا ۲۰۰ کیلوبایت را بررسی کنید. اطلاعات خصوصی را حذف کنید.'
                   if lang == 'fa' else 'Check the title, reason and text patch up to 200 KB. Remove private details.')
        return request.send(400, message.encode(), 'text/plain; charset=utf-8')
