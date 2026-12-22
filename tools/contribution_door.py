"""Static intent pages and the identical rows for the enhanced door."""
from html import escape
import json
import re
from functools import lru_cache
from pathlib import Path
import sys
from urllib.parse import urlencode

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from say import findings, notes, status_page


@lru_cache(maxsize=1)
def live_kinds():
    return notes.enabled(notes.settings(None))


def finding_footer(html, path):
    """Keep the original page, without collecting query strings or browser state."""
    html = re.sub(r'<footer data-finding>.*?</footer>', '', html)
    if "fault" not in live_kinds() or not path.endswith("/index.html"):
        return html
    try:
        page = findings.target(path.removesuffix("index.html"), "en", "")
    except ValueError:
        return html
    url = context("en", "fault", page)
    label = status_page.words()["en"]["forms"]["note"]["findings"]["footer"]
    footer = f'<footer data-finding><p><a href="{escape(url)}">{escape(label)}</a></p></footer>'
    return html.replace("</body>", footer + "</body>", 1)


def enabled(name):
    try:
        config = json.loads(notes.EDITOR.read_text(), object_pairs_hook=notes.join_requests.unique)
        return config["features"].get(name) is True
    except (AttributeError, KeyError, ValueError, OSError):
        return False


def error_pilot():
    return enabled("error_pilot")


def context(lang, kind, place, kinds=None, *, pilot=None):
    if lang == "en" and kind == "error" and (error_pilot() if pilot is None else pilot):
        if place.startswith(notes.PAPER + "#p-"):
            return "/account/errors/?" + urlencode({"paragraph": place.partition("#")[2]})
        return notes.PAPER + "#reading"
    if kinds is None:
        kinds = live_kinds()
    if kind in kinds:
        return '/say?note&' + urlencode(dict(lang=lang, do=kind, on=place))
    return f'/{lang}/contribute/?' + urlencode(dict(do=kind, on=place))


def route(lang, action, kinds, skills, writer):
    prefix = '/' + lang
    if action == "project" and lang == "en" and enabled("project_start"):
        return "open", "account", "/account/projects/"
    if action == "error" and lang == "en" and error_pilot():
        return "open", "account", notes.PAPER + "#reading"
    if action == "support" and lang != "en":
        return "off", "reader", prefix + "/finances/"
    if action in kinds and action not in ("reproduce", "data"):
        language = 'fa' if action == 'ask' else 'en' if action in ('error','check') else lang
        return 'open', 'reader', context(language, action, '', kinds)
    if action in skills:
        return 'open', 'reader', f'{prefix}/contribute/tasks/{action}/'
    if action == 'answer':
        return 'invite', 'invite', '/account/#answers' if lang == 'en' else prefix + '/questions/browse/tab/help/'
    if action == 'write' and writer:
        return 'invite', 'invite', notes.PAPER + '#reading'
    if action == 'review' and lang == 'en':
        from say import paper_reports
        if paper_reports.review_open():
            return 'invite', 'invite', '/account/#reviews'
    if action == 'reproduce':
        slug = 'open-science-civic-tech'
        url = f'{prefix}/papers/{slug}/results/'
        if lang == 'en' and action in kinds:
            from say import paper_reports
            import paper_results
            recipes = paper_reports.catalog().get(slug, {}).get('results', {})
            if recipes:
                # Only statements on the results page get a submission link.
                data = paper_results.results(slug)
                shown = {item['statement'] for item in data['findings'] + data['claims']}
                if any(r['statement'] in shown for r in recipes.values()):
                    return 'open', 'reader', url
        return 'off', 'reader', url
    if action == 'check':
        return 'off', 'reader', prefix + '/questions/browse/needs/check/'
    # No public form is built for these journeys yet. Link to a useful
    # read-only destination, never to an unrelated intake or another guide.
    need = ('invite' if action == 'review' else 'role' if action in ('moderate','maintain') else 'account'
            if action in ('discussion','project','problem','idea','ai','write','translate') else 'reader')
    fallback = dict(ask='questions/', unclear='questions/', problem='problems/', idea='ideas/',
                    discussion='decisions/#opening-writing', project='start-a-project/' if lang == 'en' else 'projects/',
                    translate='learn/',
                    code='contribute/tasks/', design='contribute/tasks/', data='contribute/tasks/',
                    fault='contribute/tasks/design/' if 'design' in skills else 'contribute/tasks/',
                    support='finances/', ai='provenance/', moderate='problems/', maintain='ideas/browse/tab/help/')
    return 'off', need, prefix + '/' + fallback.get(action, 'papers/' if lang == 'en' else 'questions/')


