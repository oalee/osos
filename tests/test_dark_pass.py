"""Offline palette and first-paint checks. Run python3 -B tests/test_dark_pass.py."""
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import topbar_nav


def read(path):
    return (ROOT / path).read_text(encoding='utf-8')


def dark(path):
    """Read explicit dark declarations, independently of the OS setting."""
    blocks = re.findall(r'\[data-theme="?dark"?\][^{}]*\{([^{}]*)\}', read(path))
    return dict(re.findall(r'--([\w-]+):\s*(#[\da-fA-F]{6})\b', ' '.join(blocks)))


def rgb(value):
    return tuple(int(value[i:i+2], 16) for i in (1, 3, 5))


def luminance(channels):
    def linear(c):
        c /= 255
        return c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4
    return sum(k * linear(c) for k, c in zip((.2126, .7152, .0722), channels))


class DarkPass(unittest.TestCase):
    def pairs(self, palette, fg, bg, minimum=4.5, opacity=1):
        for ink in fg.split():
            for surface in bg.split():
                with self.subTest(ink=ink, surface=surface, value=palette[ink]):
                    base = rgb(palette[surface])
                    paint = [a * opacity + b * (1-opacity) for a, b in zip(rgb(palette[ink]), base)]
                    lo, hi = sorted((luminance(base), luminance(paint)))
                    self.assertGreaterEqual((hi+.05)/(lo+.05), minimum)

    def test_shared_pages_and_buttons(self):
        shell = dark('shell/shell.css')
        self.pairs(shell, 'text muted accent warn', 'bg panel accent-bg')
        bar = dark('shell/topbar.css') | dark('shell/look.css')
        self.pairs(bar, 'ob-text ob-muted ob-accent ol-accent', 'ob-panel ob-bg ob-accent-bg')
        self.pairs(bar, 'ol-accent-ink', 'ol-accent')
        for selector in ('.casebtn:hover', '.path h3::before', '.saygo'):
            rule = read('shell/shell.css').split(selector+'{')[1].split('}')[0]
            self.assertIn('color:var(--bg)', rule)
        self.assertIn('background:var(--ob-bg)', read('shell/paper-history.css'))
        self.assertIn('color:var(--ob-muted)', read('shell/paper-bar.css'))
        self.assertIn('color:var(--ob-text)', read('shell/papers.css'))

    def test_reader_cards_video_and_history(self):
        self.pairs(dark('reader/src/styles/global.css'), 'ink mute accent warn ok bad', 'bg surface code')
        cards = read('shell/pcards.css')
        for key in ('text', 'muted', 'accent', 'warn', 'surface', 'bg'):
            self.assertIn('--pc-' + key + ':var(--ds-', cards)
        self.pairs(dark('shell/ds.css'), 'ds-ink ds-muted ds-accent ds-changes', 'ds-sheet ds-page')
        self.pairs(dark('shell/video.css'), 'text accent muted ok del warn', 'panel bg')
        self.pairs(dark('variants/history/common.css'), 'fg muted accent challenge', 'card bg')
        self.pairs(dark('tools/discussions.py'), 't m a', 's bg')

    def test_diagrams_timeline_and_charts(self):
        shell = dark('shell/shell.css')
        self.pairs(shell | dark('shell/how.css'), 'hw-learn hw-research hw-papers hw-ideas hw-problems hw-about', 'panel bg hw-soft')
        self.pairs(dark('shell/landing-v3.css'), 'a-blue a-green a-amber a-red a-soft', 'a-paper a-plate', 3)
        self.pairs(shell | dark('shell/time-explorer.css'), 'route-0 route-1 route-2 route-3 route-4 route-5', 'panel bg', 3, .86)
        for selector in ('.map .edge', '.plot .ax'):
            self.assertIn(selector+'{stroke:var(--muted)', read('shell/shell.css'))
        graph = dark('explorer/src/styles.css')
        self.pairs(graph, 'text muted accent state-no', 'surface bg')
        self.pairs(graph, 'muted', 'surface bg', 3, .72)
        self.pairs(graph, 'accent-ink', 'accent state-idle state-open state-proposed state-underway state-planned state-decided state-built state-no')

    def test_account_and_editor(self):
        account = dark('editor/account.css')
        self.pairs(account, 'text ink control danger', 'bg paper')
        self.pairs(account, 'danger-ink', 'danger')
        editor = dark('editor/src/style.css')
        self.pairs(editor, 'ink muted accent warn ok err', 'bg panel panel2')
        self.pairs(editor, 'accent-ink', 'accent')
        for name in ('add', 'del'):
            self.pairs(editor, name+'-ink', name+'-bg')
            self.assertIn('var(--'+name+'-ink)', read('editor/src/inbox.css'))
        self.pairs(editor, 'warn ink', 'warn-bg')
        self.assertIn('.modal.send .ferr { color: var(--err)', read('editor/src/style.css'))
        self.assertIn('.modal.send .ferr{color:var(--err)', read('editor/static/app.css'))

    def test_figure_and_forge_surfaces(self):
        css = read('shell/topbar.css')
        for selector in ('.pl-fig', '.doc figure', 'article figure', '.lb-scroll', '.vp-frame'):
            self.assertIn(selector, css.split('> img:not([data-theme])')[0])
        self.assertIn('filter:var(--ob-figure,none)', css)
        self.assertNotIn('background:#fff', read('shell/paper.css').split('.lb-scroll{')[1].split('}')[0])
        forge = read('deploy/forgejo/templates/custom/body_outer_pre.tmpl')
        for name in ('color-body', 'color-text', 'color-primary'):
            self.assertIn('var(--'+name, forge)
        self.assertNotRegex(forge, r'#[a-fA-F0-9]{3,6}\b')

    def test_early_theme(self):
        page = topbar_nav.with_theme('<html><head><meta charset="utf-8"><link rel="stylesheet"></head><body></body></html>')
        self.assertEqual(page, topbar_nav.with_theme(page))
        for source in (page, read('editor/static/index.html')):
            self.assertLess(source.index('dataset.theme'), source.index('rel="stylesheet"'))
            self.assertIn('prefers-color-scheme: dark', source)

    def test_storage_and_system(self):
        node = os.environ.get('NODE') or shutil.which('node')
        if not node:
            self.skipTest('Set NODE to also run the first-paint scripts')
        for source in (topbar_nav.THEME, read('editor/static/index.html')):
            script = re.search(r'<script[^>]*>(.*?)</script>', source, re.S)[1]
            subprocess.run([node, '-'], input="""
const assert = require('node:assert/strict');
for (const [saved, system, want] of [['light',true,'light'],['dark',false,'dark'],
    ['invalid',true,'dark'],[null,false,'light'],['blocked',true,'dark']]) {
  const localStorage = {getItem(key) {
    if (saved==='blocked') throw Error();
    return key==='osos.theme' ? saved : null;
  }};
  const document = {documentElement:{dataset:{}}};
  const matchMedia = () => ({matches:system});
""" + script + """
  assert.equal(document.documentElement.dataset.theme,want);
}
""", text=True, check=True)


if __name__ == '__main__':
    unittest.main()
