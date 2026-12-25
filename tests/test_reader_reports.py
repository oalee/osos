"""Offline HTTP adapter and private SQLite tests. No sockets or real identities."""
import io
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'editor'))
import server

PAPER = server.reader_reports.PAPER
AUTHOR = dict(role='author', roots=['Paper'])
REPORT = dict(slug=PAPER, anchor='p-intro-1', version=2, problem='Private reader wording', lang='fa')


class Reports(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        words = root / 'fixture'
        words.write_text('blockedword')
        self.enterContext(patch.object(server.privacy_scan, 'LISTS', [words]))
        self.cfg = dict(reader_reports=True, review_dir=str(root / 'private'), osos_root=str(root),
                        roots=[dict(label='Paper', path=str(root / 'paper'))],
                        proposals=dict(allow=['Paper'], papers={'Paper': dict(slug=PAPER, doc='paper.md', released_version=2)}))
        dist = root / 'released'
        self.enterContext(patch.dict(os.environ, OSOS_NOTE_PUBLIC=str(dist)))
        api = dist / 'api/papers' / PAPER
        paper = dist / 'en/papers' / PAPER
        for path in (api, paper):
            path.mkdir(parents=True)
        (api / 'activity.json').write_text(json.dumps(dict(slug=PAPER, version=dict(number=2),
            propose_url="/edit/", tab_urls=dict(read=f"/en/papers/{PAPER}/"))))
        (paper / 'index.html').write_text(''.join(f'<p id="p-intro-{i}">Text</p>' for i in range(1, 8)))
        self.store = server.Store(self.cfg)
        self.handler = server.make_handler(self.store, 1234, 'fixture.test')

    def request(self, data=None, suffix='', user=None, status=200, client='visitor', origin='https://fixture.test'):
        body = b'' if data is None else data if isinstance(data, bytes) else json.dumps(data).encode()
        method = 'GET' if data is None else 'POST'
        raw = (f'{method} /api/reader-reports{suffix} HTTP/1.0\r\nHost: fixture.test\r\n'
               f'Origin: {origin}\r\nContent-Type: application/json\r\nX-OSOS-Editor: 1\r\n'
               f'Content-Length: {len(body)}\r\n\r\n').encode()
        h = self.handler.__new__(self.handler)
        h.rfile, h.wfile = io.BytesIO(raw + body), io.BytesIO()
        h.client_address = (client, 0)
        h.user = lambda: user
        h.handle_one_request()
        headers, payload = h.wfile.getvalue().split(b'\r\n\r\n')
        self.assertIn(b'Cache-Control: no-store', headers)
        self.assertEqual(int(headers.split()[1]), status, payload)
        return json.loads(payload)

    def test_anonymous_paper_switch_tracks_available_queue(self):
        from email.message import Message
        from types import SimpleNamespace
        def available(slug):
            request = SimpleNamespace(headers=Message(), path="/api/me?paper=" + slug, send=lambda code, data: data)
            with patch.object(server.auth, "user_for_cookie", return_value=None):
                return server.account_ui.me(request, self.store)["features"].get("reader_reports", False)
        self.assertIs(available(PAPER), True)
        self.assertIs(available("other"), False)
        self.store.reports = None
        self.assertIs(available(PAPER), False)

    def test_closed(self):
        self.assertIs(json.loads((ROOT / 'editor/config.json').read_text())['features']['reader_reports'], False)
        for enabled in (False, 'true'):
            store = server.Store(dict(self.cfg, reader_reports=enabled))
            self.handler = server.make_handler(store, 1234, 'fixture.test')
            self.request(status=404)
            self.request(REPORT, status=404)
            self.request(None, '/inbox', AUTHOR, 404)
            self.assertFalse(store.report_author(AUTHOR))

    def test_controls(self):
        for who in (None, dict(AUTHOR, role='reviewer'), dict(AUTHOR, guest=True), dict(AUTHOR, roots=['Other'])):
            self.request(None, '/inbox', who, 403)
            self.request({}, '/inbox', who, 403)
        self.request(REPORT, origin='https://elsewhere.test', status=403)
        self.request({'receipt': 'anything'}, '/appeal', status=501)
        self.assertEqual(self.request(None, '/inbox', AUTHOR), [])

    def test_schema(self):
        for change in (dict(slug='wlf-propaganda'), dict(version=True), dict(version=1), dict(anchor='p-intro-9'),
                       dict(email='x'), dict(problem=[]), dict(problem=' '), dict(problem='a'*1501),
                       dict(evidence='blockedword'), dict(pen='@person'), dict(lang='ar'), dict(pen='x'*49)):
            self.request(dict(REPORT, **change), status=400)
        for data in (b'{', b'{"a":1,"a":2}', [], {}):
            self.request(data, status=400)
        self.request(b'x'*16385, status=413)
        with patch.object(server.privacy_scan, 'LISTS', []):
            self.request(REPORT, status=503)

    def test_flood(self):
        for i in range(1, 7):
            self.request(dict(REPORT, anchor=f'p-intro-{i}'), status=201 if i <= 5 else 429)
        for i in range(56):
            self.request(REPORT, client=f'192.0.2.{i}', status=201 if i < 55 else 429)
        self.assertEqual(len(self.store.reports.waiting()), 60)

    def test_capacity_and_duplicates(self):
        self.request(REPORT, status=201)
        self.request(REPORT, status=400)
        with sqlite3.connect(self.store.reports.path) as db:
            db.executemany("INSERT INTO reports(id,created) VALUES(?,0)", [(str(i),) for i in range(499)])
        self.request(dict(REPORT, anchor='p-intro-2'), status=429)

    def test_projection(self):
        expected = []
        for i, action in enumerate(['accept', 'accept', 'decline', 'spam'], 1):
            data = dict(REPORT, anchor=f'p-intro-{i}', evidence='Private source')
            if i == 2:
                data['pen'] = 'باران'
            receipt = self.request(data, status=201)['receipt']
            self.assertEqual(self.request()['errors'], expected)
            self.assertEqual(self.request(None, '/inbox', AUTHOR)[0][0], receipt)
            decision = dict(receipt=receipt, action=action, text='')
            if action != 'spam':
                self.request(decision, '/inbox', AUTHOR, 400)
                decision['text'] = 'Private reason'
            if action == 'accept':
                for text in ('blockedword', '/home/example', receipt):
                    self.request(dict(decision, text=text), '/inbox', AUTHOR, 400)
                decision['text'] = 'The year is incorrect'
                item = dict(summary=decision['text'], anchor=data['anchor'], version=2)
                if i == 2:
                    item['pen'] = data['pen']
                expected.insert(0, item)
            self.request(decision, '/inbox', AUTHOR)
            self.request(decision, '/inbox', AUTHOR, 400)
            self.assertEqual(self.request(), dict(errors=expected))
        with sqlite3.connect(self.store.reports.path) as db:
            self.assertEqual(db.execute('SELECT reason FROM reviews WHERE reason IS NOT NULL').fetchall(),
                             [('Private reason',)])
        self.assertEqual(self.store.reports.waiting(), [])


if __name__ == '__main__':
    unittest.main()
