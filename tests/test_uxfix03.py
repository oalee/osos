"""Offline bilingual reader fixtures. Run python3 -B tests/test_uxfix03.py."""
from collections import defaultdict
from contextlib import nullcontext
from email.message import Message
import io
import sqlite3
from types import SimpleNamespace
from urllib.parse import urlparse
import json
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import sys
import unittest
from unittest.mock import patch

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import items_index as items
import paper_history
import paper_versions as versions
import papers
import site_search
import tasks
from tools import open_queue
from say import receipts
sys.path.insert(0, str(ROOT / 'editor'))
import platform_proposals as intake
import decisions


class Fixture(PurePosixPath):
    """Generated HTML stays in memory. Only the source readers use the filesystem."""
    files = {}

    def mkdir(self, **kwargs):
        pass

    def write_text(self, text, **kwargs):
        self.files[self] = text

    def read_text(self, **kwargs):
        return self.files[self]

    def write_bytes(self, data):
        self.files[self] = data.decode('utf8')

    def replace(self, target):
        self.files[target] = self.files.pop(self)

    def is_file(self):
        return self in self.files

    exists = is_file

    def resolve(self):
        return self

    def rglob(self, name):
        return (p for p in self.files if p.name == name and p.is_relative_to(self))

    def html(self, route):
        return BeautifulSoup(papers.path(self, route).read_text(), 'html.parser')


