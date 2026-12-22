"""Render real guide, task and research components without a deployment or public requests."""
from functools import lru_cache
import json
from pathlib import Path
import tempfile
from unittest.mock import patch
from urllib.parse import urlsplit

import about_page
import contribute_page as guide
import papers
import paper_results
import problems
import reader_questions
import tasks

ROOT = Path(__file__).resolve().parents[3]
CIVIC = 'open-science-civic-tech'
GUIDE = guide.read('contribute.yml')
FLAGS = guide.read('chipin.yml')
QA = guide.read('reader-questions.yml')


def wrap(lang, body):
    direction = 'rtl' if lang == 'fa' else 'ltr'
    return f'<html lang="{lang}" dir="{direction}"><main>{body}</main></html>'


@lru_cache(maxsize=1)
def pages():
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)
        tasks.build(out)
        result = {f'/{lang}/contribute/tasks/': (out/lang/'contribute/tasks/index.html').read_text()
                  for lang in ('en', 'fa')}
    for lang in ('en', 'fa'):
        result[f'/{lang}/contribute/'] = guide.page(GUIDE, lang, FLAGS.get('answer_days') or FLAGS['join_days'], True, True)
    about = guide.read('about.yml')
    for lang in ('en', 'fa'):
        groups = ''.join(about_page.group(g) for g in about[lang]['groups'])
        result[f'/{lang}/about/'] = wrap(lang, groups)
        paper = guide.read(f'projects/{CIVIC}/paper.yml')
        paper.update(url=f'/en/papers/{CIVIC}/', project=f'/en/projects/{CIVIC}/',
                     code_url=f'/en/papers/{CIVIC}/{paper["code"]}')
        with tempfile.TemporaryDirectory() as tmp:
            hub = papers.hub(Path(tmp), CIVIC, paper, lang, {}, set())
        result[f'/{lang}/papers/{CIVIC}/'] = wrap(lang, hub)
    # Only the curated additions, without unrelated Astro content.
    q = QA['papers'][CIVIC]['open-science']
    paragraph = f'/en/papers/{CIVIC}/#{q["paragraph"]}'
    answer = reader_questions.answer(*q['fa'], reader_questions.link(paragraph, 'بند مقاله'), True)
    ask = reader_questions.ask('fa', 'osos', QA['ask_enabled'])
    result[f'/fa/papers/{CIVIC}/questions/'] = wrap('fa', answer + reader_questions.ask('fa', CIVIC, QA['ask_enabled']))
    items = [reader_questions.answer(*row['fa'][:2], reader_questions.link(
        '/fa/' + row['source'] + '/', row['fa'][2]), True) for row in QA['faq']]
    result['/fa/faq/'] = wrap('fa', ''.join(items) + ask)
    entries = [p for _, p in problems.problems()]
    projects, bugs = problems.graph()
    problem = next(p for p in entries if p['id'] == 'results-that-do-not-replicate')
    with patch.object(problems, 'messages', return_value=[]):
        for lang in ('en', 'fa'):
            result[f'/{lang}/problems/'] = problems.index_page(entries, projects, lang=lang)
            result[f'/{lang}/problems/{problem["id"]}/'] = problems.page(
                problem, projects, bugs, ds=entries, lang=lang)
    # Include a cited claim even when the real paper has no published results.
    evidence = dict(slug=CIVIC, findings=[], claims=[dict(statement='Water flows.', source='River observations')])
    paper = dict(title='River study', url=f'/en/papers/{CIVIC}/')
    _, body = paper_results.render(evidence, paper, False)
    result[paper['url'] + 'results/'] = f'<html lang="en" dir="ltr"><main>{body}</main></html>'
    return result


