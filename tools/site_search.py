"""Build bounded search projections from final public HTML and public feeds only."""
import brand
from collections import defaultdict
from html import escape
import json
from pathlib import Path
import re
import sys
from urllib.parse import quote

from bs4 import BeautifulSoup

import credit_labels
import items_index as items
import problems
import search_shards
import yaml
from say.request_guard import PRIVATE_DETAIL, public_record

BUDGET = 1024 * 1024  # uncompressed bytes per language
PAGES = set("""about about-osos ask code-of-conduct contribute contribute/code contribute/git contribute/rules contribute/tasks decisions faq finances goal
governance how-it-works idea-map projects provenance qa roadmap start-a-project
translations tree vision what-is-science what-is-open-source what-is-open-science
open-source-open-science osos-overview osos-method osos-explainer""".split())
ROUTE = re.compile(r'(?:wiki(?:-[a-z0-9-]+)?|(?:projects|people|papers|problems|questions|video|case|ideas|learn)'
                   r'(?:/[a-z0-9-]+)?|questions/research/[a-z0-9-]+|learn/(?:level|subject)/[a-z0-9-]+)')
BLOCKED = re.compile(r'(?:^|[-/])(?:private|raw|drafts?|wlf|preview|internal|unpublished|withdrawn|editor)(?:$|[-/])')
UNSAFE = re.compile('(?i:' + PRIVATE_DETAIL.pattern + r')|/(?:home|Users|tmp|var|mnt|root|srv|opt)/'
                    r'|\b[A-Z]-\d+\b|\b[A-Z]{2,5}-\d{3,}\b'
                    r'|\b(?:site|docs|tools|editor|video/common)/|\.(?:md|ya?ml|py|json|txt|sh)\b')
WITHHELD = ('[data-private], [hidden], .private, [data-search-ignore], [data-test-account], '
            '[data-status=held i], [data-status=hidden i], [data-visibility=held i], [data-visibility=hidden i]')
DRAFT = re.compile(r'\bdraft(?:ed|s)?\b|پیش[\s‌]*نویس|بازبینی نشده', re.I)
MODEL = re.compile(r'\b(?:claude-[\w.-]+|(?:Codex )?GPT-[\d.]+)', re.I)


def public_file(root, path):
    return path.is_file() and path.resolve() == path and path.is_relative_to(root)


def clean(text):
    return ' '.join(text.split())


TIMELINE = '/en/science-through-time/'
DECISION = re.compile(r'records/osos/D-[0-9]+')
LESSONS = {'what-is-science', 'what-is-open-source', 'what-is-open-science', 'open-source-open-science'}


def safe_text(node):
    return ' '.join(t for t in node.get_text(' ', strip=True).split() if not UNSAFE.search(t))


