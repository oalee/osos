"""Offline virtual push commands, private OSOS authentication, queue and pages."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from test_fp1011 import AccountFixture, MAIL, ROOT, intake, patch_box, patch_mail
import forge_receive as forge

BASE, ONE, TWO = (c * 40 for c in 'abc')
PEN = 'Sky <sky@users.osos.invalid>'
FOREIGN = 'Other Writer <other@example.invalid>'
HOST = 'forge.example.invalid'
DIFF = MAIL[MAIL.index('diff --git '):]
SCRATCH = ROOT.parent / 'osos-scratch-fp20'


def command(tip=ONE, ref='refs/for/sky/fix'):
    return f'{"0"*40} {tip} {ref}\n'


def commit(parent=BASE, author=PEN, committer=PEN):
    return (f'tree {"d"*40}\nparent {parent}\nauthor {author} 1000 +0330\n'
            f'committer {committer} 2000 -0400\n\nFrom: {PEN}\nPrivate message\n')


class Receiver(AccountFixture):
    def setUp(self):
        super().setUp()
        self.fixture_queue()
        self.cfg.update(forge_host=HOST, signup='open')
        self.cfg['features']['forge_push'] = True
        self.check = self.enterContext(patch.object(patch_box, 'check', return_value=True))
        self.objects = {ONE: commit(), TWO: commit(ONE)}
        self.diffs = {ONE: DIFF, TWO: DIFF.replace('check.py', 'second.py')}
        self.git_patch = patch.object(forge, 'git', side_effect=self.read_git)
        self.git = self.git_patch.start()
        self.addCleanup(self.git_patch.stop)

    def read_git(self, repo, verb, *args):
        if verb == 'rev-parse':
            self.assertEqual(args, ('--verify', 'refs/heads/main'))
            return BASE + '\n'
        if verb == 'cat-file':
            op, oid = args
            if op == '-t':
                return 'commit\n'
            self.assertEqual(op, 'commit')
            return self.objects[oid]
        self.assertEqual(verb, 'diff')
        self.assertIn('--no-ext-diff', args)
        self.assertIn('--no-textconv', args)
        self.assertEqual(args[-1], '--')
        return self.diffs[args[-2]]

    def receive(self, line=command(), **options):
        data = dict(host=HOST, title='Alert', why='Check', credit='yes')
        data.update(options)
        if 'code' not in data:
            data['code'] = self.code()
        return forge.receive(self.cfg, '/fixture', line, **data)

    def test_foreign_author_anywhere_refused_with_instructions(self):
        for bad in (commit(author=FOREIGN), commit(author='Sky <other@example.invalid>'),
                    commit(author='Other <sky@users.osos.invalid>'), commit(committer=FOREIGN),
                    commit().replace('\n\n', f'\nauthor {FOREIGN} 1000 +0000\n\n')):
            with self.subTest(bad=bad):
                self.objects[ONE] = bad
                code = self.code()
                status, reply = self.receive(command(TWO), code=code)
                self.assertEqual(status, 1)
                self.assertIn(PEN, reply)
                self.assertIn('user.name', reply)
                self.assertIn('user.email', reply)
                self.assertNotRegex(reply, 'Other|other@|0330|Private message')
                self.assertIsNone(intake.redeem(code))
        self.assertFalse(any(c.args[1] == 'diff' for c in self.git.call_args_list))
        self.check.assert_not_called()
        self.assertFalse(self.rows)
        self.assertFalse(self.db.execute('SELECT * FROM patch_pages').fetchall())

    def test_private_page_rounds_and_same_cli_branch(self):
        status, reply = self.receive()
        self.assertEqual(status, 0)
        url = '/account/propose/1/?lang=en'
        self.assertEqual(reply, f'Review on {forge.brand.EN} only. https://{forge.propose.HOST}{url}')
        self.check.assert_called_once_with([DIFF])
        row, = self.rows
        self.assertTrue(row['private'])
        self.assertEqual((row['kind'], row['author'], row['date']), ('code', PEN, patch_mail.STAMP))
        self.assertNotRegex(str(row), r'\+0330|-0400|Private message|forge.example|refs/for|' + ONE)
        self.assertEqual(self.browser('river').send(url)[0], 404)
        status, _, page = self.b.send(url)
        self.assertEqual(status, 200)
        self.assertEqual(page, intake.proposal_page.render_code('en', row, 'changes'))
        self.assertIn('The person responsible for the code decides', page)
        self.assertNotIn(HOST, page)
        self.assertIn('check.py', page)
        self.assertIn('sky@users.osos.invalid', self.b.send(url + '&download=1')[2])
        row['returned'] = 'Add a test'
        self.check.return_value = False
        self.assertEqual(self.receive(command(TWO)), (0, reply))
        self.check.assert_called_with([DIFF, self.diffs[TWO]])
        self.assertIn('Add a test', self.b.send(url + '&tab=rounds')[2])
        self.assertIn('Offline tests failed', self.b.send(url + '&tab=checks')[2])
        self.assertIn('second.py', self.b.send(url)[2])
        self.assertEqual(self.receive(command(ONE, 'refs/for/sky/different'))[0], 1)
        self.assertEqual(self.rows[0]['round'], 2)
        status, raw = self.api(dict(code=self.code(), credit='yes', title='Alert', why='Check',
                                    branch=hashlib.sha256(b'fix').hexdigest(), patch=MAIL))
        self.assertEqual(status, 201)
        result = json.loads(raw)
        self.assertEqual((result['round'], result['url']), (3, url))
        self.assertEqual(len(self.rows), 1)
        self.assertIn('Round 3', self.b.send(url)[2])
        self.assertEqual(self.rows[0]['new'], row['new'])

    def test_off_same_origin_wrong_listener_and_platform_gates(self):
        cfg = json.loads((ROOT / 'editor/config.json').read_text())
        self.assertIs(cfg['features']['forge_push'], False)
        self.assertFalse(forge.features.switches(cfg)['forge_push'])
        code = self.code()
        for key in ('forge_push', 'inbox', 'inbox_decisions', 'platform_proposals'):
            with patch.dict(self.cfg['features'], {key: False}):
                self.assertEqual(self.receive(code=code)[0], 1)
        for host in (forge.propose.HOST, forge.propose.HOST.upper(), HOST + '/git/', ''):
            with patch.dict(self.cfg, forge_host=host):
                self.assertEqual(self.receive(host=host, code=code)[0], 1)
        with patch.dict(self.cfg, public_host=HOST):
            self.assertEqual(self.receive(code=code)[0], 1)
        self.assertEqual(self.receive(host='other.example.invalid', code=code)[0], 1)
        self.assertIsNotNone(intake.redeem(code))
        self.git.assert_not_called()

    def test_only_osos_code_lane_for_review(self):
        self.assertEqual(self.receive()[0], 0)
        reviewer = self.browser('owner')
        self.db.execute("INSERT INTO roles SELECT id,'*','author' FROM accounts WHERE handle='owner'")
        self.store.secret = 'fixture'
        decisions = intake.decisions
        with (patch.object(decisions.inbox, 'project', return_value=dict(waiting=[], errors=[])),
              patch.object(decisions, 'queue_rows', return_value=self.rows)):
            _, entries = decisions.collect(self.store, intake.auth.user_for_cookie(reviewer.session))
        entry, = entries.values()
        self.assertEqual(entry['lane'], 'Code')
        self.assertEqual(entry['link'], dict(kind='code', number=1))
        self.assertIn('check.py', reviewer.send('/account/propose/1/?lang=en')[2])
        self.assertNotIn(HOST, str(entry))

    def test_session_owner_and_single_virtual_ref_only(self):
        for line in (command(ref='refs/for/river/fix'), command(ref='refs/heads/main'),
                     command(ref='refs/for/sky/../fix'), command('0'*40), command() * 2,
                     command().replace('0'*40, BASE), command(ref='refs/tags/v1')):
            self.assertEqual(self.receive(line)[0], 1)
        code = self.code()
        self.db.execute('DELETE FROM sessions')
        self.assertEqual(self.receive(code=code)[0], 1)
        self.git.assert_not_called()
        self.assertFalse(self.rows)

    def test_refuse_merges_empty_oversize_and_private_changes(self):
        self.objects[ONE] = commit().replace('author ', f'parent {TWO}\nauthor ')
        self.assertEqual(self.receive()[0], 1)
        self.objects[ONE] = commit()
        self.assertEqual(self.receive(command(BASE))[0], 1)
        for diff in ('', DIFF + 'x'*200000, DIFF.replace('check.py', 'wlf/paper.md'),
                     DIFF.replace('False', 'privateword'), DIFF.replace('False', 'name@example.invalid')):
            self.diffs[ONE] = diff
            self.assertEqual(self.receive()[0], 1)
        self.assertEqual(self.receive(credit='no')[0], 1)
        self.check.assert_not_called()
        self.assertFalse(self.rows)

    def test_shared_rate_limit_and_sandbox_required(self):
        self.check.side_effect = RuntimeError('private failure')
        self.assertEqual(self.receive()[0], 1)
        self.db.execute("UPDATE attempts SET count=10 WHERE key LIKE 'code:%'")
        self.assertIn('limit', self.receive()[1])
        self.check.assert_called_once()
        self.assertFalse(self.rows)

    @unittest.skipUnless(SCRATCH.is_dir() and os.access(SCRATCH, os.W_OK), 'needs FP-20 scratch')
    def test_real_git_objects_without_push(self):
        self.git_patch.stop()
        work = Path(self.enterContext(tempfile.TemporaryDirectory(dir=SCRATCH)))
        env = dict(PATH='/usr/bin:/bin', HOME=str(work), TMPDIR=str(work), GIT_CONFIG_NOSYSTEM='1',
                   GIT_CONFIG_GLOBAL=os.devnull, GIT_AUTHOR_NAME='Sky', GIT_COMMITTER_NAME='Sky',
                   GIT_AUTHOR_EMAIL='sky@users.osos.invalid', GIT_COMMITTER_EMAIL='sky@users.osos.invalid')

        def git(*args):
            return subprocess.check_output(['git', *args], cwd=work, env=env, stderr=subprocess.PIPE).decode()

        git('init', '-b', 'main')
        for n in range(3):
            if n == 1:
                git('switch', '-c', 'fix')
            if n == 2:
                env['GIT_AUTHOR_NAME'] = 'Other'
            (work / 'check.py').write_text(f'return {n}\n')
            git('add', 'check.py')
            git('commit', '-m', 'Private message', '-m', 'AI draft, not reviewed by a person.')
            if n:
                refs = git('show-ref')
                status, reply = forge.receive(self.cfg, work / '.git', command(git('rev-parse', 'HEAD').strip()),
                                              host=HOST, code=self.code(), title='Alert', why='Check', credit='yes')
                self.assertEqual(status, n - 1, reply)
                self.assertEqual(git('show-ref'), refs)
        self.assertIn('user.name', reply)
        self.assertEqual(len(self.rows), 1)
        self.assertIn('+return 1', self.rows[0]['new'])


if __name__ == '__main__':
    unittest.main()
