"""Offline account, patch transport, queue, Git and network isolation acceptance tests."""
from contextlib import chdir, contextmanager, nullcontext, redirect_stdout
from http.client import HTTPResponse
import io
import json
import os
from pathlib import Path
import re
import select
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from test_platform import Browser, ROOT, accounts, account_ui, auth, identity, server
import patch_box
import patch_mail
import platform_proposals as intake
from say import notes, join_requests
from tools import propose

MAIL = """From 1111111111111111111111111111111111111111 Mon Sep 17 00:00:00 2001
From: Sample Writer <writer@example.invalid>
Date: Fri, 18 Dec 2026 10:34:12 +0330
Subject: [PATCH] Not stored

Signed-off-by: Sample Writer <writer@example.invalid>
---
 check.py | 2 +-
 1 file changed, 1 insertion(+), 1 deletion(-)

diff --git a/check.py b/check.py
index 12345ab..bbee012 100644
--- a/check.py
+++ b/check.py
@@ -1 +1 @@
-return False
+return not backup_present
"""
USER = dict(id='sample', name='Sky Blue', account='sky')
SCRATCH = ROOT.parent / 'osos-scratch-fp1011'


class Mail(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(patch_mail.privacy_scan, 'words', return_value=['privateword']))

    def test_multiple_commits_and_download(self):
        row, found = patch_mail.prepare(dict(title='Test', why='Check', credit='yes', patch=MAIL*2), USER)
        self.assertEqual(len(found), 2)
        clean = patch_mail.download(row)
        self.assertNotRegex(clean + str(row), 'Sample Writer|writer@|0330|10:34:12|1111111|Signed-off|Not stored')
        self.assertEqual(clean.count('00:00:00 +0000'), 2)
        self.assertEqual(clean.count('sky@users.osos.invalid'), 2)
        self.assertEqual(patch_mail.diff_only(clean), row['new'])
        result = subprocess.check_output(['git', 'apply', '--numstat'], input=clean.encode())
        self.assertIn(b'check.py', result)

    def test_paths_size_files_private_text(self):
        bad = [MAIL.replace('check.py', path) for path in
               ['../outside', '/root/file', '.git/config', 'lib/.hidden', 'x/../../file', 'wlf/a']]
        bad.extend([MAIL + 'a' * (201000 - len(MAIL)), MAIL.replace('100644', '120000'),
                    MAIL.replace('+++ b/check.py', '+++ b/../x'), MAIL + '--- a/file\n+++ b/../file\n',
                    MAIL.replace('backup_present', 'privateword'), MAIL.replace('backup_present', 'Sample Writer'),
                    MAIL.replace('backup_present', 'person@real.invalid')])
        for mail in bad:
            with self.subTest(length=len(mail)), self.assertRaises(ValueError):
                patch_mail.prepare(dict(title='Test', why='Check', credit='yes', patch=mail), USER)
        with patch.object(patch_mail.privacy_scan, 'words', return_value=[]), self.assertRaises(ValueError):
            patch_mail.prepare(dict(title='Test', why='Check', credit='yes', patch=MAIL), USER)

    def test_network_filter_inherited_by_tests(self):
        probe = """import socket
for family in (socket.AF_INET, socket.AF_INET6, socket.AF_UNIX):
    try:
        socket.socket(family)
    except PermissionError:
        continue
    raise AssertionError('socket allowed')
"""
        code = f'''import patch_box, subprocess, sys
patch_box.disconnect()
subprocess.run([sys.executable, "-IB", "-c", {probe!r}], check=True)'''
        subprocess.run([sys.executable, '-B', '-c', code], cwd=ROOT/'editor', check=True)

    def test_no_host_fallback(self):
        with patch.dict(os.environ, OSOS_PLATFORM_TREE='', OSOS_PLATFORM_TESTS=''), self.assertRaises(RuntimeError):
            patch_box.check([])
        with (patch.dict(os.environ, OSOS_PLATFORM_TREE=str(ROOT/'tests'), OSOS_PLATFORM_TESTS='tests/test_example.py'),
              patch.object(Path, 'is_file', return_value=True),
              patch.object(subprocess, 'run', return_value=SimpleNamespace(returncode=1)) as run):
            with self.assertRaises(RuntimeError):
                patch_box.check(['synthetic'])
            run.assert_called_once()
            self.assertIn('--unshare-all', run.call_args.args[0])
            self.assertNotIn('OSOS_EDITOR_DB', run.call_args.kwargs['env'])


