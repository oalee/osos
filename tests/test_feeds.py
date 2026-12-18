"""Offline, using only a temporary public repository and fabricated build outputs."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools'))
import fa_check
import feeds
import papers

A = '{http://www.w3.org/2005/Atom}'


class Feeds(unittest.TestCase):
    def git(self, *args):
        subprocess.run(['git', '-c', 'user.name=Fixture', '-c', 'user.email=private@example.invalid',
                        *args], cwd=self.root, check=True, stdout=subprocess.DEVNULL)

    def put(self, path, data):
        file = self.root/path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(data if isinstance(data, str) else json.dumps(data))

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.dist = self.root/'out'
        self.git('init', '-q')
        self.paper = dict(title='Science & art', title_fa='علم و هنر', url='/en/papers/art/',
                          project='/en/projects/art/', code_url='#code', source='art.md',
                          summary='Short', summary_fa='کوتاه', status='Draft')
        self.put('out/en/feeds/wlf-propaganda.atom', 'stale')
        self.put('out/fa/feeds/blind.atom', 'stale')
        self.put('out/api/papers.json', dict(papers={'art': self.paper, 'wlf-propaganda': {},
                                                     'blind': {}}))
        self.put('site/map/graph.yml', dict(projects=[dict(slug='art'), dict(slug='blind', blind=True)],
                 claims=[dict(id='secret-key', paper='art', status='accepted', statement='claim'),
                         dict(id='pending', paper='art', status='pending', statement='claim')]))
        self.put('site/decisions.md', '## OSOS platform\n### D-120 · Decision · accepted (2026-01-02)\n'
                 '**Use a library**\n## wlf-propaganda: study\n'
                 '### D-222 · Decision · accepted (2026-01-03)\n**secret**\n')
        self.put('site/projects/art/paper.yml', 'title: Art')
        self.put('site/projects/art/art.md', 'first')
        self.put('site/projects/art/checks.yml', dict(checks=[
            dict(id='secret-report', kind='possible-error', state='open', text='secret'),
            dict(id='private', kind='error', state='pending')]))
        self.put('site/projects/art/study/findings.yml', [dict(id='secret-study', statement='found')])
        self.put('out/api/papers/art/results.json', dict(slug='art', claims=[dict(statement='claim')],
                                                       findings=[dict(statement='found')]))
        self.put('out/api/papers/art/versions.json', dict(versions=[
            dict(number=1, day='2026-01-01', commit='secret')]))
        self.git('add', 'site')
        self.git('commit', '-qm', 'initial')
        for action in ('accept', 'decline'):
            self.put('site/projects/art/art.md', action)
            self.git('commit', '-qam', f'secret\n\nChange: {action}\nSuggested-by: گل\n'
                     'Suggested-by: Fern\nSuggested-by: acct_secret\nSuggested-by: private@example.invalid\nChange-request: secret')
        self.releases = [dict(created=1770000000, name='secret', message='/home/secret')]
        feeds.build(self.dist, self.releases, self.root)

    def read(self, lang, name):
        return (self.dist/lang/'feeds'/(name+'.atom')).read_bytes()

    def test_atom(self):
        self.assertEqual(len(list(self.dist.rglob('*.atom'))), 4)
        for lang in ('en', 'fa'):
            for name, count in [('site', 3), ('art', 5)]:
                raw = self.read(lang, name).decode()
                self.assertNotRegex(raw, r'secret|private|@|/home/|D-120|wlf|blind')
                root = ET.fromstring(raw)
                self.assertEqual(root.tag, A+'feed')
                self.assertEqual(root.get('{http://www.w3.org/XML/1998/namespace}lang'), lang)
                self.assertEqual(root.findtext(A+'id'), feeds.ORIGIN+f'/{lang}/feeds/{name}.atom')
                entries = root.findall(A+'entry')
                self.assertEqual(len(entries), count)
                self.assertEqual(len({e.findtext(A+'id') for e in entries}), count)
                self.assertIn('گل, Fern' if name == 'art' else 'Use a library', raw)
                for e in entries:
                    self.assertTrue(e.find(A+'link').get('href').startswith(feeds.ORIGIN+'/'))
                    self.assertTrue(e.findtext(A+'title'))
                    self.assertRegex(e.findtext(A+'updated'), r'T\d\d:\d\d:\d\dZ$')

    def test_repeat_and_append(self):
        before = self.read('en', 'site')
        feeds.build(self.dist, self.releases, self.root)
        self.assertEqual(before, self.read('en', 'site'))
        feeds.build(self.dist, [dict(created=1780000000, name='next')]+self.releases, self.root)
        def ids(raw):
            return {e.findtext(A+'id') for e in ET.fromstring(raw).findall(A+'entry')}
        self.assertLess(ids(before), ids(self.read('en', 'site')))

    def test_reject_duplicate_and_unsafe(self):
        with self.assertRaises(ValueError):
            feeds.build(self.dist, self.releases*2, self.root)
        for text in ('/tmp/private', 'D-001', 'private@example.invalid'):
            with self.assertRaises(ValueError):
                feeds.public(text)

    def test_follow(self):
        for lang, label in [('en', 'Follow'), ('fa', 'دنبال کردن')]:
            html = papers.hub(self.dist, 'art', self.paper, lang, {}, set())
            self.assertIn('<details class="rp-follow"><summary>'+label+'</summary>', html)
            self.assertEqual(html.count('class="rp-more"'), 1)
            if lang == 'fa':
                follow = html.split('<details class="rp-follow">')[1].split('</details>')[0]
                self.assertNotIn('Atom', follow)
                self.assertIn('اتم', follow)
                self.assertFalse(fa_check.check(follow)['counts'].get('english'))
            for name in ('art', 'site'):
                self.assertIn(f'href="/{lang}/feeds/{name}.atom"', html)
            self.assertNotIn('.atom', papers.hub(self.dist, 'wlf-propaganda', self.paper, lang, {}, set()))


if __name__ == '__main__':
    unittest.main()
