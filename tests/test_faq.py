"""Offline paper hook with synthetic reader output and no message service."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
import reader_questions as qa
from papers import path, read, DRAFT, FA_DRAFT


class Questions(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.dist = dist = Path(scratch.name)
        (dist/'en/_app').mkdir(parents=True)
        (dist/'api').mkdir()
        projects = {s: {'doors': []} for s in read(ROOT/'site/reader-questions.yml')['papers']}
        (dist/'api/doors.json').write_text(json.dumps(dict(projects=projects, search=[], index={})))
        slot = '<div id="reader-questions"></div>'
        self.assertIn(slot, (ROOT/'reader/src/pages/[lang]/faq/index.astro').read_text())
        for lang in ('en', 'fa'):
            for route in ['projects', 'questions', 'faq', 'how-it-works', 'contribute', 'decisions',
                          'osos-paper', 'wlf-paper', *('projects/'+s for s in projects)]:
                file = path(dist, f'/{lang}/{route}/')
                file.parent.mkdir(parents=True, exist_ok=True)
                content = 'Existing FAQ'+slot if route == 'faq' else 'Original reader'
                if route == 'wlf-paper':
                    content += ' @fixture_handle tweet-canary account-canary'
                file.write_text(f'<html><head></head><body><main><h1>Title</h1>{content}</main></body></html>')
        hook, = (ROOT/'tools/build_hooks').glob('*-papers.sh')
        subprocess.run(['sh', hook], check=True, env=dict(os.environ, ROOT=str(ROOT),
                       DIST=str(dist), PYTHONDONTWRITEBYTECODE='1'))
        self.api = dist/'api/papers.json'
        self.records = json.loads(self.api.read_text())['papers']

    def check_links(self, html):
        for url in re.findall(r'href="([^"]+)"', html):
            if url.endswith('.css'):
                self.assertTrue((self.dist/url.lstrip('/')).is_file())
                continue
            route, _, fragment = url.partition('#')
            target = path(self.dist, route)
            self.assertTrue(target.is_file(), url)
            if fragment:
                self.assertEqual(target.read_text().count(f'id="{fragment}"'), 1, url)

    def test_build(self):
        wlf = self.records['wlf-propaganda']
        wlf['questions'][0]['answer'] = '@fixture_handle tweet-canary'
        wlf['summary'] = 'account-canary'
        self.api.write_text(json.dumps({'papers': self.records}))
        qa.build(self.dist)
        for lang, direction, draft in [('fa', 'rtl', FA_DRAFT), ('en', 'ltr', DRAFT)]:
            faq = path(self.dist, f'/{lang}/faq/').read_text()
            self.assertIn('Existing FAQ', faq)
            self.assertEqual(faq.count(draft), 3)
            self.check_links(faq)
            for slug, paper in self.records.items():
                route = f'/{lang}/papers/{slug}/questions/'
                original = path(self.dist, paper['url'].replace('/en/', f'/{lang}/')).read_text()
                self.assertIn(f'data-tab="questions" href="{route}"', original)
                html = path(self.dist, route).read_text()
                self.assertIn(f'lang="{lang}" dir="{direction}"', html)
                self.assertEqual(html.count(draft), len(paper['questions']))
                self.assertEqual(html.count(paper['url']+'#p-'), len(paper['questions']))
                self.check_links(html)
                self.assertNotRegex(html+faq, r'@|canary|/home/|\b[QID]-\d+|<form|ask-question.js|/say')
                self.assertIn(f'/{lang}/questions/', html)
                if slug == 'wlf-propaganda':
                    self.assertNotRegex(html, r'/edit/|wlf-data|twitter\.com|x\.com/')

    def test_missing_anchor(self):
        file = path(self.dist, '/en/papers/open-science-civic-tech/')
        file.write_text(file.read_text().replace('p-5-9', 'removed'))
        with self.assertRaisesRegex(ValueError, 'p-5-9'):
            qa.build(self.dist)

    def test_opt_in(self):
        data = read(ROOT/'site/reader-questions.yml')
        self.assertIs(data['ask_enabled'], False)
        with patch.object(qa, 'read', return_value=dict(data, ask_enabled=True)):
            qa.build(self.dist)
        for lang in ['fa', 'en']:
            for route in ['faq', 'papers/osos/questions']:
                html = path(self.dist, f'/{lang}/{route}/').read_text()
                self.assertIn('data-question="osos"', html)
                self.assertIn('<textarea', html)
        script = (self.dist/'en/_app/ask-question.js').read_text()
        self.assertIn("fetch('/say'", script)
        self.assertIn("kind: 'remark'", script)
        self.assertIn("part: 'questions'", script)


if __name__ == '__main__':
    unittest.main()
