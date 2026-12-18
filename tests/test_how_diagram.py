"""Offline regression tests. Run python3 -B tests/test_how_diagram.py."""
import ast
import gzip
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit

from bs4 import BeautifulSoup
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import contribute_page
import fa_check
import how_page
import problems

PROBLEM = 'research-behind-paywalls'
SOURCE = f'site/problems/{PROBLEM}.yml'


def parse(path):
    return BeautifulSoup(path.read_text(encoding='utf-8'), 'html.parser')


class Cycle(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.dist = Path(tmp.name) / 'html'
        for lang in ('en', 'fa'):
            (cls.dist / lang).mkdir(parents=True)
        for script in ('landing.py', 'how_page.py'):
            subprocess.run([sys.executable, '-B', ROOT / 'tools' / script, cls.dist], check=True)
        cls.home = {l: parse(cls.dist / l / 'index.html') for l in ('en', 'fa')}
        cls.how = {l: parse(cls.dist / l / 'how-it-works/index.html') for l in cls.home}

    def test_one_sequence_and_both_guides(self):
        for lang, page in self.home.items():
            fa = lang == 'fa'
            section = page.select_one('section[aria-labelledby=h-sys]')
            cycle = section.select_one('.hc')
            self.assertEqual(cycle, self.how[lang].select_one('#design .hc'))
            self.assertEqual(len(page.select('.ld-steps > li')), 4)
            self.assertTrue(page.select_one('#video'))
            self.assertEqual([a['href'] for a in section.select('.ld-gos a')],
                             [f'/{lang}/how-it-works/{suffix}' for suffix in ('', '#parts')])
            self.assertEqual(len(cycle.select('ol[role=list] > li > a[href]')), 6)
            self.assertEqual([mark.text for mark in cycle.select('.hc-mark')],
                             list('۱۲۳۴۵۶' if fa else '123456'))
            self.assertFalse(cycle.select('[tabindex], [hidden], script, img, a button, a .gl'))
            self.assertTrue(cycle.select_one('.gl[data-term=git]'))
            for svg in cycle.select('svg'):
                self.assertEqual(svg['focusable'], 'false')
                self.assertTrue(svg.get('aria-hidden') == 'true' or svg.find_parent(attrs={'aria-hidden': 'true'}))
            for doc in (page, self.how[lang]):
                self.assertEqual(doc.html['dir'], 'rtl' if fa else 'ltr')
                self.assertEqual(len(doc.select('link[href="/en/_app/how-cycle.css"]')), 1)
                self.assertFalse(doc.select('.ld-map, .hw-fig'))
            self.assertNotRegex(cycle.text, r'/home/|/tmp/|file:|\b[A-Z]+-\d+\b')
            if fa:
                self.assertFalse(fa_check.check(f'<html lang="fa" dir="rtl">{cycle}</html>')['counts'])
                self.assertNotRegex(cycle.text, '[0-9]')
                self.assertIn('هوش مصنوعی', cycle.select_one('.hc-label').text)
            else:
                self.assertIn('AI', cycle.select_one('.hc-label').text)
                self.assertEqual([a.find(string=True, recursive=False).strip() for a in section.select('.ld-gos a')],
                                 ['How OSOS works', 'The system design'])

    @patch.object(problems, 'messages', return_value=[])
    def test_follow_the_edit(self, _messages):
        data = yaml.safe_load((ROOT / SOURCE).read_text())
        contribute_page.build(self.dist)
        for lang, home in self.home.items():
            fact = 'دست‌کم ۲۸٪' if lang == 'fa' else 'at least 28%'
            problem = BeautifulSoup(problems.page(data, {}, {}, lang=lang), 'html.parser')
            self.assertIn(fact, problem.select_one('#known').text)
            self.assertTrue(problem.select_one('#known .unk'))
            cycle = home.select_one('.hc')
            draft, revision = cycle.select('.hc-text strong')
            self.assertNotIn(fact, draft.text.lower())
            self.assertIn(fact, revision.text.lower())
            self.assertTrue(cycle.select_one('li:last-child .hc-next').text.endswith(('?', '؟')))
            expected = [f'/{lang}/problems/{PROBLEM}/', f'/{lang}/contribute/#platform',
                        f'/{lang}/problems/{PROBLEM}/#known', f'/{lang}/decisions/',
                        '/git/osos/osos/commits/branch/main/' + SOURCE,
                        f'/{lang}/problems/{PROBLEM}/#known', f'/{lang}/how-it-works/#recursive']
            self.assertEqual([a['href'] for a in cycle.select('a')], expected)
            pages = {f'/{lang}/contribute/': parse(self.dist / lang / 'contribute/index.html'),
                     f'/{lang}/how-it-works/': self.how[lang], f'/{lang}/problems/{PROBLEM}/': problem}
            for a in home.select('section[aria-labelledby=h-sys] a'):
                url = urlsplit(a['href'])
                if url.fragment:
                    self.assertTrue(pages[url.path].find(id=url.fragment), a['href'])
        self.assertTrue((ROOT / 'reader/src/pages/[lang]/decisions/index.astro').is_file())

    def test_search_text_and_translation(self):
        cfg = how_page.config()
        md = (ROOT / 'site/how-it-works.md').read_text()
        po = (ROOT / 'locales/fa/LC_MESSAGES/how-it-works.po').read_text()
        translations = {}
        for entry in po.split('\n\n'):
            if '\nmsgid ' in entry and 'fuzzy' not in entry:
                a, b = entry.split('\nmsgid ', 1)[1].split('\nmsgstr ')
                translations[ast.literal_eval('(' + a + ')')] = ast.literal_eval('(' + b + ')')
        for en, fa in zip(*(how_page.cycle_words(cfg[l]['design']['cycle']) for l in self.home), strict=True):
            self.assertIn(en, md)
            self.assertEqual(translations[en], fa)

    def test_small_static_component(self):
        css = (self.dist / 'en/_app/how-cycle.css').read_bytes()
        self.assertIn(b':focus-visible', css)
        self.assertNotIn(b'url(', css)
        for page in self.home.values():
            self.assertLess(len(gzip.compress(css)) + len(gzip.compress(str(page.select_one('.hc')).encode())), 4096)


if __name__ == '__main__':
    unittest.main()
