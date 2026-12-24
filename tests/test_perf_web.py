"""Offline budgets. Optionally set PERF_HTML to the staged html directory."""
import gzip
from io import BytesIO
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import unittest
from unittest.mock import patch

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import contribute_page
import ideas
import landing_fixture
import page_weights
import perf_web
import time_variants
import time_view


def compressed(blob):
    return len(gzip.compress(blob, 6))


class PublicWeight(unittest.TestCase):
    def test_timeline_and_shell(self):
        with patch.dict(os.environ, OSOS_TIME_VIEW='1', OSOS_TIME_STORY='1', OSOS_SCI_PEOPLE='1'):
            url, page = next(time_variants.pages(time_view.load(), 'en', time_view.SLUG, time_view.page))
        self.assertEqual(url, '/en/science-through-time/')
        self.assertIn('data-design="tree"', page)
        self.assertLess(compressed(page.encode()), 55000)
        for name, limit in [('timeview.js', 13500), ('items.js', 11500),
                            ('shell.css', 8500), ('topbar.js', 14500)]:
            self.assertLess(compressed((ROOT / 'shell' / name).read_bytes()), limit, name)
        self.assertIn('class="tv-list', page)

    def test_player(self):
        # A non-uniform 720p source exercises the actual JPEG encoder.
        image = Image.linear_gradient('L').resize((1280, 720)).convert('RGB')
        buf = BytesIO()
        image.save(buf, 'JPEG', quality=95)
        raw = buf.getvalue()
        small = perf_web.poster(raw)
        self.assertLess(len(small), len(raw))
        self.assertEqual(Image.open(BytesIO(small)).size, (960, 540))
        self.assertEqual(perf_web.poster(small), small)
        self.assertIn('aspect-ratio:16/9', (ROOT / 'shell/ladder.css').read_text())
        for lang in ("en", "fa"):
            html = landing_fixture.home(lang)
            self.assertNotIn("<video", html)
            self.assertNotIn(".mp4", html)

    def test_font(self):
        page = contribute_page.page(contribute_page.read('contribute.yml'), 'en', 7, True, True)
        self.assertNotIn('vazirmatn.css', page)
        self.assertIn('lang="en" dir="ltr"', page)

    def test_graph(self):
        person = dict(id='p', kind='person', vision='v', title='Guest author')
        graph = dict(nodes=[person, dict(id='v', kind='idea', sentence='Bio'),
                            dict(id='a', kind='idea', history=['x'] * 1000),
                            dict(id='b', kind='project'), dict(id='c', kind='decision'),
                            dict(id='d', kind='topic')],
                     edges=[('a','by','p'), ('p','works-on','b'), ('c','by','p'), ('d','about','a')])
        cards = ideas.people_view(graph)
        self.assertEqual(cards['edges'], graph['edges'][:3])
        self.assertEqual(cards['nodes'][0], person)
        self.assertEqual(cards['nodes'][1]['sentence'], 'Bio')
        self.assertNotIn('history', cards['nodes'][2])
        self.assertEqual(len(cards['nodes']), 5)
        self.assertLess(len(json.dumps(cards)), 600)
        self.assertIn('history', graph['nodes'][2])

    def test_paging(self):
        node = os.getenv('NODE') or shutil.which('node')
        if not node:
            self.skipTest('Set NODE for client checks')
        subprocess.run([node, '-e', """
const assert = require('node:assert/strict')
const {staticSlice} = require('./shell/items.js')
const slice = (s, query='', scoped=false) => staticSlice(query, new URLSearchParams(s), scoped)
assert(slice(''))
assert(slice('page=2'))
assert(slice('tab=people&page=2','',true))
assert(!slice('page=2','?q=biology'))
assert(!slice('topic=math&page=2'))
assert(!slice('tab=following'))
"""], cwd=ROOT, check=True)

    def test_cache_default(self):
        config = (ROOT / 'deploy/site.Caddyfile').read_text()
        self.assertIn('{$SITE_ASSET_CACHE:off}', config)
        self.assertIn('header @publicAssets Cache-Control "private, no-cache"', config)
        self.assertIn('{$SITE_ENCODINGS:gzip}', config)

    @unittest.skipUnless(os.getenv('PERF_HTML'), 'Set PERF_HTML for the build budgets')
    def test_build(self):
        limits = {'/explore/': 135000, '/en/': 80000, '/en/contribute/': 50000,
                  '/en/ideas/page/2/': 55000, page_weights.TIMELINE: 100000}
        root = Path(os.environ['PERF_HTML'])
        for page in page_weights.measure(root):
            route = page['route']
            with self.subTest(route=route):
                self.assertFalse(page['issues'].get('missing'))
                self.assertFalse(page['issues'].get('external'))
                self.assertLessEqual(page['metrics']['bytes'], limits.get(route, 100000))
                self.assertLessEqual(page['metrics']['requests'], 12)
                if route == '/en/ideas/page/2/':
                    self.assertLess(page['weights']['data'], 5000)
                if route == '/en/':
                    self.assertLessEqual(page['weights']['images'], 45000)
        video = next(p for p in page_weights.measure(root, include_lazy=True)
                     if p['route'] == '/en/video/')
        self.assertFalse(video['issues'].get('missing'))
        self.assertLessEqual(video['weights']['images'], 80000)


if __name__ == '__main__':
    unittest.main()
