"""Public paper projections. Run python3 -B tests/test_paper_repo.py offline."""
import json
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

import test_paper_reading as fixture
from test_paper_reading import PAPER, SLUG, papers, paper_workspace
import paper_repo as repo


class Repository(unittest.TestCase):
    def build(self, notes=0):
        self.dist = dist = fixture.build()
        records = json.loads((dist/'api/papers.json').read_text())['papers']
        self.record = records[SLUG]
        activity = dict(counts=dict(changes={}), life={}, tab_urls={})
        self.activity = activity
        events = [dict(proposals=[], day='2026-03-01', people=['Oak'], ai=True),
                  dict(proposals=[3], day='2026-03-02', people=['River'], ai=False, version=2)]
        (dist/PAPER.strip('/')/'history.json').write_text(json.dumps(dict(events=events)))
        reviews = [dict(credit='count', pen='Suppressed', points=[]),
                   dict(credit='named', pen='Not public', test_account=True, points=[])]
        for n in range(notes):
            answer = dict(action='changed', value=PAPER+'changes/2/') if not n else dict(action='unchanged', value='See Table 3.')
            reviews.append(dict(credit='named', pen='Brook', owner='Secret', points=[
                dict(kind='paragraph', number=1, text=f'Where is the source for figure {n}?', answer=answer)]))
        snapshot = {SLUG: dict(versions={'2': reviews})}
        with patch.object(repo.paper_reports, 'load', return_value=snapshot), patch.object(
                repo.paper_versions, 'manuscript_at', return_value='Text {++private draft++}here.'):
            repo.build(dist, SLUG, self.record, activity, copies=True, reports=True, reviews=True)
        paper_workspace.inject(dist)

    def test_views_and_anchors(self):
        self.build()
        for lang in ('en','fa'):
            base = PAPER.replace('/en/', f'/{lang}/')
            for key in repo.LABELS:
                page = self.dist.html(base + (key+'/' if key != 'read' else ''))
                nav, = page.select('.pw-tabs')
                self.assertEqual(list(repo.LABELS), [a['data-tab'] for a in nav.select('a')])
                self.assertEqual(nav.select_one('[aria-current]')['data-tab'], key)
                self.assertEqual([int(b.text) for b in nav.select('bdi')], [0,1,4])
                self.assertFalse(page.select('.rp-contribute,.read-strip [data-copy],#paper-lists'))
                self.assertEqual(len(page.select('.pb-issue')), 1)
                self.assertEqual(len(page.select('[data-copy=""]')), int(key != 'issues'))
                for a in nav.select('a'):
                    self.assertTrue(a['href'].startswith('#') or papers.path(self.dist, a['href']).is_file())
            source = self.dist.html(base+'source/')
            self.assertTrue(source.select_one('a[download][href$=".md"]'))
            self.assertTrue(source.select_one('a[href*="/commits/"]'))
            timeline = self.dist.html(base+'history/')
            self.assertTrue(timeline.select_one('a[href$="/versions/v2/"]'))
            self.assertIn('River', timeline.text)
            for name in ('Example Pen','Oak','River'):
                self.assertIn(name, self.dist.html(base+'people/').text)
            self.assertEqual(len(self.dist.html(base+'issues/new/').select('.repo-pick')), repo.LIMIT)
        page = self.dist.html(PAPER)
        href = page.select_one('[data-copy="p-1-5"]')['href']
        self.assertTrue(parse_qs(urlsplit(href).query)['next'][0].endswith('#p-1-5'))
        self.assertIn('No public errors or questions yet.', self.dist.html(PAPER+'issues/').text)

    def test_approved_paragraphs_and_reciprocal_public_links(self):
        self.build(14)
        for lang in ('en','fa'):
            base = PAPER.replace('/en/',f'/{lang}/')
            issues = self.dist.html(base+'issues/')
            self.assertEqual(len(issues.select('.repo-entry')), 10)
            self.assertIn('Text here.', issues.blockquote.text)
            self.assertEqual(int(issues.select_one('[data-tab=issues] bdi').text), 14)
            self.assertEqual(len(self.dist.html(base+'issues/page/2/').select('.repo-entry')), 4)
            self.assertTrue(issues.find('a', href=base+'proposals/3/'))
            self.assertTrue(self.dist.html(base+'proposals/3/').find('a', href=base+'issues/1/'))
            self.assertIn('Brook', self.dist.html(base+'people/').text)
            index = (self.dist/base.strip('/')/'issues/index.json').read_text()
            self.assertNotRegex(index + str(issues), 'private draft|Secret|Suppressed|Not public')
        self.assertIn('Addressed by proposal 3', self.dist.html(PAPER+'issues/1/').text)
        self.assertIn('Addresses issue 1', self.dist.html(PAPER+'proposals/3/').text)

    def test_excluded_before_any_read(self):
        record = dict(url='/en/wlf-paper/', source='wlf-paper.md')
        self.assertIn('href="/fa/wlf-paper/issues/"', repo.tabs('wlf-propaganda', record, 'fa', 'read', {}))
        self.assertFalse(repo.tabs('wlf-propaganda', dict(record, source='wlf-data.md'), 'fa', 'read', {}))
        for slug, record in [('wlf-propaganda',{}),('private',dict(blind=True)), ('hidden',dict(private=True))]:
            self.assertFalse(repo.tabs(slug, record, 'en', 'read', {}))
            repo.build(None, slug, record, {}, copies=True, reports=True)


if __name__ == '__main__':
    unittest.main()
