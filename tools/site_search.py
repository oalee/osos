"""Build bounded search projections from final public HTML and public feeds only."""
from collections import defaultdict
from html import escape
import json
from pathlib import Path
import re
import sys
from urllib.parse import quote

from bs4 import BeautifulSoup

import items_index as items

BUDGET = 1024 * 1024  # uncompressed bytes per language
PAGES = set("""about about-osos ask code-of-conduct contribute contribute/code contribute/git contribute/rules contribute/tasks decisions faq finances goal
governance how-it-works idea-map projects provenance qa roadmap start-a-project
translations tree vision what-is-science what-is-open-source what-is-open-science
open-source-open-science osos-overview osos-method osos-explainer""".split())
ROUTE = re.compile(r'(?:wiki(?:-[a-z0-9-]+)?|(?:projects|people|papers|problems|questions|video|case|ideas|learn)'
                   r'(?:/[a-z0-9-]+)?|questions/research/[a-z0-9-]+|learn/(?:level|subject)/[a-z0-9-]+)')
BLOCKED = re.compile(r'(?:^|[-/])(?:private|raw|drafts?|wlf|preview|internal|unpublished|editor)(?:$|[-/])')
UNSAFE = re.compile(r'/(?:home|Users|tmp|var|mnt|root|srv|opt)/|file://|\b[A-Z]-\d+\b|\b[A-Z]{2,5}-\d{3,}\b'
                    r'|\b(?:site|docs|tools|editor|video/common)/|\.(?:md|ya?ml|py|json|txt|sh)\b')
DRAFT = re.compile(r'\bdraft(?:ed|s)?\b|پیش[\s‌]*نویس|بازبینی نشده', re.I)
MODEL = re.compile(r'\b(?:claude-[\w.-]+|(?:Codex )?GPT-[\d.]+)', re.I)


def public_file(root, path):
    return path.is_file() and path.resolve() == path and path.is_relative_to(root)


def clean(text):
    return ' '.join(text.split())


def page(path, url, lang):
    doc = BeautifulSoup(path.read_text(encoding='utf8'), 'html.parser')
    # Base.astro blocks external crawlers even on public reader articles.
    robots = doc.select_one('meta[name=robots][content*="noindex" i]')
    if robots and not (robots['content'] == 'noindex, nofollow' and doc.select_one('main[data-pagefind-body]')):
        return
    if doc.select_one('meta[http-equiv=refresh i], meta[name=draft][content=true i], '
                      'meta[name=visibility][content=private i], [data-visibility=private], '
                      'meta[name=status][content=draft i], meta[name=status][content=private i], '
                      '[data-status=draft], [data-status=private], [data-draft=true], '
                      'body[data-private], main[data-private]'):
        return
    main = doc.main or doc.article
    if doc.select_one('body.private, body.draft, main.private, main.draft, article.private, article.draft'):
        return
    if not main:
        return
    for node in main.select('.lg-more,.pagebar,.pager,.wplangs,script,style,template,noscript,nav,footer,form,button,svg,pre,code,'
                            '[hidden],[aria-hidden=true],[data-private],[data-search-ignore],'
                            '.private,.draft,[style*="display:none"],[style*="display: none"]'):
        node.decompose()
    if not main.h1:
        return
    title = clean(main.h1.get_text(' ', strip=True))
    if not title or UNSAFE.search(title):
        return
    words = clean(main.get_text(' ', strip=True))
    # Preserve the warning even when the page puts it after the searchable excerpt.
    label = ''
    if DRAFT.search(words) or main.select_one('.aidraft'):
        label = ('پیش‌نویس هوش مصنوعی، بازبینی انسانی نشده' if lang == 'fa'
                 else 'AI draft, not reviewed by a person')
        models = sorted(set(MODEL.findall(words)))
        if models:
            label += ' (' + ', '.join(models) + ')'
    for node in main.select('[data-pagefind-ignore]'):
        node.decompose()
    words = clean(main.get_text(' ', strip=True))
    if main.select_one('article#reading'):
        words = clean(main.select_one('article#reading').get_text(' ', strip=True))
    body = ' '.join(t for t in words.split() if not UNSAFE.search(t))
    row = dict(url=url, title=title, text=body[:1800], label=label)
    if url == f'/{lang}/how-it-works/' and (parts := main.select_one('section#parts')):
        words = clean(parts.get_text(' ', strip=True))
        row['design'] = dict(url=url + '#parts', label=label,
                             title='طراحی سامانه' if lang == 'fa' else 'System design',
                             text=' '.join(t for t in words.split() if not UNSAFE.search(t))[:1800])
    return row


