"""Private receipt view, shared by static entry pages and form responses."""
from datetime import date
from functools import lru_cache
from html import escape
from pathlib import Path
import re
import yaml

ROOT = Path(__file__).resolve().parents[1]
WAITING = {'sent', 'seen', 'review'}
CSP = ("default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
       "font-src 'self'; img-src 'self' data:; connect-src 'self'; form-action 'self'; base-uri 'none'")


@lru_cache(maxsize=1)
def words():
    return yaml.safe_load((ROOT / 'site/contribute.yml').read_text())


def num(value, lang):
    return str(value).translate(str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹')) if lang == 'fa' else str(value)


def public_text(value):
    # Only the decision sentence and reviewed credit can be projected.
    if not isinstance(value, str) or re.search(
            r'[/\\]|\b[A-Z]-\d{3,}|\bo-[a-f0-9]{12}|[a-zA-Z0-9_-]{32,}|[\u202a-\u202e\u2066-\u2069]', value):
        return ''
    return escape(value.strip())


def request_label(lang, action):
    labels = {"appeal": ("Ask for a second look", "درخواست بازبینی دوباره"),
              "remove-name": ("Remove my name", "نامم را بردارید")}
    return labels[action][lang == "fa"]


def action_hint(lang, action):
    receipt = words()[lang]["receipt"]
    if action not in receipt.get("effects", {}):
        return ""
    return f'<p>{receipt["effects"][action]}</p><small>{receipt["deletion"]}</small>'


def request_fields(lang, action):
    label = (("Which name? Published versions and public history may keep it.",
              "کدام نام؟ نسخه‌های منتشرشده و تاریخچه ممکن است آن را نگه دارند.") if action == "remove-name"
             else ("Why? One sentence.", "چرا؟ یک جمله."))[lang == "fa"]
    return (action_hint(lang, action) + f'<input type="hidden" name="action" value="{action}"><label>{label}'
            '<input name="text" required maxlength="300"></label>')


def result(row, lang, days, code, confirm):
    t = words()[lang]
    s = t['status']
    state = row['state']
    if state in ('withdrawn', 'removed', 'unknown', 'unavailable'):
        return f'<p role="status">{escape(s[state])}</p>'
    if state not in s['states']:
        return f'<p role="status">{escape(s["unknown"])}</p>'
    outcome = row.get('outcome') or {}
    title = s['states'][state]
    note = public_text(outcome.get('note'))
    advice = ''
    if state == 'declined':
        reason, advice = s['reasons'].get(outcome.get('code'), ('', s['alternative']))
        title = s['decline'] + (' · ' + reason if reason else '')
        if not (note or reason):
            return escape(s['unavailable'])
    kind = row.get('kind')
    label = s[kind if kind in ('report', 'join') else 'note']
    body = f'<article aria-live="polite"><p>{label}</p><h2>{escape(title)}</h2>'
    day = outcome.get('date')
    if isinstance(day, str) and re.fullmatch(r'\d{4}-\d{2}-\d{2}', day):
        body += f'<time datetime="{day}" dir="ltr">{num(day, lang)}</time>'
    if kind == "support" and state == "answered":
        labels = t["forms"].get("support", words()["en"]["forms"]["support"])
        if row.get("research"):
            labels = t["forms"].get("research", words()["en"]["forms"]["research"])
        body += f'<p>{escape(labels[outcome["decision"]])}</p>'
        if row.get("credit") or row.get("anonymous"):
            name = escape(labels["anonymous"]) if row.get("anonymous") else public_text(row["credit"])
            body += '<p>' + s["credited"].format(name=f'<bdi>{name}</bdi>') + '</p>'
    if kind == 'join' and state == 'answered' and row.get('invitation'):
        invite = 'Open your invitation' if lang == 'en' else 'دعوت‌نامه‌تان را باز کنید'
        body += (f'<form method="post" action="/edit/api/join/claim" autocomplete="off">'
                 f'<input type="hidden" name="code" value="{escape(code)}"><button>{invite}</button></form>')
    if state in WAITING:
        late = (date.today() - date.fromisoformat(row['sent'])).days > days
        body += '<p>' + s['late' if late else 'wait'].format(days=num(days, lang)) + '</p>'
        if row.get('withdraw'):
            body += action_hint(lang, "withdraw")
            body += f'''<form method="post" action="/say?status" autocomplete="off">
<input type="hidden" name="lang" value="{lang}"><input type="hidden" name="code" value="{escape(code)}">'''
            if confirm:
                body += f'<p>{s["confirm"]}</p><button name="action" value="show">{s["cancel"]}</button> '
            body += f'<button name="action" value="{"withdraw" if confirm else "confirm"}">{t["receipt"]["undo"]}</button></form>'
    if note:
        body += f'<blockquote dir="auto">{note}</blockquote><small>— {s["author"]}</small>'
    if advice:
        body += f'<h3>{s["declined_do"]}</h3><p>{advice}</p>'
    version = outcome.get('version')
    change = s['in_version'].format(n=num(version, lang)) if type(version) is int and version > 0 else s['changed']
    for key, text in [('link', change), ('diff', s['diff'])]:
        link = outcome.get(key, '')
        if isinstance(link, str) and re.fullmatch(r'/(?:en|fa)/(?:papers|questions|ideas|problems|projects|video)/[a-z0-9/-]+(?:#[a-z0-9-]+)?', link):
            body += f'<p><a href="{link}">{text}</a></p>'
    if state in ('accepted', 'part', 'answered') and kind not in ('join', 'support') and (kind != 'reproduce' or row.get('credit')):
        credit = public_text(row.get('credit')) or s['reader']
        body += '<p>' + s['credited'].format(name=f'<bdi>{credit}</bdi>') + '</p>'
    if action := row.get("request"):
        body += (f'<form method="post" action="/say?status" autocomplete="off">'
                 f'<input type="hidden" name="lang" value="{lang}"><input type="hidden" name="code" value="{escape(code)}">'
                 + request_fields(lang, action) + f'<button>{request_label(lang, action)}</button></form>')
    if action := row.get("followup"):
        body += '<h3>' + request_label(lang, action) + '</h3>'
        if not row.get("finished"):
            body += s["states"]["sent"]
        elif action == "appeal":
            body += '<blockquote dir="auto">' + public_text(row["result"]) + '</blockquote>'
        else:
            body += ("Name removed " if lang == "en" else "نام برداشته شد ") + escape(row["finished"])
            for href in row["result"].split():
                if re.fullmatch(r"/(?:en|fa)/[a-z0-9/#-]+", href):
                    body += f'<p><a href="{href}">{href}</a></p>'
    return body + "</article>"


def entry(lang, days, *, lookup, reports):
    """Build only same-origin forms for services actually mounted on this site."""
    if not lookup and not reports:
        t = words()[lang]
        message = t["receipt"].get("unavailable", t["status"]["unavailable"])
        return document(lang, t["status"]["h"], f'<p role="status">{escape(message)}</p>',
                        script='<script defer src="/assets/receipt.js"></script>')
    return page(lang, days, report=not lookup, reports=reports)


def page(lang, days, row=None, *, report=False, reports=False, code='', confirm=False, issued=False, different=False):
    t = words()[lang]
    s, r = t['status'], t['receipt']
    action = '/edit/api/reader-reports/status' if report else '/say?status'
    report_label = r.get("report", s["report"])
    button = report_label if report else r.get("regular", s["show"])
    alternate = f'<button formaction="/edit/api/reader-reports/status">{report_label}</button>' if reports and not report else ''
    body = result(row, lang, days, code, confirm) if row else ''
    receipt = f'<h2>{r["h"]}</h2><p>{r["code_l"]} <strong dir="ltr">{escape(code)}</strong></p><p>{r["keep"]}</p><p>{s["wait"].format(days=num(days, lang))}</p>' if issued else ''
    if issued and row and row.get("state") == "answered":
        receipt = receipt.replace(f'<p>{s["wait"].format(days=num(days, lang))}</p>', '')
    if issued and "where" in r:
        receipt += (f'<p>{r["where"]} <a href="/{lang}/contribute/status/">{s["check"]}</a>'
                    f' · {button}</p>')
    if different:
        receipt = '<p role="status">' + t["paper_reports"]["thanks"] + '</p>' + receipt
    content = f'''{receipt}
<form id="lookup" method="post" action="{action}" autocomplete="off">
<input type="hidden" name="lang" value="{lang}">
<label for="code">{s["code_l"]}</label><div class="line">
<input required id="code" name="code" dir="ltr" spellcheck="false" autocomplete="off" maxlength="32" value="{escape(code) if issued else ''}" placeholder="XXXX-XXXX-XXXX">
<button>{button}</button>{alternate}</div>
<div hidden id="device"><label><input id="remember" type="checkbox"> {r["remember"]}</label><small>{r["remember_hint"]}</small></div>
</form>{body}
'''
    return document(lang, s['h'], content, script='<script defer src="/assets/receipt.js"></script>')


def document(lang, title, content, script=''):
    t = words()[lang]
    s = t['status']
    other, direction, switch = ('en', 'rtl', 'English') if lang == 'fa' else ('fa', 'ltr', 'فارسی')
    return f'''<!doctype html>
<html lang="{lang}" dir="{direction}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex"><meta name="referrer" content="same-origin">
<meta http-equiv="Content-Security-Policy" content="{CSP}">
<title>{title} · OSOS</title><link rel="stylesheet" href="/assets/vazirmatn.css">
<style>
*{{box-sizing:border-box}}body{{margin:0;color:#173737;background:#faf9f5;font:1.05rem/1.7 Vazirmatn,system-ui,sans-serif}}
main{{margin:2rem auto;max-width:38rem;padding:0 1.15rem;overflow-wrap:anywhere}}
nav,.line{{display:flex;align-items:center;gap:.65rem;flex-wrap:wrap}}nav{{justify-content:space-between}}
a,small{{color:#125d59}}h1,h2{{line-height:1.35}}button,input,textarea,select{{font:inherit;min-height:44px;max-width:100%;border:1px solid #176a63;border-radius:.4rem;padding:.45rem .8rem}}
button{{background:#115f59;color:white;cursor:pointer}}#code{{flex:1 1 12rem;min-width:0;font:1.1rem monospace}}
input[type=checkbox]{{min-height:0}}label{{display:block;margin-block:.6rem}}article,[role=status]{{margin-block:1.4rem;background:white;padding:1rem;border-inline-start:4px solid #177269}}
blockquote{{margin:1rem 0}}footer{{border-top:1px solid #cedad5;margin-block:2rem;padding-block:1rem}}
@media (prefers-color-scheme:dark) {{
  body {{color-scheme:dark;background:#14171a;color:#e8e6e1}}
  a,small {{color:#98ded5}}
  article,[role=status] {{background:#1b1f23;border-inline-start-color:#98ded5}}
  button,input,textarea,select {{border-color:#98ded5}}
  :focus-visible {{outline:3px solid #98ded5;outline-offset:3px}}
}}
</style>{script}</head><body>
<main><nav aria-label="{escape(t["entry"]["label"])}"><a href="/{lang}/contribute/">{t["entry"]["label"]}</a>
<a lang="{other}" href="/{other}/contribute/status/">{switch}</a></nav>
<h1>{title}</h1>{content}
<footer><button hidden id="forget">{s["clear"]}</button><p><small>{t["ai_note"]}</small></p></footer>
</main></body></html>'''


def intake(lang, days, *, anchors=None, version=None):
    """Plain forms only for already enabled mechanisms, at their own store."""
    t = words()[lang]
    form, s = t['form'], t['status']
    fa = lang == 'fa'
    if anchors is None:
        title = form['h']
        action = '/say?join-form'
        fields = f"""<label>{form['topic_l']} <select name="track">
<option value="platform">{t['tracks']['platform']['name']}</option>
<option value="paper">{'مقاله' if fa else 'A paper'}</option></select></label>
<label>{form['area_l']} <input required name="area" maxlength="160"></label>
<label>{form['pen_l']} <input required name="pen" maxlength="60"></label>
<label>{form['text_l']} <textarea required name="text" maxlength="1000"></textarea></label>
<label>{form['reach_l']} <input name="contact" maxlength="254"></label>
<input hidden name="website">"""
    else:
        title = s['report']
        action = '/edit/api/reader-reports/form'
        options = ''.join(f'<option value="{i}">{num(i, lang)}</option>' for i in range(1, len(anchors)+1))
        fields = f"""<input type="hidden" name="version" value="{int(version)}">
<label>{'شمارهٔ بند' if fa else 'Paragraph number'} <select name="paragraph">{options}</select></label>
<label>{'چه چیزی اشتباه است؟' if fa else 'What is wrong?'} <textarea name="problem" required maxlength="1500"></textarea></label>
<label>{'منبع (اختیاری)' if fa else 'Source (optional)'} <input name="evidence" maxlength="1500"></label>
<label>{'نام مستعار عمومی (اختیاری)' if fa else 'Public pen name (optional)'} <input name="pen" maxlength="48"></label>"""
    return document(lang, title, f"""<p>{t['safety']}</p><p>{s['wait'].format(days=num(days, lang))}</p>
<form method="post" action="{action}" autocomplete="off">
<input type="hidden" name="lang" value="{lang}">{fields}<button>{form['send']}</button></form>""")


def send(handler, html, status=200):
    data = html.encode()
    handler.send_response(status)
    handler.send_header('Content-Type', 'text/html; charset=utf-8')
    handler.send_header('Cache-Control', 'no-store')
    handler.send_header('Referrer-Policy', 'same-origin')
    handler.send_header('Content-Security-Policy', CSP + "; frame-ancestors 'none'")
    handler.send_header('Content-Length', str(len(data)))
    handler.end_headers()
    handler.wfile.write(data)