def page(path, url, lang):
    if url == '/en/about-osos/':
        return  # The old reader tour stays at its original URL.
    doc = BeautifulSoup(path.read_text(encoding='utf8'), 'html.parser')
    # Base.astro blocks external crawlers even on public reader articles.
    robots = doc.select_one('meta[name=robots][content*="noindex" i]')
    # Only the canonical generated timeline has this crawler directive and
    # list. Its build switch remains off by default. Never index design trials.
    timeline = url == TIMELINE and doc.select_one('main.tv-page .tv-list')
    if url == TIMELINE and not timeline:
        return
    if robots and not timeline and not (robots['content'] == 'noindex, nofollow' and doc.select_one('main[data-pagefind-body]')):
        return
    if doc.select_one('meta[http-equiv=refresh i], meta[name=draft][content=true i], '
                      'meta[name=visibility][content=private i], [data-visibility=private], '
                      'meta[name=status][content=draft i], meta[name=status][content=private i], '
                      '[data-status=withdrawn], meta[name=status][content=withdrawn i], [data-status=draft], [data-status=private], [data-draft=true], '
                      'meta[name=status][content=held i], meta[name=visibility][content=held i], '
                      'meta[name=status][content=hidden i], meta[name=visibility][content=hidden i]'):
        return
    main = doc.main or doc.article
    if not main or any(node.css.match(WITHHELD + ', .draft') for node in (main, *main.parents)):
        return
    decision = DECISION.fullmatch(url[4:-1])
    if decision:
        status = main.select_one('.recmeta .rbadge')
        if not status or not status.get_text(strip=True).lower().startswith('accepted'):
            return
        for node in main.select('.rid,.kind'):
            node.decompose()
    agent = url.startswith("/en/people/") and main.select_one("h1 .initial.ai") is not None
    for node in main.select(WITHHELD):
        node.decompose()
    provenance = ' '.join(node.get_text(' ', strip=True) for node in main.select('footer.prov')) if lang == 'en' else ''
    for node in main.select('.lg-more,.pagebar,.pager,.wplangs,script,style,template,noscript,nav,footer,form,button,svg,pre,code,'
                            '[aria-hidden=true],.draft,[style*="display:none"],[style*="display: none"]'):
        node.decompose()
    if not main.h1:
        return
    heading = main.select_one('h1 bdi') if url.startswith('/en/people/') else None
    if url == '/en/about/' and doc.title:
        heading = doc.title
    title = clean((heading or main.h1).get_text(' ', strip=True))
    if agent:
        title += " · AI agent"
    if not title or UNSAFE.search(title):
        return
    words = clean(main.get_text(' ', strip=True) + ' ' + provenance)
    # Preserve the warning even when the page puts it after the searchable excerpt.
    label = ''
    if timeline or DRAFT.search(words) or main.select_one('.aidraft'):
        label = ('پیش‌نویس هوش مصنوعی، بازبینی انسانی نشده' if lang == 'fa'
                 else 'AI draft, not reviewed by a person')
        models = sorted(set(MODEL.findall(words)))
        if models:
            label += ' (' + ', '.join(models) + ')'
    for node in main.select('[data-pagefind-ignore]'):
        node.decompose()
    if timeline:
        moments = []
        for moment in main.select('.tv-list li.tv-m[id]'):
            if not re.fullmatch('m-[a-z0-9-]+', moment['id']):
                continue
            who = moment.select_one('h4,h3')
            if who and (name := safe_text(who)):
                moments.append(dict(url=url+'#'+moment['id'], title=name, label=label,
                                    text=safe_text(moment), kind='timeline'))
        return dict(parts=moments)
    reading = main.select_one('article#reading')
    body = safe_text(reading or main)
    row = dict(url=url, title=title, text=body[:1800] if lang == 'fa' else body, label=label)
    if decision:
        row['kind'] = 'decisions'
    if lang == 'en' and (url == '/en/osos-paper/' or re.fullmatch('/en/papers/[a-z0-9-]+/', url)):
        parts = []
        for paragraph in main.select('p[id^="p-"]'):
            if paragraph['id'] == 'p-summary-1':
                # The summary belongs to the paper hit. Number the manuscript
                # from one, in agreement with the reader's paragraph controls.
                continue
            key = paragraph['id']
            if re.fullmatch('p-[a-z0-9-]+', key) and (text := safe_text(paragraph)):
                number = items.label(lang, 'Paragraph') + ' ' + str(len(parts)+1)
                parts.append(dict(url=url+'#'+key, title=title+' · '+number, text=text,
                                  label=label, kind='papers'))
                paragraph.decompose()
        row.update(kind='papers', parts=parts, text=safe_text(main))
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
                or not public_record(item)):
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


def records(root, lang, excluded=()):
    aliases = {}
    excluded = set(excluded)
    # A reused staging tree can retain an earlier profile page after delisting.
    for person in feed(root, 'people', 'people'):
        if not public_record(person) or person.get("former"):
            excluded.add(f'/{lang}/people/{person["id"]}/')
    excluded.update(f'/{lang}/people/{handle}/' for handle in credit_labels.test_identities())
    for person in feed(root, 'people-of-science', 'people'):
        if not public_record(person):
            excluded.add(person.get('url', {}).get(lang))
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
        extra = route == 'osos-paper' or (lang == 'en' and (
            route == 'science-through-time' or DECISION.fullmatch(route)))
        if not extra and route not in PAGES and not ROUTE.fullmatch(route):
            continue
        if BLOCKED.search(route) or not public_file(root, path):
            continue
        url = f'/{lang}/{route}/'
        if url in excluded:
            continue
        row = page(path, url, lang)
        if row:
            parts = row.pop('parts', ())
            if url == TIMELINE:
                yield from parts
                continue
            if url in aliases:
                row['aliases'] = aliases[url]
            design = row.pop("design", None)
            yield row
            yield from parts
            if design:
                yield design

    if lang == 'fa':
        yield from research_questions(root)

    # Explorer has one public English record per idea. Only use its public card.
    if public_file(root, root / 'api/items.json') or not public_file(root, root / 'explore/index.html'):
        return
    for node in feed(root, 'graph-views', 'nodes'):
        if (node.get('kind') != 'idea' or node.get('stage') not in ('proposed', 'underway', 'built')
                or not re.fullmatch(r'osos/I-\d+', node['id']) or not public_record(node)):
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


def kind_label(kind, lang):
    extra = {'decisions': 'Decisions', 'timeline': 'Timeline moments', 'wiki': 'Wiki pages'}
    if kind in extra:
        return items.label(lang, extra[kind])
    return KINDS[kind][lang == 'fa']


