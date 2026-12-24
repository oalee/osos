"""Generate bilingual research views from project sources after the project and reader builds."""
if __package__:
    from . import brand
else:
    import brand
from collections import Counter
from datetime import date
from html import escape as esc, unescape
from pathlib import Path
import json
import os
import re
import shutil
import subprocess
import sys

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from contribution_door import context, error_pilot, live_kinds, notes
from say import paper_reports
from strip_critic import strip as strip_marks   # the editor's comments and pending suggestions never reach a built page (workspace slice 2)
CSS = '<link rel="stylesheet" href="/en/_app/papers.css">'
START, END = '<!-- research:start -->', '<!-- research:end -->'
DRAFT = 'AI draft, not reviewed by a person'


def read(path):
    return yaml.safe_load(path.read_text(encoding='utf-8'))


CONTRIBUTE = read(ROOT / "site/contribute.yml")
READING = CONTRIBUTE['en']['reading']


def link(url, label, active=False):
    current = ' aria-current="page"' if active else ''
    return f'<a href="{esc(url)}"{current}>{esc(label)}</a>'


def nav(entries, active, label):
    links = ''.join(link(url, name, url == active) for name, url in entries)
    return f'<nav class="rp-tabs" aria-label="{label}">{links}</nav>'


def tabs(active):
    return nav([('Projects', '/en/projects/'),
                ('Questions', '/en/questions/')], active, 'Research')


def research_tabs(lang, active):
    labels = ('پروژه‌ها', 'مقاله‌ها') if lang == 'fa' else ('Projects', 'Papers')
    title = 'پژوهش' if lang == 'fa' else 'Research'
    links = ''.join(link(f'/{lang}/{slug}/', label, slug == active)
                    for slug, label in zip(('projects', 'papers'), labels))
    return f'<nav class="ds research-tabs" aria-label="{title}">{links}</nav>'


def path(dist, url):
    return dist / url.strip('/') / 'index.html'


READER_CSS = CSS.replace('papers.css', 'paper-reading.css')


def stylesheet(contents):
    return READER_CSS if 'src="/en/_app/paper.js"' in contents else CSS


def insert(file, contents):
    """Keep the original reader, Q&A and project content. Replace only this hook's block."""
    html = re.sub(START + '.*?' + END, '', file.read_text(), flags=re.S)
    html = html.replace(READER_CSS, CSS)
    if CSS not in html:
        html = html.replace('</head>', CSS + '</head>', 1)
    html = html.replace(CSS, stylesheet(contents), 1)
    main = re.search(r'<main\b[^>]*>', html)
    if not main:
        raise ValueError(f'No main element in {file}')
    i = main.end()
    if 'class="project-summary"' in html:
        i = html.index('</header>', i) + len('</header>')
    # Keep the original reader title above the hub or question collections.
    if file.parent.name == 'questions' or 'id="paper-bar"' in contents:
        end = html.find('</h1>', i)
        if end >= 0:
            i = end + len('</h1>')
    file.write_text(html[:i] + START + contents + END + html[i:])


def page(dist, url, title, contents):
    file = path(dist, url)
    file.parent.mkdir(parents=True, exist_ok=True)
    lang, direction = ('fa', 'rtl') if url.startswith('/fa/') else ('en', 'ltr')
    styles = stylesheet(contents)
    if url in ('/en/papers/', '/fa/papers/'):
        styles += '<link rel="stylesheet" href="/en/_app/ds.css"><link rel="stylesheet" href="/en/_app/listings.css">'
    file.write_text(f'''<!doctype html><html lang="{lang}" dir="{direction}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)} · {esc(brand.name(lang))}</title>{styles}
<script>try{{if(localStorage.getItem('osos.theme')==='dark')document.documentElement.dataset.theme='dark'}}catch(e){{}}</script>
</head><body class="rp-page"><main id="main" class="rp" data-pagefind-body>{contents}</main></body></html>''')


def inline(text):
    """Escape first, then apply a small safe subset: code, bold, italic, links and citations."""
    keep = []

    def hold(html):
        keep.append(html)
        return f'\x00{len(keep)-1}\x00'

    text = esc(text, quote=False)
    text = re.sub(r'`([^`]+)`', lambda m: hold('<code>' + m.group(1) + '</code>'), text)

    def url(m):
        raw = m.group(0)
        tail = re.search(r'[.,;:]+$', raw)
        tail = tail.group(0) if tail else ''
        raw = raw[:len(raw) - len(tail)]
        return hold(f'<a href="{raw}">{raw}</a>') + tail
    text = re.sub(r'https?://[^\s<>)]+', url, text)
    text = re.sub(r'\*\*([^*]+)\*\*', r'<strong>\1</strong>', text)
    text = re.sub(r'(?<![*\w])\*([^*\n]+)\*(?!\*)', r'<em>\1</em>', text)

    def cite(m):
        nums = re.sub(r'\d+', lambda n: f'<a href="#ref-{n.group(0)}">{n.group(0)}</a>', m.group(1))
        return '[' + nums + m.group(2) + ']'
    text = re.sub(r'\[(\d+(?:, ?\d+)*)([^\]\[]*)\]', cite, text)
    return re.sub('\x00(\\d+)\x00', lambda m: keep[int(m.group(1))], text)


