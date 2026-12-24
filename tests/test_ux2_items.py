"""Questions, problems and the Ideas entry point. Run python3 -B tests/test_ux2_items.py."""
from collections import defaultdict
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import unittest
import warnings
from unittest.mock import patch

from bs4 import BeautifulSoup
from items_fixture import generate
import test_uxfix03 as fixture
from test_uxfix03 import ROOT, items
from tools import proposals
import ideas
import item_browse
import item_query
import item_service


QUESTIONS = '/en/questions/'
REVISIONS = QUESTIONS+'research/testing-revisions/'
PAYWALLS = '/en/problems/research-behind-paywalls/'


def build():
    """Render the question and problem sources, then run the public item hook."""
    source = fixture.Reader()
    source.setUp()
    dist = source.dist
    source.build_papers()
    errors = []
    # The reader fixture imports editor.proposals. Graph uses the public proposal loader.
    with patch.dict(sys.modules, proposals=proposals), warnings.catch_warnings():
        warnings.filterwarnings('ignore',category=ResourceWarning,module=r'(field|ideas|tree|tools\.proposals)')
        graph = ideas.Graph(errors, dist=dist).build()
    if errors:
        raise AssertionError(errors)
    (dist/'api/graph-views.json').write_text(items.dump(graph))
    with warnings.catch_warnings(), patch.object(items, 'dates', return_value=defaultdict(list)), \
            patch.object(items.problems, 'messages', return_value=[]):
        warnings.filterwarnings('ignore',category=ResourceWarning,module='(ladder|study_html)')
        rows, detail = items.collect(dist)
        record = detail[PAYWALLS]['record']
        items.write(dist, PAYWALLS, items.problems.page(record, {}, []))
        items.details(dist, rows, detail)
        items.build(dist, rows)
    return dist, rows, detail


def reader(rows):
    db = sqlite3.connect(':memory:')
    item_query.compile_index(db, rows)
    return item_service.Reader(db)


def links(html):
    return [a['href'] for a in html.select('.item-list h2 a')]


