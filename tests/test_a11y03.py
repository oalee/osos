"""Offline screen fixtures. Run with python3 -B tests/test_a11y03.py [--browser]."""
from contextlib import nullcontext
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import unittest
from unittest.mock import Mock, patch
from urllib.parse import urlsplit
from tempfile import TemporaryDirectory

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'editor'), str(ROOT / 'tools')]
import account_ui as account
import latex_papers
import mcp_agent
import logic_map
from say import support
from tools import a11y_check as audit, time_view


def read(name):
    return (ROOT / name).read_text()


def wrap(title, body, css='editor/account.css'):
    return (f'<!doctype html><html lang="en" dir="ltr"><title>{title}</title>'
            f'<style>{read(css)}</style><body><main><h1>{title}</h1>{body}</main></body></html>')


def account_pages():
    t = account.translator(False)
    user = account.auth.PersonSession(id='reader', account='Reader')
    store = Mock(lock=nullcontext())
    store.copy_info.return_value = {'copy': True}
    store.proposal_status.return_value = dict(summary='Clarify rainfall', status='returned',
        return_reason='Add units', paragraphs=[], number=1)
    papers = [('Rainfall', dict(slug='rainfall', label='Rainfall'))]

    def form(path, content, button):
        return f'<form method="post" action="/account/{path}/">{content}<button>{button}</button></form>'

    db = sqlite3.connect(':memory:')
    db.executescript("""
        CREATE TABLE accounts(id PRIMARY KEY, disabled, deleted);
        CREATE TABLE credentials(uid);
        CREATE TABLE intake(uid,ticket,project,state,kind,reason,payload,parent,created);
        INSERT INTO intake VALUES ('reader','first','Rainfall','rejected','proposal','Add units',
          '{"form":{"summary":"Clarify rainfall"}}',NULL,1);
    """)
    mcp_agent.schema(db)
    db.execute("INSERT INTO mcp_queue VALUES ('one','reader','rainfall','Reader','comment','Text','Add units','pending')")
    with patch.object(account.accounts, 'connect', return_value=db), \
         patch.object(account.contributions, 'papers', return_value=papers), \
         patch.object(account.contributions, 'copy_spaces', return_value=papers), \
         patch.object(latex_papers.papers, 'projects', return_value={}), \
         patch.object(mcp_agent, 'enabled', return_value=True):
        pages = {
            'latex': wrap(*latex_papers.screen(store, user, '', None, t, form, ValueError)),
            'agents': wrap('Account', mcp_agent.panel(store, user, t, form, 'fixture.invalid')),
            'account': wrap('Account', account.submission_panel(store, user, 'en', t, ValueError)),
            'inbox': wrap('Your contributions', account.personal_inbox(store, user, t, 'en')),
        }
    db.close()
    return pages


def fixtures():
    pages = account_pages()
    for kind in support.RESEARCH:
        pages[kind] = support.research_form('en', 7, kind)
    results = dict(claims=[dict(statement=f'Rainfall in June {year}') for year in range(2010, 2014)])
    groups = logic_map.extract('rainfall', {}, {}, '', results, [])
    pages['logic'] = wrap('Rainfall', logic_map.render(groups), 'shell/logic-map.css')
    styles = ''.join(read('shell/' + name + '.css') for name in ('shell', 'topbar', 'look', 'papers'))
    pages['logic'] = pages['logic'].replace('<style>', '<style>' + styles)
    with patch.dict(os.environ, OSOS_TIME_VIEW='1', OSOS_TIME_STORY='1'):
        data = time_view.load()
        for design in ('tree', 'story'):
            pages[design] = time_view.page(data, 'en', design=design)
    for name in ('ai', 'git'):
        content = ('<button id="btn-more" class="btn" aria-haspopup="dialog">More</button><div id="modal-root"></div><div id="toast" role="status"></div>'
                   if name == 'ai' else '<div id="copybar" class="on"></div>')
        pages[name] = wrap('Editor', content, 'editor/src/style.css')
    return pages