def evidence_guide(article, guide, lang):
    """Resolve the guide against this edition, including the citation in each passage."""
    fa = lang == 'fa'
    base = notes.PAPER if fa else ''
    paragraphs = re.findall(r'<p id="(p-[a-z0-9-]+)">(.*?)</p>', article, re.S)
    refs = dict(re.findall(r'<p class="rp-ref" id="(ref-\d+)">(.*?)</p>', article, re.S))

    def passage(row):
        hits = [(key, body) for key, body in paragraphs if esc(row['passage'], quote=False) in body]
        if len(hits) != 1 or article.count(f'id="{hits[0][0]}"') != 1:
            raise ValueError(f'Check the plain summary passage for {row["passage"]}')
        return hits[0]

    rows = []
    for row in guide['claims']:
        key, body = passage(row)
        cited = set(re.findall(r'href="#(ref-\d+)"', body))
        matches = [ref for ref in cited if esc(row['source'], quote=False) in refs.get(ref, '')]
        if len(matches) != 1 or article.count(f'id="{matches[0]}"') != 1:
            raise ValueError(f'Check the plain summary source for {row["source"]}')
        claim = esc(row[lang])
        label = 'متن مقاله' if fa else 'Read passage'
        target = f'<a href="{base}#{key}" aria-describedby="claim-{key}">{label}</a>'
        source = link(base + '#' + matches[0], row['label'])
        rows.append(f'<li><span id="claim-{key}">{claim}</span>'
                    f'<div>{target} <bdi dir="ltr">{source}</bdi></div></li>')
    limits = guide['limits']
    key, _ = passage(limits)
    sure = link(base + '#' + key, 'چقدر مطمئنیم؟' if fa else 'How sure?')
    title = 'خلاصه و شواهد (پیوندها به انگلیسی)' if fa else 'What the evidence shows'
    return (f'<aside class="ds rp-evidence" aria-label="{title}"><strong>{title}</strong>'
            f'<ol>{"".join(rows)}</ol><p>{sure} {esc(limits[lang])}</p></aside>')


def paragraph_actions(article, url):
    if url != notes.PAPER:
        return article
    words = CONTRIBUTE['en']['forms']['note']['h']
    kinds = live_kinds()
    attributes = ""
    pilot = error_pilot()
    paused = False
    if pilot:
        settings = notes.settings(None)
        until = settings.get('paused_until')
        paused = (not notes.promise(settings) or "error" in notes.meter.pauses(settings)
                  or bool(until and date.fromisoformat(str(until)) > date.today()))
        kinds = kinds - {"error"} if paused else kinds | {"error"}
        labels = CONTRIBUTE["en"]["forms"]["note"]
        attributes = f' data-fix="{esc(labels["fixed"])}" data-thanks="{esc(labels["thanks"])}" data-reader="{esc(labels["reader"])}"'
    actions_here = ('error', 'wording', 'source')
    door = CONTRIBUTE['en']['door']
    # The question form only accepts Farsi. Keep English readers on the guide.
    other = {key: door['tiles'][tile]['rows'][key] for key, tile in
             (('ask', 'questions'), ('problem', 'bring'))}
    closed = CONTRIBUTE['en']['door']['chip']['off']
    public = any(key in kinds and not (key == 'error' and pilot) for key in actions_here)
    state = READING['note_state'].format(state=closed)
    if public:
        state = READING['reader']
    elif pilot:
        state = READING['paused' if paused else 'member']
    hint = '' if public or pilot else f'<p>{esc(READING["guide"])}</p>'
    ordinal = 0
    ids = Counter(re.findall(r'\bid="(p-[a-z0-9-]+)"', article))

    def actions(match):
        nonlocal ordinal
        # Match the released paragraph rules in error_pilot.release. The server
        # still verifies the version and exact passage when the report is sent.
        quote = unescape(re.sub('<[^>]+>', '', match[2])).strip()
        if (ids[match[1]] != 1 or not re.fullmatch(r'p-[a-z0-9-]{1,140}-[1-9][0-9]{0,5}', match[1])
                or not 0 < len(quote) <= 12000):
            # The later workspace hook only adds copy links to bare manuscript paragraphs.
            return match[0].replace('<p id=', '<p class="rp-read-only" id=', 1)
        ordinal += 1
        place = url + '#' + match[1]
        marker = f'{attributes} id="report-{match[1]}"' if pilot else ''
        if pilot and not paused:
            marker += f' data-feedback="{ordinal}"'
        links = []
        for key in actions_here:
            label = words[key]
            if key == 'error' and pilot:
                label += ' · ' + READING['paused' if paused else 'members']
            elif key not in kinds:
                label += ' · ' + closed
            else:
                label += ' · ' + CONTRIBUTE['en']['door']['chip']['open']
            links.append(link(context('en', key, place, kinds, pilot=pilot), label))
        for key, label in other.items():
            links.append(link(context('en', key, place, ()), label + ' · ' + closed))
        name = READING['paragraph'].format(n=ordinal)
        cue = words['error'] if pilot and not paused else READING["contribute"]
        return (match[0] + f'<div class="rp-note" data-pagefind-ignore{marker}>'
                f'<details class="rp-options"><summary><span>{esc(cue)}</span>'
                f'<span class="rp-sr"> · {esc(name)}</span> <small data-granted="{esc(READING["access_open"])}">{esc(state)}</small>'
                f'<small class="rp-copy-cue">{esc(READING["propose"])}</small></summary>'
                f'<div class="rp-choices">{hint}{"".join(links)}</div></details></div>')
    return re.sub(r'<p id="(p-[a-z0-9-]+)">(.*?)</p>', actions, article, flags=re.S)


def slug_anchor(title):
    number = re.match(r'(\d+)\.', title)
    if number:
        return number.group(1)
    return re.sub('[^a-z0-9]+', '-', title.lower().split('. ')[0]).strip('-') or 'section'