def kind_of(row):
    if 'kind' in row:
        return row['kind']
    url = row['url']
    route = url.split('/')[2]
    if route == 'osos-paper':
        return 'papers'
    if route.startswith('wiki'):
        return 'wiki'
    if url.startswith('/en/') and route in LESSONS:
        return 'learn'
    if url.startswith('/explore/'):
        return 'ideas'
    return route if route in KINDS else 'pages'


class Suggestions:
    """Keep only links that passed the same publication checks as a search hit."""

    def __init__(self, lang, projection):
        self.lang = lang
        self.papers = []
        self.problems = {}
        self.recent = []
        self.projection = projection

    def add(self, row):
        url = row['url']
        route = url[4:-1]
        if not url.startswith(f'/{self.lang}/') or '#' in url:
            return
        link = f'<li><a href="{escape(url)}" dir="auto">{escape(row["title"])}</a></li>'
        if route == 'osos-paper' or re.fullmatch('papers/[a-z0-9-]+', route):
            if len(self.papers) < 2:
                self.papers.append(link)
        elif route.startswith('problems/') and route.removeprefix('problems/') in problems.ROOTS:
            self.problems[route.removeprefix('problems/')] = link
        elif day := self.projection.get(url, {}).get('updated'):
            self.recent.append((day, link))
            self.recent.sort(key=lambda pair: pair[0], reverse=True)
            del self.recent[3:]

    def html(self, fallback):
        fa = self.lang == 'fa'
        roots = [self.problems[key] for key in problems.ROOTS if key in self.problems]
        groups = [('مقاله‌ها' if fa else 'Papers', self.papers),
                  ('مسئله‌های باز' if fa else 'Open problems', roots),
                  ('تازه به‌روز شده' if fa else 'Recently updated', [link for _, link in self.recent])]
        if not any(links for _, links in groups):
            groups = [('برای شروع' if fa else 'Start here', [
                f'<li><a href="{escape(r["url"])}" dir="auto">{escape(r["title"])}</a></li>'
                for r in fallback[:3]])]
        sections = ''.join(f'<section><h2>{title}</h2><ul>{"".join(links)}</ul></section>'
                           for title, links in groups if links)
        return f'<div id="search-start">{sections}</div>'


START_STYLE = """<style>
#search-total:empty,.item-tabs:empty{display:none}
#search-start{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,18rem),1fr));gap:1.5rem;margin-block:1.5rem}
#search-start h2{margin:0;font-size:1.2rem}
#search-start ul{list-style:none;padding:0;margin:.5rem 0}
#search-start li{border-top:1px solid var(--line)}
#search-start a{display:flex;padding-block:.65rem;line-height:1.45;text-decoration:none}
#search-start a:hover{text-decoration:underline}
</style>"""


def results_page(root, lang, rows, projection, suggestions):
    fa = lang == 'fa'
    title = 'جست‌وجو' if fa else 'Search'
    hint = 'از جست‌وجوی مرورگر استفاده کنید.' if fa else 'Use Find in your browser to search this selection of titles.'
    groups = defaultdict(list)
    for row in rows:
        url = row['url']
        kind = kind_of(row)
        if fa and kind == 'wiki':
            kind = 'learn'
        label = kind_label(kind, lang)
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
    hints = 'placeholder="جست‌وجو در سایت" data-hint="موضوع، عنوان یا نام را جست‌وجو کنید."' if fa else (f'data-hint="{escape(items.label(lang,"Search by topic, title or name."))}" '
                           f'data-error="{items.label(lang,"Search unavailable")}" '
                           f'placeholder="{escape(items.label(lang,"Search " + brand.EN))}"')
    # Search stays in the browser. Do not send the query to a static URL
    # when scripts are unavailable or the index is still loading.
    body = (f'<h1>{title}</h1><form class="ds search-form" role="search">'
            f'<input type="search" id="all-query" maxlength="120" {hints} '
            f'aria-label="{items.label(lang,"Search")}" aria-describedby="search-total" autocomplete="off" dir="auto">'
            '<button hidden disabled type="submit"></button></form>'
            f'<nav class="item-tabs"></nav><p role="status" id="search-total"><noscript>{hint}</noscript></p>'
            f'{suggestions.html(rows)}<div id="all-results">')
    for kind, group in groups.items():
        body += (f'<section data-kind="{kind}"><h2>{kind_label(kind, lang)}</h2>'
                 f'<ol class="item-list">{"".join(group)}</ol></section>')
    body += '</div><nav class="item-pages"></nav>'
    if fa:
        body += '<script defer src="/en/_app/results.js"></script>'
    else:
        body += ('<script defer src="../_app/search.js"></script>'
                 '<script defer src="../_app/search-page.js"></script>')
    mirror = '/en/search/' if fa else '/fa/search/'
    html = items.document(lang,title,body,mirror,styles=items.DS + START_STYLE)
    if not fa:
        html = html.replace('href="/en/_app/', 'href="../_app/')
    write_asset(root, f'{lang}/search/index.html', html)


