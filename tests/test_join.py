"""Offline handlers and scratch asset build. Run python3 -B tests/test_join.py."""
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'editor'), str(ROOT)]
import server as editor
from say import server as say, join_requests as join

OWNER = dict(role='author')
REQUEST = dict(kind='join', pen='Fixture Finch', track='paper', area='Methods',
               text='Private draft', contact='fixture-only@example.invalid')


class Join(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.pending = self.root / 'pending.jsonl'
        self.config = self.root / 'join.json'
        self.config.write_text('{"enabled":true}')
        self.enterContext(patch.multiple(join, CONFIG=self.config, DEFAULT_PENDING=str(self.pending)))
        self.enterContext(patch.multiple(say, PENDING=str(self.pending), HITS=say.collections.defaultdict(say.collections.deque)))
        self.owner = editor.make_handler(None, 1234, 'fixture.test')

    def request(self, data=None, status=200, *, owner=False, user=OWNER, client='visitor', origin='fixture.test'):
        body = b'' if data is None else data if isinstance(data, bytes) else json.dumps(data).encode()
        method = 'GET' if data is None else 'POST'
        path = '/api/join/inbox' if owner else '/say?join' if data is None else '/say'
        raw = (f'{method} {path} HTTP/1.0\r\nHost: fixture.test\r\n'
               f'Origin: https://{origin}\r\nContent-Type: application/json\r\nX-OSOS-Editor: 1\r\n'
               f'Content-Length: {len(body)}\r\n\r\n').encode()
        cls = self.owner if owner else say.H
        h = cls.__new__(cls)
        h.rfile, h.wfile = io.BytesIO(raw + body), io.BytesIO()
        h.client_address = (client, 0)
        h.user = lambda: user
        h.handle_one_request()
        headers, payload = h.wfile.getvalue().split(b'\r\n\r\n')
        self.assertIn(b'Cache-Control: no-store', headers)
        self.assertNotIn(b'Set-Cookie', headers)
        self.assertEqual(int(headers.split()[1]), status, payload)
        if not owner:
            self.assertNotIn(REQUEST['contact'].encode(), payload)
        return json.loads(payload)

    def test_closed(self):
        self.assertIs(json.loads((ROOT / 'say/join.json').read_text())['enabled'], False)
        for config in ('{"enabled":false}', '{"enabled":1}', '{'):
            self.config.write_text(config)
            self.assertFalse(self.request(status=503)['enabled'])
            self.assertIn('not open yet', self.request(REQUEST, 503)['error'])
            self.request(owner=True, status=404)
        self.assertEqual(list(self.root.iterdir()), [self.config])

    def test_storage(self):
        marker = self.root / '.git'
        marker.write_text('gitdir: fixture')
        with self.assertRaises(PermissionError):
            join.Inbox(self.pending)
        marker.unlink()
        marker.mkdir()
        (marker / 'HEAD').touch()
        with self.assertRaises(PermissionError):
            join.Inbox(self.pending)

    def test_schema(self):
        for i, change in enumerate((dict(pen=' '), dict(area=[]), dict(contact=None), dict(track='other'),
                                    dict(text='a'*1001), dict(extra=True), dict(project='open'),
                                    dict(website=False), dict(contact='a'*255), dict(pen='a\x00b'))):
            self.request(dict(REQUEST, **change), 400, client=f'192.0.2.{i % 250 + 1}')
        self.request(b'{"kind":"join","kind":"join"}', 400)
        self.request(dict(REQUEST, text='x'*8200), 413)
        self.request(dict(REQUEST, website='bot'))
        self.assertEqual(self.request(owner=True), [])
        data = dict(REQUEST, text='x'*1000, track='platform')
        del data['contact']
        self.request(data)
        self.assertEqual(self.request(owner=True)[0]['contact'], '')

    def test_flood(self):
        for i in range(6):
            self.request(REQUEST, 429 if i == 5 else 200)
        for i in range(116):
            self.request(REQUEST, 429 if i == 115 else 200, client=f'192.0.2.{i % 250 + 1}')
        self.assertEqual(sum(self.request()['weeks'].values()), 120)

    def test_private(self):
        for user in (None, dict(role='reviewer'), dict(OWNER, guest=True), dict(OWNER, sandbox=True)):
            self.request(owner=True, user=user, status=403)
            self.request({}, 403, owner=True, user=user)
        for state in ('invited', 'not now'):
            self.assertEqual(self.request(REQUEST), {'ok': True})
            row = self.request(owner=True)[0]
            self.assertEqual(row['contact'], REQUEST['contact'])
            decision = dict(receipt=row['receipt'], state=state, reason='Private decision')
            self.request(decision, 403, owner=True, origin='other.test')
            self.request(dict(decision, reason=' '), 400, owner=True)
            self.request(dict(decision, state='publish'), 400, owner=True)
            self.request(decision, owner=True)
            self.request(decision, 400, owner=True)
        self.assertEqual({r['state'] for r in self.request(owner=True)}, {'invited', 'not now'})
        self.assertFalse(self.pending.exists())
        public = self.request()
        self.assertEqual(set(public), {'enabled', 'weeks'})
        self.assertEqual(list(public['weeks'].values()), [2])
        self.assertRegex(next(iter(public['weeks'])), r'^\d{4}-W\d{2}$')
        dist = self.root / 'dist'
        (dist / 'assets').mkdir(parents=True)
        hook = next(line for line in (ROOT / 'build-sites.sh').read_text().splitlines() if 'shell/join.js' in line)
        subprocess.run(['bash', '-ec', hook], env=dict(ROOT=str(ROOT), DIST=str(dist)), check=True)
        (dist / 'status.json').write_text(json.dumps(public))
        self.assertTrue((dist / 'assets/join.js').is_file())
        for file in dist.rglob('*'):
            if file.is_file():
                for private in (REQUEST['contact'], REQUEST['pen'], REQUEST['text'], row['receipt'], decision['reason']):
                    self.assertNotIn(private.encode(), file.read_bytes())


if __name__ == '__main__':
    unittest.main()
