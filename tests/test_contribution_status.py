"""Offline CJ-02 and CJ-07. Run python3 -B tests/test_contribution_status.py."""
from collections import defaultdict, deque
from contextlib import closing
from datetime import date, timedelta
from html import escape
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
from urllib.parse import urlencode, urlsplit

from bs4 import BeautifulSoup
from say_fixture import request, server
from say import join_requests, receipts, status_page as view
from tools import contribute_page as guide

ROOT = Path(__file__).resolve().parents[1]
LANGS = ('en', 'fa')
STATES = 'sent seen review accepted part returned declined answered'.split()
FORM = 'application/x-www-form-urlencoded'
CODE = 'K7QD-2MXP-9RTA'
DAYS = guide.read('chipin.yml')['answer_days']


def parse(content):
    return BeautifulSoup(content, 'html.parser')


def row(state):
    return dict(state=state, kind='note', sent=date.today().isoformat(),
                outcome=dict(code='already-said', note='A reviewed sentence.', version=3,
                             link='/en/papers/example/', diff='/en/papers/example/changes/3/'))


def post(data, path='/say?status', **kwargs):
    return request(path, urlencode(data).encode(), content_type=FORM, **kwargs)


class Status(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.pending = self.root / 'pending.jsonl'
        self.config = self.root / 'chipin.yml'
        self.config.write_text('answer_days: 11\nreceipt_lookup: true\nopen_writing: {preview: [comment]}\nreceipt_withdraw: true\n')
        self.enterContext(patch.multiple(server, PENDING=str(self.pending), SITE='preview',
                                         CHIPIN=str(self.config), HITS=defaultdict(deque), PEN_DAY={}, HOUR=deque()))
        self.enterContext(patch.object(join_requests, 'CONFIG', self.root / 'join.json'))

    def test_build_post_without_scripts(self):
        read = guide.read
        with patch.object(guide, "read", side_effect=lambda name: (
                dict(read(name), receipt_lookup=True) if name == "chipin.yml" else read(name))):
            guide.build(self.root)
        subprocess.run([sys.executable, '-B', 'tools/inject_topbar.py', self.root], cwd=ROOT, check=True, capture_output=True)
        for lang in LANGS:
            file = self.root / lang / 'contribute/status/index.html'
            if lang == 'en':
                self.assertEqual(file.read_bytes(), (self.root / 'contribute/status/index.html').read_bytes())
            doc = parse(file.read_text())
            self.assertEqual(doc.html['dir'], 'rtl' if lang == 'fa' else 'ltr')
            for script in doc.select('script'):
                script.decompose()
            self.assertEqual(doc.form['method'], 'post')
            self.assertFalse(doc.select('[checked], [onsubmit]'))
            self.assertEqual(doc.select_one('[name=code]')['autocomplete'], 'off')
            s = view.words()[lang]['status']
            self.assertEqual(list(s['states']), STATES)
            data = {field['name']: field.get('value') for field in doc.form.select('input[name]')}
            data['code'] = CODE.lower()
            status, html = post(data, doc.form['action'])
            self.assertEqual(status, 200)
            self.assertIn(s['unknown'], html.decode())
            self.assertNotIn(CODE.lower(), html.decode())
            for state in STATES:
                item = dict(row(state), status=state, time='2000-01-01', receipt_hash=receipts.digest(CODE),
                            text='PRIVATE', id='o-123456abcdef', target='/home/hidden')
                self.pending.write_text(json.dumps(item)+'\n')
                status, html = post(data, doc.form['action'])
                self.assertEqual(status, 200)
                page = parse(html.decode())
                self.assertIn(s['decline'] if state == 'declined' else s['states'][state], page.h2.text)
                self.assertEqual(s['late'].format(days=view.num(11, lang)) in page.text, state in view.WAITING)
                self.assertNotRegex(html.decode(), 'PRIVATE|/home/|o-123456abcdef')
                self.assertLess(len(html), 200000)
            self.pending.unlink()

    def test_private_projection_and_reasons(self):
        self.assertEqual(post(dict(code=CODE), origin='https://other.invalid')[0], 403)
        self.assertEqual(request('/say?status', b'code=a&code=b', content_type=FORM)[0], 400)
        for lang in LANGS:
            s = view.words()[lang]['status']
            for code, (reason, advice) in s['reasons'].items():
                item = row('declined')
                item['outcome'] = dict(code=code, note='<script>alert(1)', link='//other.invalid')
                html = view.page(lang, DAYS, item)
                for text in (reason, advice, s['declined_do']):
                    self.assertIn(text, html)
                self.assertNotRegex(html, '<script>|other.invalid')
            accepted = parse(view.page(lang, DAYS, row('accepted')))
            self.assertEqual(len(accepted.select('article a')), 2)
            self.assertIn(s['reader'], accepted.text)
            self.assertIn(s['in_version'].format(n=view.num(3, lang)), accepted.text)

    def test_open_receipts(self):
        body = dict(project='open', kind='comment', part='example', text='Private wording')
        status, response = request('/say', json.dumps(body).encode())
        self.assertEqual(status, 200)
        reply = json.loads(response)
        code = reply['receipt']
        self.assertRegex(code, r'^[A-Z2-9]{4}(-[A-Z2-9]{4}){2}$')
        self.assertNotIn(code, self.pending.read_text())
        self.assertIn(b'Sent, waiting', post(dict(code=code))[1])
        self.assertNotIn(b'Private wording', post(dict(code=code))[1])
        self.assertTrue(json.loads(request('/say', json.dumps({'mine': reply['pen']}).encode())[1])['waiting'])
        for action, expected in [(['seen'], 'Seen by a person'), (['decline', '--reason', 'advertisement'], 'Advertisement')]:
            subprocess.run([sys.executable, '-B', 'tools/open_queue.py', '--pending', self.pending,
                            action[0], reply['id'], *action[1:]], cwd=ROOT, check=True, capture_output=True)
            self.assertIn(expected, post(dict(code=code))[1].decode())
        self.assertNotIn(b'Taken back', post(dict(code=code, action='withdraw'))[1])
        for file in self.root.iterdir():
            self.assertNotRegex(file.read_text(), '203.0.113|X-Forwarded|'+code)

    def test_withdraw_switch(self):
        self.assertFalse(guide.read('chipin.yml')['receipt_withdraw'])
        item = dict(receipt_hash=receipts.digest(CODE), kind='note', time='2025-01-01', text='erase me')
        self.pending.write_text(json.dumps(item)+'\n')
        data = dict(code=CODE, action='withdraw')
        with patch.object(server, 'CHIPIN', str(ROOT/'site/chipin.yml')):
            self.assertNotIn(b'Take it back', post(data)[1])
        self.assertIn(b'cannot be undone', post(dict(code=CODE, action='confirm'))[1])
        self.assertIn('erase me', self.pending.read_text())
        self.assertIn(b'Taken back', post(data)[1])
        self.assertEqual(self.pending.read_bytes(), b'')
        self.assertIn(b'do not know', post(data)[1])

    def test_report_plain_post(self):
        import test_reader_reports
        fixture = test_reader_reports.Reports()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        handler = fixture.handler
        path = '/api/reader-reports/form'
        status, content = request(path, handler=handler)
        self.assertEqual(status, 200)
        doc = parse(content.decode())
        self.assertEqual(doc.form['action'], '/edit' + path)
        self.assertNotIn('p-intro-', content.decode())
        data = dict(lang='en', version='2', paragraph='1', problem='A private error', evidence='', pen='')
        self.assertEqual(post(data, path, handler=handler, origin='https://other.invalid')[0], 403)  # SEC-OPEN: a foreign origin is refused at the boundary
        self.assertEqual(post(dict(data, version='1'), path, handler=handler)[0], 400)
        status, html = post(data, path, handler=handler)
        self.assertEqual(status, 201)
        code = parse(html.decode()).select_one('#code')['value']
        queue = fixture.store.reports
        with closing(sqlite3.connect(queue.path)) as db:
            self.assertEqual(db.execute('SELECT visitor FROM reports').fetchone(), (None,))
        self.assertNotIn(b'203.0.113.', queue.path.read_bytes())
        self.assertNotIn(code.encode(), queue.path.read_bytes())
        queue.moderate(receipts.digest(code), 'decline', 'Already fixed')
        status, html = post(dict(lang='en', code=code), '/api/reader-reports/status', handler=handler)
        self.assertEqual(status, 200)
        self.assertIn(b'Already fixed', html)
        self.assertNotIn(b'A private error', html)

    def test_device(self):
        node = os.environ.get('NODE') or shutil.which('node')
        if not node:
            self.skipTest('set NODE to run consent simulation')
        subprocess.run([node, 'tests/contribution_storage.mjs'], cwd=ROOT, check=True)
        for file in ('Add.tsx', 'OpenRow.tsx', 'Propose.tsx'):
            source = (ROOT / 'explorer/src' / file).read_text()
            self.assertNotRegex(source, r'localStorage|sessionStorage|document\.cookie')
            self.assertIn('usePen(j.pen, remember)', source)
            self.assertIn('<Remember ', source)
        video = (ROOT / 'shell/video.js').read_text()
        self.assertRegex(video, r'if \(remember.checked && x\[1\].pen\) \{\s+localStorage.setItem')
        self.assertEqual(video.count('localStorage.setItem(PEN,'), 1)
        for name in ('receipt', 'join', 'contribute', 'say', 'reader-help', 'paper-bar'):
            self.assertNotRegex((ROOT / f'shell/{name}.js').read_text(), r'document\.cookie|sessionStorage\.setItem')

    def check_journey(self, html, days):
        doc = parse(html)
        self.assertLess(len(html.encode()), 200000)
        for element in doc.select('[src], [srcset], [action], [formaction], [poster], base, object, link'):
            if element.name == 'link' and set(element.get('rel', [])) <= {'canonical', 'alternate'}:
                continue
            for key in ('src', 'href', 'poster', 'action', 'formaction', 'data', 'srcset'):
                for src in element.get(key, '').split(','):
                    if not src or src.startswith('data:'):
                        continue
                    target = urlsplit(src.strip().split()[0].replace('\\', '/'))
                    self.assertFalse(target.netloc or target.scheme, src)
        self.check_resources(html)
        # Retention is distinct from response time, and only the specified unknown-code message mentions it.
        for lang in LANGS:
            html = html.replace(view.words()[lang]['status']['unknown'], '')
        for value in re.findall(r'(?<![\w.])(\d+|three|seven|هفت|سه)\s+(?:days?\b|روز\b)', html, re.I):
            self.assertTrue(value.isdecimal() and int(value) == days, value)
        if re.search(r'(?:remov\w* (?:my|your) (?:pen )?name|name removed|برداشتن نام|حذف نام)', doc.text, re.I):
            self.assertRegex(doc.text, 'person who invited you|contact the maintainer privately|کسی که شما را دعوت کرده')

    def check_resources(self, source):
        self.assertNotRegex(source, r'''(?i)(?:url\(|@import\s+|fetch\(|sendBeacon\(|\.open\(|import\(|new (?:WebSocket|EventSource|Worker)\(|\.src\s*=)\s*['"` ]*(?:https?:|wss?:)?//''')

    def test_journeys_and_promises(self):
        sys.path.insert(0, str(ROOT / 'tools'))
        import problems
        import tasks
        dist = self.root / 'dist'
        tasks.build(dist)
        guide.build(dist)
        subprocess.run([sys.executable, '-B', 'tools/video_pages.py', dist], cwd=ROOT, check=True, capture_output=True)
        subprocess.run([sys.executable, '-B', 'tools/inject_topbar.py', dist], cwd=ROOT, check=True, capture_output=True)
        self.assertTrue(list(dist.glob('en/video/*/index.html')))
        for file in dist.rglob('*.html'):
            with self.subTest(page=file.relative_to(dist)):
                self.check_journey(file.read_text(), DAYS)
        projs, bugs = problems.graph()
        ds = [item for _, item in problems.problems()]
        for lang in LANGS:
            for d in ds:
                self.check_journey(problems.page(d, projs, bugs, ds=ds, lang=lang), DAYS)
            self.check_journey(guide.page(view.words(), lang, 13, True, True, join=True, reports=True), 13)
            for form in (view.intake(lang, 13), view.intake(lang, 13, anchors=['example'], version=1)):
                self.check_journey(form, 13)
            for state in STATES + ['unknown']:
                self.check_journey(view.page(lang, 13, row(state)), 13)
        self.check_journey((ROOT / 'explorer/index.html').read_text(), DAYS)
        for file in [*(ROOT / 'shell').glob('*.css'), *(ROOT / 'explorer/src').glob('*.*')]:
            self.check_resources(file.read_text())
        for name in ('reader-help', 'topbar', 'video', 'problem', 'case', 'paper', 'paper-bar', 'say', 'chipin', 'join', 'contribute', 'receipt'):
            self.check_resources((ROOT / f'shell/{name}.js').read_text())
        for fail in ('<script src="//fixture.invalid/x"></script>', 'fetch("https://fixture.invalid")',
                     'Answer in 42 days', 'تا ۴۲ روز', 'Remove your name'):
            with self.assertRaises(AssertionError):
                self.check_journey(fail, DAYS)

    def test_browser(self):
        """Real layout engine, offline file with script-disabled frames. No driver/server."""
        from PIL import Image
        firefox = os.environ.get('FIREFOX') or '/snap/firefox/9036/usr/lib/firefox/firefox'
        if not Path(firefox).is_file():
            firefox = shutil.which('firefox')
        if not firefox:
            self.skipTest('set FIREFOX to a local Firefox binary')
        frames = []
        for lang in LANGS:
            for state in STATES:
                for width in (375, 1366):
                    content = view.page(lang, DAYS, row(state), reports=True)
                    frames.append(f'<iframe sandbox="allow-same-origin allow-forms" width="{width}" height="900" srcdoc="{escape(content)}"></iframe>')
        fixture = self.root / 'layout.html'
        # Green pixel only when every frame loads, at the requested width, without overflow.
        fixture.write_text('''<!doctype html><meta charset="utf-8"><style>
iframe {position:absolute;left:0;top:0;border:0} #check{position:fixed;inset:0;z-index:2;background:red}
</style>''' + ''.join(frames) + '''<div id="check"></div><script>
window.onload = () => {
  const frames = Array.from(document.querySelectorAll("iframe"));
  if (frames.length === 32 && frames.every(frame => {
    const doc = frame.contentDocument;
    const root = doc.documentElement;
    return doc.querySelector("article h2") && doc.querySelector("form").method === "post" &&
      frame.contentWindow.innerWidth === Number(frame.width) && root.scrollWidth <= root.clientWidth;
  })) document.querySelector("#check").style.background = "lime";
};
</script>''')
        profile = self.root / 'profile'
        profile.mkdir()
        image = self.root / 'layout.png'
        env = dict(os.environ, HOME=str(self.root), XDG_RUNTIME_DIR=str(self.root),
                   MOZ_HEADLESS='1', MOZ_CRASHREPORTER_DISABLE='1')
        with subprocess.Popen([firefox, '--headless', '--no-remote', '--profile', str(profile),
                               '--window-size', '1400,950', '--screenshot', str(image), fixture.as_uri()],
                              cwd=self.root, env=env, stderr=subprocess.DEVNULL) as browser:
            for _ in range(200):
                if browser.poll() is not None or (image.exists() and image.read_bytes().endswith(b'IEND\xaeB\x60\x82')):
                    break
                time.sleep(.1)
            if browser.poll() is None:  # Some builds linger after the file is complete.
                browser.terminate()
                try:
                    browser.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    browser.kill()
        with Image.open(image) as result:
            self.assertEqual(result.getpixel((1, 1))[:3], (0, 255, 0), 'Check overflow or missing status')

    def test_join_plain_post(self):
        server.SITE = 'live'  # fixture flag, temporary inbox only
        self.assertEqual(request('/say?join-form')[0], 403)
        join_requests.CONFIG.write_text('{"enabled":true}')
        doc = parse(request('/say?join-form&lang=fa')[1].decode())
        self.assertEqual(doc.html['lang'], 'fa')
        self.assertFalse(doc.select('script'))
        data = dict(track='platform', lang='fa', area='design', pen='Finch', text='Private fixture', contact='')
        for action in ('withdraw', 'decide'):
            status, response = post(data, doc.form['action'])
            self.assertEqual(status, 200)
            code = parse(response.decode()).select_one('#code')['value']
            inbox = join_requests.Inbox(self.pending)
            stored = inbox.listing()[0]
            self.assertEqual(stored['receipt'], receipts.digest(code))
            if action == 'withdraw':
                self.assertIn(b'Taken back', post(dict(code=code, action=action))[1])
                self.assertEqual(inbox.listing(), [])
            else:
                inbox.decide(dict(receipt=stored['receipt'], state='not now', reason='No capacity'))
                html = post(dict(code=code))[1]
                self.assertIn(b'No capacity', html)
                self.assertNotIn(b'Private fixture', html)
                self.assertNotIn(b'Finch', html)


if __name__ == '__main__':
    unittest.main()
