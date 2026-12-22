"""Offline system diagram regressions. Run python3 -B tests/test_how_diagram.py."""
from copy import copy
import gzip
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

from bs4 import BeautifulSoup
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import contribute_page
import how_page
import landing_home


def parse(html):
    return BeautifulSoup(html, 'html.parser')


def render(lang):
    cfg = yaml.safe_load((ROOT / 'site/landing.yml').read_text())
    home = dict(cfg['home'], provenance=cfg['home_provenance'], _langs=['en', 'fa'])
    return (parse(landing_home.page(home, lang, '<video></video>', None, None)),
            parse(how_page.page(how_page.config(), lang)))


class SystemDiagram(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home, cls.how = render('en')
        cls.section = cls.home.select_one('section[aria-labelledby=h-sys]')
        cls.flow = cls.section.select_one('.hs')
        cls.parts = cls.flow.select('ol[role=list] > li')
        cls.css = (ROOT / 'shell/how-system.css').read_bytes()

    def test_one_list_on_both_pages(self):
        how = copy(self.how.select_one('#design .hs'))
        self.assertIn('reproduction reports are planned', how.select_one('.hs-checks').text)
        self.assertNotIn('Reviewers check sources', how.text)
        self.assertIn('Reviewers check sources', self.flow.select_one('.hs-checks').text)
        how.select_one('.hs-checks').replace_with(copy(self.flow.select_one('.hs-checks')))
        self.assertEqual(self.flow, how)
        for page in (self.home, self.how):
            self.assertEqual(len(page.select('.hs')), 1)
            self.assertEqual(len(page.select('link[href="/en/_app/how-system.css"]')), 1)
            self.assertFalse(page.select('.hc, [href$="/how-cycle.css"]'))
        self.assertTrue(self.home.select_one('#video video'))
        self.assertEqual(len(self.home.select('.ld-steps > li')), 4)
        self.assertEqual([a['href'] for a in self.section.select('.ld-gos a')],
                         ['/en/how-it-works/', '/en/how-it-works/#parts'])
        self.assertTrue(self.how.select_one('#parts'))
        self.assertTrue(self.how.select_one('#recursive a[href="/en/decisions/#opening-writing"]'))

    def test_every_part_and_destination_in_reading_order(self):
        targets = [
            ('inputs', '/en/questions/', '/en/ideas/', '/en/problems/'),
            ('people', '/en/people/', '/account/signup/'),
            ('projects', '/en/projects/', '/en/papers/'),
            ('proposals', '/en/contribute/#paper'),
            ('checks', '/en/contribute/review/'),
            ('decisions', '/en/decisions/'),
            ('releases', '/versions/', '/en/papers/open-science-civic-tech/changes/', '/git/osos'),
        ]
        for item, (key, *urls) in zip(self.parts, targets, strict=True):
            with self.subTest(key=key):
                self.assertEqual(item['class'], ['hs-' + key])
                self.assertEqual(item.select_one('a.hs-name')['href'], urls[0])
                self.assertEqual([a['href'] for a in item.select('a[href]')], urls)
                self.assertTrue(item.select_one('.hs-caption').get_text(strip=True))
                self.assertTrue(all(a.get_text(strip=True) for a in item.select('a')))
        cfg = contribute_page.read('contribute.yml')
        guide = parse(contribute_page.page(cfg, 'en', 7, True, True))
        self.assertTrue(guide.select_one('#paper [data-paper=open-science-civic-tech]'))
        checks = parse(contribute_page.page(cfg, 'en', 7, True, True, selected='review'))
        self.assertTrue(checks.select_one('[data-action=reproduce]'))
        self.assertTrue(checks.select_one('[data-action=review]'))

    def test_flow_and_limits_are_in_the_text(self):
        self.assertIn('AI can draft. Only people decide.', self.flow.select_one('.hs-intro').text)
        self.assertIn('by invitation', self.flow.select_one('.hs-access').text)
        for part, terms in zip(self.parts, (
            ('ideas', 'problems', 'questions', 'topic'),
            ('account', 'profile', 'sign up', 'free'),
            ('git repository', 'online editor', 'co-write', 'live', 'comments', 'suggestions'),
            ('open paper', 'sign in', 'private copy', 'send a proposal'),
            ('reviewers', 'sources', 'error reports', 'people who repeated the work'),
            ('author', 'accept all or part', 'ask for changes', 'credit', 'words they accept'),
            ('site and paper versions', 'paragraph', 'public releases', 'history', 'git mirrors', 'developers'),
        ), strict=True):
            for term in terms:
                self.assertIn(term, part.get_text(' ', strip=True).lower())
        self.assertIn('new questions', self.flow.select_one('.hs-feedback').text)
        self.assertNotRegex(str(self.flow), r'paywalls|28%|/edit/|wlf|/home/|/tmp/|file:|\b[A-Z]+-\d+\b')

    def test_static_reading_keyboard_and_budget(self):
        self.assertEqual((self.flow['lang'], self.flow['dir']), ('en', 'ltr'))
        self.assertFalse(self.flow.select('[tabindex], [hidden], [aria-hidden], img, svg, [onclick], a .gl, a button'))
        self.assertEqual(len(self.flow.select('.gl[data-term=git]')), 1)
        self.assertNotIn('data-how', self.flow.attrs)
        self.assertEqual(len(self.flow.select('script')), 1)
        self.assertIn('get("how")==="b"', self.flow.script.string)
        self.assertIn(b':focus-visible', self.css)
        self.assertNotRegex(self.css, rb'url\(|animation|transition|#[a-fA-F0-9]{3,6}\b')
        self.assertLess(len(gzip.compress(self.css)) + len(gzip.compress(str(self.flow).encode())), 4096)

    def test_search_text_and_paused_language(self):
        cfg = how_page.config()
        md = (ROOT / 'site/how-it-works.md').read_text()
        self.assertNotIn('Imagine an edit', md)
        for line in how_page.diagram_words(cfg['en']['design']):
            self.assertIn(line, md)
            self.assertNotIn('](', line)
        # A partial translation must never pair unrelated paragraphs by position.
        home, how = render('fa')
        self.assertEqual(home.select_one('.hc'), how.select_one('#design .hc'))
        for page in (home, how):
            self.assertTrue(page.select_one('html[dir=rtl] .hc'))
            self.assertTrue(page.select_one('link[href="/en/_app/how-cycle.css"]'))
            self.assertFalse(page.select('.hs'))
        with (patch.object(how_page, 'config', return_value=cfg),
              patch.object(how_page, 'open') as output, patch('builtins.print')):
            how_page.text()
        output.assert_called_once_with(str(ROOT / 'site/how-it-works.md'), 'w', encoding='utf-8')
        output.return_value.write.assert_called_once_with(md)

    def test_caption_markup_is_restricted_and_direction_is_local(self):
        t = how_page.config()['en']
        t['dir'] = 'rtl'
        t['design']['flow']['parts'][0]['text'] = '<b>test</b> [x](//example.org) [y](javascript:bad) [z](/safe/)'
        flow = parse(how_page.diagram(t, 'xx'))
        self.assertTrue(flow.select_one('.hs[dir=rtl][lang=xx]'))
        self.assertFalse(flow.select('b'))
        self.assertEqual([a['href'] for a in flow.select('.hs-inputs .hs-caption a')], ['/safe/'])


if __name__ == '__main__':
    unittest.main()