class Reader(unittest.TestCase):
    def setUp(self):
        Fixture.files.clear()
        self.dist = Fixture('/fixture')

    def build_papers(self):
        d = self.dist
        records = papers.read(ROOT / 'site/map/papers.yml')
        projects = {p.parent.name for p in (ROOT / 'site/projects').glob('*/paper.yml')} | records.keys()
        doors = dict(search=[], index={}, projects={slug:dict(doors=[]) for slug in projects})
        (d / 'api/doors.json').write_text(json.dumps(doors))
        routes = ['/en/projects/', '/en/questions/'] + [f'/en/projects/{p}/' for p in projects]
        for record in records.values():
            routes.extend([record['url'], record['url'].replace('/en/', '/fa/')])
        for url in routes:
            papers.page(d, url, 'Fixture', '<h1>Reader</h1>')
        with patch.object(paper_history, 'build', return_value=''), patch.object(shutil, 'copyfile'), \
                patch.object(papers, 'revision_list', return_value=''):
            papers.build(d)
        return json.loads((d / 'api/papers.json').read_text())

    def test_questions_and_search(self):
        d = self.dist
        api = self.build_papers()
        (d / 'api/graph-views.json').write_text('{"nodes":[],"edges":[]}')
        with patch.object(items, 'dates', return_value=defaultdict(list)), \
                patch.object(items.problems, 'messages', return_value=[]):
            rows, _ = items.collect(d)
        questions = [r for r in rows if r['kind'] == 'question']
        items.build(d, questions)
        expected = {q['url'] for q in api['questions'].values()}
        self.assertEqual(len(expected), 5)
        for lang in ('en', 'fa'):
            urls = set()
            for suffix in ('', 'browse/tab/closed/'):
                page = d.html(f'/{lang}/questions/' + suffix)
                for a in page.select('.item-row h2 a'):
                    urls.add(a['href'])
                    if lang == 'fa' and a['href'] in expected:
                        self.assertIn('انگلیسی', a.text)
            self.assertTrue(expected <= urls)
            general = {f'/{lang}/questions/{p.stem}/' for p in (ROOT / 'site/qa/qa').glob('*.yml')}
            self.assertGreaterEqual(len(general), 9)
            self.assertTrue(general <= urls, general - urls)
            hits = [r for r in site_search.records(d, lang) if '/questions/research/' in r['url']]
            self.assertCountEqual([r['url'] for r in hits], expected)
            if lang == 'fa':
                self.assertTrue(all('انگلیسی' in r['label'] for r in hits))
                self.assertTrue(any('علم باز' in r['title'] for r in hits))
            cards = d.html(f'/{lang}/papers/').select('.rp-row')
            self.assertEqual(len(cards), len(api['papers']))
            for card in cards:
                url = card.h2.a['href']
                self.assertTrue(card.select_one('details summary'))
                self.assertEqual(card.select_one('a[href$="#research-questions"]')['href'], url+'#research-questions')
                paper = d.html(url)
                self.assertTrue(paper.select_one('#paper-summary'))
                links = paper.select('#research-questions a')
                self.assertTrue(links)
                for a in links:
                    self.assertIn(a['href'], expected)
                    if lang == 'fa':
                        self.assertEqual((a.parent.parent['lang'], a.parent.parent['dir']), ('en', 'ltr'))
                        answer = d.html(a['href'])
                        self.assertTrue(answer.select_one(f'a[lang="fa"][dir="rtl"][href="{url}#paper-summary"]'))
        research = next(r for r in questions if r['url'] in expected)
        source = d / 'api/items.json'
        source.write_text(json.dumps([research, research]))
        self.assertEqual(len(list(site_search.research_questions(d))), 1)
        papers.path(d, research['url']).write_text('<main data-private><h1>Hidden</h1></main>')
        self.assertFalse(list(site_search.research_questions(d)))

    def test_citations(self):
        d = self.dist
        self.build_papers()
        slug = 'open-science-civic-tech'
        tagged = [dict(number=n, day=f'2026-01-0{n}', title=f'Paper & title {n}', author=f'Pen {n}',
                       pdf_url=f'/papers/{slug}/v{n}.pdf') for n in (1, 2)]
        for lang in ('en', 'fa'):
            index = f'/{lang}/papers/'
            for has_pdf in (False, True):
                d.files.pop(d / tagged[-1]['pdf_url'].lstrip('/'), None)
                if has_pdf:
                    (d / tagged[-1]['pdf_url'].lstrip('/')).write_text('fixture')
                original = papers.path(d, index).read_text()
                versions.index_versions(d, lang, {slug: tagged[-1]})
                page = d.html(index)
                self.assertEqual(len(page.select('a[href$=".pdf"]')), int(has_pdf))
                self.assertEqual(len(page.select('a[href$="/versions/"]')), 1)
                self.assertTrue(page.select_one(f'a[href="{index}{slug}/versions/#v2"]'))
                self.assertEqual(len(page.select('[data-version-for]')), 2)
                self.assertFalse(page.select_one('a[href^="/edit/"]'))
                papers.path(d, index).write_text(original)
            html = versions.versions_page(slug, 'Title', tagged, 'Draft', lang == 'fa')
            page = BeautifulSoup(html, 'html.parser')
            for n in (1, 2):
                row = page.select_one(f'#v{n}')
                text = row.select_one('p[lang=en][dir=ltr]').text
                self.assertIn(f'Pen {n}. Paper & title {n}. {versions.brand.EN}, version {n}, 2026-01-0{n}', text)
                self.assertTrue(text.endswith(f'/versions/#v{n}'))
                self.assertIn(text, row.pre.text)
                self.assertNotIn('latest.pdf', str(row))
            unavailable = versions.versions_page(slug, 'Title', [dict(tagged[0], pdf_url=None)], 'Draft', lang == 'fa')
            self.assertNotIn('.pdf', unavailable)
            self.assertIn('/versions/#v1', unavailable)

    def test_long_paper_lists(self):
        for lang in ('en','fa'):
            cards = []
            for n in range(1000):
                title = 'پژوهش & Science ' * 25
                paper = dict(title=title, title_fa=title, summary='summary', summary_fa='خلاصه',
                             url=f'/en/papers/example-{n}/', project='/en/projects/', questions=[],
                             type='Paper', status='Draft')
                slug = f'example-{n}'
                papers.pending[slug,lang] = []
                cards.append(papers.paper_card(slug, paper, lang))
            html = ''.join(cards)
            self.assertEqual(html.count('<details>'), 1000)
            self.assertIn('پژوهش &amp; Science', html)
            self.assertNotIn('/versions/', html)
            self.assertNotIn('.pdf', html)

    def test_search_menu(self):
        source = (ROOT / 'shell/topbar.js').read_text()
        engine = source[source.index('  function normalize('):source.index('  var fa = ROOT', source.index('  function normalize('))]
        menu = source[source.index('  function suggestions('):source.index('  function search()')]
        runner = shutil.which('node') or shutil.which('gjs')
        self.assertTrue(runner, 'Node or gjs is needed for the search fixture')
        test = (ROOT / 'tests/uxfix03.js').read_text()
        subprocess.run([runner, '-e' if runner.endswith('node') else '-c', engine + menu + test], check=True)

    def test_developer_route(self):
        d = self.dist
        tasks.build(d)
        for lang in ('en', 'fa'):
            base = f'/{lang}/contribute/tasks/'
            for suffix in ('', 'code/'):
                listing = d.html(base + suffix)
                if lang == 'en' and not suffix:
                    self.assertFalse(listing.select('li, a[href$="#send"]'))
                    continue
                self.assertTrue(listing.select_one(f'a[href="{base}send/#send"]'))
                self.assertIn('نداریم' if lang == 'fa' else 'closed', listing.select_one('.ol-lead').text)
            guide = d.html(base + 'send/')
            self.assertEqual(guide.html['dir'], 'rtl' if lang == 'fa' else 'ltr')
            self.assertFalse(guide.select('form, input, a[href*="/pulls"], a[href*="sign_up"]'))
            self.assertIn('git format-patch main --stdout', guide.select('#send code')[-1].text)
            self.assertIn('۲۰۰' if lang == 'fa' else '200 KB', guide.main.text)
            self.assertNotRegex(guide.main.text, r'/home/|/tmp/|\b[A-Z]+-\d+')
            example = guide.select_one('#practice pre code').text
            fix = guide.select('#practice p code')[-1].text
            for text, status in ((example, 1), (example.replace('return False', fix), 0)):
                run = subprocess.run([sys.executable, '-B', '-c', text], capture_output=True, text=True)
                self.assertEqual(run.returncode, status)
                self.assertIn('AssertionError: missing backup' if status else 'OK', run.stderr + run.stdout)

        # Rehearse the enabled build without touching any repository settings.
        original = Path.read_text
        def enabled(path, *args, **kwargs):
            if path == ROOT / 'editor/config.json':
                return 'features: {platform_proposals: true, inbox: true, inbox_decisions: true}'
            if path == ROOT / 'site/chipin.yml':
                return 'receipt_withdraw: true\nanswer_days: 7'
            return original(path, *args, **kwargs)

        with patch.object(Path, 'read_text', enabled):
            tasks.build(d)
        for lang in ('en', 'fa'):
            base = f'/{lang}/contribute/tasks/'
            listing = d.html(base + 'code/')
            route = listing.select_one(f'a[href="{base}send/#send"]')
            self.assertIn('وصله' if lang == 'fa' else 'patch', route.text)
            guide = d.html(route['href'].split('#')[0])
            self.assertTrue(guide.select_one(f'#send a[href="/account/propose/?lang={lang}"]'))
            self.assertTrue(guide.select_one(f'#send a[href="/{lang}/contribute/status/"]'))
            self.assertFalse(guide.select('form, input'))