class AccountFixture(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)
        self.db.execute('PRAGMA foreign_keys=ON')
        accounts.initialize(self.db)
        identity.upgrade(self.db)
        identity.upgrade(self.db)
        self.enterContext(patch.object(accounts, 'DB', ':memory:'))
        self.enterContext(patch.object(accounts, 'connect', self.connect))
        self.enterContext(patch.object(join_requests, 'DEFAULT_PENDING', '/fixtures/queue'))
        self.enterContext(patch.object(notes, 'settings', return_value=dict(answer_days=7, receipt_withdraw=True)))
        self.enterContext(patch.object(patch_mail.privacy_scan, 'words', return_value=['privateword']))
        self.cfg = dict(features=dict(inbox=True, inbox_decisions=True, platform_proposals=True))
        self.store = SimpleNamespace(cfg=self.cfg, roots={}, review_papers={}, proposals=None)
        self.handler = server.make_handler(self.store, 0, 'test.invalid')
        self.b = self.browser('sky')
        self.rows = []

    @contextmanager
    def connect(self, path=None, write=False):
        with self.db:
            yield self.db

    def browser(self, handle):
        uid = identity.grant(self.db)
        self.db.execute('UPDATE accounts SET handle=?,display_name=? WHERE id=?', (handle, handle.title(), uid))
        b = Browser(self.handler)
        b.jar[account_ui.SESSION] = identity.secret()
        self.db.execute('INSERT INTO sessions VALUES(?,?,?,0)', (auth.h(b.session), uid, time.time()+3600))
        self.db.commit()
        return b

    def code(self):
        status, _, page = self.b.send('/account/')
        self.assertEqual(status, 200)
        fields = page.split('action="/account/patch-code/"')[1]
        csrf = re.search('name="csrf" value="([^"]+)"', fields)[1]
        status, headers, body = self.b.send('/account/patch-code/', dict(csrf=csrf))
        self.assertEqual(status, 200)
        self.assertEqual(headers['Cache-Control'], 'no-store')
        return re.search('<code dir="ltr">([^<]+)</code>', body)[1]

    def api(self, payload):
        body = json.dumps(payload).encode()
        raw = ('POST /account/propose/ HTTP/1.0\r\nHost: test.invalid\r\nContent-Type: application/json\r\n'
               f'Content-Length: {len(body)}\r\n\r\n').encode() + body
        buf = io.BytesIO()
        self.handler(SimpleNamespace(makefile=lambda *_: io.BytesIO(raw), sendall=buf.write), ('127.0.0.1', 1), None)
        buf.seek(0)
        with HTTPResponse(SimpleNamespace(makefile=lambda *_: buf)) as r:
            r.begin()
            return r.status, r.read()

    def fixture_queue(self):
        def persist(path, rows, row, prior):
            if prior:
                rows.remove(prior)
            rows.append(row)
        self.enterContext(patch.object(notes, 'locked', return_value=nullcontext(self.rows)))
        self.enterContext(patch.object(notes, 'persist', persist))


