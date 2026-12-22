"""Offline checks for the reading design system. Run python3 -B tests/test_design_system.py."""
from itertools import product
from pathlib import Path
import re
import sys
import unittest

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from build_hooks import design_page as ds
from test_internal_links import Build
from test_public_words import violation


def luminance(value):
    def linear(channel):
        c = channel / 255
        return c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4

    r, g, b = map(linear, bytes.fromhex(value.removeprefix('#')))
    return .2126 * r + .7152 * g + .0722 * b


def contrast(a, b):
    low, high = sorted(map(luminance, (a, b)))
    return (high + .05) / (low + .05)


class DesignSystem(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.docs = {path: BeautifulSoup(src, 'html.parser') for path, src in ds.pages(2)}

    def test_all_foregrounds_on_all_surfaces(self):
        # Reject unclassified colours and literal overrides, including in inline styles.
        surfaces = {'page', 'sheet', 'tint'}
        inks = {'ink', 'muted', 'accent', 'open', 'accepted', 'changes'}
        # The filled part of each track and the palette icons carry no text.
        styles = re.sub(r'\.ds-track i\s*\{[^}]*\}', '', ds.CSS)
        styles += '\n'.join(e['style'] + ';' for doc in self.docs.values()
                            for e in doc.select('[style]') if e.name != 'i')

        def roles(prop):
            values = re.findall(r'(?<![\w-])' + prop + r'\s*:\s*([^;}]+)', styles)
            for value in values:
                self.assertRegex(value, r'^var\(--ds-[a-z]+\)$')
            return {v[9:-1] for v in values}

        self.assertEqual(roles('color'), inks)
        # Swatches and the bars are empty decorative elements, never text surfaces.
        self.assertEqual(roles('background(?:-color)?'), surfaces)
        for doc in self.docs.values():
            for sample in doc.select('[style*="background"], .ds-track i'):
                self.assertFalse(sample.get_text(strip=True))
        for mode, palette in ds.PALETTE.items():
            self.assertEqual(set(palette), inks | surfaces)
            scores = {(fg, bg): contrast(palette[fg], palette[bg])
                      for fg, bg in product(inks, surfaces)}
            for pair, ratio in scores.items():
                self.assertGreaterEqual(ratio, 4.5, (mode, pair))
            print(mode, len(scores), 'pairs, lowest', min(scores, key=scores.get), min(scores.values()))

    def test_guide_covers_every_property_and_component(self):
        guide = self.docs['en/design/index.html']
        declared = set(re.findall(r'--ds-([\w-]+):', ds.CSS))
        self.assertEqual(declared, ds.BASE.keys() | ds.PALETTE['light'].keys())
        self.assertEqual([float(ds.BASE[key][:-3])*16 for key in
                          ('note', 'base', 'read', 'subtitle', 'title', 'display')], [14, 16, 20, 28, 40, 64])
        for key, value in ds.BASE.items():
            if key.startswith('space-'):
                self.assertEqual(value, f'{int(key[6:])*8}px')
        for lang, theme in product(('en', 'fa'), ('light', 'dark')):
            specimen = guide.find(id=f'{lang}-{theme}')
            self.assertEqual(specimen['lang'], lang)
            self.assertEqual(specimen['dir'], 'rtl' if lang == 'fa' else 'ltr')
            self.assertIn('ds-' + theme, specimen['class'])
            self.assertEqual({tag['data-token'] for tag in specimen.select('[data-token]')}, declared)
            for name, value in (ds.BASE | ds.PALETTE[theme]).items():
                self.assertIn(value, specimen.find(attrs={'data-token': name}).text)
            components = ('bar header depth card paragraph proposal verdict version person meter '
                          'node step empty').split()
            for component in components:
                self.assertIsNotNone(specimen.select_one('.ds-' + component), component)
            for name, icon in ds.ICONS.items():
                state = specimen.select_one('.ds-' + name.split('_')[0])
                self.assertEqual(state.select_one('[aria-hidden=true]').text, icon)
                self.assertIn(ds.WORDS[name][lang == 'fa'], state.text)
            self.assertIn(ds.WORDS['examples'][lang == 'fa'], specimen.text)
            self.assertIn(ds.WORDS['usage']['review'][lang == 'fa'], specimen.text)

    def test_preview_boundaries_and_anchors(self):
        for path, doc in self.docs.items():
            self.assertEqual(doc.select_one('meta[name=robots]')['content'], 'noindex')
            self.assertEqual(doc.html['lang'], path[:2])
            self.assertEqual(doc.html['dir'], 'rtl' if path.startswith('fa/') else 'ltr')
            self.assertEqual(len(doc.select('h1')), 1)
            self.assertFalse(violation(str(doc)))
            self.assertNotRegex(doc.get_text(), r'/home/|\b[IDQ]-\d{3}\b')
            self.assertNotRegex(str(doc), r'/edit/|/account/|wlf-propaganda|<form')
            ids = [node['id'] for node in doc.select('[id]')]
            self.assertEqual(len(ids), len(set(ids)), path)
            for a in doc.select('a[href]'):
                url = a['href']
                if url.startswith('#'):
                    self.assertIn(url[1:], ids)
                route, _, fragment = url.partition('#')
                if route.endswith('/next/'):
                    target = self.docs[route[1:] + 'index.html']
                    if fragment:
                        self.assertTrue(target.find(id=fragment))

    def test_paper_keeps_reader_addresses_and_questions(self):
        for lang in ('en', 'fa'):
            doc = self.docs[f'{lang}/{ds.PAPER_PATH}next/index.html']
            self.assertEqual(doc.article['lang'], 'en')
            self.assertEqual(doc.article['dir'], 'ltr')
            self.assertEqual(doc.select_one('.ds-version').text, 'v2')
            self.assertTrue(doc.find(id='s-references'))
            self.assertTrue(doc.find(id='ref-12'))
            self.assertGreater(len(doc.select('article p[id^=p-]')), 100)
            for p in doc.select('article p[id^=p-]'):
                self.assertEqual(p.parent.select_one('a[href^="/en/papers/"]')['href'],
                                 '/en/' + ds.PAPER_PATH + '#' + p['id'])
            for item in ds.papers.read(ROOT / 'site/reader-questions.yml')['papers'][ds.PAPER].values():
                self.assertIn(item[lang][0], doc.find(id=item['paragraph']).parent.text)

    def test_problem_shows_uncertainty_and_counterevidence(self):
        record = ds.papers.read(ROOT / f'site/problems/{ds.PROBLEM}.yml')
        for lang in ('en', 'fa'):
            doc = self.docs[f'{lang}/{ds.PROBLEM_PATH}next/index.html']
            self.assertEqual([bar['style'] for bar in doc.select('figure i')], ['width:97%', 'width:36%'])
            self.assertIn(record['statements'][0]['against'][0]['source']['url'],
                          [a['href'] for a in doc.select('a[href]')])
            self.assertEqual(len(doc.select('.ds-node a')), 3)
            self.assertIn('۰ از ۳' if lang == 'fa' else '0 of 3', doc.select_one('.ds-meter').text)

    def test_only_new_routes_and_assets_written(self):
        root = Build('/design-fixture')
        Build.files.clear()
        self.addCleanup(Build.files.clear)
        versions = root / f'api/papers/{ds.PAPER}/versions.json'
        versions.write_text('{"latest":{"number":7}}')
        existing = {root / f'{lang}/{kind}index.html': 'live'
                    for lang, kind in product(('en', 'fa'), (ds.PAPER_PATH, ds.PROBLEM_PATH))}
        Build.files.update(existing)
        before = dict(Build.files)
        ds.build(root)
        for path, value in before.items():
            self.assertEqual(path.read_text(), value)
        expected = {root / f'{lang}/{route}index.html' for lang, route in product(
            ('en', 'fa'), ('design/', ds.PAPER_PATH+'next/', ds.PROBLEM_PATH+'next/'))}
        self.assertEqual(Build.files.keys() - before.keys(), expected | {root/'en/_app/ds.css', root/'en/_app/ds.js'})
        self.assertIn('>v7<', (root / f'en/{ds.PAPER_PATH}next/index.html').read_text())
        built = dict(Build.files)
        ds.build(root)
        self.assertEqual(built, Build.files)

    def test_motion_and_fonts(self):
        before, after = ds.CSS.split('@media (prefers-reduced-motion: no-preference)')
        self.assertNotRegex(before, r'\b(animation|transition):')
        self.assertIn('var(--ds-motion-locate)', after)
        self.assertIn('var(--ds-motion-reveal)', after)
        self.assertIn('Vazirmatn', ds.BASE['heading'])
        self.assertIn('Vazirmatn', ds.BASE['body'])
        for name in ('Variable.woff2', 'OFL.txt'):
            self.assertTrue((ROOT / ('assets/fonts/Vazirmatn-' + name)).is_file())


if __name__ == '__main__':
    unittest.main()
