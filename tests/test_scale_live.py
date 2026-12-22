"""Offline release and HTTP checks. Run python3 -B tests/test_scale_live.py."""
from collections import defaultdict
from contextlib import closing
from urllib.parse import parse_qsl, urlsplit
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import sqlite3
import subprocess
import unittest
from unittest.mock import patch, Mock

from bs4 import BeautifulSoup
from benchmark_scale_live import fixture
import scale_build as build
import scale_live as live
import scale_places as places
from test_platform import server, Browser

ROOT = Path(__file__).resolve().parents[1]
NODE = os.environ.get('NODE') or shutil.which('node')


class Memory(PurePosixPath):
    files = {}

    def write_text(self, text):
        self.files[self] = text

    def read_text(self):
        return self.files[self]

    def mkdir(self, **kw):
        pass

    def is_file(self):
        return self in self.files

    def glob(self, pattern):
        return (p for p in self.files if p.is_relative_to(self) and p.match(pattern))


class Browse(unittest.TestCase):
    def setUp(self):
        self.db = self.enterContext(closing(sqlite3.connect(':memory:')))
        self.db.execute('PRAGMA temp_store=MEMORY')
        self.rows = list(fixture(480))
        build.compile_index(self.db, self.rows)

    def test_paging(self):
        for kind in live.ITEM_KINDS:
            for order in live.SORTS:
                params = dict(kind=kind, sort=order, q='Learning study')
                page = live.query(self.db, params)
                self.assertFalse(page['previous'])
                seen = []
                while True:
                    self.assertLessEqual(len(page['rows']), live.LIMIT)
                    seen.extend(page['rows'])
                    if not page['next']:
                        break
                    after = live.query(self.db, dict(params, cursor=page['next']))
                    self.assertEqual(page, live.query(self.db, dict(params, cursor=after['previous'])))
                    page = after
                self.assertEqual(len(seen), 120)
                self.assertEqual(len({r['url'] for r in seen}), 120)
                self.assertTrue(all(r['url'].startswith('/en/'+kind+'s/') for r in seen))
                key = dict(help='needs', active='updated', new='created')[order]
                values = [r[key] for r in seen]
                self.assertEqual(values, sorted(values, reverse=True))

    def test_permalink_after_release(self):
        first = live.query(self.db, dict(kind='idea'))
        params = dict(kind='idea', cursor=first['next'])
        second = live.query(self.db, params)
        boundary = first['rows'][-1]['url']
        with closing(sqlite3.connect(':memory:')) as db:
            db.execute('PRAGMA temp_store=MEMORY')
            rows = [r for r in reversed(self.rows) if r['url'] != boundary]
            rows.append(dict(self.rows[0], url='/en/ideas/new/', created='2026-12-20'))
            build.compile_index(db, rows)
            self.assertEqual(live.query(db, params), second)
        for override in [dict(q='study'), dict(sort='active'), dict(kind='project'),
                         dict(cursor='bad'), dict(topic='different')]:
            with self.assertRaises(ValueError):
                live.query(self.db, {**params, **override})

    def test_filters(self):
        for row in self.rows[:28]:
            item = build.project(row)
            params = dict(kind=row['kind'], q='results SCHOOLS', topic=row['topics'][0].lower(),
                          needs='yes' if item['needs'] else 'no', state=item['state'],
                          lang=row['languages'][-1])
            self.assertIn(item, live.query(self.db, params)['rows'])
            if params['lang'] == 'en':
                self.assertNotIn(item, live.query(self.db, dict(params, lang='fa'))['rows'])
            self.assertNotIn(item, live.query(self.db, dict(params, topic='xxx'))['rows'])
        topics = live.query(self.db, dict(kind='idea', topics='region 9'))['topics']
        self.assertIn('Region 99', topics)
        self.assertLessEqual(len(live.query(self.db, dict(kind='idea', topics=''))['topics']), 40)

    def test_queries_and_suggestions(self):
        for row in self.rows[:3]:
            result = live.query(self.db, dict(kind=row['kind'], suggest=row['title']))['rows']
            self.assertEqual(result[0], dict(url=row['url'], title=row['title']))
            self.assertLessEqual(len(result), 3)
            self.assertTrue(live.query(self.db, dict(kind=row['kind'], suggest='Learning from study'))['rows'])
        for bad in [dict(kind='draft'), dict(sort='q'), dict(q='x'*161), dict(sort=[]),
                    dict(state='hidden'), dict(needs='x'), dict(lang='xx'), dict(q='*'),
                    dict(kind='project', suggest='learning'), dict(offset='1'), dict(q='a '*17)]:
            with self.assertRaises(ValueError):
                live.query(self.db, {'kind':'idea', **bad})
        self.assertFalse(live.query(self.db, dict(kind='idea', q='study" OR *'))['rows'])

    def test_classic_index_has_no_placements(self):
        for params in (dict(level='world'), dict(area='education'), dict(part='/en/ideas/book/'),
                       dict(parts=''), dict(kind='paper')):
            with self.assertRaises(ValueError):
                live.query(self.db, dict({'kind':'idea'}, **params))

    def test_release_projection(self):
        for change in (dict(status='duplicate'), dict(visibility='private'), dict(test_account=True),
                       dict(hidden=True), dict(held=True), dict(blind=True), dict(status='draft'),
                       dict(withdrawn=True), dict(title='@private'), dict(title='I-099'),
                       dict(url='/en/ideas/wlf-study/'), dict(project=['wlf-propaganda']),
                       dict(url='//example.org'), dict(url='/en/ideas/../')):
            self.assertIsNone(build.project({**self.rows[0], **change}))
        self.assertNotIn('reviewed', build.project(self.rows[0]))
        self.assertTrue(build.project(dict(self.rows[0], review='reviewed'))['reviewed'])
        row = dict(self.rows[0], summary='/home/private', topics=['I-123', '@name'], people=['private'])
        self.assertNotRegex(json.dumps(build.project(row)), r'private|@|I-123')
        sample = dict(k='project', s='school', u='/en/projects/school/', t='School', g='Share books',
                      st='In progress', d='2026-12-01', n=[dict(k='check')], tp=['learn'])
        data = dict(rows=[sample, dict(sample, k='proposal')], topics={'learn':'Learning'})
        self.assertFalse(list(build.project_rows(data, {'school':dict(blind=True)}, {})))
        item, = build.project_rows(data, {'school':{'home':sample['u']}}, {'school':'2020-01-03'})
        self.assertEqual(item['created'], '2020-01-03')
        self.assertEqual(item['state'], 'active')
        self.assertEqual(item['topics'], ['Learning'])

    def test_release_markup(self):
        dist = Memory('/fixture/html')
        self.enterContext(patch.object(Memory, 'files', {}))
        for kind in live.ITEM_KINDS:
            build.items.write(dist, '/en/'+kind+'s/', build.items.document('en', 'Title', '<h1>Static</h1>'))
        build.items.write(dist, '/explore/', '<title>Explorer</title>')
        build.items.write(dist, '/en/faq/', '<title>FAQ</title><form data-question="test"></form>')
        build.items.write(dist, '/fa/ideas/', 'unchanged')
        build.enhance(dist, self.db)
        self.assertEqual((dist/'fa/ideas/index.html').read_text(), 'unchanged')
        for path in ('explore', 'en/faq'):
            self.assertIn('scale-live.js', (dist/path/'index.html').read_text())
        for kind in live.ITEM_KINDS:
            html = (dist/'en'/(kind+'s')/'index.html').read_text()
            doc = BeautifulSoup(html, 'html.parser')
            self.assertEqual(doc.select_one('[data-original] h1').text, 'Static')
            panel = doc.select_one('[data-live-list][hidden]')
            self.assertEqual(panel['id'], 'live-list')
            self.assertEqual(panel['data-live-list'], kind)
            self.assertEqual({i['name'] for i in panel.select('form [name]')},
                             {'q','topic','state','needs','lang','sort'})
            filters = panel.select_one('form details')
            self.assertFalse(filters.has_attr('open'))
            self.assertEqual(filters.summary.text, 'Filter (0)')
            self.assertEqual([i['name'] for i in filters.select('[name]')], ['topic','state','needs','lang'])
            self.assertEqual([i['name'] for i in panel.select('form > label > [name]')], ['q','sort'])
            for el in panel.select('select,input'):
                self.assertTrue(el.find_parent('label'))
            self.assertTrue(panel.select_one('[role=status][aria-atomic=true]'))
            self.assertTrue(all(n.has_attr('aria-label') for n in panel.select('nav')))
            self.assertLess(html.index('scale-live.js'), html.index('/items.js'))
            self.assertEqual(json.loads(doc.select_one('[data-live-words]')['data-live-words']), build.messages())

        build.guard_pages(dist)
        self.assertNotIn('scale-live.js', (dist/'explore/index.html').read_text())

    def test_publish_hook(self):
        # Exercise the publish compiler without running the site or promotion.
        dist = Memory('/fixture/html')
        self.enterContext(patch.object(Memory, 'files', {}))
        for kind in live.ITEM_KINDS:
            build.items.write(dist, '/en/'+kind+'s/', build.items.document('en', 'Title', '<h1>Static</h1>'))
        import people_pages
        people_pages.directory(lambda url, body: build.items.write(dist, url, body),
                               people_pages.projection([dict(id='pen', display_name='River')],
                                                       dict(people=[]), {}))
        url = '/en/projects/river/'
        row = dict(k='project', s='river', u=url, t='River', g='Share books', st='Idea',
                   d='2026-01-01', n=[], tp=[])
        (dist/'api/projects-rows.json').write_text(json.dumps(dict(rows=[row], topics={})))
        (dist/'api/doors.json').write_text(json.dumps(dict(projects=dict(river=dict(home=url)))))
        db = self.enterContext(closing(sqlite3.connect(':memory:')))
        from unittest.mock import MagicMock
        staged = MagicMock()
        temp = self.enterContext(patch('tempfile.TemporaryDirectory'))
        temp.return_value.__enter__.return_value = '/fixture/private'
        self.enterContext(patch.object(build, 'Path', return_value=staged))
        self.enterContext(patch.object(build, 'project_dates', return_value={}))
        self.enterContext(patch.object(sqlite3, 'connect', return_value=db))
        self.enterContext(patch('contextlib.closing', lambda obj: obj))
        build.build(dist, self.rows[:3])
        self.assertEqual(live.query(db, dict(kind='project'))['rows'][0]['url'], url)
        self.assertIn('data-live-list="person"', (dist/'en/people/index.html').read_text())
        self.assertEqual(live.query(db, dict(kind='person'))['rows'][0]['url'], '/en/people/pen/')
        staged.__truediv__.return_value.replace.assert_called_once_with(dist.parent/'browse.sqlite')
        self.assertFalse(any('sqlite' in str(path) for path in Memory.files))

    def test_editor(self):
        browser = Browser(server.make_handler(object(), 0, 'test.invalid'))
        def call(data, **options):
            code, headers, body = browser.send('/api/item-browse', data, editor=True, prefix='/edit', **options)
            self.assertEqual(headers['Cache-Control'], 'no-store')
            return code, json.loads(body)
        path = self.enterContext(patch.object(live, 'LIVE'))
        path.is_file.return_value = False
        self.assertEqual(call(dict(kind='idea'))[0], 404)
        path.is_file.return_value = True
        path.resolve.return_value.as_uri.return_value = 'file:///fixture'
        connect = sqlite3.connect
        def snapshot(target, **opts):
            self.assertEqual(target, 'file:///fixture?mode=ro&immutable=1')
            db = connect(':memory:')
            self.db.backup(db)
            return db
        with patch.object(live.sqlite3, 'connect', side_effect=snapshot):
            for kind in live.KINDS:
                self.assertEqual(call(dict(kind=kind)), (200,live.query(self.db,dict(kind=kind))))
            self.assertEqual(call(dict(kind='problem', suggest='learning'))[0], 200)
            self.assertEqual(call(dict(kind='bad'))[0], 400)
            self.assertEqual(call(dict(kind='idea'), origin='https://other.invalid')[0], 403)
            self.assertEqual(call(dict(kind='idea', q='a'*4100))[0], 413)
            with patch.object(live, 'READERS', Mock(acquire=Mock(return_value=False))):
                self.assertEqual(call(dict(kind='idea'))[0], 429)
        with patch.object(live.sqlite3, 'connect', side_effect=sqlite3.Error('private')):
            self.assertEqual(call(dict(kind='idea')), (503, {}))

    @unittest.skipUnless(NODE, 'Node required for client check')
    def test_client(self):
        subprocess.run([NODE, 'tests/scale_live.cjs'], cwd=ROOT, check=True,
                       input=json.dumps(build.messages()), text=True)