def feed(root, name, key):
    path = root / 'api' / (name + '.json')
    if public_file(root, path):
        return json.loads(path.read_text(encoding='utf8'))[key]
    return []


def research_questions(root):
    """Use public translated previews, keeping the actual English answer URL."""
    source = root / 'api/items.json'
    if not public_file(root, source):
        return
    seen = set()
    for item in json.loads(source.read_text(encoding='utf8')):
        url = item.get('url', '')
        if (item.get('kind') != 'question' or item.get('origin') != 'paper'
                or not re.fullmatch(r'/en/questions/research/[a-z0-9-]+/', url)
                or BLOCKED.search(url) or url in seen or 'fa' in item.get('languages', [])
                or item.get('private') or item.get('draft') or item.get('public') is False
                or item.get('visibility', 'public') != 'public'
                or item.get('status') in ('private', 'draft', 'withdrawn')):
            continue
        path = root / url.strip('/') / 'index.html'
        if not public_file(root, path) or not (row := page(path, url, 'fa')):
            continue
        title = item.get('title_fa') or row['title']
        summary = item.get('summary_fa') or ''
        if UNSAFE.search(title + ' ' + summary):
            continue
        seen.add(url)
        row['aliases'] = row['title']
        row['title'] = title
        row['text'] = clean(summary + ' ' + row['text'])[:1800]
        row['label'] = ('پرسش پژوهشی به انگلیسی · ' + row['label']).rstrip(' ·')
        yield row


def records(root, lang):
    aliases = {}
    for person in feed(root, 'people-of-science', 'people'):
        if (person.get('private') or person.get('draft') or person.get('visibility', 'public') != 'public'
                or person.get('status') in ('private', 'draft', 'withdrawn')):
            continue
        names = list(person['name'].values()) + person.get('also', [])
        if person.get('id') == 'einstein':
            names.extend(['آلبرت انیشتین', 'آلبرت اینشتاین', 'آلبرت انیشتاین'])
        if person.get('id') == 'newton':
            names.extend(['اسحاق نیوتن', 'ایزاک نیوتن'])
        aliases[person['url'].get(lang)] = ' '.join(n for n in names if not UNSAFE.search(n))
    for path in sorted((root / lang).rglob('index.html')):
        route = path.parent.relative_to(root / lang).as_posix()
        if re.fullmatch(r'(ideas|questions|problems)/(browse|raise)', route):
            continue
        if route not in PAGES and not ROUTE.fullmatch(route):
            continue
        if BLOCKED.search(route) or not public_file(root, path):
            continue
        url = f'/{lang}/{route}/'
        row = page(path, url, lang)
        if row:
            if url in aliases:
                row['aliases'] = aliases[url]
            design = row.pop("design", None)
            yield row
            if design:
                yield design

    if lang == 'fa':
        yield from research_questions(root)

    # Explorer has one public English record per idea. Only use its public card.
    if public_file(root, root / 'api/items.json') or not public_file(root, root / 'explore/index.html'):
        return
    for node in feed(root, 'graph-views', 'nodes'):
        if (node.get('kind') != 'idea' or node.get('stage') not in ('proposed', 'underway', 'built')
                or not re.fullmatch(r'osos/I-\d+', node['id']) or node.get('private')
                or node.get('draft') or node.get('status') in ('private', 'draft', 'withdrawn')
                or node.get('visibility', 'public') != 'public'):
            continue
        title, text = node['title'], node['sentence']
        if UNSAFE.search(title + ' ' + text):
            continue
        yield dict(url='/explore/#/idea/' + quote(node['id'], safe=''), title=title, text=text,
                   label=('English · پیش‌نویس هوش مصنوعی، بازبینی انسانی نشده' if lang == 'fa'
                          else 'AI draft, not reviewed by a person'))


KINDS = {
    'ideas': ('Ideas', 'ایده‌ها'), 'questions': ('Questions', 'پرسش‌ها'),
    'problems': ('Problems', 'مسئله‌ها'), 'papers': ('Papers', 'مقاله‌ها'),
    'people': ('People', 'افراد'), 'projects': ('Projects', 'پروژه‌ها'),
    'learn': ('Learn', 'یادگیری'), 'video': ('Videos', 'ویدیوها'),
    'case': ('Cases', 'مطالعه‌های موردی'), 'pages': ('Pages', 'صفحه‌ها')
}