def write_asset(root, name, text):
    path = root/name
    if path.resolve() != path:
        raise ValueError('Refusing to write through a symlink')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf8')


def english(root, projection, excluded, budget, suggestions):
    folder = root/'en/search/data'
    emitted = set()

    def write(name, data):
        write_asset(folder, name, data.decode())
        emitted.add(name)

    directory = []

    # Mirror the candidate filter even when staging includes the preview tree.
    tree = items.ROOT/'site/projects/knowledge-tree-education-open-science/tree.yml'
    if not yaml.safe_load(tree.read_text()).get('live'):
        excluded.add('/en/tree/')

    def documents():
        for row in records(root, 'en', excluded):
            suggestions.add(row)
            row['kind'] = kind_of(row)
            row['text'] = row['text'].removeprefix(row['title']).lstrip()
            # Older item templates may put the public summary outside the reading area.
            if (item := projection.get(row['url'])) and item['summary'] not in row['text']:
                row['text'] = clean(item['summary']+' '+row['text'])
            if len(directory) < items.SIZE:
                directory.append(dict(row, text=row['text'][:600]))
            yield row

    labels = {key: kind_label(key, 'en') for key in search_shards.KINDS}
    labels['of'] = items.label('en', 'Of').lower()
    labels.update({key: items.label('en', value) for key, value in {
        'all': 'All', 'next': 'Next', 'previous': 'Previous',
        'more': 'See all results', 'empty': 'No results found',
        'filter': 'Filter by kind', 'paging': 'Results pages'}.items()})
    count = search_shards.build(documents(), labels, write, budget)
    # --only shell can reuse an earlier staging tree. Drop obsolete generated
    # shards too, so withdrawn material cannot linger at an old URL.
    for path in folder.glob('*.js'):
        if (path.name not in emitted and re.fullmatch(r'r?\d+\.js', path.name)
                and public_file(root, path)):
            path.unlink()
    print(f'en search: {count} destinations, {len(emitted)} shards')
    return directory


def build(root, budget=BUDGET):
    root = root.resolve()
    source = root / 'api/items.json'
    public = json.loads(source.read_text()) if public_file(root, source) else []
    for name in ('results.js', 'search.js', 'search-page.js'):
        write_asset(root, 'en/_app/'+name, (items.ROOT/'shell'/name).read_text())
    for lang in ('en', 'fa'):
        output = root / lang / 'search.json'
        if output.resolve() != output:
            raise ValueError('Refusing to write through a symlink')
        excluded = {items.href(r, lang) for r in public if r.get('url') and not public_record(r)}
        projection = {items.href(r,lang):r for r in public
                      if r['kind'] in items.LISTS.values() and items.href(r,lang) not in excluded
                      and not UNSAFE.search(items.local(r,'title',lang)+' '+items.local(r,'summary',lang))}
        # English search.json is only a bounded compatibility sample for old
        # cached bars. Current clients query the inverted index directly.
        suggestions = Suggestions(lang, projection)
        rows = english(root, projection, excluded, budget, suggestions) if lang == 'en' else list(records(root, lang, excluded))
        # Keep the original URL when an English-only question has a translated title.
        if lang == 'fa':
            for row in rows:
                suggestions.add(row)
            for url,r in projection.items():
                if not url.startswith('/en/') or BLOCKED.search(url) or not ROUTE.fullmatch(url[4:-1]):
                    continue
                path = root/url.strip('/')/'index.html'
                if public_file(root,path) and (row := page(path,url,'en')):
                    row.update(title=items.local(r,'title',lang), aliases=row['title'],
                               text=(items.local(r,'summary',lang)+' '+row['text'])[:1800],
                               label='به انگلیسی'+(' · پیش‌نویس هوش مصنوعی، بازبینی انسانی نشده' if row['label'] else ''))
                    rows.append(row)
        data = search_shards.encode(rows)
        if lang == 'en':
            while rows and len(data) > min(budget, search_shards.BUDGET):
                rows.pop()
                data = search_shards.encode(rows)
        if not rows or len(data) > budget:
            raise ValueError(f'{lang} search index empty or exceeds budget ({len(data)} bytes)')
        output.write_bytes(data)
        results_page(root, lang, rows, projection, suggestions)
        print(f'{lang} search: {len(rows)} results, {len(data)} bytes')


if __name__ == '__main__':
    build(Path(sys.argv[1]))