class PlacementBrowse(unittest.TestCase):
    def setUp(self):
        self.db = self.enterContext(closing(sqlite3.connect(':memory:')))
        self.db.execute('PRAGMA temp_store=MEMORY')
        self.enterContext(patch.object(Memory, 'files', {}))
        self.dist = Memory('/fixture/html')
        self.rows = []
        self.graph = {}

    def add(self, key, kind, level='world', *, state='open', hidden=False, **links):
        self.graph[key] = dict(kind=kind, level=level, **links)
        slug = build.items.public_id(key)
        url = f'/en/{kind}s/{slug}/'
        self.rows.append(dict(kind=kind, id=slug, title='Books & schools '+slug, url=url, hidden=hidden,
                              languages=['en'], state=state, topics=['Schools'], needs=[], area='education'))
        return url

    def index(self):
        self.places = places.Places(self.graph, {})
        build.compile_index(self.db, iter(self.rows), places=self.places)

    def test_transitive_distinct_filtered_and_paged(self):
        root = self.add('problem/books','problem')
        child = self.add('problem/library','problem',parent='problem/books')
        self.add('problem/school','problem',parent='problem/library')
        for i in range(60):
            self.add('idea-'+str(i),'idea',addresses=['problem/books','problem/school'],
                     state='open' if i < 30 else 'done')
        self.add('other','idea')
        self.add('secret','idea',hidden=True,addresses=['problem/books'])
        self.index()
        self.assertEqual(live.query(self.db, dict(kind='problem', part=root))['total'], 2)
        for sort in live.SORTS:
            params = dict(kind='idea', part=root, sort=sort)
            page = live.query(self.db, params)
            self.assertEqual(page['total'], 60)
            self.assertEqual(len(page['rows']), live.LIMIT)
            for changes in (dict(part=child), dict(level='world'), dict(area='education')):
                with self.assertRaises(ValueError):
                    live.query(self.db, {**params, **changes, 'cursor':page['next']})
            filters = dict(params, level='world', area='education', state='open', q='books', topic='Schools')
            first = live.query(self.db, filters)
            last = live.query(self.db, dict(filters,cursor=first['next']))
            self.assertEqual(len(last['rows']), 5)
            self.assertNotIn('total', first)
            self.assertEqual(first, live.query(self.db, dict(filters,cursor=last['previous'])))
            self.assertFalse(live.query(self.db, dict(filters,level='project'))['rows'])
        doc = BeautifulSoup(self.places.detail('problem/books'),'html.parser')
        self.assertNotIn('secret', str(doc))
        self.assertEqual(len(doc.select('a[href^="/en/ideas/idea-"]')),3)
        self.assertIn('All 60',doc.text)
        self.assertIn('Books &amp; schools',str(doc))
        trail = BeautifulSoup(self.places.detail('problem/school'),'html.parser').nav
        self.assertEqual([a['href'] for a in trail.select('a')], ['/en/problems/',root,child])
        for bad in (dict(level='unknown'),dict(part='problem/books'),dict(area='fake'),dict(via='anything'),
                    dict(parts='',q='a'),dict(kind='person',part=root),dict(part=root,linked=root)):
            with self.assertRaises(ValueError):
                live.query(self.db, {'kind':'idea',**bad})

    def test_explicit_subjects_only(self):
        root = self.add('problem/books', 'problem')
        self.add('problem/school', 'problem', parent='problem/books')
        idea = self.add('book', 'idea', addresses=['problem/books'])
        child = self.add('library', 'idea', parent='book')
        lab = self.add('lab', 'project', works_on=['library'])
        sub = self.add('sub', 'project', parent='lab')
        self.add('paper/lab', 'paper', reports_on=['lab'])
        self.add('why', 'question', asked_about=['paper/lab', 'library'])
        direct = self.add('how', 'question', asked_about=['problem/school', 'problem/books'])
        follow = self.add('when', 'question', parent='how', project='lab')
        self.index()

        def matches(kind, part):
            data = live.query(self.db, dict(kind=kind, part=part))
            self.assertEqual(data['total'], len(data['rows']))
            return {r['url'] for r in data['rows']}

        self.assertEqual(matches('idea', root), {idea})
        self.assertEqual(matches('question', root), {direct})
        self.assertEqual(matches('project', root), set())
        self.assertEqual(matches('project', idea), set())
        self.assertEqual(matches('project', child), {lab})
        for kind, url in [('idea', child), ('project', sub), ('question', follow)]:
            self.assertEqual(matches(kind, 'unlinked'), {url})

    def test_counted_routes_in_both_directions(self):
        root = self.add('problem/books','problem')
        lab = self.add('lab','project',works_on=['problem/books','idea'])
        self.add('idea','idea',addresses=['problem/books'])
        self.add('problem/task','problem','project',project='lab',serves=['problem/books'])
        self.add('problem/shelf','problem',parent='problem/books')
        self.add('paper/lab','paper','project',project='lab',reports_on=['lab'])
        self.add('first','question',asked_about=['paper/lab','idea'])
        self.add('next','question',asked_about=['paper/lab'],state='done')
        self.add('private','question',hidden=True,asked_about=['idea'])
        self.index()
        self.assertEqual(live.query(self.db,dict(kind='problem',part=lab))['total'],1)
        self.assertEqual(live.query(self.db,dict(kind='problem',part=root,via='parent'))['total'],1)
        self.assertEqual(live.query(self.db,dict(kind='problem',part=root,via='serves'))['total'],1)
        for key in self.places.cards:
            doc = BeautifulSoup(self.places.detail(key),'html.parser')
            self.assertNotIn('private',str(doc))
            for link in doc.select('a[href*="?"]'):
                params = dict(parse_qsl(urlsplit(link['href']).query))
                data = live.query(self.db,params)
                self.assertEqual(data['total'], len(data['rows']))
                self.assertTrue(link.text.startswith('All '+str(data['total'])))
        self.assertIn('Open questions (1)', self.places.detail('paper/lab'))
        self.assertIn('All 2 questions', self.places.detail('paper/lab'))

    def test_bounded_picker_hides_filtered_targets(self):
        for i in range(50):
            self.add('problem/book-'+str(i),'problem',hidden=i==49)
            self.add('idea-'+str(i),'idea',addresses=['problem/book-'+str(i)])
        self.index()
        search = lambda prefix: live.query(self.db,dict(kind='idea',parts=prefix))['parts']
        self.assertEqual(len(search('')),20)
        self.assertEqual(len(search('books & schools book-4')),10)
        self.assertFalse(search('Books & schools book-49'))
        panel = BeautifulSoup(build.panel(self.db,'idea',self.places),'html.parser')
        self.assertEqual(len(panel.select('[name=part] option')),21)
        self.assertNotIn('book-49',str(panel))

    def test_paper_release_requires_public_page_and_project(self):
        project = '/en/projects/lab/'
        paper = dict(title='School books', url='/en/papers/lab/', project=project, summary='Reading',
                     status='Draft, written with AI', draft='Draft, written with AI.')
        def release(door, **changes):
            build.items.write(self.dist, '/api/papers.json',
                              json.dumps(dict(papers=dict(lab=dict(paper, **changes)))))
            return list(build.paper_rows(self.dist, dict(lab=door)))
        door = dict(home=project)
        self.assertFalse(release(door))
        build.items.write(self.dist, paper['url'], '<main>Paper</main>')
        self.assertEqual(release(door)[0]['title'], 'School books')
        self.assertFalse(release(dict(door, blind=True)))
        self.assertFalse(release(door, draft=True))
        self.assertFalse(release(door, status='private'))
        self.assertFalse(release(door, project='/en/projects/other/'))

    def test_item_hook_requires_both_switches(self):
        for scale, proposals in ((False,True), (True,False), (True,True)):
            with patch.object(places.idea_map,'placement_enabled',return_value=proposals), \
                    patch.object(build.items, 'lists'), patch.object(build, 'build') as hook:
                build.items.build(self.dist,rows=[],scale=scale)
            self.assertEqual(hook.called, scale)
            if scale:
                self.assertEqual(hook.call_args.kwargs['scale_rows'] is not None, proposals)

    def test_canonical_english_release(self):
        from test_items_index import paper_fixture
        dist = self.dist
        nodes = [dict(kind='idea',id='osos/I-'+n,title='A public idea '+n,area='education')
                 for n in ('016','073')]
        build.items.write(dist,'/api/graph-views.json',json.dumps(dict(nodes=nodes,edges=[])))
        paper_fixture(dist)
        with patch.object(build.items, 'dates', return_value=defaultdict(list)):
            classic, _ = build.items.collect(dist, self.rows)
        self.assertIn('/en/problems/personal-learning-at-scale/', [r['url'] for r in classic])
        self.assertNotIn('/en/problems/personal-learning-at-scale/', [r['url'] for r in self.rows])
        for kind in live.ITEM_KINDS:
            build.items.write(dist,'/en/'+kind+'s/',build.items.document('en','Title','<h1>Classic</h1>'))
        for r in self.rows:
            build.items.write(dist,r['url'],'<head></head><main><h1>Original</h1></main>')
        build.items.write(dist,'/fa/ideas/i-073/','unchanged')
        projection = places.load(dist)
        build.compile_index(self.db,self.rows,places=projection)
        build.enhance(dist,self.db,projection)
        doc = BeautifulSoup((dist/'en/problems/index.html').read_text(),'html.parser')
        self.assertEqual(len(doc.select('.scale-roots h3')),4)
        self.assertIn('3 narrower',doc.text)
        self.assertIn('Digital democracy (1)',doc.text)
        self.assertIn('Computational propaganda (0)',doc.text)
        for name in ('kind','level','part','area','state'):
            self.assertTrue(doc.select_one(f'#live-list label select[name={name}]'))
        self.assertEqual(doc.select_one('[data-original] h1').text, 'Classic')
        self.assertEqual((dist/'fa/ideas/i-073/index.html').read_text(),'unchanged')
        root = '/en/problems/science-hard-to-understand/'
        page = live.query(self.db,dict(kind='idea',part=root,level='open-science'))
        self.assertEqual(sum(r['url']=='/en/ideas/i-073/' for r in page['rows']),1)
        teacher = (dist/'en/ideas/i-073/index.html').read_text()
        self.assertIn('/en/ideas/i-016/', teacher)
        self.assertIn('Problems addressed (4)', teacher)
        self.assertIn('Original',teacher)
        self.assertNotRegex(teacher, r'osos/I-|/home/|/tmp/|wlf-propaganda')


if __name__ == '__main__':
    unittest.main()
