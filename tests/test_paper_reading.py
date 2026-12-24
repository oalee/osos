"""Run python3 -B tests/test_paper_reading.py. Generated files stay in memory."""
import gzip
import os
from pathlib import Path
import shutil
import subprocess
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from bs4 import BeautifulSoup

import test_uxfix03 as fixture
from test_uxfix03 import papers, versions
import a11y_check
import paper_workspace
import reader_questions

ROOT = Path(__file__).resolve().parents[1]
PAPER = papers.notes.PAPER
SLUG = PAPER.strip('/').split('/')[-1]
INDEX = '/en/papers/'
SAMPLE = '<p id="p-test-1">First <em>passage</em>.</p>'


def parse(text):
    return BeautifulSoup(text, 'html.parser')


def build(*, changed=True, numbers=(1, 2)):
    reader = fixture.Reader()
    reader.setUp()
    dist = reader.dist
    api = reader.build_papers()
    source = ROOT / 'site/projects' / SLUG / api['papers'][SLUG]['source']
    tagged = source.read_text()
    if changed:
        tagged += '\n\nExtra paragraph in the tagged edition.'
    tags = [dict(number=n, day=f'2026-03-0{n}', tag=f'paper/{SLUG}/v{n}', commit='fixture')
            for n in numbers]

    def edition(slug, tag):
        if tag.endswith('/v1') and len(tags) > 1:
            return tagged.replace('human_reviewed: false', 'human_reviewed: true', 1)
        return tagged

    with (patch.object(versions, 'list_versions', return_value=tags),
          patch.object(versions, 'manuscript_at', side_effect=edition),
          patch.object(versions, 'git', return_value='pseudonym: Example Pen'),
          patch.object(versions, 'make_pdf', return_value='fixture'),
          patch.object(versions.shutil, 'copyfile', lambda src, dst: dst.write_text('fixture')),
          patch.object(versions, 'compare', return_value=[('added', 'Section', '<ins>Example</ins>')]),
          patch.object(versions.report_pages, 'reviews', return_value=''),
          patch.dict(os.environ, SITE_URL='https://paper.invalid')):
        versions.build(dist, scan=False)
    return dist


