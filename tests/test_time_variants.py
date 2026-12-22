"""Offline build, no-script navigation and interaction checks. Add --browser for Playwright."""
from contextlib import nullcontext
from io import StringIO
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import Mock, patch
from urllib.parse import urlsplit, parse_qs

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import design_variants, time_view
from say import notes, note_form
from say_fixture import request, server

NAMES = ('tree', 'lanes', 'metro')
BASE = '/{}/science-through-time/'


def fixtures(*, story="0", index="0"):
    # Exercise build() without a staging tree, temporary files or network.
    files = {}

    class Output(StringIO):
        def __init__(self, path, *args, **kwargs):
            super().__init__()
            self.url = path.removeprefix('/fixture').removesuffix('index.html')

        def __exit__(self, *args):
            files[self.url] = self.getvalue()
            super().__exit__(*args)

    data = time_view.load()
    people = time_view.people_ids()
    def copy(src, dest):
        files[dest.removeprefix('/fixture')] = Path(src).read_text()

    with patch.dict(os.environ, OSOS_TIME_VIEW='1', OSOS_TIME_STORY=story, OSOS_TIME_INDEX=index), patch.object(time_view, 'load', return_value=data), \
         patch.object(time_view, 'open', Output, create=True), patch.object(time_view.os.path, 'isdir', return_value=True), \
         patch.object(time_view, 'people_ids', return_value=people), \
         patch.object(time_view.os, 'makedirs'), patch.object(time_view.shutil, 'copy', copy):
        time_view.build('/fixture')
    return files


