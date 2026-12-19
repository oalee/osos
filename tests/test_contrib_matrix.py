"""Offline contributions. Run with python3 -B tests/test_contrib_matrix.py."""
from collections import Counter, defaultdict, deque
from importlib import import_module
import io
import json
import os
from pathlib import Path
import sys
import tempfile
from time import perf_counter
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tests/scenarios'), str(ROOT / 'tools'), str(ROOT)]
from contrib import CASES, GAPS, delivery
from say import join_requests, reader_reports, server as say
import open_queue

PRIVATE = {'wording', 'citation', 'passage', 'co-write', 'ai-draft', 'owner', 'assisted-access'}


class Matrix(unittest.TestCase):
    def private_paper(self, home):
        import pw_collab_journey as journey
        self.enterContext(patch.dict(os.environ))
        # The editor caches configuration on import. Rebind it for subsequent fixtures too.
        if 'server' in sys.modules:
            import server
            self.enterContext(patch.object(server.auth, 'USERS', home / 'users.json'))
            self.enterContext(patch.object(server.privacy_scan, 'LISTS', [home / 'words']))
        return journey.Fixture(home)

    def test_scenarios(self):
        self.assertEqual(len(CASES), 33)
        self.assertEqual(len(delivery.CHECKS), 19)
        self.assertTrue(set(GAPS).isdisjoint(delivery.CHECKS))
        features = json.loads((ROOT / 'editor/config.json').read_text())['features']
        for key in ('inbox', 'inbox_decisions', 'journeys', 'assistant_drafts', 'paper_reports', 'reader_reports'):
            self.assertIs(features[key], False, key)
        self.assertEqual(set(CASES), set(GAPS) | set(delivery.CHECKS) | PRIVATE)
        for name in CASES:
            with self.subTest(case=name):
                case = import_module('contrib.' + name.replace('-', '_'))
                self.assertTrue(callable(case.run))
                if name in PRIVATE:
                    if name in delivery.CHECKS:
                        delivery.verify(name)
                else:
                    ctx = SimpleNamespace(gaps=[])
                    with patch.object(delivery, 'verify', wraps=delivery.verify) as check:
                        case.run(ctx)
                        if name in delivery.CHECKS:
                            check.assert_called_once_with(name)
                    expected = [GAPS[name]] if name in GAPS else []
                    self.assertEqual([gap.split(' · ')[0] for gap in ctx.gaps], expected)

    def test_closed_open_writing_does_not_queue(self):
        with tempfile.TemporaryDirectory() as work:
            pending = Path(work) / 'pending.jsonl'
            with patch.multiple(say, SITE='live', CHIPIN=str(ROOT / 'site/chipin.yml'),
                                PENDING=str(pending), HITS=defaultdict(deque)):
                for kind in sorted(say.OPEN_KINDS):
                    body = json.dumps(dict(project='open', part='new', kind=kind, text='Example')).encode()
                    raw = (f'POST /say HTTP/1.0\r\nHost: fixture.invalid\r\n'
                           f'Content-Length: {len(body)}\r\n\r\n').encode()
                    handler = say.H.__new__(say.H)
                    handler.rfile, handler.wfile = io.BytesIO(raw + body), io.BytesIO()
                    handler.client_address = (kind + '.invalid', 0)
                    handler.handle_one_request()
                    self.assertEqual(handler.wfile.getvalue().split()[1], b'403', kind)
                self.assertFalse(pending.exists())
        self.assertFalse({'problem', 'reason', 'metoo', 'report'} & open_queue.APPROVABLE)
        self.assertTrue({'proposal', 'idea'} <= open_queue.APPROVABLE)

    @unittest.skipUnless((ROOT/'tests/pw_collab_journey.py').exists(), 'requires SCENARIOS-01 fixture')
    def test_inbox_workload(self):
        # Four private fixture stores, no inferences about UI latency or a human decision.
        with tempfile.TemporaryDirectory() as work:
            home = Path(work)
            f = self.private_paper(home)
            pending = home / 'pending.jsonl'
            joins = join_requests.Inbox(pending)
            reports = reader_reports.Queue(home / 'reports', b'x' * 32, lambda _: False, enabled=True)
            changes = f.store.threads.legacy(f.fid)
            changes.parent.mkdir(parents=True, exist_ok=True)
            with changes.open('w') as stream, patch.object(say, 'PENDING', str(pending)):
                for i in range(100):
                    values = join_requests.validate(dict(kind='join', pen='Finch', area='Methods',
                                                         text=f'Offer {i}', track='paper'))
                    self.assertTrue(joins.submit(*values))
                    self.assertTrue(say.store(dict(project='open', kind='idea', part='new',
                                                    id=f'idea{i}', text=f'Idea {i}')))
                    # Spread visits over two minutes. Fourteen repeat the very same typo.
                    with patch.object(reader_reports.time, 'time', return_value=1700000000 + 2*i):
                        reports.submit(f'visitor {i}', slug=reader_reports.PAPER, lang='en', version=1,
                                       anchor=f'p-study-{1 if i < 16 else i}', problem='Number' if i == 15 else 'Typo',
                                       evidence='page 5' if i == 14 else 'page 4')
                    item = dict(kind='change', id=f'change{i}', uid='reader', author='Dana',
                                status='open', summary=f'Edit {i}', suggestions=[], claims=[])
                    stream.write(json.dumps(item) + '\n')
            start = perf_counter()
            # Use the same filter as open_queue.list without its side effect of marking items seen.
            ideas = [json.loads(line) for line in pending.read_text().splitlines()]
            offers, edits, errors = joins.listing(), f.store.thread_list(f.fid), reports.waiting()
            self.assertEqual([len(rows) for rows in (offers, edits, errors, ideas)], [100] * 4)
            self.assertTrue(all(i['project'] == 'open' for i in ideas))
            keys = ('slug', 'lang', 'version', 'anchor', 'problem', 'evidence')
            counts = Counter(tuple(body[k] for k in keys) for _, body in errors)
            self.assertEqual(counts.most_common(1)[0][1], 14)
            self.assertEqual(sum(map(len, (offers, edits, ideas, counts))), 387)
            self.assertEqual(len(reports.waiting()), 100)
            print(f'Fixture read and grouping only, 400 submissions in {1000*(perf_counter()-start):.1f} ms')

    @unittest.skipUnless((ROOT/'tests/pw_collab_journey.py').exists(), 'requires SCENARIOS-01 fixture')
    def test_invited_citation_and_disclosure(self):
        import pw_collab_journey as journey
        with tempfile.TemporaryDirectory() as work:
            f = self.private_paper(Path(work))
            import server
            import proposals
            s = f.store
            reviewer = dict(id='reader', role='reviewer', name='Dana Reviewer', roots=[journey.LABEL])
            owner = dict(id='owner', role='author', name='Ola Owner', roots=['*'])
            copy = s.copy_start(reviewer)
            doc = s.read(copy['start'], user=reviewer)
            text = doc['text'].replace('Water flows', 'River observations (p. 4). Water flows')
            s.save(copy['start'], text, doc['version'], None, reviewer)
            status = s.copy_status(reviewer, copy['copy'])
            claim = dict(statement='Water flows', evidence='source', paragraphs=status['outstanding'])
            form = dict(copy=copy['copy'], fingerprint=status['fingerprint'], claims=[claim],
                        summary='Add the citation', ai=True, ai_model='Example Model')
            with self.assertRaises(proposals.Refused):
                proposals.check_form(form, status['outstanding'], lambda _: False)
            claim['source'] = 'River observations, page 4'
            sent = s.send_change(reviewer, form)
            self.assertNotIn('River observations', f.render())
            row, = [t for t in s.thread_list(f.fid) if t.get('change') == sent['id']]
            self.assertEqual(row['ai_model'], 'Example Model')
            decision = dict(status='accepted', tids=[row['id']])
            with self.assertRaises(server.Api) as denied:
                s.change_decide(f.fid, reviewer, decision)
            self.assertEqual(denied.exception.code, 403)
            s.change_decide(f.fid, owner, decision)
            result = s.copy_status(reviewer, copy['copy'])['request']
            self.assertEqual(result['paragraphs'][0]['state'], 'accepted')
            self.assertIn('River observations (p. 4)', f.render())
            self.assertNotIn('Example Model', f.render())
            message = f.git('log', '-1', '--format=%B', '--grep=^Change: accept$')
            for expected in ('AI-help: yes (Example Model)', 'Suggested-by: Dana Reviewer', 'Made-by: person'):
                self.assertIn(expected, message)
            optional = proposals.check_form(dict(summary='Draft', wording_only=True, ai=True), [], lambda _: False)
            self.assertEqual(optional['ai_model'], '', 'Human disclosure allows an unspecified model')


if __name__ == '__main__':
    unittest.main()