class ItemPages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dist, cls.rows, cls.details = build()
        cls.reader = reader(cls.rows)
        cls.addClassCleanup(cls.reader.catalog.db.close)

    def both(self, url):
        yield self.dist.html(url)
        status, _, text = self.reader.get(url)
        self.assertEqual(status, 200, url)
        yield BeautifulSoup(text, 'html.parser')

    def test_answers_cross_workflow_states(self):
        questions = [r for r in self.rows if r['kind']=='question' and r['status']!='duplicate']
        expected = [r['url'] for r in questions if r['counts']['answers']]
        self.assertIn(QUESTIONS+'how-can-i-take-part/', expected)
        self.assertIn(QUESTIONS+'research/civic-technology/', expected)
        self.assertNotIn(REVISIONS, expected)
        path = QUESTIONS+'browse/tab/answered/'
        for page in self.both(QUESTIONS):
            self.assertIn('Has an answer '+str(len(expected)), page.select_one('.item-tabs').text)
            self.assertIn('No answer yet', page.select_one(f'.item-row a[href="{REVISIONS}"]').find_parent('li').text)
        for page in self.both(path):
            self.assertCountEqual(links(page), expected)
            self.assertEqual(len(page.select('.answer-state')), len(expected))
            self.assertIn('Draft answer', page.select_one('.item-list').text)
        self.assertTrue((self.dist/'en/feeds/items/questions/answered.atom').exists())
        self.assertEqual(self.reader.get('/en/problems/?tab=answered')[0],400)

    def test_filtered_answer_counts_and_review_labels(self):
        rows = list(generate(4,'question'))
        for i,r in enumerate(rows):
            r.update(area='science', state=['active','done','open','done'][i])
            r['counts']['answers'] = [1,2,0,0][i]
        rows[1]['review'] = 'reviewed'
        view = reader(rows)
        self.addCleanup(view.catalog.db.close)
        pages = {}
        with patch.object(items,'write',lambda d,u,h:pages.update({u:h})), patch.object(items.item_feeds,'write_views'):
            items.lists(self.dist,rows,'en','questions',dict(questions=4,ideas=0,problems=0))
        url = QUESTIONS+'browse/area/science/tab/answered/'
        for text in [pages[url],view.get(url)[2]]:
            page = BeautifulSoup(text,'html.parser')
            self.assertEqual(links(page),[r['url'] for r in rows[:2]])
            self.assertEqual([p.text for p in page.select('.answer-state')],['Draft answer','Checked by a person'])
        node = os.environ.get('NODE') or shutil.which('node')
        if node:
            js = """
const {select,prepare} = require('./shell/items.js')
const [rows,cfg] = JSON.parse(require('node:fs').readFileSync(0,'utf8'))
prepare(rows,Object.fromEntries(rows.map(r=>[r.id,[r.summary,r.summary_fa]])),cfg)
const data=select(rows,new URLSearchParams('area=science&tab=answered'),cfg)
require('node:assert/strict').deepEqual(data.matches,rows.slice(0,2))
require('node:assert/strict').equal(data.counts.answered,2)
"""
            subprocess.run([node,'-e',js], input=json.dumps([rows,json.loads(pages[QUESTIONS+'labels.json'])]),
                           text=True,cwd=ROOT,check=True)

    def test_answer_paging_and_filter_destinations(self):
        rows = list(generate(59,'question'))
        for i,row in enumerate(rows):
            row.update(origin='paper', state='done' if i%2 else 'open')
            row['counts']['answers'] = int(i<55)
        view = reader(rows)
        self.addCleanup(view.catalog.db.close)
        pages = {}
        with patch.object(items,'write',lambda d,u,h:pages.update({u:h})), patch.object(items.item_feeds,'write_views'):
            items.lists(self.dist,rows,'en','questions',dict(questions=len(rows),ideas=0,problems=0))
        url = QUESTIONS+'browse/origin/paper/tab/answered/'
        for get in (pages.get,lambda u:view.get(u)[2]):
            first = BeautifulSoup(get(url),'html.parser')
            second = BeautifulSoup(get(first.select_one('.item-jump a')['href']),'html.parser')
            self.assertEqual(links(first)+links(second),[r['url'] for r in rows[:55]])
            closed = next(a for a in first.select('.item-tabs a') if a.text.startswith('Closed'))
            self.assertIn('origin',closed['href'])
            self.assertEqual(len(links(BeautifulSoup(get(closed['href']),'html.parser'))),29)

    def test_question_template_and_experiment_target(self):
        for r in self.rows:
            if not r['url'].startswith(QUESTIONS+'research/'):
                continue
            main = self.dist.html(r['url']).main
            self.assertEqual([h.text for h in main.select('h1')],[r['title']])
            self.assertEqual(main.text.count(r['title']),1)
            self.assertNotIn('Overview',[h.text for h in main.select('h2')])
            self.assertTrue(main.select_one('.item-back a[data-return]'))
            self.assertTrue(main.select_one('#question-tools [data-follow]'))
            self.assertTrue(main.select_one('.rp-row a[href^="/en/projects/"]'))
        main = self.dist.html(REVISIONS).main
        link = main.h1.find_next_sibling().a
        self.assertEqual(link.text,'Read the proposed experiment')
        path, fragment = link['href'].split('#')
        self.assertEqual(path,'/en/papers/open-science-civic-tech/')
        self.assertTrue(self.dist.html(path).find(id=fragment))
        self.assertIn('Not tested yet',main.text)
        study = self.dist.html(QUESTIONS+'research/propaganda-and-conversation/')
        self.assertNotRegex(study.main.text.lower(), r'\bthesis\b|\b20[0-9]{2}\b')
        self.assertFalse(study.select('[data-item-discussion], [data-copy-paper]'))

    def test_problem_needs_and_readable_stages(self):
        detail = self.dist.html(PAYWALLS)
        expected = [li.text for li in detail.select('#needs li')]
        self.assertEqual(expected,['Sources · Not open yet','A check by a person · By invitation'])
        for page in self.both('/en/problems/'):
            self.assertFalse(page.select('.item-filter, .quick-topics, .item-explore'))
            row = page.select_one(f'.item-row a[href="{PAYWALLS}"]').find_parent('li')
            needs = [li.text for li in row.select('.row-needs li')]
            self.assertEqual(needs,['Needs sources · Not open yet','Needs review · By invitation'])
            self.assertEqual([n.split(' · ')[1] for n in needs],[n.split(' · ')[1] for n in expected])
        with patch.object(items,'live_kinds',return_value={'source'}):
            row = next(r for r in self.rows if r['url']==PAYWALLS)
            self.assertIn('Needs sources</strong> · Open',items.render_row(row,'en'))
        self.assertEqual(len(detail.select('main h1')),1)
        self.assertEqual(len(detail.select('.problem-intro')),1)
        self.assertFalse(detail.select('.steps'))
        self.assertEqual([a['href'] for a in detail.select('.prail a')],
                         ['#problem','#known','#views','#proposals','#results'])
        for stage in ('problem','known','views','proposals','results'):
            self.assertTrue(detail.find(id=stage))

    def test_teacher_detail_only_links_to_available_views(self):
        for lang in ('en', 'fa'):
            page = self.dist.html(f'/{lang}/ideas/i-073/')
            self.assertTrue(page.select_one('[data-save-item]'))
            self.assertTrue(page.select_one(f'a[href="/{lang}/feeds/site.atom"]'))
            self.assertFalse(page.select_one('[data-follow]'))
            self.assertFalse(page.select_one('a[href*="/topic/personalised-learning/"]'))
            self.assertFalse(page.select_one('a[href$="/item/i-073.atom"]'))
            self.assertTrue(page.select_one(f'a[href="/{lang}/ideas/browse/area/education/"]'))
            listed = self.dist.html(item_browse.EXAMPLE_IDEA.replace('/en/', f'/{lang}/'))
            feed = listed.select_one('a[href*="/feeds/items/ideas/item/"]')
            self.assertTrue((self.dist / feed['href'].lstrip('/')).is_file())

    def test_idea_and_project_are_linked_in_the_public_graph(self):
        row = next(r for r in self.rows if r['url']==item_browse.EXAMPLE_IDEA)
        project = 'human-knowledge-tree'
        self.assertIn(project,row['project'])
        for page in self.both('/en/ideas/'):
            self.assertEqual(len(page.select('.start')),1)
            example = page.select_one('.start')
            self.assertFalse(example.find_parent('details'))
            self.assertIn('cognitive biases',example.text)
            self.assertEqual([a['href'] for a in example.select('a')],[row['url'],f'/en/projects/{project}/'])
            self.assertNotRegex(example.text,r'/home/|\b[A-Z]-[0-9]{3}\b')
        self.assertFalse(item_browse.example('en',dict(row,project=[])))


if __name__=='__main__':
    unittest.main()