def public_references(text):
    """Keep the attribution in prose without exposing the author's idea keys."""
    text = re.sub(r' recorded as I-\d+ in ', ' recorded in ', text)
    text = re.sub(r'\(record I-\d+ in ', '(in ', text)
    text = re.sub(r'\(record I-\d+\)', '(public decisions record)', text)
    text = re.sub(r' \((?:ideas )?I-\d+(?:(?:, | to )I-\d+)*\)', '', text)
    return re.sub(r"(?<=author's idea) I-\d+\b", '', text)


def manuscript(text, displayed_draft=None, collect=None):
    """Restricted format for project papers. Every source paragraph is escaped."""
    body = public_references(text.split('\n---\n', 1)[-1])
    result = []
    anchor, paragraph = "intro", 0
    line = text.count('\n') - body.lstrip().count('\n') + 1
    for block in body.strip().split('\n\n'):
        first = line
        line += block.count('\n') + 2
        lines = block.split('\n')
        if block.startswith('# '):
            continue
        if block.startswith('## '):
            title = block[3:]
            anchor = slug_anchor(title)
            paragraph = 0
            result.append(f'<h2 id="s-{esc(anchor)}">{esc(title)}</h2>')
        elif block.startswith('### '):
            title = block[4:]
            number = re.match(r'(\d+)\.(\d+)', title)
            ident = f' id="s-{number.group(1)}-{number.group(2)}"' if number else ''
            result.append(f'<h3{ident}>{esc(title)}</h3>')
        elif block.startswith('```'):
            code = '\n'.join(l for l in lines if not l.startswith('```'))
            result.append('<pre>' + esc(code) + '</pre>')
        elif block.startswith('|'):
            rows = [[c.strip() for c in l.strip().strip('|').split('|')] for l in lines]
            rows = [r for r in rows if not all(re.fullmatch(r':?-+:?', c) for c in r)]
            head, rest = rows[0], rows[1:]
            result.append('<div class="rp-table"><table><thead><tr>' + ''.join(f'<th>{inline(c)}</th>' for c in head) +
                          '</tr></thead><tbody>' + ''.join('<tr>' + ''.join(f'<td>{inline(c)}</td>' for c in r) + '</tr>' for r in rest) +
                          '</tbody></table></div>')
        elif all(re.match(r'([-*]|\d+\.) ', l) for l in lines):
            tag = 'ol' if lines[0][0].isdigit() else 'ul'
            items = ''.join('<li>' + inline(re.sub(r'^([-*]|\d+\.) ', '', l)) + '</li>' for l in lines)
            result.append(f'<{tag}>{items}</{tag}>')
        elif block.startswith('> '):
            quote = '\n'.join(re.sub(r'^> ?', '', l) for l in lines)
            result.append('<blockquote>' + inline(quote).replace('\n\n', '<br><br>') + '</blockquote>')
        elif ref := re.match(r'\[(\d+)\] (.+)', block, re.S):
            num, rest = ref.groups()
            result.append(f'<p class="rp-ref" id="ref-{num}">[{num}] {inline(rest)}</p>')
        else:
            paragraph += 1
            if displayed_draft and anchor == "intro" and paragraph == 1:
                block = block.removeprefix(f"**{displayed_draft}** ").lstrip()
            result.append(f'<p id="p-{esc(anchor)}-{paragraph}">' + inline(block) + '</p>')
        if collect:
            collect(first, line - 2, result[-1])
    return '\n'.join(result)


def revision_list(source):
    filename = source.relative_to(ROOT).as_posix()
    log = subprocess.check_output(['git', 'log', '--extended-regexp', '--invert-grep', '--grep=^Change: (request|comment|suggest|marks|raise|discuss|withdraw|copy)', '--format=%H %as', '--', filename],
                                  cwd=ROOT, text=True)
    rows = []
    for line in log.splitlines():
        commit, date = line.split()
        url = f'/git/osos/osos/src/commit/{commit}/{filename}'
        rows.append(f'<li>{date} · {link(url, "Read this version")} · {link("/git/osos/osos/commit/"+commit, "Compare changes")}</li>')
    return '<ol>' + ''.join(rows) + '</ol>' if rows else '<p>No earlier versions yet.</p>'


FORMATS = {
    'video': ('video/', 'Study video', 'ویدیوی پژوهش'),
    'background-video': ('video/', 'Background video', 'ویدیوی زمینه‌ای'),
    'plain': ('', 'Plain explanation', 'توضیح ساده'),
    'case': ('case/', 'Study walkthrough', 'پژوهش گام به گام'),
    'learn': ('learn/', 'Take the lesson', 'درس مرتبط'),
    'topic': ('wiki-', 'Background topic', 'موضوع مرتبط در ویکی'),
    'method': ('', 'Research method', 'روش پژوهش'),
    'data': ('', 'Data and code guide', 'راهنمای داده‌ها و کد'),
}
FA_DRAFT = 'پیش‌نویس هوش مصنوعی، هنوز انسانی آن را بازبینی نکرده است'


pending = {}


def later_item(name, level, fa, slug=None):
    """One greyed, non-link item. The PDF is English only, so on Farsi pages it says so instead of 'coming later'."""
    note = 'در دست تهیه' if fa else 'coming later'
    attrs = f' data-slug="{esc(slug)}" data-pdf="{esc(name)}"' if slug else ''
    label = name if fa and name.startswith('پی‌دی‌اف') else f'{name}: {note}'
    return f'<li class="rp-later" data-levels="{level}"{attrs}><span>{esc(label)}</span></li>'


def label_for(p, fa):
    return p.get('draft_fa', FA_DRAFT) if fa else p.get('draft', DRAFT)


