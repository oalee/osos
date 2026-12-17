"""Generate bilingual research views from project sources after the project and reader builds."""
from html import escape as esc
from pathlib import Path
import json
import re
import shutil
import subprocess
import sys

import yaml

ROOT = Path(__file__).resolve().parents[1]
CSS = '<link rel="stylesheet" href="/en/_app/papers.css">'
START, END = '<!-- research:start -->', '<!-- research:end -->'
DRAFT = 'AI draft, not reviewed by a person'


def read(path):
    return yaml.safe_load(path.read_text(encoding='utf-8'))


def link(url, label, active=False):
    current = ' aria-current="page"' if active else ''
    return f'<a href="{esc(url)}"{current}>{esc(label)}</a>'


def nav(entries, active, label):
    links = ''.join(link(url, name, url == active) for name, url in entries)
    return f'<nav class="rp-tabs" aria-label="{label}">{links}</nav>'


def tabs(active):
    return nav([('Projects', '/en/projects/'), ('Papers', '/en/papers/'),
                ('Questions', '/en/questions/')], active, 'Research')


def path(dist, url):
    return dist / url.strip('/') / 'index.html'


def insert(file, contents):
    """Keep the original reader, Q&A and project content. Replace only this hook's block."""
    html = re.sub(START + '.*?' + END, '', file.read_text(), flags=re.S)
    if CSS not in html:
        html = html.replace('</head>', CSS + '</head>', 1)
    main = re.search(r'<main\b[^>]*>', html)
    if not main:
        raise ValueError(f'No main element in {file}')
    i = main.end()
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
    file.write_text(f'''<!doctype html><html lang="{lang}" dir="{direction}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)} · OSOS</title>{CSS}
<script>try{{if(localStorage.getItem('osos.theme')==='dark')document.documentElement.dataset.theme='dark'}}catch(e){{}}</script>
</head><body class="rp-page"><main id="main" class="rp" data-pagefind-body>{contents}</main></body></html>''')


def manuscript(text):
    """Restricted format for project papers. Every source paragraph is escaped."""
    body = text.split('\n---\n', 1)[-1]
    result = []
    anchor, paragraph = "intro", 0
    for block in body.strip().split('\n\n'):
        if block.startswith('# '):
            continue
        if block.startswith('## '):
            title = block[3:]
            anchor = title.split('.')[0] if title[0].isdigit() else title.lower()
            paragraph = 0
            result.append(f'<h2 id="s-{esc(anchor)}">{esc(title)}</h2>')
        elif block.startswith('### '):
            result.append('<h3>' + esc(block[4:]) + '</h3>')
        elif block.startswith('> '):
            result.append('<blockquote>' + esc(block[2:]).replace('\n>\n> ', '<br><br>') + '</blockquote>')
        elif ref := re.fullmatch(r'\[(\d+)\] (.+) (https://\S+)', block):
            num, name, url = ref.groups()
            result.append(f'<p class="rp-ref" id="ref-{num}">[{num}] {link(url, name)}</p>')
        else:
            paragraph += 1
            result.append(f'<p id="p-{esc(anchor)}-{paragraph}">' + re.sub(r'\[(\d+)\]', r'<a href="#ref-\1">[\1]</a>', esc(block)) + '</p>')
    return '\n'.join(result)


def revision_list(source):
    filename = source.relative_to(ROOT).as_posix()
    log = subprocess.check_output(['git', 'log', '--format=%H %as %s', '--', filename],
                                  cwd=ROOT, text=True)
    rows = []
    for line in log.splitlines():
        commit, date, summary = line.split(' ', 2)
        url = f'/git/osos/osos/src/commit/{commit}/{filename}'
        rows.append(f'<li>{date} · {link(url, summary)} · {link("/git/osos/osos/commit/"+commit, "Compare changes")}</li>')
    return '<ol>' + ''.join(rows) + '</ol>' if rows else '<p>Draft awaiting its first commit.</p>'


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


