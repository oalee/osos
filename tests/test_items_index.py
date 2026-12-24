"""Run offline with python3 -B tests/test_items_index.py."""
import os
import re
import shutil
import gzip
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from bs4 import BeautifulSoup
from items_fixture import generate

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import fa_check
import items_index as items


def paper_fixture(dist):
    questions = {}
    records = items.read('site/map/papers.yml')
    for file in sorted((ROOT/'site/projects').glob('*/paper.yml')):
        records[file.parent.name] = items.read(file)
    for project, paper in records.items():
        for answer in paper['questions']:
            slug = answer['slug']
            url = f'/en/questions/research/{slug}/'
            q = questions.setdefault(slug,dict(papers=[],url=url))
            q['papers'].append((project,answer))
            if 'title' in answer:
                q['title'] = answer['title']
            items.write(dist,url,'<main><h1>Research</h1><p>Paper answer</p></main>')
    items.write(dist,'/api/papers.json',json.dumps(dict(questions=questions)))


class Items(unittest.TestCase):
    def test_projection(self):
        with tempfile.TemporaryDirectory() as tmp:
            dist = Path(tmp)
            subprocess.run([sys.executable,'-B',ROOT/'tools/ideas.py',dist],check=True)
            paper_fixture(dist)
            qa = '/en/questions/what-is-osos/'
            items.write(dist,qa,'<main id="main"><h1>Existing Q&amp;A</h1></main>')
            items.build(dist)
            rows = json.loads((dist/'api/items.json').read_text())
            self.assertEqual(len(rows), len({r['url'] for r in rows}))
            self.assertGreater(len(rows),160)
            by_url = {r['url']:r for r in rows}
            self.assertEqual(by_url[qa]['counts']['answers'],1)
            self.assertGreaterEqual(by_url['/en/questions/research/civic-technology/']['counts']['answers'],2)
            problem = by_url['/en/problems/propaganda/']
            self.assertEqual(problem['counts']['positions'],6)
            self.assertGreater(problem['counts']['facts'],0)
            self.assertIn('fa',problem['languages'])
            self.assertNotRegex(json.dumps(rows),r'\b[A-Z]-\d{3}|/home/|/tmp/|@')
            self.assertGreater(len({r['created'] for r in rows if r['kind']=='idea'}),1)
            for r in rows:
                self.assertTrue(r['created'] <= r['updated'])
                self.assertNotIn('\n',r['summary'])
                self.assertTrue(r['title_fa'] and r['summary_fa'])
            for kind in ('decision','proposal','question','problem','idea'):
                part = json.loads((dist/f'api/items/{kind}.json').read_text())
                self.assertEqual([r['id'] for r in part],[r['id'] for r in rows if r['kind']==kind])
                self.assertTrue(all('summary' not in r and 'summary_fa' not in r for r in part))
            # Check every generated list, browse, redirect, reader and item route in both languages.
            for file in dist.rglob('index.html'):
                html = file.read_text()
                for asset in ('/en/_app/shell.css','/assets/osos-topbar.css','/en/_app/items.css','osos.theme'):
                    self.assertIn(asset,html,str(file))
                self.assertEqual(html.count('/en/_app/items.css'),1,str(file))
            for file in (dist/'fa').rglob('index.html'):
                report = fa_check.check(file.read_text())
                self.assertFalse(report['counts'],(file,report))
            for lang in ('en','fa'):
                page = (dist/lang/'questions/index.html').read_text()
                self.assertIn('questions/what-is-osos/',page)
                closed = (dist/lang/'questions/browse/tab/closed/index.html').read_text()
                self.assertIn('/en/questions/research/civic-technology/',page+closed)
                self.assertNotIn('Draft, written with AI',page)
                labels = json.loads((dist/lang/'questions/labels.json').read_text())
                self.assertIn('origin',labels['choices'])
                self.assertIn('checked',labels['choices'])
                self.assertFalse((dist/lang/'problems/raise/index.html').exists())
            ideas = [r for r in rows if r['kind']=='idea']
            self.assertTrue(any('jolly-ocelot' in r['people'] for r in ideas))
            self.assertTrue(any('Peer review' in r['topics'] for r in ideas))
            self.assertTrue(any('Registered Reports' in t for r in ideas for t in r['topics']))
            for r in ideas:
                self.assertNotIn(items.label('en',r['area']).removeprefix('The ').casefold(),
                                 [t.casefold() for t in r['topics']])
            problems = [r for r in rows if r['kind']=='problem' and r['status']=='raised']
            self.assertEqual(len(problems),10)
            for problem in problems:
                # The live list still shows two old ids until the author switches lists (problem-levels.md):
                # a renamed problem (aliases) and a problem that became an idea (redirects_from).
                if not (ROOT/'site/problems'/(problem['id']+'.yml')).exists():
                    continue
                rec = items.read('site/problems/'+problem['id']+'.yml')
                self.assertIs(rec['human_reviewed'],False)
                if problem['area'] == 'ai':
                    self.assertEqual(rec['facts'], [])
                    self.assertTrue(rec['unknown'])
                    self.assertEqual(problem['needs'], ['check'])
                    continue
                self.assertTrue(rec['facts'] and not all(f.get('checked') for f in rec['facts']))
                self.assertEqual(problem['needs'],['sources','check'])
            help_html = (dist/'en/problems/browse/tab/help/index.html').read_text()
            self.assertEqual(help_html.count('class="item-row"'),len(problems))
            self.assertIn(f'Needs help <span>{len(problems)}</span>',help_html)
            self.assertNotIn('Pinned by',help_html)
            self.assertIn('Pinned by',(dist/'en/problems/index.html').read_text())
            self.assertFalse(any(r['kind']!='idea' and r['url'] in (dist/'en/ideas/index.html').read_text() for r in rows))
            for r in rows:
                if r['kind'] not in items.LISTS.values():
                    continue
                page = (dist/r['url'].strip('/')/'index.html').read_text()
                sections = ['Discussion','History','Details']
                if r['kind']!='idea':
                    sections += ['Overview','Linked','People']
                for word in sections:
                    self.assertIn(word,page)
                self.assertNotRegex(page,r'<(?:h[123]|summary)></')
                self.assertNotRegex(page,r'\b[a-f0-9]{40}\b|/home/|/tmp/|\.yml|\.md\b')
                if r['writer']:
                    self.assertIn('(AI)',page)
            self.assertEqual(len({r['id'] for r in rows}),len(rows))
            # Recompute from the source attached to each row, independently of the projection.
            _,detail = items.collect(dist)
            by_id = {r['id']:r for r in rows}
            # Include detail-only ideas and folded public text, but not hrefs,
            # English compounds in citations or the search index.
            for path in dist.glob('*/ideas/i-*/index.html'):
                lang, _, key, _ = path.relative_to(dist).parts
                doc = BeautifulSoup(path.read_text(),'html.parser')
                if doc.select_one('meta[http-equiv=refresh]'):
                    continue
                text = doc.main.get_text(' ',strip=True)
                with self.subTest(lang=lang, idea=key):
                    row = by_id.get(key)
                    summary = (items.local(row,'summary',lang) if row else
                               (doc.select_one('.ol-lead') or doc.h1).get_text(strip=True))
                    self.assertEqual(text.count(summary),1)
                    self.assertNotRegex(text, r'(?i)\(problem [a-z]|problem research behind paywalls|problem results that are never published|\b[A-Z]-[0-9]{3}\b')
                    self.assertNotRegex(text, r'\b(?!(?:one-to-one|text-to-speech)\b)[a-z]+(?:-[a-z0-9]+){2,}\b')
                    self.assertNotIn('gave no further reason',text)
                    self.assertNotIn('People (0)', text)
                    if row and row['people']:
                        self.assertIn(items.label(lang,'People')+' ('+items.number(len(row['people']),lang)+')',text)
                    if key=='i-062':
                        self.assertIn(items.label(lang,'Raised by')+' '+items.label(lang,'AI'),text)
                        self.assertTrue(doc.select_one(f'.idea-problem a[href="/{lang}/problems/science-out-of-reach/"]'))
                    if key=='i-001':
                        self.assertIn(items.label(lang,'Jolly Ocelot'),doc.header.text)
            for key in ('i-074', 'i-075', 'i-076'):
                row = by_id[key]
                self.assertEqual(row['area'], 'ai')
                for lang, field in (('en', 'body'), ('fa', 'body_fa')):
                    url = items.href(row, lang)
                    page = (dist/url.strip('/')/'index.html').read_text()
                    self.assertIn(items.esc(detail[row['url']][field]), page)
            for link in items.read('site/map/idea-problem-links.yml')['links']:
                if link['state'] == 'rejected':
                    continue
                if link['idea'].lower() not in by_id:
                    continue   # the teacher idea is shown as the old problem in the live list
                idea = by_id[link['idea'].lower()]
                # The live list keeps the old problem ids until the author switches lists.
                import problems as problem_pages
                target = problem_pages.live_target('osos/'+link['idea'], link['problem'])
                if target not in by_id:
                    continue
                problem = by_id[target]
                for left,right in ((idea,problem),(problem,idea)):
                    self.assertGreater(left['counts']['linked'],0)
                    d = detail[left['url']]
                    self.assertIn(right,d['links'])
                    self.assertEqual(right['url'] in d['proposed'],link['state']=='proposed')
            for lang in ('en','fa'):
                vision = (dist/lang/'ideas/i-065/index.html').read_text()
                self.assertIn(f'/{lang}/vision/',vision)
                self.assertGreater(by_id['i-065']['counts']['linked'],0)
                for name,kind in items.LISTS.items():
                    root = dist/lang/name
                    subset = [r for r in rows if r['kind']==kind and r['state'] in ('open','active')]
                    total = sum(bool(r['needs']) for r in subset)
                    page = (root/'index.html').read_text()
                    self.assertIn(items.label(lang,'help')+' <span>'+items.number(total,lang)+'</span>',page)
                    help_page = (root/'browse/tab/help/index.html').read_text()
                    self.assertEqual(help_page.count('class="item-row"'),total)
                    pages = page + ''.join(p.read_text() for p in root.glob('page/*/index.html'))
                    self.assertNotIn('class="item-counts"',pages)
                    self.assertNotIn('0 replies',pages)
                    for r in subset:
                        self.assertIn('href="'+items.href(r,lang)+'"',pages)
                        self.assertEqual(r['counts']['linked'],len(detail[r['url']]['links']))
            for r in rows:
                d = detail[r['url']]
                raw = d['record']
                expected = []
                if d['marks'].get('known')=='part' or any(
                        isinstance(x,dict) and any(k in x and not x[k] for k in ('sources','source'))
                        for x in (raw.get('facts') or [])+list(raw.get('answers') or [])):
                    expected.append('sources')
                if raw.get('stage')=='reactions' and d['marks'].get('views')=='empty':
                    expected.append('view')
                if (r['kind']=='question' and raw.get('status')=='open' or
                        r['kind']=='problem' and raw.get('stage') in ('synthesis','answer') and raw.get('proposals')==[]):
                    expected.append('proposal')
                if any(k in raw and not raw[k] for k in ('fa','title_fa','summary_fa')):
                    expected.append('fa')
                if raw.get('owner')=='not set yet':
                    expected.append('owner')
                if raw.get('human_reviewed') is False or any(
                        isinstance(x,dict) and x.get('status') in ('draft','ai-draft') for x in raw.get('answers') or []):
                    expected.append('check')
                self.assertEqual(r['needs'],expected,r['id'])
            graph = json.loads((dist/'api/graph-views.json').read_text())
            first,second = [r for r in graph['nodes'] if r['kind']=='idea'][:2]
            uid = items.public_id(first['id'])
            previous = next(r for r in rows if r['id']==uid)
            graph['nodes'].append(dict(id='open/example', kind='question',
                                       title='What happens after 3 tries?', sentence='Try 4 times.'))
            first['replies'] = 3
            first['title'] = second['title']
            items.write(dist,'/api/graph-views.json',json.dumps(graph))
            renamed,_ = items.collect(dist)
            example = next(r for r in renamed if r['title']=='What happens after 3 tries?')
            self.assertEqual(example['title_fa'], example['title'])
            self.assertEqual(example['summary_fa'], 'Try 4 times.')
            self.assertEqual(example['languages'], ['en'])
            self.assertEqual(items.href(example,'fa'), example['url'])
            self.assertIn('<bdi lang="en">Try 4 times.</bdi>', items.render_row(example,'fa'))
            self.assertEqual(next(r['counts']['replies'] for r in renamed if r['id']==uid),3)
            self.assertEqual(next(r['title'] for r in renamed if r['url']==previous['url']),second['title'])
            self.assertEqual(sum(r['title']==second['title'] for r in renamed),2)
            old = items.read('site/item-redirects.yml')[uid]
            self.assertIn('url='+previous['url'],(dist/f'en/ideas/entry/{old}/index.html').read_text())
            items.write(dist,'/en/idea-map/','<main>Map<h2>Text</h2>Archive content</main>')
            for route in ('wiki-science','projects/osos','papers/osos','people/maintainer'):
                items.write(dist,f'/en/{route}/','<main>Fixture</main>')
            items.doors(dist)
            self.assertIn('Archive content',(dist/'en/idea-map/archive/index.html').read_text())
            self.assertNotIn('Archive content',(dist/'en/idea-map/index.html').read_text())
            self.assertIn('?topic=science',(dist/'en/wiki-science/index.html').read_text())
            self.assertIn('?person=jolly-ocelot',(dist/'en/people/maintainer/index.html').read_text())
            for route in ('projects','papers'):
                self.assertIn('?project=osos',(dist/'en'/route/'osos/index.html').read_text())
            curated = dist/'reader.yml'
            curated.write_text('''faq:
  - en: ["How does this work?", "Read the article.", "Article"]
    fa: ["چگونه کار می‌کند؟", "مقاله را بخوانید.", "مقاله"]
papers:
  osos:
    civic-technology:
      en: ["Can I inspect a study?", "Yes, read the study."]
      fa: ["می‌توانم پژوهش را بررسی کنم؟", "بله، پژوهش را بخوانید."]
''')
            with patch.object(items,'READER_QUESTIONS',curated):
                items.build(dist)
            reader = (dist/'fa/questions/reader-paper-osos-civic-technology/index.html').read_text()
            self.assertIn('پژوهش را بخوانید',reader)
            self.assertIn('/fa/papers/osos/questions/',reader)
            self.assertIn('/en/questions/research/civic-technology/',reader)
            detail = (dist/qa.strip('/')/'index.html').read_text()
            self.assertIn('Existing Q&amp;A',detail)
            self.assertEqual(detail.count('item-back'),1)
            self.assertIn('/en/feeds/site.atom',detail)
            self.assertIn('People',detail)
            self.assertIn('Paper answer',(dist/'en/questions/research/civic-technology/index.html').read_text())
            sample = next(r for r in rows if r['kind']=='idea' and r['counts']['linked'])
            self.assertIn('<h3>',(dist/sample['url'].strip('/')/'index.html').read_text())

    def test_evidence(self):
        for gap,kind,yes,no in [
            ('sources','idea',{'facts':[{'source':''}]},{'facts':[{'source':'book'}]}),
            ('sources','question',{'answers':[{'sources':[]}]},{'answers':[{}]}),
            ('proposal','problem',{'stage':'answer','proposals':[]},{'stage':'answer'}),
            ('proposal','question',{'status':'open'},{'status':'answered'}),
            ('fa','idea',{'title_fa':''},{'title_fa':'پرسش'}),
            ('owner','problem',{'owner':'not set yet'},{'owner':{'named':False}}),
            ('check','idea',{'human_reviewed':False},{'human_reviewed':True}),
            ('check','question',{'answers':[{'status':'draft'}]},{'answers':[{'status':'checked'}]})]:
            self.assertEqual(items.needs(yes,kind),[gap])
            self.assertFalse(items.needs(no,kind))
            self.assertFalse(items.needs({},kind))
        for marks,want in [({},[]),({'views':'empty'},['view']),({'views':'part'},[]),({'known':'part'},['sources'])]:
            self.assertEqual(items.needs({'stage':'reactions'},'problem',marks),want)
        self.assertFalse(items.needs({},'problem',{'views':'empty'}))
        self.assertEqual(items.needs({},'question',required_fa=True),['fa'])

    def test_duplicate(self):
        a,b = list(generate(2,'problem'))
        a['counts'].update(metoo=4)
        data = {a['url']:dict(links=[]),b['url']:dict(links=[],same_as=a['id'])}
        items.duplicates([a,b],data)
        self.assertEqual(b['state'],'aside')
        self.assertEqual(a['counts']['metoo'],5)
        self.assertEqual(data[a['url']]['links'],[])
        self.assertEqual(a['alias_urls'],[b['url']])
        self.assertEqual(data[b['url']]['links'],[a])

    def test_thresholds(self):
        with tempfile.TemporaryDirectory() as tmp:
            dist = Path(tmp)
            for n in (7,12,13,50,51):
                items.build(dist,list(generate(n)),preview=True)
                page = (dist/'en/ideas/index.html').read_text()
                self.assertIn('data-tab="open" href="/en/ideas/" aria-current="page"',page)
                self.assertIn('class="item-filter"',page)
                self.assertEqual('class="item-pages"' in page,n>50)
                self.assertIn('type="search"',page)
                self.assertEqual(page.count('AI draft'),1)
                self.assertNotIn('AI draft',page.split('<ol')[1])
            raise_page = (dist/'en/problems/raise/index.html').read_text()
            self.assertLess(raise_page.index('Is it one of these?'),raise_page.index('<form'))
            items.build(dist,list(generate(51)))
            self.assertNotIn('<form',(dist/'en/problems/raise/index.html').read_text())
            for n in range(1,21):
                self.assertIn(f'aria-current="page" href="/{n}"',items.pages_nav(n,20,lambda i:f'/{i}','en'))

    def test_scale(self):
        with tempfile.TemporaryDirectory() as tmp:
            dist = Path(tmp)
            start = time.monotonic()
            items.build(dist,[r for kind in items.LISTS.values() for r in generate(10000,kind)])
            elapsed = time.monotonic()-start
            limits = items.read('tools/perf_budgets.yml')
            print(f'30000 items, {sum(1 for _ in dist.rglob("*.html"))} pages in {elapsed:.2f}s')
            for name,kind in items.LISTS.items():
                index = dist/f'api/items/{kind}.json'
                size = index.stat().st_size
                self.assertGreater(size,limits['item_index_bytes'])
                for lang in ('en','fa'):
                    files = [f'{lang}/{name}/index.html',f'{lang}/{name}/labels.json','en/_app/items.js','en/_app/items.css','en/_app/item-browse.js']
                    weight = sum(len(gzip.compress((dist/f).read_bytes())) for f in files)
                    print(kind,lang,'index',size,'budget',limits['item_index_bytes'],'gzip first visit',weight)
                    self.assertLess(weight,limits['bytes'])
                    self.assertEqual((dist/files[0]).read_text().count('class="item-row"'),50)
                    self.assertTrue((dist/lang/name/'page/200/index.html').exists())
                    directory = (dist/lang/name/'browse/index.html').read_text()
                    self.assertIn(f'/{lang}/{name}/page/200/',directory)
                    self.assertIn(f'/{lang}/{name}/browse/tab/closed/',directory)
                    self.assertTrue((dist/lang/name/'browse/tab/help/page/200/index.html').exists())
                    self.assertTrue((dist/lang/name/'browse/area/science/index.html').exists())
                    self.assertTrue((dist/lang/name/'browse/sort/old/index.html').exists())
            node = os.environ.get('NODE') or shutil.which('node')
            if node:
                subprocess.run([node,ROOT/'tests/items_client.cjs',dist],check=True)
            else:
                print('Node unavailable, client test skipped')


if __name__ == '__main__':
    unittest.main()