def draft_in_status(p):
    return label_for(p, False).rstrip('.') == p['status'].rstrip('.')


def review_label(provenance):
    reviewed = provenance.get('human_reviewed')
    state = 'checked' if reviewed is True else 'unchecked' if reviewed is False else 'unknown'
    ai = str(provenance.get('made_by', '')).startswith('AI:')
    return (READING['ai'] + ' · ' if ai else '') + READING[state]


def review_line(paper, provenance):
    """Keep author approval distinct from the manuscript's explicit review flag."""
    return (f'<details class="rp-review"><summary>{esc(review_label(provenance))}</summary>'
            f'<p>{esc(paper["status"])}</p></details>')


def participation_note(url):
    if url != notes.PAPER or os.getenv('OSOS_PAPER_RULES') != '1':
        return ''
    return (f'<p class="rp-meta" data-pagefind-ignore>{esc(READING["context"])} '
            f'{link("/en/contribute/#participation", READING["current"])}</p>')


def hub(dist, slug, p, lang, videos, allowed, article="", changes=False, back=""):
    fa = lang == 'fa'

    def tr(en, persian):
        return persian if fa else en

    reader = '' if fa else (
        f'<script defer src="/en/_app/paper.js" data-jump="{esc(READING["jump"])}" '
        f'data-sections="{esc(READING["contents"])}" data-progress="{esc(READING["progress"])}"></script>')
    other = tr('fa', 'en')
    twin = p['url'].replace('/en/', f'/{other}/')
    rows = []
    available, native = set(), set()

    def add(url, name, levels, english=False):
        rank = ('new' not in levels, fa and english)
        rows.append((rank, f'<li data-levels="{esc(levels)}">{link(url, name)}</li>'))

    text_url = p['url']+'#reading' if fa else '#reading'
    read_url = '#paper-summary' if fa and 'source' in p else '#reading'
    read_label = tr('Read', 'خلاصهٔ فارسی' if 'source' in p else 'خواندن متن فارسی')
    text_label = tr('Academic text', 'متن مقاله (به انگلیسی)')
    accepted = ''
    if changes:
        route = p['url'].replace('/en/', f'/{lang}/') + 'changes/'
        accepted = ' · ' + link(route, tr('Accepted changes', 'تغییرهای پذیرفته‌شده'))
    sections = [('errors', 'Errors', 'خطاها'), ('questions', 'Questions', 'پرسش‌ها'),
                ('changes', 'Changes', 'تغییرها'), ('results', 'Results', 'نتیجه‌ها'),
                ('discussion', 'Discussion', 'گفت‌وگو')]
    entry = CONTRIBUTE[lang]
    improve = '/fa/contribute/#plain' if fa else f'/en/contribute/?paper={esc(slug)}#paper'
    report = esc(context('en', 'error', p['url'])) if slug == 'open-science-civic-tech' else improve
    activity = ''.join(f'<a data-tab="results" href="/{lang}/papers/{esc(slug)}/results/">{tr(en, label)}</a>'
                       if key == 'results' and slug != 'wlf-propaganda' else
                       f'<a data-tab="{key}" href="/{lang}/papers/{esc(slug)}/{key}/">{tr(en, label)}</a>'
                       if key == 'questions' else
                       f'<a data-tab="{key}" href="{report if key == 'errors' else improve}">{tr(en, label)} <small>{esc(entry["empty_tab"])}</small></a>'
                       if key in ('errors', 'changes') else
                       f'<a data-tab="{key}" aria-disabled="true">{tr(en, label)}</a>'
                       for key, en, label in sections)
    pdf = tr('PDF', 'پی‌دی‌اف (به انگلیسی)')
    feed = f'data-slug="{esc(slug)}"' if slug != 'wlf-propaganda' else ''
    follow = '' if not feed else f'''<details class="rp-follow"><summary>{tr('Follow','دنبال کردن')}</summary>
<p>{tr('Add a feed link to your feed reader to get updates without an account or email.', 'پیوند خوراک را به خوراک‌خوان خود اضافه کنید تا بدون حساب کاربری یا ایمیل از تازه‌ها باخبر شوید.')}</p>
<a type="application/atom+xml" href="/{lang}/feeds/{esc(slug)}.atom">{tr('This paper','این مقاله')} ({tr('Atom','اتم')})</a> ·
<a type="application/atom+xml" href="/{lang}/feeds/site.atom">{tr(f'All {esc(brand.EN)} news', f'اخبار {esc(brand.FA)}')} ({tr('Atom','اتم')})</a></details>'''
    add(text_url, text_label, 'expert')
    for artifact in p.get('artifacts', []):
        kind, key = artifact['kind'], artifact['id']
        prefix, en, persian = FORMATS[kind]
        if not re.fullmatch('[a-z0-9-]+', key):
            raise ValueError(key)
        for edition in dict.fromkeys([lang, 'en']):
            url = f'/{edition}/{prefix}{key}/'
            if edition not in artifact['languages'] or not path(dist, url).is_file():
                continue
            label = tr(en, persian)
            if prefix == 'video/':
                record = videos[key]
                if record['level'] != 'layman' or record['stems'].get(edition) not in allowed:
                    continue
                title = record['title']
                if fa and edition == 'fa':
                    title = f'{brand.FA} چیست و چرا؟' if key == 'osos-pilot-layman' else title
                label += ' · ' + title
            levels = artifact['levels']
            if not levels or not set(levels) <= {'new', 'background', 'expert'}:
                raise ValueError(f'Invalid audience for {key}')
            add(url, label, ' '.join(levels), edition == 'en')
            available.add(kind)
            if edition == lang:
                native.add(kind)
            break

    add('#research-questions', tr('Research questions', 'پرسش‌های پژوهش'), 'background', True)
    project = p['project'].replace('/en/', f'/{lang}/')
    if not path(dist, project).is_file():
        project = p['project']
    add(project, tr('Project', 'پروژه'), '', project.startswith('/en/'))
    if 'data' not in available and slug != 'wlf-propaganda':
        add(p['code_url'], tr('Code', 'کد'), 'expert', True)
    if not fa and paper_reports.review_open(slug):
        add("/account/#reviews", paper_reports.words()["sheet"], "expert")
    if p.get('history'):
        add(p['history'], tr('Revision history', 'تاریخچهٔ تغییرها'), 'expert', True)

    if not fa and 'plain' not in native and 'id="s-lay-summary"' in article:
        add('#s-lay-summary', 'Plain summary', 'new')
        native.add('plain')

    later = []
    # Only the plain summary, the wiki-style description and the video are written in Farsi.
    slots = [(('plain', 'case'), tr('Plain summary', 'خلاصهٔ ساده'), 'new', native),
             (('topic',), tr('Wiki-style description', 'توضیح ویکی‌گونه'), 'background', native),
             (('video', 'background-video'), tr('Video', 'ویدیو'), 'new', native),
             (('data',), tr('Study dataset', 'داده‌های پژوهش'), 'expert', available)]
    for kinds, name, level, have in slots:
        if not have & set(kinds):
            later.append((name, level))
    for name, level in later:
        rows.append(((level != 'new', True), later_item(name, level, fa)))
    pdf_item = later_item(pdf, 'expert', fa, slug if 'source' in p else None)
    pending[(slug, lang)] = [pdf_item] + [later_item(n, l, fa) for n, l in later]
    note = tr('Some links and raw data are omitted for privacy.',
              'برای حفظ حریم خصوصی برخی پیوندها و داده‌های خام نمایش داده نمی‌شوند.') if slug == 'wlf-propaganda' else ''
    rows.sort(key=lambda item: item[0])
    draft = ''
    if fa or 'source' not in p or not draft_in_status(p):
        draft = f'<br><small>{esc(label_for(p, fa))}</small>'
    notice = 'برخی پیوندها به مطالب انگلیسی می‌رسند و بعضی صفحه‌ها فقط تا حدی ترجمه شده‌اند.' if fa else ''
    twin_link = f'<a hreflang="{other}" lang="{other}" href="{esc(twin)}">{tr("فارسی","English")}</a>'
    chooser = f'''<label hidden>{tr('Show first for','اولویت نمایش برای')}
<select><option value="new">{tr('New to the subject','تازه‌کار')}</option>
<option value="background">{tr('Some background','آشنا با موضوع')}</option>
<option value="expert">{tr('Expert','متخصص')}</option></select></label>
<ul>{''.join(row for _, row in rows)}</ul>'''
    if not fa and p['url'] == notes.PAPER:
        # The versions hook fills the static slot only once the numbered files exist.
        headings = re.findall(r'<h2 id="(s-[a-z0-9-]+)">(.*?)</h2>', article)
        contents = ''.join(f'<li><a href="#{key}">{text}</a></li>' for key, text in headings)
        lay = link('#s-lay-summary', READING['lay_summary']) if 's-lay-summary' in dict(headings) else ''
        short = '<a class="rp-shortcut" href="#s-lay-summary">In short</a>' if lay else ''
        target = '#s-abstract' if 'id="s-abstract"' in article else '#reading'
        return f'''<section class="rp-hub" lang="en" dir="ltr">
<link rel="stylesheet" href="/en/_app/paper-versions.css">
<div id="paper-summary"><p class="rp-abstract" id="p-summary-1"><strong>{esc(READING['claims'])}</strong> {esc(READING['claim'])}</p>{short}</div>
<div id="paper-bar" data-paper="{esc(slug)}"><a class="rp-contribute" href="{improve}">{esc(READING['access'])}</a></div>
<details class="rp-about"><summary>{esc(READING['about'])}</summary>
{back}
<nav class="rp-work" {feed} aria-label="Paper">
<a data-tab="read" aria-current="page" href="{target}">{esc(READING['read'])}</a>
{lay}
<details class="rp-activity"><summary>{esc(READING['activity'])}</summary>
<div>{activity}<a data-tab="versions" href="#paper-versions">{esc(READING['editions'])}</a></div></details>
</nav>
<div id="paper-versions"><span data-pdf="{pdf}">{esc(READING['untagged'])}</span></div>
<p class="rp-editions">{esc(READING['citation_help'])}</p>
<div class="rp-explore">
<details class="rp-more"><summary>{esc(READING['formats'])}</summary>
{chooser}</details>
{follow}{twin_link}{accepted.removeprefix(' · ')}</div>
{participation_note(p['url'])}
<p>{esc(p['summary'])}</p>
<!--paper-context-->
</details>
</section>{reader}
<nav class="read-strip" aria-label="{esc(READING['contents'])}">
<details class="rp-contents"><summary>{esc(READING['contents'])}</summary><ol>{contents}</ol></details>
<progress hidden max="100" aria-label="{esc(READING['progress'])}"></progress></nav>
<script defer src="/en/_app/papers.js"></script>'''
    return f'''<div id="paper-bar" data-paper="{esc(slug)}"><a class="rp-contribute" href="{improve}">{esc(entry['entry']['paper_bar'])}</a></div>
<section class="rp-hub" lang="{lang}" dir="{tr('ltr','rtl')}">
<link rel="stylesheet" href="/en/_app/paper-versions.css">
<nav class="rp-work" {feed} aria-label="{tr('Paper','مقاله')}">
<a data-tab="read" aria-current="page" href="{read_url}">{read_label}</a>
{activity}
<a data-tab="versions" href="#paper-versions">{tr('Versions','نسخه‌ها')}</a>
</nav>
<div id="paper-versions">
<span data-pdf="{pdf}">{pdf}{tr(': coming later','، در دست تهیه')}</span></div>
{twin_link} · {link(text_url, text_label)}{accepted}{draft}
<!-- citation -->
{follow}
<div id="paper-summary"><p class="rp-links" id="p-summary-1"><strong>{tr(READING['claims'],'خلاصه')}</strong><br>{esc(p[tr('summary','summary_fa')])}</p></div>
{notice}
<details class="rp-more"><summary>{tr('More ways to explore this paper','راه‌های دیگر برای آشنایی با مقاله')}</summary>
{chooser}
<p class="rp-meta">{note}</p></details></section>{reader}
<script defer src="/en/_app/papers.js"></script>'''


