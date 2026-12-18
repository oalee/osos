"""Offline Git fixtures. Uses the same local Node and diff dependency as WRITER-04."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import paper_history as history
import papers


class PaperHistory(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.source = self.root/'paper.md'
        self.dist = self.root/'out'
        (self.dist/'en/_app').mkdir(parents=True)
        people = self.root/'site/people'
        people.mkdir(parents=True)
        for key, name in [('acct-seven', 'River'), ('acct-nine', 'Oak')]:
            (people/f'{key}.yml').write_text(f'id: {key}\ndisplay_name: {name}\n')
        self.git('init', '-q')
        self.git('config', 'user.name', 'Unpublished Author')
        self.git('config', 'user.email', 'hidden@example.invalid')

    def git(self, *args):
        return subprocess.check_output(['git', *args], cwd=self.root, text=True)

    def commit(self, text, message):
        self.source.write_text(text)
        self.git('add', 'paper.md')
        self.git('-c', 'commit.gpgsign=false', 'commit', '-qm', message)

    def test_credit_private_marks_and_routes(self):
        initial = '# Paper\n\n## Method\n\nA red\nstone lies here.\n\nLast note.'
        self.commit(initial, 'First draft\n\nMade-by: AI')
        self.commit(initial + '{++private words++}{>>private comment<<}', 'Private subject\n\nChange: suggest')
        self.commit(initial.replace('red', 'blue'), '''Clarify colour in secret-key /home/fixture/paper.md hidden@example.invalid D-038

Change: accept
Change-request: secret-key
Thread: abcxyz
Suggested-by: acct-seven
Co-authored-by: Oak <oak@example.invalid>
Made-by: person''')
        url = '/en/papers/fixture/'
        assets = history.build(self.root, self.dist, self.source, dict(title='Test', title_fa='آزمون'), url)
        self.assertIn('data-history="/en/papers/fixture/history.json"', assets)
        self.assertNotIn('blue', assets)
        data = json.loads((self.dist/'en/papers/fixture/history.json').read_text())
        first, second = data['events']
        self.assertTrue(first['ai'])
        self.assertFalse(second['ai'])
        self.assertEqual(second['people'], ['River', 'Oak'])
        self.assertEqual(second['proposals'], [1])
        self.assertEqual(second['day'], self.git('log', '-1', '--format=%as').strip())
        self.assertEqual(data['paragraphs']['p-method-1'], [[1, 0], [0, 1]])
        self.assertEqual(data['paragraphs']['p-method-2'], [[0, 2]])
        self.assertEqual(history.snapshot(initial, None, [])[1][0], (5, 6))
        for lang in ('en', 'fa'):
            folder = self.dist/lang/'papers/fixture/changes'
            page = (folder/'index.html').read_text()
            self.assertIn(f'/{lang}/papers/fixture/changes/2/', page)
            self.assertIn('Clarify colour', page)
            self.assertIn('Accepted proposal 1' if lang == 'en' else 'پیشنهاد پذیرفته‌شدهٔ 1', page)
            diff = (folder/'2/index.html').read_text()
            self.assertIn('<del>red</del>', diff)
            self.assertIn('<ins>blue</ins>', diff)
        public = ''.join(p.read_text() for p in self.dist.rglob('*') if p.suffix in ('.html', '.json'))
        for term in ('private', 'secret-key', 'abcxyz', 'acct-seven', 'Unpublished Author', '@',
                     '/home', 'D-038', self.git('rev-parse', 'HEAD').strip()):
            self.assertNotIn(term.lower(), public.lower())

    def test_move_split_and_stale_preview(self):
        self.commit('First sentence. Second sentence.\n\nStable text.', 'First')
        self.commit('Stable text.\n\nFirst sentence.\n\nSecond sentence.', 'Split\n\nOSOS-Author: acct-nine')
        data = history.history(self.root, self.source)
        self.assertEqual(data['events'][1]['people'], ['Oak'])
        for key in ('p-intro-2', 'p-intro-3'):
            self.assertEqual(data['paragraphs'][key][-1], (0, 0))
            self.assertEqual(data['paragraphs'][key][0][0], 1)
        self.source.write_text('Uncommitted')
        self.assertIsNone(history.history(self.root, self.source))

    def test_myst_bilingual(self):
        self.commit('## Header\n\n- **A** [link](local.md)\n- Same\n- Same', 'Initial')
        url = '/en/design/'
        for route, text in [(url, '<p><b>A</b> link</p><p>Same</p><p>Same</p>'),
                            ('/fa/design/', '<p>پیوند</p><p>یکی</p><p>یکی</p>')]:
            papers.page(self.dist, route, 'Test', papers.END + text)
        for _ in range(2):
            history.annotate_myst(self.dist, url, self.source)
        data = history.history(self.root, self.source, parse=history.myst_snapshot)
        for route in (url, '/fa/design/'):
            html = papers.path(self.dist, route).read_text()
            for key in data['paragraphs']:
                self.assertEqual(html.count(f'data-history-key="{key}"'), 1)

    def test_full_rewrite_and_untrusted_subject(self):
        self.commit('Start.\n\nOld.\n\nEnd.', 'Start')
        self.commit('Start.\n\nNew.\n\nEnd.', 'Unpublished Author: <script> I-099\n\nOSOS-Made-by: AI')
        data = history.history(self.root, self.source)
        self.assertEqual(data['paragraphs']['p-intro-2'], [(1, 0), (0, 1)])
        self.assertTrue(data['events'][1]['ai'])
        self.assertEqual(data['events'][1]['summary'], '<script> …')
        history.build(self.root, self.dist, self.source, dict(title='Test', title_fa='آزمون'), '/en/test/')
        self.assertIn('&lt;script&gt;', (self.dist/'en/test/changes/index.html').read_text())

    def test_missing_and_deleted(self):
        self.assertIsNone(history.history(self.root, self.source))
        self.commit('Keep.\n\nRemove.', 'Start')
        self.commit('Keep.', 'Remove last paragraph')
        data = history.history(self.root, self.source)
        self.assertEqual(data['events'][-1]['edits'][0][0], 'removed')
        self.assertEqual(data['paragraphs'], {'p-intro-1': [(0, 0)]})


if __name__ == '__main__':
    unittest.main()
