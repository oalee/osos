"""Offline fixtures for PERF-01. Run with python3 -B tests/test_perf_check.py."""
import gzip
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PIL import Image
import yaml

TOOLS = Path(__file__).resolve().parents[1] / 'tools'
sys.path.insert(0, str(TOOLS))
import figure_sizes
import perf_check
from variant_data import case_panel


class Performance(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def put(self, name, body):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body)
        return path

    def audit(self):
        return perf_check.audit(self.root, yaml.safe_load(perf_check.BUDGET.read_text()))

    def test_graph(self):
        files = {
            'en/learn/index.html': '''<link rel="stylesheet" href="/css/a.css">
              <link rel="preload" as="font" href="/x.woff2">
              <script src="/one.js"></script><script defer src="/one.js"></script>
              <script type="module" src="/two.js"></script><main id="ok" class="used"></main>''',
            'css/a.css': '''@import "b.css"; .gone {color:red} .used{color:black}
              @font-face {font-family:x;src:url(../x.woff2),url(../fallback.ttf)}''',
            'css/b.css': '@import "a.css"; .used {background:url(../img.png)}',
            'one.js': 'document.getElementById("ok");document.querySelector(".missing")',
            'two.js': 'import "./three.js"',
            'three.js': 'import "./two.js"',
        }
        for name, body in files.items():
            self.put(name, body)
        self.put('x.woff2', 'fake')
        self.put('img.png', 'image')
        self.put('fa/learn/index.html', '<p>small</p>')
        result = self.audit()
        page = result['pages'][0]
        self.assertEqual(page['route'], '/en/learn/')
        self.assertEqual(page['metrics']['requests'], 8)
        self.assertEqual(page['metrics']['bytes'], 9 + sum(len(gzip.compress(v.encode(), 6)) for v in files.values()))
        self.assertEqual(page['issues']['blocking'], ['/one.js'])
        self.assertEqual(set(page['over']), {'blocking', 'font_display_missing'})
        self.assertEqual(page['metrics']['subset_unconfirmed'], 1)
        self.assertEqual(result['by_type']['learn']['unused_css'], {'/css/a.css .gone': 1})
        self.assertEqual(result['by_type']['learn']['unused_js'], {'/one.js .missing': 1})

    def test_images(self):
        file = self.put('en/index.html', '''<img src="/en/_public/x.png" loading="lazy">
            <img width="40" height="50" src="/big.png" srcset="/small.png 1x, /chosen.png 2x">''')
        img = self.put('en/_public/x.png', '')
        Image.new('RGB', (1000, 600)).save(img)
        Image.new('RGB', (80, 100)).save(self.root / 'chosen.png')
        page = self.audit()['pages'][0]
        self.assertEqual(page['metrics']['requests'], 2)
        self.assertEqual(page['metrics']['oversized'], 1)
        self.assertEqual(page['weights']['images'], (self.root / 'chosen.png').stat().st_size)
        self.assertEqual(page['metrics']['missing_dimensions'], 1)
        figure_sizes.reserve(self.root)
        after = file.read_text()
        self.assertIn('width="1000" height="600"', after)
        figure_sizes.reserve(self.root)
        self.assertEqual(after, file.read_text())
        self.assertNotIn('missing_dimensions', self.audit()['pages'][0]['issues'])

    def test_limits_and_unresolved(self):
        self.put('index.html', '''<script async src="https://invalid.invalid/x.js"></script>
            <img src="/missing.png"><img src="data:image/png,123">
            <style>@font-face{src:url(subset.woff2);unicode-range:U+0600-06FF;font-display:swap}</style>''')
        self.put('subset.woff2', 'font')
        p = perf_check.audit(self.root, {'bytes': 1, 'requests': 3})['pages'][0]
        self.assertEqual(p['over'], ['bytes', 'requests'])
        self.assertEqual(set(p['issues']), {'missing_dimensions', 'external', 'missing'})
        run = subprocess.run([sys.executable, '-B', TOOLS / 'perf_check.py', self.root, '--check'],
                             capture_output=True, text=True)
        self.assertEqual(run.returncode, 1)
        self.assertIn('1 incomplete', run.stdout)

    def test_case(self):
        row = dict(id='chapter', title='One', doc='Body', file='one.md', site_url='/one/')
        money = dict(id='finances', finance={'currency': 'EUR'})
        panel = case_panel(dict(extras=[money], case_docs=[row], items=[dict(id='x', text='omit')]))
        self.assertEqual(panel['items'], [money, dict(row, doc=True), {'id': 'x'}])
        self.put('fa/case/example/index.html', '<script src="/en/_app/case.js"></script>')
        self.put('en/_app/case.js', 'fetch("case-panel.json")')
        for f in ('en/_app/case-panel.json', 'en/_app/paper-blocks.json', 'api/doors.json'):
            self.put(f, '{}')
        p = self.audit()['pages'][0]
        self.assertEqual(p['weights']['data'], 3 * len(gzip.compress(b'{}')))
        self.assertEqual(p['metrics']['requests'], 5)

    def test_navigation(self):
        file = self.put('en/index.html', '''<body><link rel="stylesheet" href="/assets/osos-topbar.css"><script src="/assets/osos-topbar.js"></script>
          <script src="/assets/osos-doors.js"></script><script src="/assets/osos-learn.js"></script></body>''')
        for _ in range(2):
            subprocess.run([sys.executable, '-B', TOOLS / 'inject_topbar.py', self.root],
                           stdout=subprocess.PIPE, check=True)
        result = file.read_text()
        self.assertEqual(result.count(' defer>'), 3)
        self.assertEqual(result.count('window.OSOS_NAV='), 1)
        self.assertLess(result.index('window.OSOS_NAV='), result.index('osos-topbar.js'))


if __name__ == '__main__':
    unittest.main()