def paper_card(slug, paper, lang, summary_link='', review=''):
    fa = lang == 'fa'
    url = paper['url'].replace('/en/', f'/{lang}/')
    title = paper['title_fa' if fa else 'title']
    summary = paper['summary_fa' if fa else 'summary']
    count = len(paper['questions'])
    if fa:
        number = str(count).translate(str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹'))
        related = f'{number} پرسش پژوهشی (به انگلیسی)'
        status = esc(label_for(paper, True))
        version = 'هنوز نسخهٔ ثابتی برای ارجاع ندارد'
    else:
        related = f'{count} research question' + ('s' if count != 1 else '')
        status = esc(paper['type']) + ' · ' + esc(paper['status'])
        if not draft_in_status(paper):
            status += ' · ' + esc(label_for(paper, False))
        version = READING['untagged']
    actions = [link(url + '#research-questions', related)] if count else []
    if not fa:
        actions.append(link(paper['project'], 'Project'))
        if review:
            status = esc(paper['type'])
        return (f'<section class="rp-row"><h2>{link(url, title)}</h2>'
                f'<p class="rp-meta">{status}</p>{review}<p class="rp-abstract">{esc(summary)}</p>'
                f'<a class="rp-draft" href="{esc(url)}" aria-label="{esc(READING["read_draft"])} — {esc(title)}">'
                f'{esc(READING["read_draft"])}</a>'
                f'<p class="rp-version" data-version-for="{esc(slug)}">{esc(version)}</p>'
                f'<details><summary>{esc(READING["more"])}</summary>'
                f'<div class="rp-note">{"".join(actions)}</div></details></section>')
    # The later versions hook fills this slot only after producing the tagged pages.
    return (f'<section class="rp-row"><h2>{link(url, title)}</h2>'
            f'<p class="rp-meta">{status}</p>'
            f'<p class="rp-version" data-version-for="{esc(slug)}">{version}</p>'
            f'<div class="rp-note">{"".join(actions)}</div>'
            f'<details><summary>{"خلاصه" if fa else "Summary"}</summary><p>{esc(summary)}</p>'
            f'{summary_link}<ul class="rp-pending">{"".join(pending[slug, lang])}</ul></details></section>')


def reading_anchors(html):
    """Add link targets after the MyST history matcher has paired both editions."""
    def article(match):
        position = 0

        def mark(tag):
            nonlocal position
            position += 1
            if re.search(r'\sid=', tag[0]):
                return tag[0]
            return f'<p id="p-reading-{position}"' + tag[0][2:]

        return re.sub(r'<p\b[^>]*>', mark, match[0])

    return re.sub(r'<article\b[^>]* id="reading"[^>]*>.*?</article>', article, html, flags=re.S)


def build(dist):
    videos = {v['id']: v for v in read(ROOT/'site/projects/video-explanations/videos.yml')['videos']}
    allowed = set((ROOT/'video/publish.txt').read_text().splitlines())
    shutil.copyfile(ROOT/'shell/papers.js', dist/'en/_app/papers.js')
    projects = {p['slug']: p for p in read(ROOT/'site/map/graph.yml')['projects']}
    records = {p.parent.name: read(p) for p in sorted((ROOT/'site/projects').glob('*/paper.yml'))}
    existing = read(ROOT/'site/map/papers.yml')
    if records.keys() & existing.keys():
        raise ValueError('Each project must have one canonical paper view')
    records.update(existing)
    questions = {}
    doors_file = dist/'api/doors.json'
    doors = json.loads(doors_file.read_text())
    doors['search'] = [r for r in doors['search'] if r['k'] not in ('paper', 'research-question')]
    shutil.copyfile(ROOT/'shell/papers.css', dist/'en/_app/papers.css')
    # The shared bar already supplies ds.css. Keep chapter controls off the index.
    (dist/'en/_app/paper-reading.css').write_text('\n'.join(
        (ROOT/'shell'/name).read_text() for name in ('papers.css', 'paper.css')))
    for slug, paper in records.items():
        project = projects[slug]
        if slug == 'wlf-propaganda' and (
                paper['status'] != 'Paper under revision' or
                {'history', 'git', 'date', 'pdf', 'source'} & paper.keys()):
            raise ValueError('Withhold protected paper details')
        if project.get('blind'):
            raise ValueError('Withhold identity and history for blind projects')
        paper.setdefault('title', project['title'])
        paper.setdefault('url', f'/en/papers/{slug}/')
        paper['project'] = f'/en/projects/{slug}/'
        for item in paper['questions']:
            key = item['slug']
            q = questions.setdefault(key, dict(papers=[], url=f'/en/questions/research/{key}/'))
            if 'title' in item:
                if q.get('title', item['title']) != item['title']:
                    raise ValueError(f'Conflicting titles for {key}')
                q['title'] = item['title']
            q['papers'].append((slug, item))

    insert(path(dist, '/en/projects/'), tabs('/en/projects/'))
    cards, fa_cards = [], []
    for slug, p in records.items():
        url, title, project = p['url'], p['title'], p['project']
        related = [questions[item['slug']] for item in p['questions']]
        qlinks = ''.join('<li>'+link(q['url'], q['title'])+'</li>' for q in related)
        info = f'<p class="rp-meta">{esc(p["type"])} · {esc(p["status"])}</p>'
        if 'source' in p:
            directory = ROOT/'site/projects'/slug
            source = directory/p['source']
            base = '/git/osos/osos'
            folder = directory.relative_to(ROOT).as_posix()
            p['history'] = f'{base}/commits/branch/main/{folder}'
            p['code_url'] = url+p['code']
            p['git'] = f'{base}/src/branch/main/{folder}'
        fa_url = url.replace('/en/', '/fa/')
        fa_title = p['title_fa']
        doors['projects'][slug]['title_fa'] = fa_title
        summary_link = ''
        for artifact in p.get('artifacts', []):
            if artifact['kind'] == 'plain' and 'fa' in artifact['languages']:
                summary_url = f"/fa/{artifact['id']}/"
                if path(dist, summary_url).is_file():
                    summary_link = link(summary_url, 'خلاصهٔ ساده به فارسی')
                    break
        study = [('Project', project), ('Paper', url), ('Questions', url+'#research-questions'),
                 ('Data and code' if slug == 'wlf-propaganda' else 'Code', p['code_url'])]
        if p.get('history'):
            study.append(('History', p['history']))
        intro = nav(study, project, 'Study')
        prefix = tabs(None)
        fa_prefix = link('/fa/papers/', 'مقاله‌ها')
        back = ''
        article = history_assets = fa_reading = review = ''
        if 'source' in p:
            text = strip_marks(source.read_text())
            article = manuscript(text, displayed_draft=label_for(p, False))
            if url == notes.PAPER:
                from paper_versions import split_front
                head, _ = split_front(text)
                review = review_line(p, head.get('options', {}).get('provenance', {}))
                back = (f'<div class="rp-back">{link("/en/papers/", READING["papers"])}'
                        f'{link("/en/projects/", READING["projects"])}{link("/en/questions/", READING["questions"])}'
                        f'<p class="rp-type">{esc(p["type"])}</p></div>')
                prefix = info = ''
            if source.suffix.lower() in ('.md', '.markdown'):
                import paper_history
                history_assets = paper_history.build(ROOT, dist, source, p, url)
                if history_assets:
                    fa_reading = ('<details class="rp-more"><summary>متن انگلیسی با تاریخچهٔ هر بند</summary>'
                                  f'<article class="ph-reading" lang="en" dir="ltr">{article}</article></details>')
        elif slug != 'wlf-propaganda' and p.get('history'):
            # Existing MyST pages keep their own reader and translation.
            source = ROOT/'site/projects'/slug/(url.strip('/').split('/')[-1]+'.md')
            if source.is_file():
                import paper_history
                history_assets = paper_history.build(ROOT, dist, source, p, url, paper_history.myst_snapshot)
        en_hub = hub(dist, slug, p, 'en', videos, allowed, article, bool(history_assets), back)
        fa_hub = hub(dist, slug, p, 'fa', videos, allowed, changes=bool(history_assets))
        if url == notes.PAPER and 'id="s-lay-summary"' in article:
            guide = read(directory / 'in-short.yml')
            fa_hub += evidence_guide(article, guide, 'fa')
            heading = '<h2 id="s-lay-summary">Lay summary</h2>'
            article = article.replace(heading, heading + evidence_guide(article, guide, 'en'), 1)
        cards.append(paper_card(slug, p, 'en', review=review))
        fa_cards.append(paper_card(slug, p, 'fa', summary_link))
        related_html = (f'<details class="rp-links" id="research-questions"><summary>Research questions</summary>'
                        f'<ul>{qlinks}</ul></details>')
        fa_related = related_html.replace('Research questions','پرسش‌های پژوهش (به انگلیسی)').replace(
            '<ul>', '<ul lang="en" dir="ltr">')
        if 'source' in p:
            for item in p['questions']:
                if f'id="s-{item["section"]}"' not in article:
                    raise ValueError(f'Missing section for {item["slug"]}')
            article = paragraph_actions(article, url)
            if url == notes.PAPER:
                preface, heading, body = article.partition('<h2 id="s-abstract">')
                if heading and preface.strip():
                    article = (f'<details class="rp-preface"><summary>{esc(READING["notes"])}</summary>'
                               f'{preface}</details>{heading}{body}')
            assets = (link(url+p['source'], 'Manuscript')+' · '+link(p['git'],'Source files')+
                      ' · '+link('#revisions','Revisions'))
            page(dist, url, title, prefix+history_assets+f'<article class="rp-paper">{info}<h1>{esc(title)}</h1>'+
                 review+en_hub+f'<div id="reading" data-link="{esc(READING["link"])}" data-label="{esc(READING["permalink"])}">{article}</div>'+
                 related_html+f'<p class="rp-actions">{assets}</p></article>'
                 f'<section id="revisions"><h2>Revision history</h2>{revision_list(source)}</section>')
            page(dist, fa_url, fa_title, fa_prefix+f'<h1>{esc(fa_title)}</h1>'+fa_hub+fa_related+history_assets+fa_reading)
            for name in (p['source'], p['code']):
                target = path(dist, url).parent/name
                if name.endswith('.md'):
                    target.write_text(public_references(strip_marks((directory/name).read_text())), encoding='utf-8')
                else:
                    shutil.copyfile(directory/name, target)
            intro += f'<div class="rp-links"><strong>{link(url,"Read the academic paper")}</strong> · {link(p["git"],"Git source")} · {link(url+"#revisions","Revisions")}<p>{esc(p["summary"])}</p></div>'
            entry = doors['projects'][slug]
            for door in entry['doors']:
                if door['id'] in ('read', 'code', 'history'):
                    door.update(state='ok', url={'read':url,'code':p['git'],'history':p['history']}[door['id']])
                    door.pop('reason', None)
            doors['index'][url] = slug
            flat = '/en/'+source.stem+'/'
            if path(dist,flat).exists():
                path(dist,flat).write_text(f'<!doctype html><meta charset="utf-8"><meta http-equiv="refresh" content="0;url={esc(url)}"><title>{esc(title)}</title>'+link(url,title))
        else:
            insert(path(dist,url), prefix+history_assets+en_hub+related_html)
            insert(path(dist,fa_url), fa_prefix+history_assets+fa_hub+fa_related)
            if history_assets:
                paper_history.annotate_myst(dist, url, source)
            if url == '/en/osos-paper/':
                target = path(dist, url)
                target.write_text(reading_anchors(target.read_text()))
        # Current project homes already link the reader, questions and repository.
        # Keep the older navigation for archived shells and standalone reader builds.
        home = path(dist, project)
        if 'class="project-summary"' in home.read_text():
            extras = [('Data and code' if slug == 'wlf-propaganda' else 'Code', p['code_url'])]
            if 'source' in p:
                extras.append(('Revisions', url+'#revisions'))
            intro = nav(extras, project, 'Study')
        insert(home, intro)
        doors['search'].append(dict(k='paper', t=title, x=p['summary'], u=url, p=slug, d='read'))

    for lang, title, rows in (('en', 'Papers', cards), ('fa', 'مقاله‌ها', fa_cards)):
        fa = lang == 'fa'
        other = link('/en/papers/', 'English') if fa else link('/fa/papers/', 'فارسی')
        questions_link = link(f'/{lang}/questions/', 'پرسش‌ها' if fa else 'Questions')
        intro = '' if fa else f'<p>{esc(READING["browse"])}</p>'
        page(dist, f'/{lang}/papers/', title,
             f'<div class="rp-index"><h1>{title}</h1>' + research_tabs(lang, 'papers') + intro +
             '<script defer src="/en/_app/papers.js"></script>' + ''.join(rows) +
             '<p>' + questions_link + ' · ' + other + '</p></div>')
    listing = []
    for q in questions.values():
        url, title = q['url'], q['title']
        own = {label_for(records[s_], False) for s_, _ in q['papers']} - {DRAFT}
        listing.append(f'<li>{link(url,title)}' + (f' <small>({esc("; ".join(sorted(own)))})</small>' if own else '') + '</li>')
        answers = []
        experiment = ''
        for slug, item in q['papers']:
            p = records[slug]
            target = p['url'] + (f'#s-{item["section"]}' if 'section' in item else '')
            if item['slug'] == 'testing-revisions' and item.get('open'):
                experiment = '<p class="rp-experiment">'+link(target, READING['experiment'])+'</p>'
            label = 'Open question' if item.get('open') else p['type']
            summary_url = p['url'].replace('/en/', '/fa/') + '#paper-summary'
            answers.append(f'<section class="rp-row"><p class="rp-meta">{esc(label)}</p>'
                           f'<h2>{link(target,p["title"])}</h2><p>{esc(item["answer"])}</p>'
                           f'<p>{link(target,"Read the paper")} · {link(p["project"],"View project")}</p>'
                           f'<a lang="fa" dir="rtl" hreflang="fa" href="{esc(summary_url)}">'
                           f'خلاصهٔ فارسی مقالهٔ «{esc(p["title_fa"])}»</a></section>')
            doors['search'].append(dict(k='research-question', t=title, x=p['title'], u=url, p=slug, d='read'))
        labels = list(dict.fromkeys(label_for(records[s_], False) for s_, _ in q['papers']))
        back = (f'<span class="item-back"><a href="/en/questions/" data-return="{esc(READING["back_results"])}" '
                'aria-current="page">Questions</a></span>')
        page(dist, url, title, '<nav class="rp-tabs" aria-label="Research">'
             +link('/en/projects/','Projects')+back+'</nav>'+
             f'<p class="rp-meta">Research question · {esc(" / ".join(labels))}</p><h1>{esc(title)}</h1>'
             +experiment+''.join(answers)+'<div id="question-tools"></div>')
        if len(q['papers']) == 1:
            doors['index'][url] = q['papers'][0][0]
    insert(path(dist, '/en/questions/'), tabs('/en/questions/')+
           f'<section class="rp-links"><h2>Research questions</h2><p>Each question carries the label of the paper it comes from. Other questions: {DRAFT}.</p><ul>'+''.join(listing)+'</ul></section>')
    doors_file.write_text(json.dumps(doors, ensure_ascii=False))
    (dist/'api/papers.json').write_text(json.dumps(dict(papers=records,questions=questions),ensure_ascii=False,indent=2))
    print(f'{len(records)} papers · {len(questions)} questions')


if __name__ == '__main__':
    build(Path(sys.argv[1]))