class Account(AccountFixture):
    def test_human_code_lane_and_decision(self):
        self.fixture_queue()
        payload = dict(code=self.code(), title='Alert', why='Check', credit='yes', branch='f'*64, patch=MAIL)
        with patch.object(patch_box, 'check', return_value=False):
            status, body = self.api(payload)
        self.assertEqual(status, 201)
        url = json.loads(body)['url']
        reviewer = self.browser('owner')
        self.db.execute("""INSERT INTO roles SELECT id,'*','author' FROM accounts WHERE handle='owner'""")
        self.assertIn('Offline tests failed', reviewer.send(url+'&tab=checks')[2])
        decisions = intake.decisions
        self.store.secret = 'fixture'
        with (patch.object(decisions.inbox, 'project', return_value=dict(waiting=[], errors=[])),
              patch.object(decisions, 'queue_rows', return_value=self.rows)):
            _, entries = decisions.collect(self.store, auth.user_for_cookie(reviewer.session))
            entry, = entries.values()
            self.assertEqual(entry['link'], dict(kind='code', number=1))
            self.assertEqual(entry['lane'], 'Code')
        self.rows.clear()
        outcome = dict(state='accepted', credit='Sky', sent='2026-12-19', outcome=dict(note='Check passed'))
        with patch.object(intake.receipts, 'queue_row', return_value=outcome):
            page = self.b.send(url)[2]
            self.assertIn('Accepted', page)
            self.assertIn('Check passed', page)
            self.assertNotIn('check.py', page)

    def test_code_once_expiry_and_logout(self):
        now = int(time.time())
        with patch.object(time, 'time', return_value=now):
            first = self.code()
            code = self.code()
            self.assertIsNone(intake.redeem(first))
            self.assertNotIn(code, str(self.db.execute('SELECT * FROM patch_codes').fetchall()))
        with patch.object(time, 'time', return_value=now+599):
            self.assertEqual(intake.redeem(code)['account'], 'sky')
            self.assertIsNone(intake.redeem(code))
            expired = self.code()
        with patch.object(time, 'time', return_value=now+1199):
            self.assertIsNone(intake.redeem(expired))
        code = self.code()
        self.db.execute('DELETE FROM sessions')
        self.assertIsNone(intake.redeem(code))

    def test_gates_and_failed_checks(self):
        self.fixture_queue()
        payload = dict(code=self.code(), title='Alert', why='Check', credit='yes', branch='f'*64, patch=MAIL)
        with patch.object(patch_box, 'check', side_effect=RuntimeError()):
            self.assertEqual(self.api(payload)[0], 503)
        self.assertEqual(self.api(payload)[0], 403)
        self.assertFalse(self.rows)
        self.assertEqual(self.b.send('/account/patch-code/', dict(csrf='bad'))[0], 403)
        self.cfg['features']['platform_proposals'] = False
        self.assertNotIn('patch-code', self.b.send('/account/')[2])
        self.assertEqual(self.api(payload)[0], 404)
        self.assertEqual(self.b.send('/account/propose/')[0], 404)
        self.assertFalse(json.loads((ROOT/'editor/config.json').read_text())['features']['platform_proposals'])

    def cli(self):
        result = {}
        def request(connection, verb, path, body, headers):
            self.assertEqual((verb, path), ('POST', '/account/propose/'))
            response = self.api(json.loads(body))
            self.assertEqual(response[0], 201, response)
            result.update(json.loads(response[1]))
        connection = type('Transport', (), dict(request=request, close=lambda _: None,
            getresponse=lambda _: SimpleNamespace(status=201, read=lambda _: json.dumps(result).encode())))
        code = self.code()
        output = io.StringIO()
        with (patch.object(propose, 'HTTPSConnection', return_value=connection()),
              patch.object(propose.getpass, 'getpass', return_value=code),
              patch.object(sys, 'argv', ['tools/propose.py', '--title', 'Alert']), redirect_stdout(output)):
            self.assertEqual(propose.main(), 0)
        self.assertNotIn(code, output.getvalue())
        return result

    def test_rounds_acl_and_receipts(self):
        self.fixture_queue()
        def git(command, *args):
            return {'symbolic-ref': b'fix', 'rev-list': b'', 'format-patch': MAIL.encode()}[command]
        with patch.object(propose, 'git', git), patch.object(patch_box, 'check', return_value=True):
            first = self.cli()
            self.assertEqual(first['round'], 1)
            self.rows[0]['returned'] = 'Add a check'
            second = self.cli()
            self.assertEqual((second['round'], second['url']), (2, first['url']))
            self.assertNotEqual(first['receipt'], second['receipt'])
            other = dict(code=self.code(), title='Alert', why='Check', credit='yes', branch='f'*64, patch=MAIL)
            self.assertEqual(self.api(other)[0], 429)
        self.assertEqual(len(self.rows), 1)
        self.assertNotRegex(str(self.rows), 'Sample Writer|writer@|0330|10:34:12|1111111|Signed-off|Not stored')
        self.assertEqual(self.rows[0]['date'], 'Mon, 17 Sep 2001 00:00:00 +0000')
        url = first['url']
        self.assertEqual(self.browser('river').send(url)[0], 404)
        self.assertIn('check.py', self.b.send(url)[2])
        self.assertIn('Add a check', self.b.send(url+'&tab=rounds')[2])
        self.assertIn('Offline tests passed', self.b.send(url+'&tab=checks')[2])
        self.assertIn('dir="rtl"', self.b.send(url.replace('lang=en', 'lang=fa'))[2])
        clean = self.b.send(url+'&download=1')[2]
        self.assertIn('sky@users.osos.invalid', clean)
        self.assertIn('00:00:00 +0000', clean)
        self.assertNotIn('Sample Writer', clean)

    @unittest.skipUnless(SCRATCH.is_dir() and os.access(SCRATCH, os.W_OK),
                         'requires the writable task scratch directory')
    def test_clean_clone_and_real_sandbox(self):
        work = Path(self.enterContext(tempfile.TemporaryDirectory(dir=SCRATCH)))
        source, clone, export, home = [work / name for name in ('source', 'clone', 'export', 'home')]
        for path in (source, export, home):
            path.mkdir()
        (export/'tests').mkdir()
        (export/'tests/test_patch.py').write_text("""from pathlib import Path
import socket
assert Path('check.py').read_text() in ('second', 'third')
assert not Path('/source/check.py').read_text() == Path('check.py').read_text()
try:
    socket.socket()
except PermissionError:
    pass
else:
    raise AssertionError('socket allowed')
""")
        (source/'check.py').write_text('first')
        shutil.copyfile(source/'check.py', export/'check.py')
        self.enterContext(patch.dict(os.environ, HOME=str(home), TMPDIR=str(work),
                          OSOS_PLATFORM_TREE=str(export), OSOS_PLATFORM_TESTS='tests/test_patch.py',
                          GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull,
                          GIT_AUTHOR_NAME='Sample Writer', GIT_AUTHOR_EMAIL='writer@example.invalid',
                          GIT_AUTHOR_DATE='Fri, 18 Dec 2026 10:34:12 +0330',
                          GIT_COMMITTER_NAME='Fixture', GIT_COMMITTER_EMAIL='fixture@example.invalid'))
        def git(*args):
            return subprocess.check_output(['git', *args], stderr=subprocess.PIPE)
        with chdir(source):
            git('init', '-b', 'main')
            git('add', 'check.py')
            git('commit', '-m', 'Initial')
            git('clone', '--local', '.', str(clone))
        self.enterContext(patch.object(join_requests, 'DEFAULT_PENDING', str(work/'pending.jsonl')))
        with chdir(clone):
            git('switch', '-c', 'fix')
            config = Path('.git/config').read_bytes()
            for value in ('second', 'third'):
                Path('check.py').write_text(value)
                git('commit', '-am', value)
                reply = self.cli()
                self.assertTrue(reply['tests'])
                self.assertEqual(config, Path('.git/config').read_bytes())
                self.assertEqual(git('status', '--porcelain'), b'')
                self.assertEqual(list(home.iterdir()), [])
                if value == 'second':
                    url = reply['url']
                else:
                    self.assertEqual((reply['url'], reply['round']), (url, 2))
            clean = self.b.send(url+'&download=1')[2]
            self.assertNotRegex((work/'pending.jsonl').read_text(), 'Sample Writer|writer@|0330|10:34:12')
        with chdir(source):
            subprocess.run(['git', 'am'], input=clean.encode(), check=True)
            self.assertEqual(Path('check.py').read_text(), 'third')
            self.assertIn(b'Sky <sky@users.osos.invalid> 2001-09-17 00:00:00 +0000',
                          git('log', '-1', '--format=%an <%ae> %ai'))

    @unittest.skipUnless(SCRATCH.is_dir() and os.access(SCRATCH, os.W_OK),
                         'requires the writable task scratch directory')
    def test_account_unit_process(self):
        work = Path(self.enterContext(tempfile.TemporaryDirectory(dir=SCRATCH)))
        database = work/'accounts.db'
        with sqlite3.connect(database) as db:
            accounts.initialize(db)
            identity.upgrade(db)
        db.close()
        config = work/'config.json'
        config.write_text(json.dumps(dict(roots=[], port=0, review_dir=str(work/'review'),
                                          collab_start=False, features={})))
        env = dict(OSOS_EDITOR_DB=str(database), OSOS_PRIVACY_LISTS=os.devnull, HOME=str(work),
                   PATH='/usr/bin:/bin', TMPDIR=str(work))
        with subprocess.Popen([sys.executable, '-B', str(ROOT/'editor/server.py'), '--config', str(config)],
                              env=env, cwd=work, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as child:
            try:
                self.assertTrue(select.select([child.stdout], [], [], 10)[0])
                self.assertIn(b'OSOS editor on http://127.0.0.1:', child.stdout.readline())
                self.assertIsNone(child.poll())
            finally:
                child.terminate()
                child.wait(timeout=10)

    def test_account_start(self):
        # Exercise main and real HTTP handler creation with the unit's account environment.
        cfg = json.dumps(dict(roots=[], collab_start=False))
        with (patch.dict(os.environ, {'OSOS_EDITOR_DB': '/fixture/accounts.db'}, clear=True),
              patch.object(accounts, 'DB', os.environ['OSOS_EDITOR_DB']),
              patch.object(sys, 'argv', ['server.py']), patch.object(Path, 'read_text', return_value=cfg),
              patch.object(server, 'Store', return_value=self.store), patch.object(server, 'ThreadingHTTPServer') as http,
              patch.object(server.threading, 'Thread'), patch.object(server.signal, 'signal'), patch('builtins.print')):
            self.store.ticker = lambda: None
            self.assertTrue(accounts.enabled())
            server.main()
            http.return_value.serve_forever.assert_called_once()


if __name__ == '__main__':
    unittest.main()
