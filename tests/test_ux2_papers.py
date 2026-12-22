"""Offline reading and private draft regressions. Run python3 -B tests/test_ux2_papers.py."""
from copy import deepcopy
import json
import os
import shutil
import subprocess
import unittest
from unittest.mock import patch

import test_journey_fix as journey
import test_paper_reading as reading
import test_research_ux as research

ROOT = journey.ROOT
NODE = os.environ.get('NODE') or shutil.which('node')


class Public(unittest.TestCase):
    def test_lead_with_and_without_the_separate_study_checkout(self):
        pp = research.pp
        row = dict(lead=True, s=research.STUDY, u='/en/projects/wlf-propaganda/',
                   st='In progress', t='Study', by=None, src=None)
        steps = [dict(id='thesis', title='Legacy heading', state='done'),
                 dict(id='revise', title='Method being revised', state='now'),
                 dict(id='reviewed', title='Reviewed by others', state='next')]
        study = {'journey': {'steps': steps}}

        def card(source):
            with patch.object(pp.study, 'load', return_value=source):
                lead = pp.lead_card([row])
            return research.soup(pp.lead_html(lead, pp.STR['en'], 'en'))

        for source in (None, study):
            doc = card(source)
            self.assertIn('paper under revision', doc.text.lower())
            self.assertEqual(doc.select_one('.done').text, 'Initial study finished')
            self.assertIn('No review recorded for this draft', doc.select_one('.next').text)
            self.assertNotRegex(doc.text, r'(?i)thesis|legacy heading|reviewed by others|study.{0,8}20\d\d')
            self.assertFalse(doc.select('a[href*="/edit/"]'))
        steps[-1]['state'] = 'done'
        self.assertNotIn('No review recorded', card(study).text)

    def test_each_draft_is_a_direct_link_before_the_version_slot(self):
        for numbers in ((), (1, 2)):
            dist = reading.build(numbers=numbers)
            rows = dist.html(reading.INDEX).select('.rp-index > .rp-row')
            self.assertGreaterEqual(len(rows), 3)
            for row in rows:
                draft, = row.select(':scope > a.rp-draft')
                self.assertEqual(draft.text, 'Read draft')
                self.assertEqual(draft['href'], row.h2.a['href'])
                self.assertIn(row.h2.get_text(strip=True), draft['aria-label'])
                self.assertTrue(draft.find_next_sibling(class_='rp-version'))
            page = dist.html(reading.PAPER)
            nav = page.select_one('.rp-work')
            link = nav.select_one('[data-tab=read] + a')
            self.assertEqual(link.text, 'Lay summary')
            self.assertEqual(link['href'], '#s-lay-summary')
            self.assertEqual(page.select_one('#reading ' + link['href']).text, link.text)
            self.assertIn('rp-about', link.find_parent('details')['class'])

    def test_no_missing_summary_anchor(self):
        dist = reading.build(numbers=())
        paper = json.loads((dist / 'api/papers.json').read_text())['papers'][reading.SLUG]
        hub = reading.papers.hub(dist, reading.SLUG, paper, 'en', {}, set(), '<h2 id="s-abstract">Abstract</h2>')
        self.assertNotIn('#s-lay-summary', hub)
        self.assertIn('href="#s-abstract"', hub)


class Versions(unittest.TestCase):
    def test_copy_owner_names_a_version_and_only_a_separate_send_proposes(self):
        f = journey.Member()
        self.addCleanup(f.doCleanups)
        f.setUp()
        f.f.flags.clear()
        f.f.flags.update(open_copies=True, proposal_pages=True, proposal_rounds=True)
        copy = 'Copy by Brook/paper.md'
        draft = f.f.text[copy] = 'A green bird.\n\nAnother small bird.'
        before = deepcopy(f.store.copies)
        body = dict(id=copy, text=draft, force=True, named=True, message='Check the colour')

        def save(person, **changes):
            return person.send('/api/save', dict(body, **changes), prefix='/edit', editor=True)[0]

        with patch.object(f.store, 'flush', return_value={'subject': 'Version: Check the colour'}) as flush:
            self.assertEqual(save(f.owner), 403)
            self.assertEqual(save(f.writer, id=journey.FID), 403)
            self.assertEqual(save(f.writer, message='One\nTwo'), 400)
            with patch.object(journey.contributions, 'copy_budget',
                              side_effect=journey.proposals.Refused('Limit', 429)):
                self.assertEqual(save(f.writer), 429)
            flush.assert_not_called()
            self.assertEqual(save(f.writer), 200)
            flush.assert_called_once_with(copy, f.f.uid, named=body['message'])
        self.assertEqual(f.store.copies, before)
        self.assertEqual(f.f.text[journey.FID], journey.BASE)
        self.assertEqual(f.writer.send(journey.PAGE)[0], 404)
        self.assertTrue(f.submit('green')['held'])

    @unittest.skipUnless(NODE, 'Node needed for editor events')
    def test_version_action(self):
        shell = reading.parse((ROOT / 'editor/static/index.html').read_text())
        self.assertEqual(shell.select_one('#btn-version').text, 'Name this version')
        subprocess.run([NODE, 'tests/ux2_papers.mjs'], cwd=ROOT, check=True)


if __name__ == '__main__':
    unittest.main()