MAIL = """From: Sample Writer <example@example.invalid>
Date: Fri, 18 Dec 2026 10:34:12 +0330
Subject: [PATCH] Alert
---
diff --git a/check.py b/check.py
--- a/check.py
+++ b/check.py
@@ -1 +1 @@
-return False
+return not backup_present
--\x20
2.51.0
"""


class Patch(unittest.TestCase):
    user = dict(id='sample', name='Sky', account='sky', roles={})
    config = dict(features=dict(inbox=True, inbox_decisions=True, platform_proposals=True))

    def test_patch_bounds(self):
        for text in (MAIL.replace('check.py', '../outside'), MAIL.replace('check.py', 'site/wlf-paper'),
                     MAIL.replace('check.py', '/etc/test'), MAIL.replace('check.py', 'a/../b'),
                     MAIL + 'x'*201000, MAIL.replace('@@', 'GIT binary patch'), 'empty'):
            with self.assertRaises(ValueError):
                intake.diff_only(text)
        for word in ('sample-private', 'person@example.invalid', '/home/person', 'WLF'):
            with patch.object(intake.privacy_scan, 'words', return_value=['sample-private']), self.assertRaises(ValueError):
                intake.prepare(dict(title='task', why=word, credit='yes', patch=MAIL), self.user)

    def test_account_submission(self):
        db = sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        db.execute('CREATE TABLE attempts(key TEXT PRIMARY KEY, count INTEGER, until REAL, blocked REAL)')
        settings = dict(answer_days=7, receipt_withdraw=True)
        for lang in ('en', 'fa'):
            route = urlparse('/account/propose/?lang=' + lang)
            h = Message()
            h['Host'] = 'fixture.invalid'
            h['Origin'] = 'https://fixture.invalid'
            h['Cookie'] = intake.account_ui.SESSION + '=fixture; ' + intake.account_ui.CSRF + '=' + 'a'*43
            request = SimpleNamespace(headers=h, command='GET', send=lambda *args: args)
            self.assertEqual(intake.page(request, route, {})[0], 404)
            with patch.object(intake.accounts, 'enabled', return_value=True), \
                    patch.object(intake.accounts, 'connect', return_value=nullcontext(db)), \
                    patch.object(intake.notes, 'settings', return_value=settings), \
                    patch.object(intake.auth, 'user_for_cookie', return_value=self.user) as session, \
                    patch.object(intake.privacy_scan, 'words', return_value=['synthetic-ban']), \
                    patch.object(intake.patch_box, 'check', return_value=True), \
                    patch.object(intake.notes, 'append_private', return_value=receipts.issue()) as save:
                def store(path, language, kind, place, values, **kwargs):
                    values.update(number=1, round=1)
                    return save.return_value
                save.side_effect = store
                for user in (None, dict(self.user, ai=True), dict(self.user, test=True)):
                    session.return_value = user
                    self.assertIn(intake.page(request, route, self.config)[0], (303,403))
                session.return_value = self.user
                status, body, *_ = intake.page(request, route, self.config)
                self.assertEqual(status, 200)
                page = BeautifulSoup(body.decode(), 'html.parser')
                self.assertTrue(page.select_one('input[type=file]'))
                self.assertIn('sky@users.osos.invalid', page.text)
                data = dict(csrf=page.select_one('[name=csrf]')['value'], title='Backup', why='Both checks',
                            patch=MAIL, credit='yes')
                raw = ''
                for key, value in data.items():
                    extra = '; filename="change.patch"' if key == 'patch' else ''
                    raw += f'--fixture\r\nContent-Disposition: form-data; name="{key}"{extra}\r\n\r\n{value}\r\n'
                body = (raw + '--fixture--\r\n').encode()
                h['Content-Type'] = 'multipart/form-data; boundary=fixture'
                h['Content-Length'] = str(len(body))
                request.command = 'POST'
                request.rfile = io.BytesIO(body)
                status, html, *_ = intake.page(request, route, self.config)
                self.assertEqual(status, 200)
                save.assert_not_called()
                self.assertIn('+0330', html.decode())
                self.assertNotIn('Sample Writer', html.decode())
                fields = BeautifulSoup(html.decode(), 'html.parser').select('input')
                raw = ''.join(f'--fixture\r\nContent-Disposition: form-data; name="{i["name"]}"\r\n\r\n{i["value"]}\r\n' for i in fields)
                confirmed = (raw + '--fixture--\r\n').encode()
                h.replace_header('Content-Length', str(len(confirmed)))
                request.rfile = io.BytesIO(confirmed)
                status, html, *_ = intake.page(request, route, self.config)
                h.replace_header('Content-Length', str(len(body)))
                self.assertEqual(status, 201)
                self.assertIn(save.return_value, html.decode())
                _, language, kind, place, values = save.call_args.args
                self.assertEqual((language,kind,place), (lang,'code',f'/{lang}/contribute/tasks/'))
                self.assertEqual(values['credit'], 'Sky')
                self.assertEqual(decisions.lane(kind, values), 'Code')
                self.assertIn(kind, decisions.NOTES & decisions.INDIVIDUAL)
                self.assertIn('+return not backup_present', values['new'])
                self.assertNotRegex(str(values), r'Sample Writer|example@|0330|Date:|Subject:')
                request.rfile = io.BytesIO(body.replace(data['csrf'].encode(), b'0'*64))
                self.assertEqual(intake.page(request, route, self.config)[0], 403)
                save.assert_called_once()

    def test_review_fixture(self):
        row = dict(id='sample', project='note', private=True, kind='code', part='/en/contribute/tasks/',
                   credit='Sky', receipt_hash=receipts.digest(receipts.issue()), time='2026-12-19')
        with patch.object(open_queue.say, 'add_outcome') as outcome, \
                patch.dict(open_queue.os.environ, OSOS_MADE_BY='person'):
            def decide(action, why):
                open_queue.decide('fixture', [row], [row], action, '', why, '2026-12-19', lambda keep: None)
            decide('return', 'Check the backup present case')
            self.assertEqual(outcome.call_args.args[-1], 'returned')
            row = dict(row, id='revised', receipt_hash=receipts.digest(receipts.issue()))
            row.pop('returned')
            decide('accept', 'Both cases passed independent review')
            self.assertEqual(outcome.call_args.kwargs['credit'], 'Sky')
            self.assertEqual(outcome.call_args.args[-1], 'accepted')
            for lang in ('en','fa'):
                result = intake.status_page.result(dict(state='accepted', credit='Sky',
                    outcome=dict(note=outcome.call_args.kwargs['note'],link=f'/{lang}/projects/osos/#release')),
                    lang, 7, '', False)
                self.assertIn('Sky', result)
                self.assertIn('independent review', result)
                self.assertIn('#release', result)
            with patch.dict(open_queue.os.environ, OSOS_MADE_BY='ai'), self.assertRaises(PermissionError):
                decide('accept', 'Not permitted')


if __name__ == '__main__':
    unittest.main()