class Reading(unittest.TestCase):
    def test_static_index_and_dated_reader_agree_without_scripts(self):
        dist = build()
        reader = dist.html(PAPER)
        listing = dist.html(INDEX)
        card = listing.select_one(f'h2 a[href="{PAPER}"]').find_parent('section')
        self.assertIn('differs from version 2', reader.select_one('.rp-drift').text)
        for root in (reader, card):
            self.assertIn('Not checked by a person', root.select_one('.rp-review summary').text)
            self.assertFalse(root.select_one('.rp-abstract').find_parent('details'))
            self.assertEqual(root.time['datetime'], '2026-03-02')
            self.assertEqual(root.time.text, '2 March 2026')
            self.assertEqual(root.select_one('a[href$=".pdf"]')['href'], f'/papers/{SLUG}/v2.pdf')
            self.assertIn('Compare', root.select_one(f'a[href="{PAPER}versions/v2/"]').text)
            self.assertNotIn('PDF: coming later', root.text)
        compare = dist.html(PAPER+'versions/v2/')
        self.assertTrue(compare.ins)
        self.assertIn('Version 1 — AI draft · Checked by a person', compare.text)
        self.assertIn('Version 2 — AI draft · Not checked by a person', compare.text)
        self.assertTrue(card.select_one(f'a[href="{PAPER}versions/#v2"]'))
        self.assertTrue(dist.html(PAPER+'versions/').select_one('#v2 .pv-cite'))
        cite = reader.select_one('#paper-versions .pv-cite')
        self.assertEqual(cite.summary.text, 'Cite version 2')
        self.assertEqual(len(cite.select('pre + button[hidden] + [role=status]')), 2)
        for block in cite.select('pre'):
            for word in ('Example Pen', '2026-03-02', '/versions/#v2', '/v2.pdf'):
                self.assertIn(word, block.text)
            self.assertNotIn('latest.pdf', block.text)

    def test_first_and_untagged(self):
        dist = build(changed=False, numbers=(1,))
        page = dist.html(PAPER)
        self.assertFalse(page.select_one('.rp-drift'))
        self.assertIn('Cite this version', page.select_one('.pv-cite summary').text)
        self.assertFalse(page.select_one('a[href$="/versions/v1/"]'))
        dist = build(numbers=())
        for page in [dist.html(PAPER), dist.html(INDEX)]:
            self.assertIn('No fixed version', page.text)
            self.assertFalse(page.select_one('.pv-cite, a[href^="/papers/"][href$=".pdf"], a[href*="/versions/"]'))

    def test_reader_assets_and_weight(self):
        dist = build()
        page = dist.html(PAPER)
        self.assertIn(papers.READING['claims'], page.select_one('#paper-summary').text)
        self.assertTrue(page.select_one('.rp-paper > .read-strip .rp-contents summary'))
        self.assertTrue(page.select_one('.read-strip progress[hidden][aria-label]'))
        self.assertTrue(page.select_one('script[data-jump][src$="/paper.js"][defer]'))
        self.assertFalse(dist.html(PAPER.replace('/en/', '/fa/')).select('.read-strip, script[data-jump]'))
        cites = page.select('#reading a[href^="#ref-"]')
        self.assertTrue(cites)
        for cite in cites:
            self.assertIsNotNone(page.select_one('.rp-ref' + cite['href']))
        # Count the document and local reader assets, including the shared shell styles.
        assets = {'look.css', 'topbar.css', 'topbar.js', 'paper-history.js', 'paper-history.css',
                  'paper-bar.css', 'paper-bar.js'}
        for tag in page.select('script[src], link[rel=stylesheet]'):
            assets.add(Path(tag.get('src') or tag['href']).name)
        blobs = [papers.path(dist, PAPER).read_text().encode()]
        self.assertIn('paper-reading.css', assets)
        for name in assets:
            if name == 'topbar.css':
                blobs.append((ROOT/'shell/ds.css').read_bytes() + (ROOT/'shell/topbar.css').read_bytes())
            elif name in ('paper-reading.css', 'papers.js'):
                blobs.append((dist/'en/_app'/name).read_text().encode())
            else:
                blobs.append((ROOT/'shell'/name).read_bytes())
        self.assertLessEqual(len(blobs), 12)
        self.assertLessEqual(sum(len(gzip.compress(blob, 6)) for blob in blobs), 100000)

    def test_public_paragraphs_and_navigation(self):
        dist = build()
        page = dist.html(PAPER)
        ids = [tag['id'] for tag in page.select('[id]')]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(page.select_one('[data-tab=read]')['href'], '#s-abstract')
        self.assertEqual([a['href'][1:] for a in page.select('.rp-contents a')],
                         [h['id'] for h in page.select('#reading h2')])
        for a in page.select('a[href^="#"]'):
            self.assertIn(a['href'][1:], ids)
        self.assertTrue(page.select_one('#research-questions a'))
        self.assertTrue(page.select_one('#p-abstract-1 + .rp-note .rp-options > summary'))
        self.assertEqual(len(page.select('#reading p[id^="p-"]')), len(page.select('.rp-options')))
        manuscript = dist / PAPER.strip('/') / versions.record(SLUG)['source']
        for text in [page.text, dist.html(INDEX).text, manuscript.read_text()]:
            self.assertNotRegex(text, r'\b[A-Z]+-\d{2,}\b|/home/|/tmp/|file://|\{\+\+')
        wlf = dist.html(INDEX).select_one('h2 a[href="/en/wlf-paper/"]').find_parent('section')
        self.assertFalse(wlf.select_one('time, [data-copy], a[href$=".pdf"], a[href*="/versions/"]'))
        self.assertEqual(papers.paragraph_actions(SAMPLE, '/en/wlf-paper/'), SAMPLE)

    def test_questions_link_back_and_landmarks_survive(self):
        dist = build()
        for lang in ('en', 'fa'):
            papers.page(dist, f'/{lang}/faq/', 'Fixture', '<div id="reader-questions"></div>')
        with patch.object(reader_questions.shutil, 'copyfile'):
            reader_questions.build(dist)
        page = dist.html(PAPER)
        links = dist.html(PAPER + 'questions/').select(f'a[href^="{PAPER}#p-"]')
        self.assertTrue(links)
        for link in links:
            self.assertTrue(page.find(id=urlsplit(link['href']).fragment))
        for path in [INDEX, PAPER, PAPER + 'versions/', PAPER + 'versions/v2/']:
            self.assertEqual(list(a11y_check.check_html(papers.path(dist, path).read_text())), [])

    def test_only_a_recorded_human_check_changes_the_label(self):
        paper = {'status': 'Awaiting author approval'}
        for value, label in [(True, 'Checked by a person'), (False, 'Not checked by a person'),
                             ('true', 'No record'), (None, 'No record')]:
            meta = {'made_by': 'AI: example', 'human_reviewed': value}
            tag = parse(papers.review_line(paper, meta))
            self.assertIn('AI draft', tag.summary.text)
            self.assertIn(label, tag.summary.text)
            self.assertIn(paper['status'], tag.p.text)

    def actions(self, kinds=(), pilot=False):
        with patch.object(papers, 'live_kinds', return_value=set(kinds)), patch.object(papers, 'error_pilot', return_value=pilot):
            return papers.paragraph_actions(SAMPLE, PAPER)

    def test_reader_choices_and_disabled_explanations(self):
        for kinds in ((), ('source',), ('error', 'wording', 'source')):
            page = parse(self.actions(kinds))
            self.assertEqual(page.p.get_text(), 'First passage.')
            self.assertIn('Open to readers' if kinds else 'Off for now', page.summary.text)
            self.assertFalse(page.details.has_attr('open'))
            links = page.select('.rp-choices a')
            self.assertEqual([parse_qs(urlsplit(a['href']).query)['do'][0] for a in links],
                             ['error', 'wording', 'source', 'ask', 'problem'])
            for link in links:
                url = urlsplit(link['href'])
                query = parse_qs(url.query)
                enabled = query['do'][0] in kinds
                self.assertEqual(query['on'], [PAPER + '#p-test-1'])
                self.assertEqual(url.path, '/say' if enabled else '/en/contribute/')
                self.assertEqual('Off for now' in link.text, not enabled)

    def test_member_pilot_and_pause(self):
        page = parse(self.actions(pilot=True))
        self.assertIn('Members', page.summary.text)
        self.assertIn('Sign-in required', page.a.text)
        self.assertEqual(page.a['href'], '/account/errors/?paragraph=p-test-1')
        with patch.object(papers.notes, 'promise', return_value=0):
            paused = parse(self.actions(pilot=True))
        self.assertIn('paused', paused.summary.text)
        self.assertIn('paused', paused.a.text)
        self.assertNotIn('/account/errors/', self.actions())

    def test_copy_target_is_in_the_menu_outside_the_quote(self):
        html = f'<div id="paper-bar" data-paper="{SLUG}"></div>' + self.actions()
        result = paper_workspace.copy_links(html, SLUG, 'en')
        self.assertEqual(result, paper_workspace.copy_links(result, SLUG, 'en'))
        page = parse(result)
        self.assertEqual(page.p.text, 'First passage.')
        entry = page.select_one('.rp-options .rp-choices [data-copy="p-test-1"]')
        self.assertTrue(parse_qs(urlsplit(entry['href']).query)['next'][0].endswith('#p-test-1'))

    @unittest.skipUnless(os.environ.get('NODE') or shutil.which('node'), 'requires local Node')
    def test_history_and_personal_actions(self):
        subprocess.run([os.environ.get('NODE') or 'node', 'tests/paper_reading.mjs'], cwd=ROOT, check=True)

    @unittest.skipUnless(os.environ.get('NODE') or shutil.which('node'), 'requires local Node')
    def test_no_versions_feed_request_without_a_fixed_version(self):
        subprocess.run([os.environ.get('NODE') or 'node', 'tests/paper_versions_feed.mjs'], cwd=ROOT, check=True)


if __name__ == '__main__':
    unittest.main()
