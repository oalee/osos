"""One no-script intake for the door, paragraph links, answers and items."""
from datetime import datetime, timezone
from html import escape
from html.parser import HTMLParser
import os
from pathlib import Path
import re
from urllib.parse import parse_qsl, urlencode

if __package__:
    from . import evidence, findings, join_requests, journeys, notes, status_page as view
else:
    import evidence, findings, join_requests, journeys, notes, status_page as view


class Reading(HTMLParser):
    """Quote only visible text from the configured public build, never client HTML."""
    def __init__(self, path, *, root=None):
        super().__init__()
        self.parts = {}
        self.anchors = set()
        self.duplicates = set()
        self.current = None
        root = root or Path(os.environ['OSOS_NOTE_PUBLIC']).resolve(strict=True)
        page = root / path.strip('/') / 'index.html'
        if page.resolve() != page or page.stat().st_size > 4_000_000:
            raise ValueError()
        self.feed(page.read_text())
        self.close()
        for key in self.duplicates:
            if key:
                self.parts.pop(key, None)

    def handle_starttag(self, tag, attrs):
        anchor = dict(attrs).get('id') or ''
        if anchor.startswith("p-"):
            if anchor in self.anchors:
                self.duplicates.add(anchor)
            self.anchors.add(anchor)
        if tag == 'h1' or tag == 'p' and re.fullmatch('p-[a-z0-9-]+', anchor):
            self.current = '' if tag == 'h1' else anchor
            if self.current in self.parts:
                self.duplicates.add(self.current)
            self.parts[self.current] = ''

    def handle_data(self, data):
        if self.current is not None:
            self.parts[self.current] += data

    def handle_endtag(self, tag):
        if tag in ('p', 'h1'):
            self.current = None


def hidden(**fields):
    return ''.join(f'<input type="hidden" name="{key}" value="{escape(value)}">' for key, value in fields.items())


def picker(lang, kind, n, kinds):
    first = ''
    if lang == 'en':
        params = urlencode(dict(lang=lang, do=kind, on=notes.PAPER))
        first = f'<p><a href="/say?note&amp;{escape(params)}">{escape(Reading(notes.PAPER).parts[""])}</a></p>'
    hint = alternate = ""
    if kind == "error" and "example" in n:
        hint = f'<p>{n["example"]} · <bdi dir="ltr">{notes.PAPER}#p-2-1</bdi></p>'
        if "source" in kinds:
            alternate = f'<button name="do" value="source">{n["add_source"]}</button>'
    return view.document(lang, n['h'][kind], f'''{first}
<form method="get" action="/say" autocomplete="off">
{hidden(note='', lang=lang)}
<label>{n["pick"]}<input required name="on" dir="ltr"></label>{hint}
<button name="do" value="{escape(kind)}">{n["go"]}</button> {alternate}</form>
<p><a href="/{lang}/questions/">{view.words()[lang]["door"]["tiles"]["questions"]["title"]}</a></p>''')


