"""Offline release, reader, Contribute and account fixtures. No listeners or files."""
import json
import os
import shutil
import subprocess
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

import yaml

import test_paper_reading as reading
import test_journey_fix as journey
import contribute_page
import first_contributions as first
import first_tasks
from first_contributions import PAPER, ROOT, SLUG

GUIDE = '/en/contribute/'
ENDPOINT = '/api/first-contributions'
SOURCE = (ROOT / first.paper_versions.source_path(SLUG)).read_text()
# Removing or reordering suggestions in the author's file must not break fixtures.
with patch.object(first.paper_versions, 'manuscript_at', return_value=SOURCE):
    LISTING = first.generate(2)
FIXTURE = SimpleNamespace(read_text=lambda: yaml.safe_dump(LISTING))
NODE = os.getenv('NODE') or shutil.which('node')


def build(history=None):
    dist = reading.build()
    reader = first.papers.path(dist, PAPER)
    reader.write_text(first.paper_workspace.copy_links(reader.read_text(), SLUG, 'en'))
    if history:
        (reader.parent / 'history.json').write_text(json.dumps(history))
    guide = contribute_page.page(first.papers.CONTRIBUTE, 'en', 7, True, True)
    first.papers.path(dist, GUIDE).write_text(guide)
    with patch.dict(os.environ, OSOS_SIGNUP='open'), patch.object(first, 'LIST', FIXTURE):
        first.build(dist)
    return dist


