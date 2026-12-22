"""Render only opt-in reading previews. Run after the paper versions hook."""
from html import escape
import json
from pathlib import Path
import re
import sys

import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
import papers

PAPER = 'open-science-civic-tech'
PROBLEM = 'results-that-do-not-replicate'
PAPER_PATH = f'papers/{PAPER}/'
PROBLEM_PATH = f'problems/{PROBLEM}/'
WORDS = yaml.safe_load((ROOT / 'site/design.yml').read_text())
CSS = (ROOT / 'shell/ds.css').read_text()
ICONS = {'open': '○', 'accepted': '✓', 'changes_needed': '△'}


def tokens(selector):
    block = CSS.split(selector + ' {', 1)[1].split('}', 1)[0]
    return dict(re.findall(r'--ds-([\w-]+): ([^;]+);', block))


BASE = tokens('.ds')
PALETTE = {'light': tokens('.ds.ds-light'), 'dark': tokens('.ds.ds-dark')}


def link(url, label):
    return f'<a href="{escape(url)}">{escape(label)}</a>'


def card(content):
    return f'<div class="ds-card">{content}</div>'


def track(value):
    return f'<span aria-hidden="true" class="ds-track"><i style="width:{value:g}%"></i></span>'


def version(label):
    return f'<bdi dir="ltr" class="ds-version">{escape(label)}</bdi>'


def tree(items):
    return '<ul class="ds-tree">' + ''.join(f'<li class="ds-node">{i}</li>' for i in items) + '</ul>'


