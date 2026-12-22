"""Offline CJ-03. Check actual static pages, deep links, focus and narrow screens."""
from html import escape
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import unittest
from urllib.parse import parse_qs, urlsplit

from bs4 import BeautifulSoup
from test_items_index import paper_fixture, items
import contribute_page as guide
import papers
import tasks
from say import note_form, notes

ROOT = guide.ROOT


def parse(text):
    return BeautifulSoup(text,'html.parser')


class Door(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name)
        cls.cfg = guide.read('contribute.yml')
        tasks.build(cls.root)
        guide.build(cls.root)

    def page(self, url):
        path = self.root / urlsplit(url).path.strip('/') / 'index.html'
        data = path.read_bytes()
        self.assertLess(len(data),200000)
        return parse(data.decode())

    def test_tiles_and_destinations(self):
        for lang in ('en','fa'):
            d = self.cfg[lang]['door']
            doc = self.page(f'/{lang}/contribute/')
            self.assertEqual(doc.h1.text, d['h1'].format(paper="Carrying ideas further: open science as civic technology"))
            self.assertTrue(doc.find('a', string=d['status_link']))
            self.assertFalse(doc.select('form, [disabled], button:not([type=button]), #growth[open]'))
            self.assertEqual(bool(doc.select('#safety[open]')), lang == 'fa')
            self.assertEqual(len(doc.select('.tiles a')),6)
            self.assertEqual(len(doc.select('.choices li')),24 if lang == 'fa' else 23)
            for tile in doc.select('.tiles a'):
                self.assertTrue(tile.small.text)
                static = self.page(tile['href'])
                self.assertEqual(static.h1.text,tile.strong.text)
                self.assertFalse(static.select('button, form'))
                self.assertEqual(static.select_one('.choices'),doc.select_one('#sheet-'+tile['data-tile']+' .choices'))
                for row in static.select('li'):
                    self.assertTrue(row.small.text)
                    self.assertEqual(row.span.text, d['chip'][row['data-state']])
                    if row['data-state']=='off':
                        if lang == 'en':
                            key = row['data-action']
                            self.assertEqual([row.small.text, row.a.text, row.a['href']], d['examples'][key])
                        else:
                            self.assertIn(d['when'],row.text)
                            self.assertIn(d['today'],row.text)
                    else:
                        self.assertTrue(row.a.strong)
                        if lang == 'en' and row['data-action'] == 'answer':
                            self.assertEqual(row.a['href'], '/account/#answers')
                        else:
                            self.assertRegex(row.a['href'],r'^/(en|fa)/(papers/|questions/browse/|contribute/tasks/)')
                        if '/tasks/' in row.a['href']:
                            self.assertTrue(self.page(row.a['href']).select('li a'))
                    self.assertNotRegex(row.text,r'/home/|\b[A-Z]-\d{3}|\{\w+\}')
            if lang=='fa':
                for key in ('error','review'):
                    self.assertIn('به انگلیسی',doc.select_one(f'[data-action={key}]').text)

    def test_meter_and_switches(self):
        counts = dict(total=10,waiting=1,done=9,median=12,ads=3,names=1,extra='SECRET')
        doc = parse(guide.page(self.cfg,'fa',7,True,True,kinds={'error'},counts=counts))
        self.assertIn('۱۲ روز', doc.select_one('.meter').text)
        self.assertNotIn('SECRET', doc.text)
        self.assertEqual(doc.select_one('[data-action=error] a')['href'],'/say?note&lang=en&do=error&on=')
        self.assertEqual(doc.select_one('[data-action=source]')['data-state'],'off')
        self.assertFalse(notes.enabled(guide.read('chipin.yml')))

    def test_paragraph_and_item_context(self):
        article = papers.paragraph_actions('<p id="p-test-1">Reader</p>',notes.PAPER)
        self.assertNotIn('contribute', papers.paragraph_actions('<p id="p-test-1">x</p>','/en/wlf-paper/'))
        links = parse(article).select('a')
        self.assertEqual(len(links),5)
        for link in links:
            self.assertEqual(parse_qs(urlsplit(link['href']).query)['on'],[notes.PAPER+'#p-test-1'])
        subprocess.run([sys.executable,'-B',ROOT/'tools/ideas.py',self.root],check=True)
        paper_fixture(self.root)
        items.build(self.root)
        for lang in ('en','fa'):
            self.assertTrue(self.page(f'/{lang}/questions/browse/needs/check/').main)
            for url in ('questions/what-is-osos/', 'problems/propaganda/'):
                place = f'/{lang}/{url}'
                doc = self.page(place)
                links = doc.select('.item-detail a[href*="/contribute/"]')
                self.assertTrue(links)
                for link in links:
                    params = parse_qs(urlsplit(link['href']).query)
                    self.assertEqual(params['on'],[place])
                    self.assertTrue(params['do'])
        astro = (ROOT/'reader/src/components/QuestionPage.astro').read_text()
        self.assertIn("on:L('questions/' + q.slug)",astro)
        self.assertNotIn("href={L('contribute')}",astro)

    def test_browser(self):
        from PIL import Image
        firefox = os.getenv('FIREFOX','/snap/firefox/9036/usr/lib/firefox/firefox')
        if not Path(firefox).is_file():
            self.skipTest('set FIREFOX to a local Firefox binary')
        frames = []
        css = ''.join((ROOT/'shell'/name).read_text() for name in ('shell.css','contribute.css'))
        js = (ROOT/'shell/contribute.js').read_text()
        for lang in ('en','fa'):
            door = self.page(f'/{lang}/contribute/')
            for item in door.select('link, script'):
                item.decompose()
            door = str(door).replace('</head>',f'<style>{css}</style></head>')
            form = note_form.form(lang,'error','/en/questions/sample/','x'*500,3,7,notes.KINDS)
            form = re.sub('<link [^>]+>', '', form)
            for width in (375,1366):
                for body in (door,form):
                    frames.append(f'<iframe width="{width}" height="812" srcdoc="{escape(body)}"></iframe>')
        fixture = self.root/'frames.html'
        fixture.write_text('''<!doctype html><meta charset="utf-8"><style>
iframe{position:absolute;inset:0;border:0}#result{position:fixed;inset:0;z-index:20;background:red}</style>'''
            + ''.join(frames) + '''<div id="result"></div><script>
onload = () => {
  for (const frame of document.querySelectorAll('iframe')) {
    const doc = frame.contentDocument, root = doc.documentElement;
    if (root.scrollWidth > root.clientWidth) return;
    if (doc.querySelector('textarea')) {
      if (doc.querySelector('button').offsetHeight < 44) return;
      continue;
    }
    const script = doc.createElement('script');
    script.textContent = ''' + json.dumps(js) + ''';
    doc.body.append(script);
    doc.querySelector('#growth').open = true;
    for (const tile of doc.querySelectorAll('[data-tile]')) {
      tile.focus();
      tile.click();
      const dlg = doc.querySelector('dialog[open]');
      if (!dlg || doc.activeElement !== dlg.querySelector('button') || dlg.scrollWidth > dlg.clientWidth) return;
      dlg.querySelector('button').click();
      if (dlg.open || doc.activeElement !== tile) return;
    }
  }
  document.querySelector('#result').style.background = 'lime';
}
</script>''')
        image = self.root/'checks.png'
        profile = self.root/'profile'
        profile.mkdir()
        with subprocess.Popen([firefox,'--headless','--no-remote','--profile',str(profile),
                               '--window-size','1400,950','--screenshot',str(image),fixture.as_uri()],cwd=self.root,stderr=subprocess.DEVNULL,
                              env=dict(os.environ, HOME=str(self.root),XDG_RUNTIME_DIR=str(self.root),
                                       MOZ_HEADLESS='1',MOZ_CRASHREPORTER_DISABLE='1')) as proc:
            for _ in range(150):
                if proc.poll() is not None or (image.exists() and image.read_bytes().endswith(b'IEND\xaeB\x60\x82')):
                    break
                time.sleep(.1)
            if proc.poll() is None:
                proc.kill()
        with Image.open(image) as result:
            self.assertEqual(result.getpixel((120,320))[:3],(0,255,0))


if __name__ == '__main__':
    unittest.main()