class Suggestions(unittest.TestCase):
    def test_release_pin_distinct_targets_and_ambiguous_match(self):
        config = json.loads((ROOT / 'editor/config.json').read_text())
        version = first.release(config)
        listing = yaml.safe_load(first.LIST.read_text())
        self.assertEqual(listing['version'], version)
        self.assertLessEqual(len(listing['items']), first_tasks.LIMIT)
        self.assertEqual(len(first_tasks.candidates(SOURCE, listing)), len(listing['items']))
        with patch.object(first.paper_versions, 'manuscript_at', return_value=SOURCE) as at:
            generated = first.generate(version)
            at.assert_called_once_with(SLUG, f'refs/tags/paper/{SLUG}/v{version}')
        self.assertEqual({i['kind'] for i in generated['items']}, {'clarity', 'terms', 'typo', 'source'})
        self.assertEqual(len(first_tasks.candidates(SOURCE, generated)), len(generated['items']))
        with patch.object(first.paper_versions, 'manuscript_at', return_value=SOURCE + '\n\n' + SOURCE):
            self.assertFalse(first.generate(version)['items'])
        config['features']['open_copies'] = False
        self.assertIsNone(first.release(config))

    def test_both_pages_link_the_exact_released_paragraph_and_copy(self):
        dist = build()
        reader = dist.html(PAPER)
        for route in (PAPER, GUIDE):
            page = dist.html(route)
            block, = page.select('#first-contributions')
            self.assertEqual(block.summary.text, 'Good first contributions' if route == PAPER
                             else 'Try a small edit to the paper')
            self.assertFalse(block.has_attr('open'))
            self.assertFalse(block.find_parent('details'))
            self.assertEqual((block['lang'], block['dir']), ('en', 'ltr'))
            self.assertEqual(len(block.select('li')), len(LISTING['items']))
            self.assertNotRegex(str(block), r'/home/|/tmp/|[A-Z]+-\d{2,}|[0-9a-f]{20}|wlf')
            for item, li in zip(LISTING['items'], block.select('li'), strict=True):
                hint, action = li.select('a')
                anchor = item['paragraph'].rsplit('-', 1)[0]
                self.assertEqual(hint.text, item['hint'])
                self.assertEqual(hint['href'], ('' if route == PAPER else PAPER) + '#' + anchor)
                self.assertEqual(len(reader.select('#reading p#' + anchor)), 1)
                self.assertEqual(li.small.text, 'suggested by AI, not checked by a person')
                self.assertEqual(action.text, 'Suggest a change')
                self.assertEqual(action['data-copy'], anchor)
                url = urlsplit(action['href'])
                self.assertEqual(url.path, '/account/')
                self.assertEqual(parse_qs(url.query)['next'], [f'/edit/?do=copy&paper={SLUG}&lang=en#{anchor}'])
            self.assertTrue(page.select_one('script[src$="/first-contributions.js"]'))
            self.assertTrue(page.select_one('link[href$="/first-contributions.css"]'))
        self.assertTrue(reader.select_one('#reading + #first-contributions'))
        self.assertTrue(reader.select_one('h1 + .pw-tabs + .rp-review + .rp-hub #paper-summary + #paper-bar .pb-propose'))
        self.assertTrue(reader.select_one('.rp-about:not([open]) #paper-versions .pv-cite'))
        self.assertTrue(reader.select_one('.rp-about .rp-more'))
        self.assertTrue(reader.select_one('#reading > .rp-preface:not([open]) + #s-abstract'))
        for route in ('/en/wlf-paper/', '/en/papers/', PAPER + 'versions/'):
            self.assertFalse(dist.html(route).select('#first-contributions'))
        self.assertFalse(dist.html(GUIDE).select('[data-paper=wlf-propaganda] [data-copy]'))

    def test_accepted_proposal_lineage_suppresses_static_rows_on_both_pages(self):
        anchors = list(first_tasks.candidates(SOURCE, LISTING))
        history = dict(events=[dict(proposals=[]), dict(proposals=[1])],
                       paragraphs={anchors[0]: [[0, 0], [1, 0]], anchors[1]: [[0, 0]]})
        dist = build(history)
        for route in (PAPER, GUIDE):
            rows = dist.html(route).select('#first-contributions [data-copy]')
            self.assertEqual([r['data-copy'] for r in rows], anchors[1:])

    def test_maximum_duplicates_stale_and_recycled_anchors(self):
        text = '\n\n'.join(f'Line {i}' for i in range(16))
        items = [dict(paragraph=r['id']) for r in first.comments.paragraphs(text)]
        listing = dict(items=[items[0], *items])
        self.assertEqual(len(first_tasks.candidates(text, listing)), 12)
        self.assertNotIn('p-intro-1', first_tasks.candidates(text.replace('Line 0', 'New'), listing))
        self.assertNotIn('p-intro-1', first_tasks.candidates(text + '\n\nLine 0', listing))

    def test_author_edits_are_escaped_and_empty_section_disappears(self):
        words = first.papers.CONTRIBUTE['en']['first_contributions']
        def render(rows):
            return first.render(rows, words, reader=False)

        self.assertEqual(render({}), '')
        item = dict(kind='terms', hint='Explain “A & B”.')
        rows = {'p-intro-1': ('Original', item)}
        self.assertIn('A &amp; B', render(rows))
        for value in ('Two\nlines', '/home/example', 'See I-123'):
            item['hint'] = value
            with self.assertRaises(ValueError):
                render(rows)

    @unittest.skipUnless(NODE, 'Node for browser events')
    def test_refresh_removes_only_taken_rows_and_then_the_empty_list(self):
        subprocess.run([NODE, '-'], cwd=ROOT, text=True, check=True, input="""
const assert = require('node:assert/strict');
let refresh, available;
const rows = new Set(['p-1-2','p-1-4']);
const list = {
  querySelectorAll: () => Array.from(rows, key => ({
    querySelector: () => ({hash:'#'+key}), remove: () => rows.delete(key)
  })),
  querySelector: () => rows.size, remove: () => list.gone = true
};
global.document = {getElementById: () => list};
global.window = {addEventListener: (name, fn) => {assert.equal(name,'pageshow'); refresh = fn}};
global.fetch = async (url, opts) => {
  assert.equal(url,'/edit/api/first-contributions');
  assert.equal(opts.credentials,'omit');
  return {ok:true, json:async () => ({available})};
};
require('./shell/first-contributions.js');
(async () => {
  available = ['p-1-4']; await refresh();
  assert.deepEqual([...rows], ['p-1-4']);
  assert.ok(!list.gone);
  available = []; await refresh();
  assert.ok(list.gone);
})();
""")