class View:
    def __init__(self, lang):
        self.lang = lang
        self.fa = lang == 'fa'
        self.direction = 'rtl' if self.fa else 'ltr'
        self.other = 'en' if self.fa else 'fa'
        self.suffix = '_fa' if self.fa else ''
        self.paper = f'/{lang}/{PAPER_PATH}'
        self.problem = f'/{lang}/{PROBLEM_PATH}'

    def t(self, key):
        return escape(WORDS[key][self.fa])

    def number(self, n):
        return str(n).translate(str.maketrans('0123456789%', '۰۱۲۳۴۵۶۷۸۹٪')) if self.fa else str(n)

    def state(self, name):
        kind = name.split('_')[0]
        return (f'<span class="ds-state ds-{kind}"><span aria-hidden="true">{ICONS[name]}</span> '
                f'{self.t(name)}</span>')

    def bar(self, path, title):
        other = 'English' if self.fa else 'فارسی'
        return (f'<nav class="ds-bar"><strong>{title}</strong>'
                f'{link("/" + self.lang + "/" + path, self.t("live"))}'
                f'<a lang="{self.other}" href="/{self.other}/{path}next/">{other}</a></nav>')

    def header(self, title, lead, entries, meta='', heading='h1'):
        choices = ''.join(link(url, self.t(key)) for url, key in entries)
        return f"""<header class="ds-header">{meta}
<{heading} class="ds-heading">{title}</{heading}>
<p class="ds-lead">{lead}</p>
<nav class="ds-depth" aria-label="{self.t('choice')}">{choices}</nav></header>"""

    def paragraph(self, text, anchor=None, question=''):
        if anchor:
            options = link('/en/' + PAPER_PATH + '#' + anchor, self.t('original'))
            options += link(f'/{self.lang}/contribute/?paper={PAPER}#paper' if not self.fa
                            else '/fa/contribute/#plain', self.t('help'))
        else:
            options = link(self.paper + 'next/#p-3-1', self.t('try_actions'))
        return (f'<div class="ds-paragraph">{text}{question}'
                f'<details lang="{self.lang}" dir="{self.direction}"><summary>{self.t("actions")}</summary>'
                f'<div class="ds-row">{options}</div></details></div>')

    def meter(self, n, total):
        label = self.t('checked').format(n=self.number(n), total=self.number(total))
        return f'<div class="ds-meter">{label}{track(100*n/total)}</div>'

    def ideas(self):
        labels = {'I-006': 'history', 'I-025': 'report', 'I-059': 'data'}
        connections = papers.read(ROOT / 'site/map/idea-problem-links.yml')['links']
        items = [link(f'/{self.lang}/ideas/{row["idea"].lower()}/', self.t(labels[row['idea']]))
                 for row in connections if row['problem'] == PROBLEM and row['state'] == 'proposed'
                 and row['idea'] in labels]
        return (f'<h2>{self.t("ideas")}</h2><p class="ds-note">{self.t("idea_note")}</p>'
                + tree(items))

    def paper_page(self, latest):
        t = self.t
        folder = ROOT / 'site/projects' / PAPER
        paper = papers.read(folder / 'paper.yml')
        title = escape(paper['title' + self.suffix])
        # Preserve the reader's escaping, paragraph addresses and removal of pending edits.
        source = papers.strip_marks((folder / paper['source']).read_text())
        html = papers.manuscript(source, displayed_draft=papers.label_for(paper, False))
        prompts = papers.read(ROOT / 'site/reader-questions.yml')['papers'][PAPER]
        questions = {q['paragraph']: q[self.lang] for q in prompts.values()}

        def annotate(match):
            anchor = match[1]
            note = ''
            if anchor in questions:
                question, answer = map(escape, questions[anchor])
                note = (f'<details dir="{self.direction}" lang="{self.lang}">'
                        f'<summary>{question}</summary><div>{answer}</div></details>')
            return self.paragraph(match[0], anchor, note)

        manuscript = re.sub(r'<p id="(p-[a-z0-9-]+)">.*?</p>', annotate, html, flags=re.S)
        meta = f'<div class="ds-row"><span class="ds-note">{t("draft")}</span>'
        if latest:
            meta += f'<span>{t("latest")} {version(f"v{latest}")}</span>'
        entries = [('#short', 'short'), ('#reading', 'text'), ('#s-references', 'sources')]
        start = self.bar(PAPER_PATH, t('paper')) + self.header(title, t('paper_lead'), entries, meta + '</div>')
        extras = (f'<nav class="ds-extras">{link(self.paper+"#paper-changes", t("changes"))} · '
                  f'{link(self.paper+"versions/", t("versions"))}</nav>')
        summary = (f'<h2>{t("short")}</h2><p class="ds-lead">{escape(paper["summary"+self.suffix])}</p>'
                   + link(self.paper + 'questions/', t('questions')) + extras)
        q, a = questions['p-3-1']
        side = (f'<span class="ds-label">{t("issue")}</span><h2 class="ds-heading">{escape(q)}</h2>'
                f'<p>{escape(a)}</p>' + link('#p-3-1', t('passage')))
        body = f"""{start}<div class="ds-layout ds-block" id="short">
<section class="ds-content">{summary}</section><aside class="ds-aside">{card(side)}</aside></div>
<article class="ds-prose ds-block" id="reading" dir="ltr" lang="en">{manuscript}</article>"""
        return self.page(title, body)

    def problem_page(self):
        t = self.t
        problem = papers.read(ROOT / f'site/problems/{PROBLEM}.yml')
        facts = problem['facts']
        statement = problem['statements'][0]
        entries = [('#short', 'short'), ('#evidence', 'evidence'), ('#ideas', 'ideas')]
        meta = f'<div class="ds-row">{self.state("open")}<span class="ds-note">{t("draft")}</span></div>'
        start = self.bar(PROBLEM_PATH, t('problem')) + self.header(
            t('problem_title'), t('problem_lead'), entries, meta)

        def cite(record):
            source = record['source']
            if not source['url'].startswith('https://'):
                raise ValueError('Expected an HTTPS reference')
            return '<div class="ds-note" lang="en" dir="ltr">' + link(source['url'], source['label']) + '</div>'

        def field(record, key='text'):
            return escape(record[key + self.suffix])

        # Read both percentages from the same observation as the caption and citation.
        first, repeat = map(int, re.findall(r'(\d+)%', facts[0]['text']))
        chart = f'<figure class="ds-chart"><figcaption>{t("measure")}</figcaption>'
        for value, key in [(first, 'first'), (repeat, 'repeat')]:
            chart += f'<strong>{self.number(str(value)+"%")}</strong> {t(key)}{track(value)}'
        chart += '</figure>' + cite(facts[0])
        chart += self.meter(sum(f['checked'] for f in facts), len(facts))
        chart += f'<details><summary>{t("counting")}</summary><div>{field(facts[0], "detail")}</div></details>'
        side = self.ideas() + link(self.problem + '#needs', t('help_problem'))
        side += '<p>' + link(f'/{self.lang}/feeds/items/problems/item/{PROBLEM}.atom', t('follow')) + '</p>'
        objection = statement['against'][0]
        evidence = f'<h3>{t("dispute")}</h3><p>{field(objection)}</p>{cite(objection)}'
        for fact in facts[1:]:
            evidence += f'<div class="ds-proposal"><p>{field(fact)}</p>{cite(fact)}</div>'
        unknown = ''.join(f'<li>{escape(item)}</li>' for item in problem['unknown'+self.suffix])
        body = f"""{start}<div class="ds-layout ds-block">
<section class="ds-content" id="short">{card(chart)}</section><aside class="ds-aside" id="ideas">{card(side)}</aside></div>
<section class="ds-content ds-block" id="evidence"><h2>{t("evidence")}</h2>
<p class="ds-lead">{field(problem, 'plain')}</p>{evidence}</section>
<section class="ds-content ds-block"><h2>{t("unknown")}</h2><ul>{unknown}</ul>
<p class="ds-note">{field(problem, 'raised_by')}</p>{link(self.problem, field(problem, 'title'))}</section>"""
        return self.page(t('problem_title'), body)

    def specimens(self, theme):
        t = self.t

        def note(key):
            return f'<p class="ds-note">{escape(WORDS["usage"][key][self.fa])}</p>'

        def token(key, value, sample):
            return (f'<div class="ds-token" data-token="{key}">{sample}'
                    f'<bdi dir="ltr">--ds-{key} · {escape(value)}</bdi></div>')

        out = f'<h3>{t("styles")}</h3>' + note('type')
        for key in ('body', 'heading'):
            out += token(key, BASE[key], f'<span style="font-family:var(--ds-{key})">{t("type_sample")}</span>')
        scale = ('note', 'base', 'read', 'subtitle', 'title', 'display')
        for key, role in zip(scale, WORDS['type_roles'], strict=True):
            family = 'heading' if key in scale[3:] else 'body'
            style = f'font-family:var(--ds-{family});font-size:var(--ds-{key})'
            out += token(key, BASE[key], f'<span style="{style}">{role[self.fa]}</span>')
        out += note('colour') + '<div class="ds-row ds-swatches">'
        for key, colour in PALETTE[theme].items():
            out += token(key, colour, f'<i style="background:var(--ds-{key})"></i>')
        out += '</div>'
        for prefix, title, usage, prop in [('space', 'dimensions', 'space', 'width'),
                                           ('radius', 'effects', 'effects', 'border-radius'),
                                           ('shadow', 'shadows', 'effects', 'box-shadow'),
                                           ('motion', 'motion', 'motion', '')]:
            out += f'<h3>{t(title)}</h3>' + note(usage)
            for key, value in BASE.items():
                if key.startswith(prefix + '-'):
                    sample = f'<i style="background:var(--ds-tint);{prop}:var(--ds-{key})"></i>' if prop else ''
                    out += token(key, value, sample)
        return out

    def sample(self, theme):
        t = self.t
        key = self.lang + '-' + theme

        def section(name):
            note = escape(WORDS['usage'][name][self.fa])
            return f'<h3 id="{key}-{name}">{t(name)}</h3><p class="ds-note">{note}</p>'

        entries = [(f'#{key}-{name}', name) for name in ('reading', 'review', 'evidence')]
        header = self.header(t('example_title'), t('problem_lead'), entries, heading='h3')
        reading = self.paragraph(f'<p>{t("example_text")}</p>')
        review = (f'<div class="ds-proposal">{self.state("open")}<p>{t("example_proposal")}</p></div>'
                  f'<div class="ds-verdict">{self.state("changes_needed")}<p>{t("reason")}</p></div>'
                  f'<div class="ds-verdict">{self.state("accepted")}<p>{t("accepted_reason")}</p></div>'
                  f'<div class="ds-row"><span class="ds-person">{t("name")} · {t("credit")}</span>'
                  + version('v2 → v3') + '</div>')
        evidence = (f'<strong>{t("example_text")}</strong>' + self.meter(1, 3)
                    + tree([link(self.problem + 'next/', t('problem_title'))])
                    + f'<div class="ds-step"><time datetime="2026-12-18">{t("date")}</time><p>{t("step")}</p></div>'
                    + f'<div class="ds-empty"><p>{t("empty")}</p>{link(self.problem+"#needs", t("help_problem"))}</div>')
        return f"""<section class="ds ds-{theme} ds-sample" lang="{self.lang}" dir="{self.direction}" id="{key}">
<h2>{t(theme)}</h2><div class="ds-row"><span class="ds-label">{t('examples')}</span>
{link('#'+key+'-foundations', t('foundations'))}</div>
<div class="ds-row">{"".join(self.state(name) for name in ICONS)}</div>
{section('reading')}{self.bar(PAPER_PATH, t('paper'))}{header}{reading}
{section('review')}{review}{section('evidence')}{card(evidence)}
<h2 id="{key}-foundations" class="ds-jump">{t('foundations')}</h2>{self.specimens(theme)}</section>"""

    def guide(self):
        t = self.t
        entries = [(self.paper + 'next/', 'paper'), (self.problem + 'next/', 'problem')]
        start = self.header(t('guide'), t('intro'), entries, f'<p class="ds-note">{t("draft")}</p>')
        jumps = ''
        pairs = ''
        for lang in (self.lang, self.other):
            view = View(lang)
            name = 'فارسی' if view.fa else 'English'
            for theme in PALETTE:
                jumps += (f'<a href="#{lang}-{theme}" lang="{lang}" dir="{view.direction}">'
                          f'{name} · {view.t(theme)}</a>')
            pairs += '<div class="ds-pair ds-block">' + ''.join(view.sample(theme) for theme in PALETTE) + '</div>'
        return self.page(t('guide'), start + f'<nav class="ds-row ds-jumps">{jumps}</nav>' + pairs, 'ds-guide')

    def page(self, title, body, kind=''):
        return f"""<!doctype html>
<html lang="{self.lang}" dir="{self.direction}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex"><title>{title} · {self.t('preview')}</title>
<link rel="stylesheet" href="/en/_app/ds.css"><script defer src="/en/_app/ds.js"></script>
</head><body class="ds-page"><div class="ds" dir="{self.direction}"><main class="ds-wrap {kind}" id="main">{body}</main></div></body></html>"""


def pages(latest):
    for lang in ('en', 'fa'):
        view = View(lang)
        yield f'{lang}/design/index.html', view.guide()
        yield f'{lang}/{PAPER_PATH}next/index.html', view.paper_page(latest)
        yield f'{lang}/{PROBLEM_PATH}next/index.html', view.problem_page()


def build(dist):
    versions = dist / f'api/papers/{PAPER}/versions.json'
    latest = json.loads(versions.read_text()).get('latest') if versions.exists() else None
    outputs = dict(pages(int(latest['number']) if latest else None))
    outputs.update({'en/_app/ds.css': CSS, 'en/_app/ds.js': (ROOT / 'shell/ds.js').read_text()})
    for path, content in outputs.items():
        dest = dist / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(content, encoding='utf-8')


if __name__ == '__main__':
    build(Path(sys.argv[1]))