def form(lang, kind, place, quote, count, days, kinds, extended=False, lookup=False, preview=None,
         *, mode=None, upload=False):
    t = view.words()[lang]
    n = t['forms']['note']
    entered, confirmation = preview or ({}, "")
    def value(key):
        return escape(entered.get(key, ""))
    fields = hidden(lang=lang, on=place)
    context = f'<a href="{escape(place)}">{n["back"]}</a><blockquote dir="auto">{escape(quote)}</blockquote>'
    encoding = ""
    duplicate = ''
    if count and mode in (None, "fault") and (not extended or kind in ("error","unclear","fault")):
        duplicate = f'''<form method="post" action="/say?note" autocomplete="off">
{fields}{hidden(do=kind)}<p>{n["one"] if count == 1 else n["dupe"].format(n=view.num(count, lang))}</p>
<button name="metoo" value="yes">{n["metoo"]}</button></form>'''
    choices = hidden(do=kind)
    if kind in notes.KINDS[:3] and not extended:
        radios = ''.join(f'<label><input type="radio" name="do" value="{key}"'
                         f'{" checked" if key == kind else ""}> {word}</label>'
                         for key, word in zip(notes.KINDS, n['kinds']) if key in kinds)
        choices = f'<fieldset><legend>{n["what"]}</legend>{radios}</fieldset>'
    before = after = script = ""
    title = n["h"].get(kind, "پرسش شما")
    label = n["text"] + " · " + n["text_hint"]
    source = f'<label>{n["source_l"]}<input name="source" dir="auto" maxlength="1000"></label>'
    if not extended:
        source = f'<label>{n["source_l"]} · {n["source_hint"]}<input name="source" dir="auto" maxlength="1000"></label>'
    if mode:
        words = n["findings"]
        title, label = words[mode]
        links = []
        for other in findings.FIELDS:
            if other != mode:
                params = urlencode(dict(lang=lang, do=kind, mode=other, on=place))
                links.append(f'<a href="/say?note&amp;{escape(params)}">{words[other][0]}</a>')
        context = '<nav>' + ''.join(links) + '</nav>'
        context += f'<p>{words["caution"]}</p>'
        if place:
            context += f'<p>{words["page"]} <bdi dir="ltr">{escape(place)}</bdi></p>'
        else:
            fields = hidden(lang=lang)
            before = f'<label>{words["pick"]}<input name="on" dir="ltr" required maxlength="400"></label>'
        fields += hidden(mode=mode)
        for key in findings.FIELDS[mode]:
            before += f'<label>{words[key]}<input name="{key}" dir="auto" required maxlength="240"></label>'
        source = (f'<label>{words["link"]}<input name="source" dir="ltr" maxlength="1000" type="url"></label>'
                  if mode == "design" else "")
        if upload:
            encoding = ' enctype="multipart/form-data"'
            after = (f'<p id="image-hint">{words["privacy"]}</p><label>{words["file"]}'
                     '<input type="file" name="screenshot" accept="image/png,image/jpeg" aria-describedby="image-hint"></label>')
    if extended and kind == "ask":
        before = evidence.matches() + '<style>#matches a:not([hidden]){display:block}</style>'
        script = '<script defer src="/assets/question-match.js"></script>'
        label, source = "پرسش شما", ""
    if extended and kind == "wording":
        before = '<label>Original words · عبارت اصلی<input name="old" required maxlength="500"></label>'
        label = "Replacement · عبارت جایگزین"
    if extended and kind == "source":
        labels = evidence.words(lang)
        label = labels["quote"]
        options = ''.join(f'<option value="{key}"{" selected" if key == value("relation") else ""}>{text}</option>'
                          for key, text in zip(evidence.RELATIONS, labels["options"]))
        before = (f'<label>{n["source_hint"]}<input required name="source" dir="auto" maxlength="1000" '
                  f'value="{value("source")}"></label>')
        if lookup:
            before += f'<button name="lookup" value="yes" formnovalidate>{labels["lookup"]}</button>'
        if preview:
            before += f'<p role="status">{labels["confirm"]} <bdi>{escape(confirmation)}</bdi></p>'
        source = ""
        handoff = f'<p>{labels["handoff"]}</p>' if "handoff" in labels else ""
        after = (f'<label>{labels["location"]}<input dir="auto" name="location" value="{value("location")}" maxlength="160" required></label>'
                 f'<label>{labels["relation"]}<select name="relation">{options}</select></label>{handoff}'
                 f'<label>{labels["sentence"]}<input name="sentence" dir="auto" value="{value("sentence")}" maxlength="1000"></label>')
    if kind == "error" and "source" in kinds and "add_source" in n:
        params = urlencode(dict(lang=lang, do="source", on=place))
        source += f'<a href="/say?note&amp;{escape(params)}">{n["add_source"]}</a>'
    safety_open = "" if mode else " open"
    safety = t['safety'].replace(t['door']['safe_link'], '', 1)
    return view.document(lang, title, f'''
<style>fieldset{{min-width:0;margin:1rem 0;border:1px solid #aec5c0}}
[hidden]{{display:none!important}}
textarea,button,input:not([type]),input[type=url],input[type=file]{{display:block;width:100%}}
input[type=file]{{min-width:0}} #image-hint{{padding:.75rem;background:#edf3ee;border-inline-start:4px solid #18645c}}
input[type=radio]{{min-height:auto}}label,summary{{min-height:44px;cursor:pointer}}
blockquote{{padding:1rem;background:#edf3ee;border-inline-start:4px solid #18645c}}</style>
{context}
<details{safety_open}><summary>{t["door"]["safe_link"]}</summary><p>{n["privacy"]} {safety}</p></details>
<p>{n["promise"].format(days=view.num(days, lang))}</p>{duplicate}
<form method="post" action="/say?note"{encoding} autocomplete="off" spellcheck="false">
{fields}{choices}<input hidden name="website">
{before}<label>{label}<textarea name="text" dir="auto" rows="5" required minlength="2" maxlength="2000">{value("text")}</textarea></label>
{source}{after}
<fieldset><legend>{n["credit_l"]}</legend>
<label><input name="credit" type="radio" value="reader" {"checked" if value("credit") != "pen" else ""}> {n["credit_opts"][0]}</label>
<label><input name="credit" type="radio" value="pen" {"checked" if value("credit") == "pen" else ""}> {n["credit_opts"][1]}</label>
<label>{t["form"]["pen_l"]}<input name="pen" dir="auto" value="{value('pen')}" maxlength="48"></label></fieldset>
<label><input name="ai" type="checkbox" value="yes" {"checked" if value("ai") == "yes" else ""}> {n["ai"]}</label>
<label>{n["model"]}<input name="model" dir="auto" value="{value('model')}" maxlength="80"></label>
<button>{n["send"]}</button></form>''', script=script)