class Availability(unittest.TestCase):
    def setUp(self):
        f = self.member = journey.Member()
        self.addCleanup(f.doCleanups)
        f.setUp()
        self.enterContext(patch.object(first_tasks, 'LIST', FIXTURE))
        first_tasks.released.cache_clear()
        self.addCleanup(first_tasks.released.cache_clear)
        f.f.flags.clear()
        f.f.flags.update(open_copies=True, proposal_pages=True, proposal_rounds=True)
        f.f.sp.update(slug=SLUG, released_version=2)
        f.f.c.update(slug=SLUG, root_path=str(f.f.sp['path'].parent / 'released' / SLUG))
        f.f.releases[2] = SOURCE
        self.browser = f.f.b
        self.rows = first_tasks.candidates(SOURCE, LISTING)

    def remaining(self):
        code, headers, body = self.browser.send(ENDPOINT, prefix='/edit')
        self.assertEqual(code, 200, body)
        self.assertEqual(headers['Cache-Control'], 'no-store')
        self.assertEqual(list(json.loads(body)), ['available'])
        return json.loads(body)['available']

    def test_first_look_is_private_until_admission(self):
        f = self.member
        before = list(self.rows)
        original = [row[0] for row in self.rows.values()]
        draft = SOURCE.replace(original[1], 'A private suggestion.').replace(original[3], '')
        units = journey.proposals.units(SOURCE, draft, f.store.plain, 'paper.md')
        f.store._copy_units = lambda *a: (units, [('paper.md', SOURCE, draft, 0)])
        data = dict(action='send', copy='Copy by Brook', title='Check the wording', summary='Two edits',
                    wording_only=True, fingerprint=journey.proposals.fingerprint('start', [u['key'] for u in units]))
        self.assertEqual(self.remaining(), before)
        code, _, body = f.writer.send('/api/copy', data, prefix='/edit', editor=True)
        self.assertEqual(code, 200, body)
        self.assertTrue(json.loads(body)['held'])
        self.assertEqual(self.remaining(), before)
        ticket = json.loads(body)['id']
        f.moderate(ticket)
        self.assertEqual(self.remaining(), [before[0], before[2]])
        f.f.db.execute("UPDATE accounts SET test=1 WHERE id=?", (f.f.uid,))
        self.assertEqual(self.remaining(), before)
        f.f.db.execute("UPDATE accounts SET test=0 WHERE id=?", (f.f.uid,))
        for state in ('declined', 'removed', 'returned', 'hidden'):
            f.f.db.execute("UPDATE intake SET state=? WHERE ticket=?", (state, ticket))
            self.assertEqual(self.remaining(), before)

    def test_store_without_intake_table_lists_every_row(self):
        # The live account store predates member intake. That meant no
        # admitted proposals, not a server error.
        f = self.member.f
        f.db.execute("PRAGMA foreign_keys=OFF")
        for table in [r[0] for r in f.db.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND sql LIKE '%REFERENCES intake%'")]:
            f.db.execute(f"DROP TABLE {table}")
        f.db.execute("DROP TABLE intake")
        self.assertEqual(self.remaining(), list(self.rows))

    def test_no_probing_other_papers_or_private_data(self):
        f = self.member.f
        before = [self.member.store.plain(text) for text, _ in self.rows.values()]
        for n, (kind, slug, doc, old) in enumerate([
            ('comment', SLUG, 'paper.md', before[0]), ('proposal', 'other', 'paper.md', before[1]),
            ('proposal', SLUG, 'other.md', before[2]), ('proposal', SLUG, 'paper.md', '')]):
            payload = dict(slug=slug, doc=doc, paragraphs=[dict(before=old, after=before[3], n=1)])
            f.db.execute("INSERT INTO intake(ticket,uid,project,kind,created,first,state,payload) "
                         "VALUES(?,?,'First',?,0,1,'accepted',?)", (str(n), f.uid, kind, json.dumps(payload)))
        self.assertEqual(self.remaining(), list(self.rows))
        self.assertEqual(self.browser.send(ENDPOINT + '?paper=wlf')[0], 404)
        with patch.dict(f.flags, open_copies=False):
            self.assertEqual(self.browser.send(ENDPOINT)[0], 404)
        f.store.blind.add('First')
        self.assertEqual(self.browser.send(ENDPOINT)[0], 404)


if __name__ == '__main__':
    unittest.main()
