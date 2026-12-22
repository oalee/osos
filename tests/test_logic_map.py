"""Offline public projections. Run python3 -B tests/test_logic_map.py."""
import os
import unittest
from unittest.mock import patch

from bs4 import BeautifulSoup
import test_uxfix03 as fixture
import logic_map
import paper_results


class Map(unittest.TestCase):
    def test_closed(self):
        with patch.dict(os.environ, OSOS_LOGIC_MAP='true'):
            logic_map.build(None)

    def test_sparse_and_private(self):
        rows = [dict(kind='idea', project=['example'], title=text, url='/en/ideas/shared/')
                for text in ['Plain idea', 'I-123', '/home/example']]
        rows.append(dict(kind='problem', project=['other'], title='Other', url='/en/problems/other/'))
        groups = logic_map.extract('example', {}, {}, '', {}, rows)
        html = logic_map.render(groups)
        self.assertEqual(html.count('Nothing linked yet'), 6)
        self.assertIn('Plain idea', html)
        self.assertNotRegex(html, 'I-123|/home|Other|help check')
        private = logic_map.extract('wlf-propaganda', {}, {}, '<article id="reading">private</article>',
                                    {'doubts': [dict(statement='private')]}, rows)
        self.assertFalse(any(private.values()))

    def test_private_catalog_rows_are_omitted(self):
        item = dict(kind="problem", project=["sample"], title="Hidden", url="/en/problems/h/")
        results = dict(claims=[dict(statement="Unreleased", state="held")])
        questions = {"q": dict(title="Unlisted", url="/en/questions/q/", listed=False)}
        paper = dict(questions=[dict(slug="q")])
        items = [dict(item, private=True), dict(item, url="/en/problems/uabcdef12/")]
        groups = logic_map.extract("sample", paper, questions, "", results, items)
        self.assertFalse(any(groups.values()))
        groups = logic_map.extract("sample", dict(draft=True), {}, "", {}, [item])
        self.assertFalse(any(groups.values()))

    def test_reader_section_and_broken_citation(self):
        html = ('<article id="reading"><section id="test-plan"><h2>MVP and test plan</h2></section>'
                '<p id="p-3-17">Doubts are lost at the decision. <a href="#ref-1">1</a></p></article>')
        groups = logic_map.extract('open-science-civic-tech', {}, {}, html, {}, [])
        self.assertEqual(groups['method'][0].url, '#test-plan')
        self.assertTrue(groups['claims'][0].gap)

    @patch.dict(os.environ, OSOS_LOGIC_MAP='1')
    def test_results(self):
        data = dict(slug='example', claims=[dict(statement='A < B', source='Reviewed work')],
                    findings=[], doubts=[dict(statement='Uncertain', settle='New data')])
        with patch.object(paper_results.report_pages, 'result', return_value=''):
            _, page = paper_results.render(data, dict(url='/en/example/', title='Example'), False)
        groups = logic_map.extract('example', {}, {}, '', data, [])
        html = BeautifulSoup(logic_map.render(groups), 'html.parser')
        self.assertEqual(html.text.count('no source yet'), 1)
        self.assertIn('A < B', html.text)
        self.assertIn('Reviewed work', html.text)
        self.assertEqual(html.find('a', string='help check this')['href'], '/en/contribute/#paper')
        for link in html.select('a[href*="/results/"]'):
            self.assertIn('id="' + link['href'].split('#')[1] + '"', page)

    def build(self):
        reader = fixture.Reader()
        reader.setUp()
        catalog = reader.build_papers()
        dist = reader.dist
        (dist / 'api/items.json').write_text('[]')
        for slug in catalog['papers']:
            if slug != 'wlf-propaganda':
                (dist / 'api/papers' / slug / 'results.json').write_text('{}')
        for paper in catalog['papers'].values():
            self.assertFalse(dist.html(paper['url']).select('#paper-summary a[href="#logic-map"]'))
        logic_map.build(dist)
        return catalog, dist

    @patch.dict(os.environ, OSOS_LOGIC_MAP='1')
    def test_pages(self):
        catalog, dist = self.build()
        logic_map.build(dist)
        for slug, paper in catalog['papers'].items():
            page = dist.html(paper['url'])
            self.assertEqual(len(page.select('#logic-map')), 1)
            if slug == 'open-science-civic-tech':
                self.assertTrue(page.select_one('.rp-about:not([open]) #logic-map'))
            else:
                self.assertEqual(len(page.select('#paper-summary a[href="#logic-map"]')), 1)
            section = page.select_one('section#logic-map[lang=en][dir=ltr]')
            self.assertEqual(len(section.select('ol > li > h3')), 6)
            self.assertTrue(section.find(id=section['aria-labelledby']))
            self.assertFalse(section.select('script, [tabindex], a:not([href])'))
            self.assertNotRegex(section.text, r'\b[A-Z]-\d+|/home/|site/projects')
            for link in section.select('a[href^="#"]'):
                self.assertIsNotNone(page.find(id=link['href'][1:]))
            if slug == 'wlf-propaganda':
                self.assertNotRegex(section.text.lower(), r'@|thesis|\d{4}|help check')
                self.assertEqual(len(section.select('a')), 3)
            if slug == 'open-science-civic-tech':
                for target in ['#p-1-1', '#p-1-3', '#p-2-1', '#ref-12', '#p-3-17',
                               '/en/questions/research/testing-revisions/']:
                    self.assertTrue(section.find('a', href=target), target)
                self.assertIn('Eisen', section.text)
        css = (dist / 'en/_app/logic-map.css').read_text()
        for rule in [':focus-visible', 'min-width: 48rem', 'overflow-wrap: anywhere', '--ob-text']:
            self.assertIn(rule, css)

    @unittest.skipUnless(os.environ.get('LOGIC_MAP_BROWSER') == '1', 'optional offline Playwright')
    @patch.dict(os.environ, OSOS_LOGIC_MAP='1')
    def test_keyboard_and_layout(self):
        from playwright.sync_api import sync_playwright
        catalog, dist = self.build()
        styles = ''.join((fixture.ROOT / 'shell' / name).read_text()
                         for name in ('topbar.css', 'look.css', 'papers.css', 'logic-map.css'))
        with sync_playwright() as runtime:
            browser = runtime.chromium.launch()
            page = browser.new_page(offline=True)
            for paper in catalog['papers'].values():
                section = dist.html(paper['url']).select_one('#logic-map')
                for width in (375, 1366):
                    page.set_viewport_size(dict(width=width, height=800))
                    for theme in ('light', 'dark'):
                        page.set_content(f'<html data-theme="{theme}"><style>{styles}</style>'
                                         f'<body class="rp-page"><main class="rp">{section}</main></body></html>')
                        self.assertTrue(page.evaluate('document.documentElement.scrollWidth <= innerWidth'))
                        self.assertEqual(page.get_by_role('region', name='Logic map').count(), 1)
                        self.assertEqual(page.get_by_role('heading', level=3).count(), 6)
                        page.keyboard.press('Tab')
                        self.assertTrue(page.locator('#logic-map a:focus-visible').count())
                        if section.summary:
                            page.locator('#logic-map summary').first.focus()
                            page.keyboard.press('Enter')
                            self.assertEqual(page.locator('#logic-map details[open]').count(), 1)
            browser.close()


if __name__ == '__main__':
    unittest.main()
