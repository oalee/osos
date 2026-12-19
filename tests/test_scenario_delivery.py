"""Offline contribution requests, inbox decisions and receipt outcomes."""
from collections import defaultdict, deque
from contextlib import nullcontext
import json
import os
from types import SimpleNamespace
import unittest
from unittest.mock import mock_open, patch
from urllib.parse import urlencode

from bs4 import BeautifulSoup
import test_cjp1 as base
from say import evidence, journeys, notes, note_form, receipts, server, status_page
from say_fixture import request


class Delivery(unittest.TestCase):
    def setUp(self):
        f = self.inbox = base.Inbox()
        self.addCleanup(f.doCleanups)
        f.setUp()
        self.enterContext(patch.multiple(server, PENDING='/fixture/pending', SITE='preview',
                                         HITS=defaultdict(deque), PEN_DAY={}, HOUR=deque()))
        self.enterContext(patch.object(server, 'limited', return_value=False))
        self.enterContext(patch.object(server, 'paused_until', return_value=''))
        self.settings = dict(answer_days=7, journeys=True, receipt_withdraw=True, note_kinds={'preview': []})
        self.enterContext(patch.object(notes, 'settings', return_value=self.settings))
        editor = SimpleNamespace(read_text=lambda: '{"features":{"reader_reports":true,"journeys":true}}')
        self.enterContext(patch.object(notes, 'EDITOR', editor))
        self.enterContext(patch.dict(os.environ, OSOS_NOTE_PUBLIC='/fixture'))

    def decide(self, code, action, **kwargs):
        key = receipts.digest(code)
        row, = self.inbox.rows
        self.assertEqual(row['receipt_hash'], key)
        self.assertNotIn(code, json.dumps(row))
        self.inbox.send(action, **kwargs)
        self.assertNotIn(key, self.inbox.answers)
        self.inbox.flush()
        result = receipts.lookup(server.PENDING, code)
        self.assertEqual(result['outcome']['kind'], row['kind'])
        self.assertEqual(result['state'], {'publish':'accepted', 'accept':'accepted',
                         'return':'returned'}.get(action, 'answered'))
        return status_page.page('en', 7, result)

    def send_open(self, kind, part, **fields):
        rows = self.inbox.rows
        settings = f'open_writing: {{preview: [{kind}], live: []}}'
        self.enterContext(patch.object(server, 'open', mock_open(read_data=settings), create=True))
        self.enterContext(patch.object(server, 'waiting_of', side_effect=lambda pen:
                                      [r for r in rows if r['pen'] == pen]))
        def store(row):
            rows.append(row)
            return True

        self.enterContext(patch.object(server, 'store', side_effect=store))
        body = dict(project='open', kind=kind, part=part, **fields)
        status, response = request('/say', json.dumps(body).encode())
        self.assertEqual(status, 200, response)
        reply = json.loads(response)
        row, = rows
        self.assertEqual((row['kind'], row['part'], row['id']), (kind, part, reply['id']))
        if kind == 'metoo':
            body['pen'] = reply['pen']
            self.assertTrue(json.loads(request('/say', json.dumps(body).encode())[1])['duplicate'])
            self.assertEqual(len(rows), 1)
        return reply['receipt']

    def test_problem(self):
        code = self.send_open('problem', 'new', title='Unrepeatable results')
        self.decide(code, 'publish')
        self.assertIn('Unrepeatable results', self.inbox.draft.files['contributions.yml'])

    def test_idea(self):
        code = self.send_open('idea', 'open/problem', title='Share the dataset')
        self.decide(code, 'publish')
        self.assertIn('Share the dataset', self.inbox.draft.files['contributions.yml'])

    def test_decision(self):
        code = self.send_open('reason', 'open/change', side='against', text='Too costly')
        self.decide(code, 'publish')
        self.assertIn('Too costly', self.inbox.draft.files['contributions.yml'])

    def test_me_too(self):
        code = self.send_open('metoo', 'open/problem')
        self.decide(code, 'publish')
        self.assertIn('metoo', self.inbox.draft.files['contributions.yml'])

    def test_moderate(self):
        self.inbox.draft.files['contributions.yml'] = 'comments: [{id: comment, text: Spam}]'
        code = self.send_open('report', 'open/comment', code='advertisement')
        self.assertEqual(base.review.present(self.inbox.store, base.MAINT)['total'], 0)
        self.assertIn('Removed', self.decide(code, 'removed'))
        self.assertNotIn('Spam', self.inbox.draft.files['contributions.yml'])

    def test_project(self):
        code = self.send_open('proposal', 'open/idea', title='Repeat the study',
                              want='Share results', deliverables=[dict(title='Data table')])
        row, = self.inbox.rows
        self.assertEqual(row['deliverables'][0]['title'], 'Data table')
        self.assertIn('Add a deadline', self.decide(code, 'return', note='Add a deadline'))

    def note(self, kind, place, lang='en', **fields):
        self.settings['note_kinds']['preview'].append(kind)
        self.enterContext(patch.object(notes, 'locked', side_effect=lambda *a: nullcontext(self.inbox.rows)))
        self.enterContext(patch.object(notes, 'persist', side_effect=lambda path, rows, row, prior: rows.append(row)))
        self.enterContext(patch.object(note_form, 'Reading', return_value=SimpleNamespace(
            parts={place.partition('#')[2]: 'The estimate is twelve.'})))
        data = dict(do=kind, lang=lang, on=place)
        self.assertEqual(request('/say?note&' + urlencode(data))[0], 200)
        status, response = request('/say?note', urlencode(data | fields).encode(),
                                   content_type='application/x-www-form-urlencoded')
        self.assertEqual(status, 201)
        code = BeautifulSoup(response, 'html.parser').select_one('#code')['value']
        if kind != 'check' or fields['verdict'] != 'yes':
            self.assertEqual(self.inbox.rows[0]['target'], place)
        return code

    def test_design(self):
        code = self.note('fault', '/en/contribute/', text='The menu overlaps at 320 pixels')
        self.assertIn('Try the new layout', self.decide(code, 'accept', note='Try the new layout'))

    def test_report(self):
        code = self.note('error', notes.PAPER + '#p-one', text='Missing source on this estimate')
        self.assertIn('Citation added', self.decide(code, 'accept', note='Citation added'))

    def test_ask_fa(self):
        code = self.note('ask', '/fa/questions/', lang='fa', text='Which year?')
        self.assertIn('Study year 2020', self.decide(code, 'answer', note='Study year 2020'))

    def test_claim_check(self):
        place, claim = next(evidence.claims())
        code = self.note('check', place, verdict='no', text='The year is missing')
        row, = self.inbox.rows
        self.assertEqual((row['kind'], row['quote']), ('error', claim['quote']))
        self.assertIn('Year corrected', self.decide(code, 'accept', note='Year corrected'))

    def test_verified(self):
        place, _ = next(evidence.claims())
        code = self.note('check', place, verdict='yes', text='')
        self.assertFalse(self.inbox.rows)
        row = journeys.check_result(self.inbox.book, receipts.digest(code))
        self.assertEqual(row['outcome']['note'], 'Checks in agreement · 1')

    def test_unclear(self):
        # The one-tap form joins an existing report. A first report needs words.
        place = '/en/faq/#p-one'
        self.note('unclear', place, text='Which estimate?')
        params = dict(do='unclear', on=place)
        status, page = request('/say?note&' + urlencode(params))
        self.assertEqual(status, 200)
        doc = BeautifulSoup(page, 'html.parser')
        button = doc.select_one('button[name=metoo][value=yes]')
        data = {field['name']:field['value'] for field in button.parent.select('[name]')}
        status, response = request('/say?note', urlencode(data).encode(),
                                   content_type='application/x-www-form-urlencoded')
        self.assertEqual(status, 201)
        code = BeautifulSoup(response, 'html.parser').select_one('#code')['value']
        first, second = self.inbox.rows
        self.assertTrue(second['metoo'])
        self.assertEqual(first['group'], second['group'])
        self.inbox.send('return', note='Which sentence?')
        self.inbox.flush()
        self.assertEqual(len(self.inbox.answers), 2)
        self.assertEqual(self.inbox.answers[receipts.digest(code)]['state'], 'returned')

    def test_owner(self):
        f = self.inbox
        f.add('fault', part='/en/contribute/', lang='en')
        f.add('problem', project='open', part='new', title='Broken data')
        self.assertEqual(base.review.present(f.store, base.AUTHOR)['total'], 2)
        self.assertEqual(base.review.present(f.store, base.MAINT)['total'], 0)
        f.send('decline', reason='advertisement', indices=[0])
        f.flush()
        self.assertEqual(len(f.answers), 1)
        self.assertEqual(base.review.present(f.store, base.AUTHOR)['total'], 1)


if __name__ == '__main__':
    unittest.main()
