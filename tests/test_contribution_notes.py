"""CJ-04. Real HTTP parsing, synthetic scanner and files, no sockets or services."""
from collections import defaultdict, deque
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import urlencode

from bs4 import BeautifulSoup
from say_fixture import request, server
from say import notes, receipts, status_page
from tools import privacy_scan

PLACE = notes.PAPER + '#p-method-1'
FORM = 'application/x-www-form-urlencoded'


def post(data, path='/say?note', **kwargs):
    return request(path, urlencode(data).encode(), content_type=FORM, **kwargs)


def html(response):
    return BeautifulSoup(response.decode(), 'html.parser')


class Notes(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        home = self.home = Path(work.name)
        self.pending = home / 'pending.jsonl'
        self.config = home / 'settings'
        self.config.write_text('note_kinds: {preview: [error, wording, source, unclear, fault, preference], live: []}\n'
                               'receipt_withdraw: true\nanswer_days: 13\n')
        editor = home / 'features.json'
        editor.write_text('{"features":{"reader_reports":true}}')
        self.enterContext(patch.object(notes, 'EDITOR', editor))
        words = home / 'fixture'
        words.write_text('hidden word\n')
        self.enterContext(patch.object(privacy_scan, 'LISTS', [words]))
        self.enterContext(patch.multiple(server, PENDING=str(self.pending), SITE='preview',
                                         CHIPIN=str(self.config), HITS=defaultdict(deque)))
        self.enterContext(patch.dict(os.environ, OSOS_NOTE_PUBLIC=str(home/'public')))
        for route in [notes.PAPER, '/fa/questions/a/']:
            file = home/'public'/route.strip('/')/'index.html'
            file.parent.mkdir(parents=True)
            file.write_text('<h1>Title</h1><p id="p-method-1">First &amp; <em>second</em></p>')
        self.data = dict(lang='en', do='error', on=PLACE, text='Two words')

    def get(self, kind='error', place=PLACE, lang='en'):
        status, response = request('/say?note&' + urlencode(dict(lang=lang, do=kind, on=place)))
        self.assertEqual(status, 200, response)
        self.assertLess(len(response), 200000)
        return html(response)

    def send(self, data):
        status, response = post(data)
        self.assertEqual(status, 201, response)
        doc = html(response)
        self.assertFalse(doc.select('[checked]'))
        return doc.select_one('#code')['value']

    def rows(self):
        return list(map(json.loads, self.pending.read_text().splitlines()))

    def test_plain_form_receipt_and_undo(self):
        self.assertIn('Title', self.get(place='').text)
        self.assertIn('First & second', self.get(place=notes.PAPER).text)
        page = self.get()
        self.assertEqual(page.blockquote.text, 'First & second')
        self.assertFalse(page.select('script, [onsubmit]'))
        self.assertIn('13 days', page.text)
        self.assertEqual(page.textarea['maxlength'], '2000')
        form = page.form
        self.assertEqual((form['method'],form['action']), ('post','/say?note'))
        data = {x['name']: x.get('value','') for x in form.select('input[name]:not([type=radio],[type=checkbox]),input[checked]')}
        self.assertEqual(data['credit'], 'reader')
        code = self.send(dict(data,text='a'*2000, ai='yes', model='Model 2.5', source='https://doi.org/10.12/abc'))
        self.assertRegex(code, r'^[A-Z2-9]{4}(-[A-Z2-9]{4}){2}$')
        self.assertEqual(self.pending.stat().st_mode & 0o777, 0o600)
        self.assertNotIn('.git', str(self.pending))
        row, = self.rows()
        self.assertEqual(row['target'], PLACE)
        self.assertEqual(row['ai_model'], 'Model 2.5')
        self.assertEqual(row['credit'], '')
        self.assertEqual(row['receipt_hash'], receipts.digest(code))
        self.assertTrue(row['private'])
        self.assertRegex(row['time'], r'^\d{4}-\d\d-\d\d$')
        for file in self.home.rglob('*'):
            if file.is_file():
                self.assertNotIn(b'203.0.113.5', file.read_bytes())
                self.assertNotIn(code.encode(), file.read_bytes())
        def status(action):
            return html(post(dict(code=code, lang='en', action=action), '/say?status')[1])
        self.assertTrue(status('confirm').select_one('[value=withdraw]'))
        self.assertIn(status_page.words()['en']['status']['withdrawn'],status('withdraw').text)
        self.assertEqual(self.rows(), [])
        self.assertIn(status_page.words()['en']['status']['unknown'],status('show').text)

    def test_group_and_metoo(self):
        self.assertEqual(post(dict(lang='en', do='error', on=PLACE, metoo='yes'))[0],400)
        first = self.send(self.data)
        form = self.get().form
        self.assertEqual(form.button.text, 'I saw this too')
        self.assertIn('One person',form.p.text)
        self.send({x['name']:x['value'] for x in form.select('[name]')})
        with ThreadPoolExecutor(4) as pool:
            codes = list(pool.map(self.send, [self.data]*5))
        rows = self.rows()
        self.assertTrue(rows[1]['metoo'])
        self.assertEqual(len({r['group'] for r in rows}),1)
        self.assertEqual(len({r['receipt_hash'] for r in rows}),7)
        receipts.lookup(self.pending,first,undo=True,can_withdraw=True)
        self.assertEqual(receipts.lookup(self.pending,codes[0])['state'],'sent')
        self.assertEqual(len(self.rows()),6)

    def test_kinds_and_farsi(self):
        for kind in notes.KINDS:
            page = self.get(kind,'/fa/questions/a/','fa')
            self.assertEqual(page.html['dir'],'rtl')
            self.assertIn('شیوهٔ نوشتن',page.select_one('details[open]').text)
            self.assertIn('۱۳ روز',page.text)
            self.send(dict(self.data,lang='fa',do=kind,on='/fa/questions/a/', text='درست نیست', credit='pen', pen='سپید'))
        self.assertEqual([r['kind'] for r in self.rows()],list(notes.KINDS))

    def test_fault_and_rate_limit(self):
        self.send(dict(self.data,do='fault',on='/en/absent/'))
        with patch.object(server,'limited',return_value=True):
            self.assertEqual(post(self.data)[0],429)
        self.assertEqual(len(self.rows()),1)

    def test_reject(self):
        for patch_data in [dict(text='a'*2001),dict(text='a'),dict(ai='yes'),dict(model='X'),
                           dict(text='＠نام'),dict(text='Hidden word'),dict(source='https://x.com/person'),
                           dict(source='@name'),dict(model='@name',ai='yes'),dict(text='look @account'),
                           dict(on='/en/wlf-paper/'),dict(on=PLACE+'9'),dict(on='/en/../secret/'),
                           dict(on='https://other.invalid/en/'),dict(extra='x')]:
            self.assertEqual(post(dict(self.data, **patch_data))[0],400,patch_data.keys())
        self.assertEqual(post(self.data,origin='https://other.invalid')[0],403)
        self.assertFalse(self.pending.exists())

    def test_switch_and_private_storage(self):
        with patch.object(server,'SITE','live'):
            self.assertEqual(post(self.data)[0],403)
        notes.EDITOR.write_text('{"features":{"reader_reports":false}}')
        self.assertEqual(post(self.data)[0],403)
        self.assertFalse(self.pending.exists())
        with self.assertRaises(PermissionError):
            notes.checked(notes.ROOT / 'pending.jsonl')
        with patch.object(privacy_scan,'LISTS',[]), self.assertRaises(PermissionError):
            notes.submit(self.pending,'en','error',PLACE,notes.validate({'text':'test'}))
        self.assertFalse(self.pending.exists())

    def test_no_dashboard_publication(self):
        self.send(self.data)
        cfg = self.home/'dashboard.json'
        cfg.write_text('{"say_pending":"pending.jsonl","messages_dir":"public","projects_dir":"projects"}')
        (self.home/'projects/note').mkdir(parents=True)
        with patch.object(sys, 'argv',['dashboard', str(cfg)]):
            dash = runpy.run_path(str(notes.ROOT/'dashboard/server.py'))
        self.assertFalse(dash['read_messages_view']())
        with self.assertRaises(dash['BadRequest']):
            dash['message_approve']({'id':self.rows()[0]['id']})
        self.assertFalse((self.home/'public/note.yml').exists())


if __name__ == '__main__':
    unittest.main()