def hub(dist, slug, p, lang, videos, allowed):
    fa = lang == 'fa'

    def tr(en, persian):
        return persian if fa else en

    other = tr('fa', 'en')
    twin = p['url'].replace('/en/', f'/{other}/')
    rows = []
    available = set()

    def add(url, name, levels, english=False):
        if fa and english:
            name += ' (انگلیسی)'
        rank = ('new' not in levels, fa and english)
        rows.append((rank, f'<li data-levels="{esc(levels)}">{link(url, name)}</li>'))

    local_text = not (fa and 'source' in p)
    text_url = '#reading' if local_text else p['url']+'#reading'
    text_label = tr('Academic text', 'متن مقاله' if local_text else 'متن مقاله (انگلیسی)')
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
                    title = 'اوسوس چیست و چرا؟' if key == 'osos-pilot-layman' else title
                label += ' · ' + title
            levels = artifact['levels']
            if not levels or not set(levels) <= {'new', 'background', 'expert'}:
                raise ValueError(f'Invalid audience for {key}')
            add(url, label, ' '.join(levels), edition == 'en')
            if edition == lang:
                available.add(kind)
            break

    add('#research-questions', tr('Research questions', 'پرسش‌های پژوهش'), 'background', True)
    project = p['project'].replace('/en/', f'/{lang}/')
    if not path(dist, project).is_file():
        project = p['project']
    add(project, tr('Project', 'پروژه'), '', project.startswith('/en/'))
    if 'data' not in available and slug != 'wlf-propaganda':
        add(p['code_url'], tr('Code', 'کد'), 'expert', True)
    if p.get('history'):
        add(p['history'], tr('Git history', 'تاریخچهٔ گیت'), 'expert', True)

    gaps = [tr('PDF', 'پی‌دی‌اف'), tr('plain and technical paper wiki', 'ویکی ساده و تخصصی مقاله'),
            tr('linked ideas and people', 'ایده‌ها و افراد مرتبط'),
            tr('reviews, errors and change requests', 'داوری‌ها، خطاها و درخواست‌های تغییر')]
    if 'video' not in available:
        gaps.append(tr('study video', 'ویدیوی فارسی پژوهش'))
    if 'data' not in available:
        gaps.append(tr('study dataset', 'داده‌های پژوهش'))
    if not local_text:
        gaps.append('متن فارسی مقاله')
    if slug == 'wlf-propaganda':
        gaps.append(tr('Git links and raw data omitted here for privacy',
                       'برای حفظ حریم خصوصی پیوند گیت و داده‌های خام اینجا نمایش داده نمی‌شوند'))
    rows.sort(key=lambda item: item[0])
    notice = 'برخی صفحه‌ها فقط بخشی از متن را به فارسی دارند.' if fa else ''
    return f'''<div id="paper-bar" data-paper="{esc(slug)}"></div>
<section class="rp-hub" lang="{lang}" dir="{tr('ltr','rtl')}">
<a hreflang="{other}" lang="{other}" href="{esc(twin)}">{tr('فارسی','English')}</a> · {link(text_url, text_label)}<br><small>{tr(DRAFT, FA_DRAFT)}</small>
<p class="rp-links"><strong>{tr('In short','خلاصه')}</strong><br>{esc(p[tr('summary','summary_fa')])}</p>
{notice}
<label hidden>{tr('Show first for','اولویت نمایش برای')}
<select><option value="new">{tr('New to the subject','تازه‌کار')}</option>
<option value="background">{tr('Some background','آشنا با موضوع')}</option>
<option value="expert">{tr('Expert','متخصص')}</option></select></label>
<ul>{''.join(row for _, row in rows)}</ul>
<details><summary>{tr('Unavailable here','در اینجا در دسترس نیست')}</summary>
{tr(', ', '، ').join(gaps)}</details></section>
<script defer src="/en/_app/papers.js"></script>'''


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
        cards.append(f'<section class="rp-row">{info}<h2>{link(url,title)}</h2><p>{esc(p["summary"])}</p>'
                     f'<p>{link(project,"Project")} · {link(url+"#research-questions","Related questions")}</p></section>')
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
        fa_cards.append(f'<section class="rp-row"><h2>{link(fa_url,fa_title)}</h2>'
                        f'<p>{esc(p["summary_fa"])}</p></section>')
        study = [('Project', project), ('Paper', url), ('Questions', url+'#research-questions'),
                 ('Data and code' if slug == 'wlf-propaganda' else 'Code', p['code_url'])]
        if p.get('history'):
            study.append(('History', p['history']))
        intro = nav(study, project, 'Study')
        prefix = tabs('/en/papers/')
        fa_prefix = nav([('مقاله‌ها','/fa/papers/')], '/fa/papers/', 'پژوهش')
        en_hub = hub(dist, slug, p, 'en', videos, allowed)
        fa_hub = hub(dist, slug, p, 'fa', videos, allowed)
        related_html = (f'<details class="rp-links" id="research-questions"><summary>Research questions</summary>'
                        f'<ul>{qlinks}</ul></details>')
        fa_related = related_html.replace('Research questions','پرسش‌های پژوهش (انگلیسی)').replace(
            '<ul>', '<ul lang="en" dir="ltr">')
        if 'source' in p:
            article = manuscript(source.read_text())
            for item in p['questions']:
                if f'id="s-{item["section"]}"' not in article:
                    raise ValueError(f'Missing section for {item["slug"]}')
            assets = (link(url+p['source'], 'Manuscript')+' · '+link(p['git'],'Git source')+
                      ' · '+link('#revisions','Revisions'))
            page(dist, url, title, prefix+f'<article>{info}<h1>{esc(title)}</h1>'+
                 en_hub+related_html+f'<div id="reading"><p class="rp-actions">{assets}</p>{article}</div></article>'
                 f'<section id="revisions"><h2>Revision history</h2>{revision_list(source)}</section>')
            page(dist, fa_url, fa_title, fa_prefix+f'<h1>{esc(fa_title)}</h1>'+fa_hub+fa_related)
            for name in (p['source'], p['code']):
                shutil.copyfile(directory/name, path(dist, url).parent/name)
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
            insert(path(dist,url), prefix+en_hub+related_html)
            insert(path(dist,fa_url), fa_prefix+fa_hub+fa_related)
        insert(path(dist, project), intro)
        doors['search'].append(dict(k='paper', t=title, x=p['summary'], u=url, p=slug, d='read'))

    page(dist, '/en/papers/', 'Papers', tabs('/en/papers/')+
         link('/fa/papers/', 'فارسی')+f'<p class="rp-meta">Research · {DRAFT}</p><h1>Papers</h1>'
         '<p>Read the academic text, trace its evidence or explore the project behind it.</p>'+''.join(cards))
    page(dist, '/fa/papers/', 'مقاله‌ها', nav([('پروژه‌ها','/fa/projects/'), ('مقاله‌ها','/fa/papers/'),
         ('پرسش‌ها','/fa/questions/'), ('English','/en/papers/')], '/fa/papers/', 'پژوهش')+
         f'<p class="rp-meta">{FA_DRAFT}</p><h1>مقاله‌ها</h1>'+''.join(fa_cards))
    listing = []
    for q in questions.values():
        url, title = q['url'], q['title']
        listing.append(f'<li>{link(url,title)}</li>')
        answers = []
        for slug, item in q['papers']:
            p = records[slug]
            target = p['url'] + (f'#s-{item["section"]}' if 'section' in item else '')
            label = 'Open question' if item.get('open') else p['type']
            answers.append(f'<section class="rp-row"><p class="rp-meta">{esc(label)}</p>'
                           f'<h2>{link(target,p["title"])}</h2><p>{esc(item["answer"])}</p>'
                           f'<p>{link(target,"Read the paper")} · {link(p["project"],"View project")}</p></section>')
            doors['search'].append(dict(k='research-question', t=title, x=p['title'], u=url, p=slug, d='read'))
        page(dist, url, title, tabs('/en/questions/')+
             f'<p class="rp-meta">Research question · {DRAFT}</p><h1>{esc(title)}</h1>'+''.join(answers))
        if len(q['papers']) == 1:
            doors['index'][url] = q['papers'][0][0]
    insert(path(dist, '/en/questions/'), tabs('/en/questions/')+
           f'<section class="rp-links"><h2>Research questions</h2><p>{DRAFT}</p><ul>'+''.join(listing)+'</ul></section>')
    doors_file.write_text(json.dumps(doors, ensure_ascii=False))
    (dist/'api/papers.json').write_text(json.dumps(dict(papers=records,questions=questions),ensure_ascii=False,indent=2))
    print(f'{len(records)} papers · {len(questions)} questions')


if __name__ == '__main__':
    build(Path(sys.argv[1]))
