"""One no-script intake for the door, paragraph links, answers and items."""
from datetime import datetime, timezone
from html import escape
from html.parser import HTMLParser
import os
from pathlib import Path
import re
from urllib.parse import parse_qsl, urlencode

if __package__:
    from . import join_requests, notes, status_page as view
else:
    import join_requests, notes, status_page as view


class Reading(HTMLParser):
    """Quote only visible text from the configured public build, never client HTML."""
    def __init__(self, path):
        super().__init__()
        self.parts = {}
        self.current = None
        root = Path(os.environ['OSOS_NOTE_PUBLIC']).resolve(strict=True)
        page = root / path.strip('/') / 'index.html'
        if page.resolve() != page or page.stat().st_size > 4_000_000:
            raise ValueError()
        self.feed(page.read_text())
        self.close()

    def handle_starttag(self, tag, attrs):
        anchor = dict(attrs).get('id') or ''
        if tag == 'h1' or tag == 'p' and re.fullmatch('p-[a-z0-9-]+', anchor):
            self.current = '' if tag == 'h1' else anchor
            self.parts[self.current] = ''

    def handle_data(self, data):
        if self.current is not None:
            self.parts[self.current] += data

    def handle_endtag(self, tag):
        if tag in ('p', 'h1'):
            self.current = None


def hidden(**fields):
    return ''.join(f'<input type="hidden" name="{key}" value="{escape(value)}">' for key, value in fields.items())


def picker(lang, kind, n):
    first = ''
    if lang == 'en':
        params = urlencode(dict(lang=lang, do=kind, on=notes.PAPER))
        first = f'<p><a href="/say?note&amp;{escape(params)}">{escape(Reading(notes.PAPER).parts[""])}</a></p>'
    return view.document(lang, n['h'][kind], f'''{first}
<form method="get" action="/say" autocomplete="off">
{hidden(note='', lang=lang, do=kind)}
<label>{n["pick"]}<input required name="on" dir="ltr"></label><button>{n["go"]}</button></form>
<p><a href="/{lang}/questions/">{view.words()[lang]["door"]["tiles"]["questions"]["title"]}</a></p>''')


def form(lang, kind, place, quote, count, days, kinds):
    t = view.words()[lang]
    n = t['forms']['note']
    fields = hidden(lang=lang, on=place)
    duplicate = ''
    if count:
        duplicate = f'''<form method="post" action="/say?note" autocomplete="off">
{fields}{hidden(do=kind)}<p>{n["one"] if count == 1 else n["dupe"].format(n=view.num(count, lang))}</p>
<button name="metoo" value="yes">{n["metoo"]}</button></form>'''
    choices = hidden(do=kind)
    if kind in notes.KINDS[:3]:
        radios = ''.join(f'<label><input type="radio" name="do" value="{key}"'
                         f'{" checked" if key == kind else ""}> {word}</label>'
                         for key, word in zip(notes.KINDS, n['kinds']) if key in kinds)
        choices = f'<fieldset><legend>{n["what"]}</legend>{radios}</fieldset>'
    safety = t['safety'].replace(t['door']['safe_link'], '', 1)
    return view.document(lang, n['h'][kind], f'''
<style>fieldset{{min-width:0;margin:1rem 0;border:1px solid #aec5c0}}
textarea,button,input:not([type]){{display:block;width:100%}}
input[type=radio]{{min-height:auto}}label,summary{{min-height:44px;cursor:pointer}}
blockquote{{padding:1rem;background:#edf3ee;border-inline-start:4px solid #18645c}}</style>
<a href="{escape(place)}">{n["back"]}</a><blockquote dir="auto">{escape(quote)}</blockquote>
<details open><summary>{t["door"]["safe_link"]}</summary><p>{n["privacy"]} {safety}</p></details>
<p>{n["promise"].format(days=view.num(days, lang))}</p>{duplicate}
<form method="post" action="/say?note" autocomplete="off" spellcheck="false">
{fields}{choices}<input hidden name="website">
<label>{n["text"]} · {n["text_hint"]}<textarea name="text" dir="auto" rows="5" required minlength="2" maxlength="2000"></textarea></label>
<label>{n["source_l"]} · {n["source_hint"]}<input name="source" dir="auto" maxlength="1000"></label>
<fieldset><legend>{n["credit_l"]}</legend>
<label><input name="credit" type="radio" value="reader" checked> {n["credit_opts"][0]}</label>
<label><input name="credit" type="radio" value="pen"> {n["credit_opts"][1]}</label>
<label>{t["form"]["pen_l"]}<input name="pen" dir="auto" maxlength="48"></label></fieldset>
<label><input name="ai" type="checkbox" value="yes"> {n["ai"]}</label>
<label>{n["model"]}<input name="model" dir="auto" maxlength="80"></label>
<button>{n["send"]}</button></form>''')


def respond(handler, pending, config, site, limited, data=None):
    lang = 'en'
    def error(code, key):
        t = view.words()[lang]
        message = t['forms']['note'].get(key) or t['form']['errors'][key]
        return view.send(handler, view.document(lang, t['door']['chip']['off'] if code == 403
                         else t['entry']['label'], f'<p role="alert">{message}</p>'), code)

    try:
        post = data is not None
        if not post:
            data = join_requests.unique(parse_qsl(handler.path.partition('&')[2], keep_blank_values=True,
                                                 strict_parsing=True, max_num_fields=3, errors='strict'))
        language = data.pop('lang', 'en')
        if language not in ('en', 'fa'):
            raise ValueError()
        lang = language
        kind = data.pop('do', '')
        settings = notes.settings(config)
        kinds = notes.enabled(settings, site)
        if kind not in kinds or not os.environ.get('OSOS_NOTE_PUBLIC'):
            return error(403, 'closed')
        if limited('note-send' if post else 'note-read', 120 if post else 600) or limited(
                ('send:' if post else 'read:') + handler.addr(), 15 if post else 90):
            return error(429, 'rate')
        value = data.pop('on', '')
        n = view.words()[lang]['forms']['note']
        if not post and data:
            raise ValueError()
        if not value and not post:
            return view.send(handler, picker(lang, kind, n))
        place = notes.target(value, lang, handler.headers['Host'])
        path, _, anchor = place.partition('#')
        try:
            parts = Reading(path).parts
        except FileNotFoundError:
            if kind != 'fault' or anchor:
                raise
            parts = {'': n['h']['fault']}
        if not anchor and path == notes.PAPER and kind != 'fault':
            if post:
                raise ValueError()
            links = ''
            for key, text in parts.items():
                if key:
                    params = urlencode(dict(lang=lang, do=kind, on=path+'#'+key))
                    links += f'<li><a href="/say?note&amp;{escape(params)}">{escape(text[:160])}</a></li>'
            return view.send(handler, view.document(lang, n['choose'], f'<ol>{links}</ol>'))
        quote = parts[anchor].strip()
        if not quote:
            raise ValueError()
        days = notes.promise(settings)
        if post:
            code = notes.submit(pending, lang, kind, place, notes.validate(data))
            row = dict(state='sent', sent=datetime.now(timezone.utc).date().isoformat(), withdraw=True, kind=kind)
            return view.send(handler, view.page(lang, days, row, code=code, issued=True), 201)
        with notes.locked(pending) as rows:
            count = len(notes.matches(rows, kind, place))
        return view.send(handler, form(lang, kind, place, quote[:1000], count, days, kinds))
    except notes.Private:
        return error(400, 'private_words')
    except OverflowError:
        return error(503, 'full')
    except (ValueError, KeyError, TypeError, OSError):
        return error(400, 'invalid')