class Trials(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = fixtures()

    def test_reviewed_tree_and_evidence(self):
        base = BASE.format("en")
        reviewed = fixtures(index="1")
        for path in (base, base + "evidence/"):
            self.assertIn('content="noindex"', self.files[path])
            self.assertNotIn('content="noindex"', reviewed[path])
        self.assertIn('content="noindex"', reviewed[base + "design/tree/"])
        self.assertIn('content="noindex"', reviewed[BASE.format("fa")])
        self.assertNotIn("timeview.js", reviewed[base + "evidence/"])

    def test_build_and_plain_links(self):
        for lang in time_view.LANGS:
            base = BASE.format(lang)
            urls = [base+'design/'+name+'/' for name in NAMES]
            original = BeautifulSoup(time_view.page(time_view.load(), lang), 'html.parser')
            for url in [base] + urls:
                with self.subTest(url=url):
                    doc = BeautifulSoup(self.files[url], 'html.parser')
                    self.assertEqual(doc.html['dir'], 'rtl' if lang == 'fa' else 'ltr')
                    if lang == 'en' and url in (base, urls[0]):
                        self.assertIn('Chosen view · Tree', doc.summary.text)
                    else:
                        self.assertIn(design_variants.WORDS[lang][0], doc.summary.text)
                    self.assertEqual(doc.select_one('meta[name=robots]')['content'], 'noindex')
                    self.assertEqual(doc.select_one('#tv-data').string, original.select_one('#tv-data').string)
                    self.assertNotIn(str(ROOT), self.files[url])
                    self.assertNotIn('/say?note', self.files[url])
                    scripts = [s['src'] for s in doc.select('script[defer]')]
                    self.assertEqual(scripts[-1], '/en/_app/timeview.js')
                    self.assertTrue(all(path in self.files for path in scripts))
                    self.assertEqual(len(doc.select('.tv-subject option')), 7)
                    self.assertTrue(doc.select_one('.tv-scrub .tv-win[role=slider]'))
                    self.assertTrue(doc.select_one('.tv-first') and doc.select_one('.tv-last'))
                    for link in doc.select('link[hreflang]'):
                        self.assertEqual(link['href'], '/' + link['hreflang'] + url[3:])
                    if url == base:  # the main page now shows Tree
                        tree = BeautifulSoup(self.files[urls[0]], 'html.parser')
                        self.assertEqual(doc.select_one('#tv'), tree.select_one('#tv'))
                    elif url == urls[1]:
                        self.assertEqual(doc.select_one('#tv'), original.select_one('#tv'))
                    else:
                        self.assertEqual(scripts[0], '/en/_app/time-explorer.js')
                        self.assertEqual(len(doc.select('.tx-today a')), 3)
                    for s in doc.select('script'):
                        s.decompose()
                    self.assertEqual(doc.select_one('#list'), original.select_one('#list'))
                    self.assertTrue(doc.select('.tv-todaylist a[href*="/papers/"]'))
                    self.assertTrue(doc.select('.tv-todaylist a[href*="/problems/"]'))
                    links = doc.select('details.ob-design .ob-designs a')
                    self.assertEqual([a['href'] for a in links], urls)
                    self.assertTrue(all(a.span.text and a.strong.text for a in links))
                    self.assertEqual([a['href'] for a in links if a.has_attr('aria-current')],
                                     [url if url != base else urls[0]])

    def test_another_page(self):
        designs = {None: ('Standard', 'Ordinary page'), 'small': ('Short', 'Less <text>')}
        def render(k, url):
            return '<head><title>Page</title></head><main>Hello</main>'
        base = '/en/other/page/'
        main, alt = design_variants.pages(base, 'en', designs, render)
        self.assertNotIn('noindex', main[1])
        self.assertIn('noindex', alt[1])
        self.assertIn('Less &lt;text&gt;', alt[1])
        self.assertIn('href="/en/other/page/"', alt[1])
        with self.assertRaises(ValueError):
            list(design_variants.pages(base, 'en', {**designs, '../bad': ('x','y')}, render))

    def test_preference_note(self):
        flags = Mock()
        flags.read_text.return_value = '{"features":{"reader_reports":true}}'
        config = {'receipt_lookup': True, 'receipt_withdraw': True, 'answer_days': 7, 'note_kinds': {'live': ['preference']}}
        self.enterContext(patch.object(notes, 'EDITOR', flags))
        self.enterContext(patch.object(notes, 'settings', return_value=config))
        self.enterContext(patch.multiple(server, SITE='live', PENDING='fixture'))
        self.enterContext(patch.dict(os.environ, OSOS_NOTE_PUBLIC='/fixture'))
        self.enterContext(patch.object(notes, 'locked', return_value=nullcontext([])))
        reading = self.enterContext(patch.object(note_form, 'Reading'))
        design_variants.live_kinds.cache_clear()
        self.addCleanup(design_variants.live_kinds.cache_clear)
        enabled = fixtures()
        for lang in time_view.LANGS:
            for name in NAMES:
                url = BASE.format(lang) + 'design/' + name + '/'
                doc = BeautifulSoup(enabled[url], 'html.parser')
                link = doc.select_one('.ob-designs a[href^="/say?note"]')['href']
                query = parse_qs(urlsplit(link).query)
                self.assertEqual(query, {'lang':[lang], 'do':['preference'], 'on':[url]})
                reading.return_value.parts = {'': doc.h1.text}
                status, response = request(link)
                self.assertEqual(status, 200)
                form = BeautifulSoup(response, 'html.parser').select_one('form[action="/say?note"]')
                self.assertEqual(form.select_one('[name=do]')['value'], 'preference')
                self.assertEqual(form.select_one('[name=on]')['value'], url)
        config['note_kinds']['live'] = []
        self.assertEqual(request(link)[0], 403)

    def test_arrows_zoom_and_placement(self):
        for lang in time_view.LANGS:
            doc = BeautifulSoup(self.files[BASE.format(lang)], 'html.parser')
            data = doc.select_one('#tv-data').string
            for script, payload in [('time_variants.cjs', data), ('time_view.cjs', '{"data":'+data+'}')]:
                subprocess.run([os.environ.get('NODE', 'node'), ROOT/'tests'/script], input=payload, text=True, check=True)

    def test_follow_a_branch(self):
        page = BeautifulSoup(self.files[BASE.format("en")], "html.parser")
        self.assertEqual([s["src"] for s in page.select("script[defer]")],
                         ["/en/_app/time-explorer.js", "/en/_app/timeview.js"])
        self.assertIsNotNone(page.select_one("marker#tv-arrow"))
        data = json.loads(page.select_one("#tv-data").string)
        subprocess.run([os.environ.get("NODE", "node"), ROOT / "tests/time_polish.cjs"],
                       input=json.dumps(data), text=True, check=True)


def browser():
    from playwright.sync_api import sync_playwright
    files = fixtures()
    for ext, extra in [('css', 'look'), ('js', 'reader-help')]:
        files['/assets/osos-topbar.' + ext] = '\n'.join(
            (ROOT/'shell'/f'{name}.{ext}').read_text() for name in ('topbar', extra))
    files['/en/_app/shell.css'] = (ROOT/'shell/shell.css').read_text()
    for asset in ('vazirmatn.css', 'fonts/Vazirmatn-Variable.woff2'):
        files['/assets/'+asset] = (ROOT/'assets'/asset).read_bytes()

    def local(route):
        url = urlsplit(route.request.url)
        path = url.path
        if url.hostname != 'fixture.invalid' or path not in files:
            route.abort()
            return
        mime = {'.css':'text/css', '.js':'application/javascript', '.woff2':'font/woff2'}
        route.fulfill(body=files[path], content_type=mime.get(Path(path).suffix, 'text/html;charset=utf-8'))

    review = (ROOT/'tests/time_variants_browser.js').read_text()
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for lang in time_view.LANGS:
            base = 'https://fixture.invalid' + BASE.format(lang)
            plain = browser.new_page(java_script_enabled=False)
            plain.route('**/*', local)
            plain.goto(base)
            for name in NAMES:
                plain.locator('.ob-design summary').click()
                plain.locator(f'.ob-design [data-design={name}]').click()
                plain.wait_for_url(base+'design/'+name+'/')
                assert plain.locator('#list').is_visible()
            plain.close()
            for width in (375, 1366):
                page = browser.new_page(viewport={'width': width, 'height': 812 if width == 375 else 900},
                                        has_touch=width == 375, reduced_motion='reduce')
                page.route('**/*', local)
                for name in NAMES:
                    page.goto(base+'design/'+name+'/')
                    page.evaluate('document.fonts.ready')
                    if lang == 'en':
                        # Verify the exposed names, real Enter/Escape path and focus return.
                        group = page.locator('.tv-stage')
                        moment = group.locator('.tv-n.current')
                        label = moment.get_attribute('aria-label')
                        assert label
                        group.get_by_role('button', name=label, exact=True).press('Enter')
                        heading = page.locator('#tv-selected')
                        assert heading.evaluate('e => document.activeElement === e')
                        assert page.get_by_role('complementary', name=heading.inner_text()).count() == 1
                        page.keyboard.press('Escape')
                        assert moment.evaluate('e => document.activeElement === e')
                        assert page.get_by_role('slider').get_attribute('aria-valuetext')
                        page.reload()
                        page.evaluate('document.fonts.ready')
                    if os.environ.get('TIME_SHOTS'):
                        page.screenshot(path=Path(os.environ['TIME_SHOTS'])/f'{name}-{lang}-{width}.png')
                    assert page.evaluate('() => {' + review + '\nreturn checkTimeTrial()}') == 'ok'
                    page.locator('#ob-versheet [role=status]').wait_for()
                    assert page.locator('#ob-versheet a[data-design]').count() == 3
                page.locator('#ob-versheet a[data-design=tree]').click()
                page.wait_for_url(base+'design/tree/')
                page.goto(base)
                page.wait_for_url(base if lang == 'en' else base+'design/tree/')
                page.close()
        browser.close()


if __name__ == '__main__':
    if '--browser' in sys.argv:
        browser()
    else:
        unittest.main()