def respond(handler, pending, config, site, limited, data=None, *, multipart_length=None):
    lang = 'en'
    def error(code, key):
        t = view.words()[lang]
        message = t['forms']['note'].get(key) or t['form']['errors'][key]
        return view.send(handler, view.document(lang, t['door']['chip']['off'] if code == 403
                         else t['entry']['label'], f'<p role="alert">{message}</p>'), code)

    try:
        image = None
        if multipart_length is not None:
            data = dict(lang="en", do="fault")
        post = data is not None
        if not post:
            data = join_requests.unique(parse_qsl(handler.path.partition('&')[2], keep_blank_values=True,
                                                 strict_parsing=True, max_num_fields=4, errors='strict'))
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
        finding = lang == 'en' and kind == 'fault'
        upload = finding and findings.uploads(settings, site)
        if multipart_length is not None:
            if not upload:
                return error(403, 'uploads_closed')
            raw = handler.rfile.read(multipart_length)
            if len(raw) != multipart_length:
                raise ValueError
            data, image = findings.multipart(handler.headers, raw)
            del data["lang"], data["do"]
        mode = data.pop("mode", "fault") if finding else None
        if finding and mode not in findings.FIELDS:
            raise ValueError
        value = data.pop('on', '')
        n = view.words()[lang]['forms']['note']
        if not post and data:
            raise ValueError()
        if kind in ("support", "data", "resources", "mediated"):
            if __package__:
                from . import support
            else:
                import support
            if lang != "en" or value:
                raise ValueError
            days = notes.promise(settings)
            if not post:
                return view.send(handler, support.form(lang, days, kind))
            code = support.submit(pending, data, kind)
            return view.send(handler, view.page(lang, days, code=code, issued=True), 201)
        extended = settings.get("journeys") is True and notes.editor_journeys()
        if kind == "ask":
            if lang != "fa":
                raise ValueError
            value = value or "/fa/questions/"
        if kind == "check" and not post and not value:
            return view.send(handler, evidence.choices())
        if not value and not post and kind != "reproduce":
            if finding:
                return view.send(handler, form(lang, kind, "", "", 0, notes.promise(settings), kinds,
                                               mode=mode, upload=upload))
            return view.send(handler, picker(lang, kind, n, kinds))
        target = findings.target if finding else notes.target
        place = target(value, lang, handler.headers['Host'])
        if kind == "reproduce":
            if __package__:
                from . import reproduction_form
            else:
                import reproduction_form
            return reproduction_form.respond(handler, pending, place, settings, data if post else None)
        if kind == "check":
            claim = dict(evidence.claims())[place]
            if not post:
                return view.send(handler, evidence.check_page(place, claim))
            kind, values = evidence.validate(kind, data, claim["statement"])
            if kind in notes.meter.pauses(settings):
                return error(403, 'closed')
            if kind == "check":
                code = journeys.check(pending, place, values)
                with journeys.ledger(pending) as db:
                    result = journeys.check_result(db, journeys.receipts.digest(code))
                return view.send(handler, view.page(lang, notes.promise(settings), result, code=code, issued=True), 201)
            values.update(quote=claim["quote"], source_url=claim["source_url"])
            code = notes.submit(pending, lang, kind, place, values)
            return view.send(handler, view.page(lang, notes.promise(settings), code=code, issued=True), 201)
        path, _, anchor = place.partition('#')
        # The live error invitation covers only the English Open science paper.
        if site == "live" and kind == "error" and path != notes.PAPER:
            raise ValueError()
        try:
            parts = {"": path} if finding and not anchor else Reading(path).parts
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
            if kind == "source" and extended and settings.get("doi_lookup") is True and data.get("lookup") == "yes":
                doi = data["source"].strip()
                notes.scan({"source": doi})
                title = evidence.doi_title(doi)
                return view.send(handler, form(lang, kind, place, quote, 0, days, kinds, True, True, (data, title)))
            if finding:
                values = findings.validate(mode, data, image)
            elif extended:
                kind, values = evidence.validate(kind, data, quote)
            else:
                values = notes.validate(data)
            if kind in notes.meter.pauses(settings):
                return error(403, "closed")
            code = notes.submit(pending, lang, kind, place, values)
            row = dict(state='sent', sent=datetime.now(timezone.utc).date().isoformat(), withdraw=True, kind=kind)
            return view.send(handler, view.page(lang, days, row, code=code, issued=True), 201)
        with notes.locked(pending) as rows:
            count = len(notes.matches(rows, kind, place, mode))
        return view.send(handler, form(lang, kind, place, quote if kind == "source" else quote[:1000], count,
                                       days, kinds, extended, settings.get("doi_lookup") is True,
                                       mode=mode, upload=upload))
    except findings.InvalidImage:
        return error(400, 'invalid_image')
    except notes.Private:
        return error(400, 'private_words')
    except OverflowError:
        return error(503, 'full')
    except (ValueError, KeyError, TypeError, OSError, IndexError, join_requests.sqlite3.Error):
        return error(400, 'invalid')