def results_page(root, lang, rows, projection):
    fa = lang == 'fa'
    title = 'نتایج جست‌وجو' if fa else 'Search results'
    hint = 'از جست‌وجوی مرورگر استفاده کنید.' if fa else 'Use Find in your browser to search these titles.'
    groups = defaultdict(list)
    for row in rows:
        url = row['url']
        route = url.split('/')[2]
        kind = 'learn' if route.startswith('wiki') else route if route in KINDS else 'pages'
        if url.startswith('/explore/'):
            kind = 'ideas'
        label = KINDS[kind][fa]
        if url in projection:
            markup = items.render_row(projection[url],lang)
            markup = markup.replace('<h2>',f'<small>{label}</small><h2>',1)
            if row['label']:
                markup = markup.replace('</h2>', '</h2><div class="item-meta">'+escape(row['label'])+'</div>',1)
        else:
            markup = (f'<li class="item-row"><span></span><div><small>{label}</small>'
                      f'<h2><a dir="auto" href="{escape(url)}">{escape(row["title"])}</a></h2>'
                      f'<p class="item-summary" dir="auto">{escape(row["text"][:150])}</p>'
                      f'<div class="item-meta">{escape(row["label"])}</div></div></li>')
        groups[kind].append(markup)
    body = (f'<h1>{title}</h1><input hidden type="search" id="all-query" maxlength="120" '
            f'aria-label="{items.label(lang,"Search")}" autocomplete="off" dir="auto">'
            '<nav class="item-tabs"></nav><p role="status" id="search-total"></p>'
            f'<noscript>{hint}</noscript><div id="all-results">')
    for kind, group in groups.items():
        body += (f'<section data-kind="{kind}"><h2>{KINDS[kind][fa]}</h2>'
                 f'<ol class="item-list">{"".join(group)}</ol></section>')
    body += '</div><nav class="item-pages"></nav><script defer src="/en/_app/results.js"></script>'
    mirror = '/en/search/' if fa else '/fa/search/'
    write_asset(root, f'{lang}/search/index.html', items.document(lang,title,body,mirror))


def write_asset(root, name, text):
    path = root/name
    if path.resolve() != path:
        raise ValueError('Refusing to write through a symlink')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf8')


def build(root, budget=BUDGET):
    root = root.resolve()
    source = root / 'api/items.json'
    public = json.loads(source.read_text()) if public_file(root, source) else []
    write_asset(root,'en/_app/results.js',(items.ROOT/'shell/results.js').read_text())
    for lang in ('en', 'fa'):
        output = root / lang / 'search.json'
        if output.resolve() != output:
            raise ValueError('Refusing to write through a symlink')
        projection = {items.href(r,lang):r for r in public
                      if r['kind'] in items.LISTS.values() and not r.get('private') and not r.get('draft')
                      and r.get('visibility','public') == 'public' and r.get('status') not in ('private','draft','withdrawn')
                      and not UNSAFE.search(items.local(r,'title',lang)+' '+items.local(r,'summary',lang))}
        rows = list(records(root, lang))
        # Keep the original URL when an English-only question has a translated title.
        if lang == 'fa':
            for url,r in projection.items():
                if not url.startswith('/en/') or BLOCKED.search(url) or not ROUTE.fullmatch(url[4:-1]):
                    continue
                path = root/url.strip('/')/'index.html'
                if public_file(root,path) and (row := page(path,url,'en')):
                    row.update(title=items.local(r,'title',lang), aliases=row['title'],
                               text=(items.local(r,'summary',lang)+' '+row['text'])[:1800],
                               label='به انگلیسی'+(' · پیش‌نویس هوش مصنوعی، بازبینی انسانی نشده' if row['label'] else ''))
                    rows.append(row)
        data = json.dumps(rows, ensure_ascii=False, separators=(',', ':')).encode()
        if not rows or len(data) > budget:
            raise ValueError(f'{lang} search index empty or exceeds budget ({len(data)} bytes)')
        output.write_bytes(data)
        results_page(root, lang, rows, projection)
        print(f'{lang} search: {len(rows)} results, {len(data)} bytes')


if __name__ == '__main__':
    build(Path(sys.argv[1]))
