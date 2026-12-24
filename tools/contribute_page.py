"""Static contributor tracks. The private join workflow is deliberately dormant."""
from html import escape
import os
from pathlib import Path
import re
import shutil
import sys

import yaml

ROOT = Path(__file__).resolve().parents[1]


sys.path.insert(0, str(ROOT))
from say import notes, status_page
from tools import brand, contribution_door as door, git_guide, paper_workspace


def read(name):
    return brand.expand(yaml.safe_load((ROOT / 'site' / name).read_text()))


def paper_cards(entries, t, fmt):
    projects = {p['slug']: p for p in read('map/graph.yml')['projects']}
    legacy = read('map/papers.yml')
    cards = []
    for item in entries:
        slug = item['slug']
        paper = legacy.get(slug) or read(f'projects/{slug}/paper.yml')
        title = paper.get('title') or projects[slug]['title']
        url = paper.get('url', f'/en/papers/{slug}/')
        if slug == 'wlf-propaganda':
            w = t['wlf']
            method = next(a['id'] for a in paper['artifacts'] if a['kind'] == 'method')
            body = f"""<p>{fmt(w['off'])}</p>
                <a href="{escape(url)}">{fmt(w['read'])}</a>
                <a href="/en/{escape(method)}/">{fmt(w['method'])}</a>"""
        elif item['track'] == 'open' and url == notes.PAPER:
            # The open paper already has its own entry at the top.
            continue
        else:
            raise ValueError('Unknown contribution track')
        cards.append(f"""<article data-paper="{escape(slug)}"><h3>{fmt(title)}</h3>
            <p>{fmt(paper['status'])}</p>{body}</article>""")
    return ''.join(cards)