def rows(lang, d, tile, kinds, skills, writer, pauses):
    result = []
    for key, label in tile['rows'].items():
        state, need, url = route(lang, key, kinds, skills, writer)
        if lang == 'en' and key == 'code' and not d.get('code_intake'):
            state = 'off'
        if lang == 'en' and (key in pauses or state == 'off'):
            state = 'paused' if key in pauses else state
            chip = d['paused'].format(day=pauses[key]) if state == 'paused' else d['chip'][state]
            access, example, target = d['examples'][key]
            link = (f'<strong>{escape(label)}</strong><span>{escape(chip)}</span>'
                    f'<small>{escape(access)}</small>'
                    f'<a data-example href="{escape(target)}">{escape(example)}</a>')
        elif key in pauses:
            day = pauses[key]
            when = escape(d.get("paused", status_page.words()["en"]["door"]["paused"]).format(day=day))
            language = '' if "paused" in d else ' lang="en" dir="ltr"'
            result.append(f'''<li data-action="{key}" data-state="paused"><strong>{escape(label)}</strong>
<span{language}>{when}</span><small><a href="/{lang}/">{d["today"]}</a></small></li>''')
            continue
        else:
            title = f'<strong>{escape(label)}</strong><span>{d["chip"][state]}</span>'
            detail = f'<small>{d["need"]} · {d["needs"][need]}</small>'
            if state == 'off':
                today = f'<a href="{escape(url)}" aria-label="{escape(d["today"])} · {escape(label)}">{d["today"]}</a>'
                link = f'{title}{detail}<div>{d["when"]} {d["off_line"].format(today=today)}</div>'
            else:
                link = f'<a href="{escape(url)}">{title}{detail}</a>'
        # Keep the existing task browser and general support links available.
        if lang == "en" and key in ("data", "support"):
            research = status_page.words()[lang]["forms"]["research"]
            for kind in (("data",) if key == "data" else ("resources", "mediated")):
                if kind in kinds:
                    url = context(lang, kind, "", kinds)
                    link += f'<a href="{escape(url)}">{escape(research[kind])}</a>'
        if key == 'moderate' and 'moderation' in d:
            link += (f'<p>{escape(d["moderation"])}</p>'
                     f'<a href="/account/report/">{escape(d["report"])}</a>')
        if key == 'answer' and state == 'invite' and 'assigned' in d:
            link += f'<p>{escape(d["assigned"])}</p>'
        if key == 'write' and state == 'invite' and 'drafts' in d:
            link += f'<a href="/account/">{escape(d["drafts"])}</a>'
        if key == 'maintain' and 'invitation' in d and lang != 'en':
            link += f'<p>{escape(d["invitation"])}</p>'
        result.append(f'<li data-action="{key}" data-state="{state}">{link}</li>')
    return '<ul class="choices">' + ''.join(result) + '</ul>'


def meter(lang, words, days, counts):
    if lang == 'en' and counts is None:
        return ''
    text = words['unavailable']
    if counts is not None:
        values = notes.meter.numbers(counts)
        if lang == 'en' and not any(values[k] for k in ('total', 'ads', 'names', 'waiting', 'done')):
            return ''
        values['days'] = max(7, days, values['median'])
        v = {k:status_page.num(n,lang) for k,n in values.items()}
        text = words['line'].format(**v) if values['total'] else words['none']
        if values['ads'] or values['names']:
            text += f'</p><p>{words["declines"]} · {v["ads"]} {words["ads"]} · {v["names"]} {words["names"]}'
    return f'<section class="meter"><h2>{words["h"]}</h2><p>{text}</p></section>'


def render(t, lang, days, kinds, skills, writer, counts, selected, pauses=None, *, extra=""):
    pauses = pauses or {}
    d = t['door']
    base = f'/{lang}/contribute/'

    def copy_link(key):
        if not d.get('copy_start') or key not in ('link', 'fix', 'review'):
            return ''
        access = d['access']
        attrs = '' if key == 'link' else (
            f' data-copy-start="{escape(d["copy_start"])}" data-passage="{escape(access["copy_passage"])}"')
        return (f'<a class="paper-copy" href="{notes.PAPER}#paper-bar"{attrs}>'
                f'{escape(access["copy_" + key])}</a>')

    if selected:
        tile = d['tiles'][selected]
        return f'''<a href="{base}">{d["back"]}</a><h1>{tile["title"]}</h1>
{copy_link(selected)}{rows(lang,d,tile,kinds,skills,writer,pauses)}'''
    tiles, sheets = [], []
    for key, tile in d['tiles'].items():
        body = rows(lang,d,tile,kinds,skills,writer,pauses)
        title = tile['title']
        detail = f'<small>{tile["example"]}</small>'
        if lang == 'fa':
            first = dict(fix='wording', questions='ask', bring='idea', review='check',
                         skills='translate', support='support')[key]
            available = first not in pauses and route(lang, first, kinds, skills, writer)[0] == 'open'
            step = tile['step'] if available else d['save']
            detail = f'<span>{tile["example"]}</span><small>{step}</small>'
        tiles.append(f'''<li><a href="{base}{key}/" data-tile="{key}">
<strong>{title}</strong>{detail}</a></li>''')
        sheets.append(f'''<dialog id="sheet-{key}" aria-labelledby="heading-{key}">
<button type="button" autofocus>{d["close"]}</button><h2 id="heading-{key}">{title}</h2>{copy_link(key)}{body}</dialog>''')
    if lang == 'en':
        start = copy_link('link')
        if start:
            start += f'<a class="starters" href="{base}tasks/">{escape(d["starters"])}</a>'
        return f'''<header id="paper"><strong id="today">{t["kicker"]}</strong><h1>{d["h1"]}</h1>
<div id="participation" data-paper="{notes.PAPER.strip('/').split('/')[-1]}">
{escape(d["membership"])} {escape(d["private"])}{start}</div>
<a href="{notes.PAPER}">{escape(t["paper"]["read"])}</a></header>
{meter(lang,d["meter"],days,counts)}
<div id="context" hidden><a>{t["forms"]["note"]["back"]}</a></div>
<!--first-contributions-->
<details id="growth"><summary>{escape(d["later"])}</summary>
<p id="tracks">{escape(d["planned"])}</p>
<ul class="tiles">{"".join(tiles)}</ul>
<a href="{base}status/">{d["status_link"]}</a>
{extra}</details>{"".join(sheets)}'''
    return f'''<header><strong>{t["kicker"]}</strong><h1>{d["h1"]}</h1><p>{d["lead"]}</p>
<a href="{base}status/">{d["status_link"]}</a></header>
<div id="context" hidden><a>{t["forms"]["note"]["back"]}</a></div>
<ul class="tiles">{"".join(tiles)}</ul>{"".join(sheets)}
{meter(lang,d["meter"],days,counts)}'''