class Screens(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pages = fixtures()

    def test_structure(self):
        for name, source in self.pages.items():
            with self.subTest(screen=name):
                self.assertEqual(list(audit.check_html(source)), [])
                self.assertEqual(source.count('<h1'), 1)

    def test_actions(self):
        for name, selector in {
            'logic': '#logic-map summary[aria-label]', 'agents': 'button .agent-context',
            'latex': 'label input[type=file]', 'account': '#submissions li a',
            'inbox': 'article a[aria-label*="Clarify rainfall"]',
            'tree': '#tv[data-design=tree] .tv-range[aria-live=polite]',
            'story': '.ts-status[role=status][aria-atomic=true]',
            'data': 'label input[type=url]', 'resources': 'label select[name=resource]',
            'mediated': 'label input[name=consent]',
        }.items():
            with self.subTest(screen=name):
                self.assertTrue(BeautifulSoup(self.pages[name], 'html.parser').select_one(selector))

    def test_editor(self):
        node = os.environ.get('NODE') or shutil.which('node')
        if not node:
            self.skipTest("Set NODE to run editor JavaScript checks")
        subprocess.run([node, ROOT / 'tests/git_sync.mjs'], check=True)
        for name in ('git', 'ai'):
            subprocess.run([node, '--check'], input=editor_script(name), text=True, check=True)

    def test_ai_status(self):
        source = read('editor/src/main.js')
        self.assertIn("toast(ui('Requesting a first-pass review", source)
        self.assertIn("role:'dialog', lang:'en', dir:'ltr', 'aria-label':title", source)
        self.assertIn('id="toast" role="status"', read('editor/static/index.html'))

    def test_contrast(self):
        for sheet, pairs in {
            'editor/account.css': [('ink','bg'), ('text','paper'), ('ink','paper')],
            'editor/src/style.css': [('muted','panel'), ('ink','accent-soft'), ('ink','panel')],
        }.items():
            for theme in ('light', 'dark'):
                env = audit.variables(audit.rules(read(sheet)), theme)
                for fg, bg in pairs:
                    with self.subTest(sheet=sheet, theme=theme, fg=fg, bg=bg):
                        low, high = sorted(audit.luminance(env['--'+key]) for key in (fg, bg))
                        self.assertGreaterEqual((high+.05)/(low+.05), 4.5)


def editor_script(name):
    """Use production DOM construction and handlers, stub the editor and API."""
    source = read('editor/src/main.js')

    def between(start, end):
        pos = source.index(start)
        return source[pos:source.index(end, pos)]

    setup = between('const el =', 'const S =') + """
    const ui = (s,...args) => typeof s === 'string' ? s : String.raw(s,...args);
    const $ = s => document.querySelector(s);
    """
    if name == 'git':
        return setup + read('editor/src/git-sync.mjs').removeprefix('export ') + """
        $('#copybar').append(gitPanel(el, ui, {author:'Reader',url:'https://fixture.invalid/copy.git',external:true},
          async (_, preview) => preview ? {version:1} :
            {count:1, paper:[], both:[], mine:[{n:1, after:'New wording'}], preview:true}));
        """
    return setup + """
    const S = {id:1, aiReview:1}, changeThreads = () => [
      {status:'open',made_by:'person',submissions:[{}],title:'Add units'}];
    const flushSave = async () => true, setThreads = () => {};
    const api = async () => ({report:'Check the units.'});
    """ + between('function toast(', 'function status(') + between('let modalOpener;', 'function btn(') + \
        between('async function requestAIReview(', '  if (PHONE() &&') + \
        between("  showModal(el('div', { class: 'modal more'", "$('#title').addEventListener('click'")


def interact(page, name):
    key = page.keyboard.press
    if name == 'ai':
        page.locator('#btn-more').press('Enter')
        key('Shift+Tab')
        assert page.locator('.more-row.close:focus').count()
        key('Tab')
        key('ArrowDown')
        assert 'review this paper' in page.locator(':focus').inner_text()
        key('ArrowDown')
        assert 'Add units' in page.locator(':focus').inner_text()
        key('Enter')
        page.get_by_role('dialog', name='First-pass review').wait_for()
        key('Escape')
        assert page.locator('#btn-more:focus').count()
    elif name == 'git':
        page.locator('summary').press('Enter')
        key('Tab')
        key('Enter')
        page.get_by_role('button', name='Bring into my copy and review').press('Enter')
        assert 'Check my Git copy' in page.locator(':focus').inner_text()
        assert 'Saved' in page.locator('[aria-live]').inner_text()
    elif name == 'story':
        before = page.locator('.ts-status').text_content()
        page.locator('.ts-next').press('Enter')
        assert page.locator('.ts-status').text_content() != before
        assert page.locator('.ts-controls :focus').count()
    elif name == 'tree':
        page.locator('[data-view=list]').press('Enter')
        assert page.locator('#list').is_visible()
        page.locator('[data-view=time]').press('Enter')
        assert page.locator('.tv-stage').is_visible()
    elif name in ('agents', 'logic'):
        page.locator('summary').first.press('Enter')
        assert page.locator('details[open]').count()


def browser():
    from playwright.sync_api import sync_playwright
    from pw_a11y_keyboard import CONTRAST

    pages = fixtures()
    assets = {'/en/_app/' + f: read('shell/' + f) for f in (
        'shell.css', 'timeview.css', 'timeview.js', 'time-explorer.css', 'time-explorer.js',
        'time-story.css', 'time-story.js')}
    assets['/assets/osos-topbar.css'] = read('shell/topbar.css') + read('shell/look.css')

    def serve(route):
        url = urlsplit(route.request.url)
        if url.hostname != 'fixture.invalid':
            return route.abort()
        if url.path[1:] in pages:
            return route.fulfill(body=pages[url.path[1:]], content_type='text/html;charset=utf-8')
        if url.path in assets:
            mime = 'text/css' if url.path.endswith('.css') else 'application/javascript'
            return route.fulfill(body=assets[url.path], content_type=mime)
        route.abort()

    scratch = ROOT.parent / 'osos-scratch-a11y03'
    scratch.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=scratch) as work, patch.dict(os.environ, TMPDIR=work), sync_playwright() as pw:
        engine = pw.chromium.launch()
        for width, height in ((375, 812), (1366, 900)):
            for zoom in (1, 2):
                for theme in ('light', 'dark'):
                    # Browser zoom halves the CSS viewport and doubles pixel density.
                    page = engine.new_page(viewport=dict(width=round(width/zoom), height=height//zoom),
                                           device_scale_factor=zoom, color_scheme=theme, reduced_motion='reduce')
                    page.route('**/*', serve)
                    page.set_default_timeout(4000)
                    cdp = page.context.new_cdp_session(page)
                    for name in pages:
                        case = name, width, zoom, theme
                        print(case, flush=True)
                        page.goto('https://fixture.invalid/' + name)
                        page.evaluate('t=>document.documentElement.dataset.theme=t', theme)
                        if name in ('ai', 'git'):
                            page.add_script_tag(content=editor_script(name))
                        if name == 'ai':
                            page.locator('#btn-more').press('Enter')
                        if name == 'git':
                            page.locator('summary').press('Enter')
                        nodes = cdp.send('Accessibility.getFullAXTree')['nodes']
                        for node in nodes:
                            role = node.get('role', {}).get('value')
                            if role in ('button','link','slider','combobox','textbox','checkbox','heading','dialog'):
                                assert node.get('name', {}).get('value','').strip(), (case, role)
                        bad = page.evaluate(CONTRAST)
                        assert not bad, (case, bad)
                        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'), case
                        small = page.evaluate("""() => [...document.querySelectorAll('button,input,textarea,select,summary')]
                          .filter(e=>e.getClientRects().length && !e.disabled && !e.closest('[hidden]'))
                          .filter(e=>e.offsetHeight<24 || e.offsetWidth<24).map(e=>e.outerHTML.slice(0,100))""")
                        assert not small, (case, small)
                        if name == 'ai':
                            page.keyboard.press('Escape')
                        elif name == 'git':
                            page.locator('summary').press('Enter')
                        else:
                            page.keyboard.press('Tab')
                            assert page.evaluate("document.activeElement !== document.body && getComputedStyle(document.activeElement).outlineStyle !== 'none'"), case
                        interact(page, name)
                    page.close()
        engine.close()


if __name__ == '__main__':
    if '--browser' in sys.argv:
        browser()
    else:
        unittest.main()
