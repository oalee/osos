"""Offline contributor hooks. Pass a built DIST to verify the reader and entry links too."""
import json
import re
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import contribute_page as guide
import tasks
import problems

DIST = Path(sys.argv.pop(1)) if len(sys.argv) > 1 and not sys.argv[1].startswith('-') else None


def parse(file):
    return BeautifulSoup(file.read_text(), 'html.parser')


class Contributor(unittest.TestCase):
    def setUp(self):
        self.cfg = guide.read('contribute.yml')

    @unittest.skipUnless(shutil.which('node'), 'requires Node')
    def test_interactions(self):
        subprocess.run(['node', 'tests/contribute.mjs'], cwd=ROOT, check=True)

    def test_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            dist = Path(tmp)
            question = dist / 'fa/questions/example/index.html'
            question.parent.mkdir(parents=True)
            question.touch()
            tasks.build(dist)
            guide.build(dist)
            for lang in ('en', 'fa'):
                t = self.cfg[lang]
                doc = parse(dist / lang / 'contribute/index.html')
                self.assertEqual(doc.html['dir'], 'rtl' if lang == 'fa' else 'ltr')
                self.assertEqual([h.text for h in doc.select('h1')], [t['door']['h1'].format(paper="Carrying ideas further: open science as civic technology")])
                if lang == 'en':
                    self.assertNotRegex(doc.main.text, r'/home/|\b[A-Z]-\d{3}|WLF')
                    self.assertTrue(doc.select_one('#growth:not([open]) .tiles'))
                    self.assertTrue(doc.select_one('header .starters'))
                    self.assertFalse(doc.select('#plain'))
                    wlf = doc.select_one('[data-paper=wlf-propaganda]')
                    self.assertFalse(wlf.select('details'))
                    self.assertIn(t['wlf']['off'], wlf.text)
                    self.assertEqual([a['href'] for a in wlf.select('a')], ['/en/wlf-paper/', '/en/wlf-method/'])
                    continue
                self.assertIn(t['form']['off_h'], doc.main.text)
                self.assertEqual(len(doc.select('#ask li')), 4)
                self.assertFalse(doc.select('form, input, [disabled]'))
                self.assertEqual({e['data-error'] for e in doc.select('[data-error]')}, set(t['form']['errors']))
                self.assertNotRegex(doc.main.text, r'\{\w+\}|/home/|\b[A-Z]-\d{3}|WLF')
                self.assertIn('۷ روز' if lang == 'fa' else '7 days', doc.main.text)
                self.assertIn(t['platform']['decide']['proposed'], doc.aside.text)
                self.assertNotIn(t['platform']['tasks_none'], doc.main.text)
                self.assertEqual(len(doc.select('.areas li')), 5)
                self.assertEqual(len(doc.select('#platform .resources a')), 5)
                self.assertEqual(len(doc.select('.steps')), 2)
                for steps in doc.select('.steps'):
                    self.assertEqual([e['data-state'] for e in steps.select('li details[open]')],
                                     ['off', 'off', 'invite', 'proposed'])
                    self.assertEqual(len(steps.select('summary h3')), 4)
                    self.assertEqual(len(steps.select('dl dt')), 6)
                    for card in steps.select('[data-state=off]'):
                        self.assertTrue(card.select_one('p.note').text)
                        self.assertFalse(card.select('dl, p:not(.note)'))
                if lang == 'fa':
                    self.assertFalse(doc.select('#paper, [data-paper]'))
                    self.assertNotIn(t['plain']['none'], doc.main.text)
                    self.assertEqual({a['href'] for a in doc.select('#plain a')},
                                     {'/fa/questions/?tab=help', '/fa/faq/', '/fa/learn/'})
                    self.assertTrue(doc.select_one('bdi[dir=ltr]').text)
                for item in t['platform']['dev']:
                    href = self.cfg['links'][item['href']].format(lang=lang)
                    self.assertTrue(doc.select_one(f'#platform a[href="{href}"]'))
            self.assertNotIn('WLF paper/', (ROOT / 'shell/paper.js').read_text())

    def test_contribution_links(self):
        for lang in ('en', 'fa'):
            reason = f'/{lang}/decisions/#opening-writing'
            words = problems.words(lang)
            self.assertEqual(words['list']['raise_url'], reason)
            self.assertEqual(words['s3']['why_url'], reason)
            self.assertEqual(guide.read('how-it-works.yml')[lang]['recursive']['honest_link']['href'], reason)

    def test_proposal_and_question_sources(self):
        project = (ROOT / 'site/start-a-project.md').read_text()
        translated = (ROOT / 'locales/fa/LC_MESSAGES/start-a-project.po').read_text()
        for text in (project, translated):
            self.assertNotRegex(text, r'\b[A-Z]-[0-9]{3}\b|/home/')
        self.assertIn('ارسال اینترنتی فعلاً بسته است', translated)
        # Compare changed PO entries with the Markdown without requiring gettext.
        for original, localized in re.findall(r'^msgid (".+")\nmsgstr (".+")$', translated, re.M):
            self.assertIn(json.loads(original).strip(), project)
            self.assertTrue(json.loads(localized).strip())
        sources = {
            '/en/contribute/rules/#accounts-and-privacy': (ROOT / 'site/contribute.md').read_text(),
            '/en/contribute/': BeautifulSoup(guide.page(self.cfg, 'en', 7, True, True), 'html.parser').get_text(),
            '/en/start-a-project/': project,
        }
        question = guide.read('qa/qa/how-can-i-take-part.yml')
        claims = question['answers'][0]['claims']
        self.assertEqual(len(claims), 3)
        for claim in claims:
            self.assertNotRegex(claim['source_title'], r'\b[A-Z]-[0-9]{3}\b')
            url = claim['source_url'].removeprefix('https://ososcience.duckdns.org')
            self.assertIn(claim['quote'], sources[url])

    def test_empty_and_closed(self):
        cfg = self.cfg
        cfg['papers'] = []
        for lang in ('en', 'fa'):
            html = guide.page(cfg, lang, 12, False, False)
            if lang == 'en':
                self.assertIn(cfg[lang]['paper']['none'], html)
                self.assertNotIn('class="starters"', html)
                continue
            self.assertIn(cfg[lang]['platform']['tasks_none'], html)
            self.assertIn(cfg[lang]['credit']['none'], html)
            self.assertIn(cfg[lang]['plain' if lang == 'fa' else 'paper']['none'], html)
            self.assertIn('۱۲ روز' if lang == 'fa' else '12 days', html)
        self.assertFalse(any(guide.read('chipin.yml')['ask_to_join'].values()))
        self.assertFalse(guide.read('chipin.yml')['wlf_text'])

    @unittest.skipUnless(DIST, 'pass scratch DIST for the integrated link check')
    def test_links(self):
        for lang in ('en', 'fa'):
            entry = self.cfg[lang]['entry']
            home = DIST / lang
            reason = f'/{lang}/decisions/#opening-writing'
            self.assertTrue(parse(home / 'how-it-works/index.html').find('a', href=reason))
            self.assertTrue(parse(home / 'decisions/index.html').find(id='opening-writing'))
            question = parse(home / 'questions/how-can-i-take-part/index.html')
            self.assertNotRegex(question.main.text, r'\b[A-Z]-[0-9]{3}\b|/home/')
            for source in question.select('article.claim a[href^="https://ososcience.duckdns.org/"]'):
                link = urlsplit(source['href'])
                target = DIST / link.path.strip('/') / 'index.html'
                self.assertTrue(target.is_file(), link.path)
                if link.fragment:
                    self.assertTrue(parse(target).find(id=link.fragment), source['href'])
            label = 'راه‌های مشارکت' if lang == 'fa' else 'Ways to contribute'
            links = question.select(f'article p[lang="{lang}"] a[href^="/{lang}/contribute/?do=source"]')
            self.assertTrue(links)
            self.assertEqual({a.text for a in links}, {label})
            for source, label, fragment in [('index.html', 'landing', ''), ('how-it-works/index.html', 'system', '#platform')]:
                self.assertTrue(parse(home / source).find('a', href=f'/{lang}/contribute/{fragment}', string=entry[label]))
            for slug, paper in json.loads((DIST / 'api/papers.json').read_text())['papers'].items():
                url = paper['url'].replace('/en/', f'/{lang}/')
                doc = parse(DIST / url.strip('/') / 'index.html')
                target = '/fa/contribute/#plain' if lang == 'fa' else f'/en/contribute/?paper={slug}#paper'
                for selector in ('#paper-bar a', '[data-tab=changes]', '[data-tab=errors]'):
                    expected = target
                    if selector == '[data-tab=errors]' and slug == 'open-science-civic-tech':
                        expected = guide.door.context('en', 'error', paper['url'])
                    self.assertEqual(doc.select_one(selector)['href'], expected)
                self.assertEqual(doc.select_one('#paper-bar a').text, entry['paper_bar'])
            for sub in ('', 'rules/', 'tasks/'):
                url = f'/{lang}/contribute/{sub}'
                doc = parse(DIST / url.strip('/') / 'index.html')
                if sub == 'rules/':
                    self.assertIn('MIT', doc.main.text)
                for a in doc.select('main a[href]'):
                    link = urlsplit(urljoin(url, a['href']))
                    if link.netloc:
                        continue
                    if link.path.startswith('/git/'):
                        if '/src/branch/main/' in link.path:
                            self.assertTrue((ROOT / link.path.split('/src/branch/main/')[1]).exists(), link.path)
                        continue
                    file = DIST / link.path.strip('/') / 'index.html'
                    self.assertTrue(file.is_file(), link.path)
                    if link.fragment:
                        self.assertTrue(parse(file).find(id=link.fragment), a['href'])


if __name__ == '__main__':
    unittest.main()