def page(cfg, lang, days, has_questions, has_tasks, *, join=False, reports=False, kinds=(), skills=(), writer=False, counts=None, selected=None, room=False, guide=False, pauses=None, editor=None):
    if counts is not None:
        days = max(7, days, notes.meter.numbers(counts)["median"])
    fa = lang == 'fa'
    other, direction, first, cross = ('en', 'rtl', 'plain', 'paper') if fa else ('fa', 'ltr', 'paper', 'plain')
    t = cfg[lang]
    if not fa:
        if editor is None:
            editor = yaml.safe_load((ROOT / "editor/config.json").read_text())
        signup = os.getenv("OSOS_SIGNUP", editor.get("signup")) == "open"
        copies = editor.get("features", {}).get("open_copies") is True
        access = t['door']['access']
        # Send visitors to the public paper. Its bar checks the current account
        # before offering a copy. Never infer eligibility from sign-up alone.
        eligible = paper_workspace.allowed_papers(copies=True, cfg=editor)
        slug = notes.PAPER.rstrip('/').rsplit('/', 1)[-1]
        show_copy = signup and slug in eligible and any(
            p['track'] == 'open' and p['slug'] == slug for p in cfg['papers'])
        private = access['copies' if copies else 'restricted']
        if copies and not eligible:
            private = t['paper']['none']
        t = dict(t, door=dict(t['door'], h1=t['door']['h1'].format(paper=read(f'projects/{slug}/paper.yml')['title']),
                              code_intake=notes.platform_enabled(editor, notes.settings(None)),
                              membership=access['open' if signup else 'invite'],
                              copy_start=paper_workspace.copy_url(slug, lang) if show_copy else '',
                              private=private if cfg['papers'] else t['paper']['none']))
    links = {k: escape(v.format(lang=lang)) for k, v in cfg['links'].items()}
    number = str(days).translate(str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹')) if fa else str(days)

    def fmt(value):
        text = escape(value.replace('{days}', number))
        return re.sub(r'\b(README|CONTRIBUTING|MIT|CC BY 4\.0|CRediT)\b', r'<bdi dir="ltr">\1</bdi>', text)

    def listing(items, tag='ul'):
        return f'<{tag}>' + ''.join(f'<li>{fmt(x)}</li>' for x in items) + f'</{tag}>'

    def resources(rows):
        return '<ul class="resources">' + ''.join(
            f"""<li class="{r['href']}"><a href="{links[r['href']]}">{fmt(r['text'])}
            <small>{fmt(r['sub'])}</small></a></li>""" for r in rows) + '</ul>'

    pilot = not fa and door.error_pilot()
    if pilot:
        paper = t["paper"]
        first_step = dict(paper["steps"][0], **paper["member_error"])
        t = dict(t, paper=dict(paper, open_now=paper["member_open"], steps=[first_step, *paper["steps"][1:]]),
                 today=dict(t["today"], off=paper["member_open"]))

    def steps(key):
        cards = []
        states = ('open' if key == 'paper' and ('error' in kinds or pilot) else 'off',
                  'open' if join else 'off', 'invite', 'proposed')
        for step, state in zip(t[key]['steps'], states, strict=True):
            facts = ''.join(f'<div><dt>{fmt(t[k])}</dt><dd>{fmt(step[k])}</dd></div>'
                            for k in ('after', 'who', 'time'))
            note = f'<p class="note">{fmt(step[state])}</p>' if state in step else ''
            # Do not advertise a form, receipt or response time when intake is closed.
            body = note if state == 'off' else (
                f'<p><strong>{fmt(step["need"])}</strong> {fmt(step["text"])}</p><dl>{facts}</dl>{note}')
            cards.append(f"""<li><details open data-state="{state}">
                <summary><h3>{fmt(step['name'])} <span>{fmt(t['state'][state])}</span></h3></summary>
                {body}</details></li>""")
        return f"""<h3>{fmt(t['steps_h'])}</h3><ol class="steps">{''.join(cards)}</ol>"""

    track = t[first]
    if fa:
        primary = f"""<h3>{fmt(track['where_h'])}</h3>{resources(track['where'])}
            {'' if has_questions else fmt(track['none'])}{steps(first)}<p>{fmt(track['safe'])}</p>"""
    else:
        primary = paper_cards(cfg['papers'], t, fmt)
    platform, credit, leave, form = (t[k] for k in ('platform', 'credit', 'leave', 'form'))
    rule = platform['decide']
    areas = ''.join(f"""<li><strong>{fmt(a['name'])}</strong> {fmt(a['text'])}</li>"""
                    for a in platform['areas'])
    tracks = ''.join(f"""<a href="#{key}"><strong>{fmt(card['name'])}</strong>
        <span>{fmt(card['text'])}</span>{fmt(card['go'])}</a>"""
        for key in (first, 'platform') for card in [t['tracks'][key]])
    nav = ''.join(f'<a href="#{key}">{fmt(label)}</a>' for key, label in (
        ('today', t['today']['h']), ('tracks', t['tracks']['h']),
        (first, t['tracks'][first]['name']),
        ('platform', t['tracks']['platform']['name']), ('credit', credit['h']),
        ('leave', leave['h']), ('ask', form['h'])))
    plain = ''
    if join:
        plain += f'<a href="/say?join-form&amp;lang={lang}">{fmt(form["h"])}</a>'
    if pilot:
        plain += f'<a href="/account/errors/">{fmt(t["paper"]["member_status"])}</a>'
    elif reports and not fa and not kinds:
        plain += '<a href="/edit/api/reader-reports/form">Report an error on the paper</a>'
    errors = ''.join(f'<span data-error="{k}">{fmt(v)}</span>' for k, v in form['errors'].items())
    invitation = '<p>' + fmt(t['door']['invitation']) + '</p>' if 'invitation' in t['door'] else ''
    offers = "".join(
        f'<p><a href="{escape(door.context(lang, kind, "", kinds))}">{escape(t["forms"]["research"][kind])}</a></p>'
        for kind in ("resources", "mediated", "data") if not fa and kind in kinds)
    extra = ''
    if not fa:
        # Closed doors stay collapsed under "Not open yet", with their information kept in the HTML.
        extra = f"""<div class="guide-index"><nav>{nav}</nav></div>
<div>{plain}</div>
{primary}
{steps('paper')}
<section id="platform"><h2>{fmt(platform['h'])}</h2><p>{fmt(platform['intro'])}</p>
<h3>{fmt(platform['areas_h'])}</h3><ul class="areas">{areas}</ul>
<h3>{fmt(platform['dev_h'])}</h3>{resources(platform['dev'])}
{'' if has_tasks else fmt(platform['tasks_none'])}<p>{fmt(platform['licence'])}</p>{steps('platform')}
<aside><strong>{fmt(rule['proposed'])}</strong><h3>{fmt(rule['h'])}</h3>
{listing(rule['steps'], 'ol')}<a href="{links['contributing']}">{fmt(rule['more'])}</a></aside></section>
<section id="ask"><h2>{fmt(form['h'])}</h2>{invitation}{offers}<div data-join>
<h3>{fmt(form['off_h'])}</h3><p>{fmt(form['off'])}</p>
<h3>{fmt(form['off_today_h'])}</h3>{listing(form['off_today'])}
<a href="{links['decision_open']}">{fmt(form['off_why'])}</a></div>
<template id="join-errors">{errors}</template><div role="status"></div></section>"""
        content = f"""<details id="safety"><summary>{fmt(t['door']['safe_link'])}</summary>
<p>{fmt(t['safety'])}</p><h2 id="leave">{fmt(leave['h'])}</h2>{listing(leave['items'])}</details>
<a id="credit" href="{links['rules']}">{fmt(credit['rules_link'])}</a>
<a href="{links['conduct']}">{fmt(t['rules_note'])}</a>"""
    else:
        content = f"""<details id="growth"><summary>{t['door']['grow']}</summary>
<div class="guide-index"><nav>{nav}</nav></div>
<section id="today"><h2>{fmt(t['today']['h'])}</h2><p>{fmt(t['today']['notes' if kinds else 'on' if join else 'off'])}</p>
<a href="/{lang}/contribute/status/">{fmt(t['status']['check'])}</a> {plain}</section>
<section id="tracks"><h2>{fmt(t['tracks']['h'])}</h2><div>{tracks}</div>
<p>{fmt(t[cross+'_note'])} <a href="{links[other+'_page']}" lang="{other}" dir="{'rtl' if not fa else 'ltr'}">{fmt(t[cross+'_link'])}</a></p></section>
<section id="{first}"><h2>{fmt(track['h'])}</h2><p>{fmt(track['intro'])}</p>{primary}</section>
<section id="platform"><h2>{fmt(platform['h'])}</h2><p>{fmt(platform['intro'])}</p>
<h3>{fmt(platform['areas_h'])}</h3><ul class="areas">{areas}</ul>
<h3>{fmt(platform['dev_h'])}</h3>{resources(platform['dev'])}
{'' if has_tasks else fmt(platform['tasks_none'])}<p>{fmt(platform['licence'])}</p>{steps('platform')}
<aside><strong>{fmt(rule['proposed'])}</strong><h3>{fmt(rule['h'])}</h3>
{listing(rule['steps'], 'ol')}<a href="{links['contributing']}">{fmt(rule['more'])}</a></aside></section>
</details>
<details id="safety"{' open' if fa else ''}><summary>{t['door']['safe_link']}</summary>
<p>{fmt(t['safety'])}</p></details>
<section id="credit"><h2>{fmt(credit['h'])}</h2>{listing(credit['items'])}<p>{fmt(credit['none'])}</p></section>
<section id="leave"><h2>{fmt(leave['h'])}</h2>{listing(leave['items'])}
<a href="{links['rules']}">{fmt(credit['rules_link'])}</a></section>
<section id="ask"><h2>{fmt(form['h'])}</h2>{invitation}{offers}<div data-join>
<h3>{fmt(form['off_h'])}</h3><p>{fmt(form['off'])} {fmt(form['guest'])}</p>
<h3>{fmt(form['off_today_h'])}</h3>{listing(form['off_today'])}
<a href="{links['decision_open']}">{fmt(form['off_why'])}</a></div>
<template id="join-errors">{errors}</template><div role="status"></div>
<a href="{links['conduct']}">{fmt(t['rules_note'])}</a></section>"""
    router = door.render(t, lang, days, kinds, skills, writer, counts, selected, pauses, extra=extra)
    if fa and room:
        router += '<p><a href="/edit/?lang=fa&amp;paper=farsi-texts">این پاسخ را بهتر کنید</a> · متن‌های سادهٔ فارسی، با دعوت</p>'
    if guide:
        router += f'<p><a href="/{lang}/contribute/git/">{git_guide.TITLE[lang]}</a></p>'
    font = '<link rel="stylesheet" href="/assets/vazirmatn.css">' if fa else ''
    return f"""<!doctype html>
<html lang="{lang}" dir="{direction}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{fmt(t['title'])}</title><link rel="alternate" hreflang="{other}" href="/{other}/contribute/">
{font}
<link rel="stylesheet" href="/en/_app/shell.css">
<link rel="stylesheet" href="/en/_app/contribute.css">
<script defer src="/en/_app/contribute.js"></script></head><body>
<link rel="stylesheet" href="/assets/osos-topbar.css"><script src="/assets/osos-topbar.js"></script>
<main class="contribute">{router}{'' if selected else content}
<small data-ai-draft>{fmt(t['ai_note'])}</small></main></body></html>"""


def support_entry(source, kinds, title):
    """Refresh English entry points on incremental builds, including closing intake."""
    source = re.sub(r'<p data-support><a [^>]+>[^<]*</a></p>', '', source)
    if "support" not in kinds:
        return source
    url = escape(door.context("en", "support", "", kinds))
    link = f'<p data-support><a href="{url}">{escape(title)}</a></p>'
    return source.replace('</h1>', '</h1>' + link, 1)


def build(dist, *, counts=None):
    cfg = read('contribute.yml')
    settings = notes.meter.snapshot(read('chipin.yml'))
    pauses = notes.meter.pauses(settings)
    if counts is None:
        counts = settings.get('contribution_counts')
    days = notes.promise(dict(settings, contribution_counts=counts))
    editor = yaml.safe_load((ROOT / 'editor/config.json').read_text())
    reports = editor.get('features', editor).get('reader_reports') is True
    proposals = editor.get('proposals', {})
    blocked = set(editor.get('private_roots', [])) | set(editor.get('blind_roots', []))
    writer = any(label not in blocked and proposals.get('papers', {}).get(label, {}).get('slug') == 'open-science-civic-tech'
                 for label in proposals.get('allow', []))
    kinds = notes.enabled(settings)
    for slug in ("about", "finances"):
        page_path = dist / "en" / slug / "index.html"
        if page_path.is_file():
            source = page_path.read_text()
            updated = support_entry(source, kinds, cfg["en"]["forms"]["support"]["title"])
            if updated != source:
                page_path.write_text(updated)
    lookup = settings.get('receipt_lookup') is True
    report_lookup = reports
    reports = reports and 'error' not in pauses
    join = lookup and settings['ask_to_join']['live'] is True and yaml.safe_load((ROOT / 'say/join.json').read_text()).get('enabled') is True
    assets = dist / 'en/_app'
    assets.mkdir(parents=True, exist_ok=True)
    for name in ('contribute.css', 'contribute.js'):
        shutil.copy(ROOT / 'shell' / name, assets)
    (dist / 'assets').mkdir(exist_ok=True)
    shutil.copy(ROOT / 'shell/receipt.js', dist / 'assets')
    shutil.copy(ROOT / 'shell/question-match.js', dist / 'assets')
    for lang in ('en', 'fa'):
        status = dist / lang / 'contribute/status'
        status.mkdir(parents=True, exist_ok=True)
        (status / 'index.html').write_text(status_page.entry(lang, days, lookup=lookup, reports=report_lookup))
        if lang == 'en':
            shutil.copytree(status, dist / 'contribute/status', dirs_exist_ok=True)
        out = dist / lang / 'contribute'
        out.mkdir(parents=True, exist_ok=True)
        guide = editor.get('features', {}).get('git_guide') is True
        room = (editor.get('features', {}).get('farsi_texts') is True
                and 'Farsi plain texts' in proposals.get('allow', [])
                and 'Farsi plain texts' not in blocked)
        if guide:
            (out / 'git').mkdir(exist_ok=True)
            (out / 'git/index.html').write_text(git_guide.page(lang))
        tasks = out / 'tasks/index.html'
        skills = {k for k in ('code','design','data','translate') if (out/'tasks'/k/'index.html').is_file()}
        for key in (None, *cfg[lang]['door']['tiles']):
            html = page(cfg, lang, days, any((dist / lang / 'questions').glob('*/index.html')),
                        tasks.exists() and '<li>' in tasks.read_text(), join=join, reports=reports,
                        kinds=kinds, skills=skills, writer=writer, counts=counts, selected=key, room=room, guide=guide, pauses=pauses, editor=editor)
            folder = out / (key or '')
            folder.mkdir(exist_ok=True)
            (folder / 'index.html').write_text(html)


if __name__ == '__main__':
    build(Path(sys.argv[1]))