class Walk:
    """Shared selectors for offline structural checks and genuine browser clicks."""
    def __init__(self, ctx, lang='en', route='contribute'):
        self.ctx = ctx
        self.lang = lang
        self.path = f'/{lang}/{route}/'
        self.browser = None
        if hasattr(ctx, 'page'):
            self.browser = ctx.page(phone=lang == 'fa', fa=lang == 'fa')
            self.browser.route('**/*', self.serve)
            assert self.browser.goto(ctx.origin + self.path).ok
        self.ready()

    def serve(self, route):
        req = route.request
        path = urlsplit(req.url).path
        if req.method != 'GET' or not req.url.startswith(self.ctx.origin + '/'):
            return route.abort()
        if path in pages():
            return route.fulfill(content_type='text/html; charset=utf-8', body=pages()[path])
        if path in ('/en/_app/contribute.css', '/en/_app/contribute.js',
                    '/en/_app/shell.css', '/en/_app/how.css'):
            return route.fulfill(path=ROOT/'shell'/Path(path).name)
        route.abort()

    def ready(self):
        if self.browser is None:
            from bs4 import BeautifulSoup
            self.doc = BeautifulSoup(pages()[self.path], 'html.parser')
        direction = 'rtl' if self.lang == 'fa' else 'ltr'
        self.require(f'html[lang="{self.lang}"][dir="{direction}"] main')

    def has(self, selector):
        if self.browser is None:
            return self.doc.select_one(selector) is not None
        return self.browser.locator(selector).count() > 0

    def require(self, selector):
        assert self.has(selector), (self.path, selector)

    def follow(self, href):
        selector = f'main a[href="{href}"]'
        if href.startswith('#') and not self.has(selector) and self.has('main ' + href):
            return  # The trimmed English page shows this section inline, with no jump link.
        self.require(selector)
        if self.browser:
            link = self.browser.locator(selector).first
            if not link.is_visible() and self.has('#growth:not([open]) ' + selector.removeprefix('main ')):
                self.browser.locator('#growth > summary').click()
            if not link.is_visible():
                # Paragraph actions sit inside a native disclosure on the English paper reader.
                link.evaluate("e => { for (let d = e.closest('details'); d; d = d.parentElement?.closest('details')) d.open = true; }")
            if not link.is_visible():
                sheet = link.evaluate("e => e.closest('dialog')?.id || ''")
                if sheet.startswith('sheet-'):
                    self.browser.locator(f'[data-tile="{sheet[6:]}"]').first.click()
            link.click()
            self.browser.wait_for_url(self.ctx.origin + (self.path if href.startswith('#') else '') + href)
        parts = urlsplit(href)
        if parts.path:
            self.path = parts.path
            self.ready()
        if parts.fragment:
            self.require('#' + parts.fragment)

    def gated(self, selector, name):
        from .delivery import verify
        assert not self.has(selector), f'Review public availability of {name}'
        verify(name)

    def research(self, kind):
        self.gated(f'main a[href*="do={kind}"]', kind)
        if self.browser is None:
            return
        from say import support
        page = self.browser
        page.set_content(support.form("en", 7, kind))
        for width in (375, 1366):
            page.set_viewport_size(dict(width=width, height=800))
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.locator("form select, form textarea, form input:not([hidden]):not([type=hidden])").first.focus()
            for _ in range(16):
                if page.locator("form button:focus").count():
                    break
                assert page.locator("form :focus").count()
                page.keyboard.press("Tab")
            assert page.locator("form button:focus").count()

    def missing(self, selector, gap):
        # Unexpected availability must trigger review of the test and the public switch.
        assert not self.has(selector), f'Recheck {gap} and exercise delivery before removing xfail'
        self.ctx.gaps.append(gap)


def closed(kind):
    assert kind in FLAGS['open_writing']['preview']
    assert kind not in FLAGS['open_writing']['live']


def config(name):
    return json.loads((ROOT/name).read_text())


def area(ctx, key, lang='en'):
    walk = Walk(ctx, lang)
    walk.follow('#platform')
    ids = [row['id'] for row in GUIDE[lang]['platform']['areas']]
    selector = f'.areas li:nth-child({ids.index(key) + 1})'
    walk.require(selector + ' strong')
    return walk, selector
