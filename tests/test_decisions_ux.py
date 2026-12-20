"""Offline checks for the decisions reader. Run with Node on PATH."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import api


class Decisions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        graph = yaml.safe_load((ROOT / 'site/map/graph.yml').read_text())
        data = []
        for kind, source in [('records', api.parse_records((ROOT / 'site/decisions.md').read_text())), ('explorations', api.parse_explorations((ROOT / 'site/explorations.md').read_text()))]:
            rows = []
            for item in graph[kind]:
                key = item['scope'] + '/' + item['id']
                rows.append({**item, **source[key], 'id': key, 'letter': item['id'][0]})
            data.append(rows)
        result = subprocess.run(['node', '--input-type=module', '-e', """
            import fs from 'node:fs';
            import assert from 'node:assert/strict';
            import { notes } from './reader/src/lib/decision-notes.mjs';
            import { timeline, publicBlocks } from './reader/src/lib/decision-list.mjs';
            const original = [{type:'link', url:'#d-042', children:[
              {type:'text',value:'D-042 /home/example/file'}]}];
            const clean = publicBlocks(original, new Map([['osos/D-042','Paper']]), {});
            assert.equal(clean[0].url, '#d-042');
            assert.equal(clean[0].children[0].value, 'Paper source file');
            assert.ok(original[0].children[0].value.includes('D-042'));
            const rows = timeline(...JSON.parse(fs.readFileSync(0,'utf8')),
              {notes, author:'person', unknown:'unknown', pending:'pending', request:'request'});
            console.log(JSON.stringify(rows));
        """], cwd=ROOT, input=json.dumps(data), text=True, stdout=subprocess.PIPE, check=True)
        cls.rows = json.loads(result.stdout)
        cls.decisions = [r for r in cls.rows if r['letter'] == 'D']

    def test_order_and_display(self):
        dates = [r['date'] for r in self.rows]
        self.assertEqual(dates, sorted(dates, reverse=True))
        self.assertEqual(set(r['letter'] for r in self.rows), set('QIPDE'))
        for r in self.rows:
            self.assertTrue(r['date'])
            for field in ('title', 'reason', 'change', 'summary'):
                self.assertNotRegex(r[field], r'\b[A-Z]-\d{3}|/(home|tmp|var)/', r['id'])
            if r['letter'] == 'E':
                self.assertIn('(' + r['anchor'] + ')=', (ROOT / 'site/explorations.md').read_text())

    def test_sources(self):
        revisions = {}
        self.assertGreaterEqual(len(self.decisions), 42)
        for r in self.decisions:
            self.assertTrue(r['change'] and r['reason'] and r['who'])
            self.assertEqual(r['status'] == 'proposed', r['who'] == 'pending', r['id'])
            sha = r['revision']
            self.assertRegex(sha, '^[0-9a-f]{40}$')
            if sha not in revisions:
                revisions[sha] = subprocess.check_output(
                    ['git', 'show', sha + ':site/decisions.md'], cwd=ROOT, text=True)
            self.assertIn('### ' + r['id'].split('/')[1] + ' ·', revisions[sha])
        who = {r['id']: r['who'] for r in self.decisions}
        self.assertEqual(who['osos/D-042'], 'person')
        self.assertEqual(who['osos/D-001'], 'unknown')
        self.assertEqual(who['osos/D-038'], 'pending')

    def test_browser_handlers(self):
        page = (ROOT / 'reader/src/pages/[lang]/decisions/index.astro').read_text()
        script = page.split('    (function () {', 1)[1].split('</script>')[0]
        subprocess.run(['node', '-'], cwd=ROOT, check=True, text=True, input="""
          const assert = require('node:assert/strict');
          const window = {addEventListener(){}}, location = new URL('https://example.test/en/decisions/?area=technical&kind=D');
          const history = {replaceState(a,b,url){location.href=new URL(url,location).href}};
          const anchorMap={}, nTotal=2, shownTpl='{n}/{m}', fa=false;
          const controls = {}, fixture = ['technical','general'].map(aud =>
            ({dataset:{kind:'D',aud},textContent:'Why Preserve a revision'}));
          const document = {
            getElementById(i){return i==='ixt'?null:controls[i]??={value:'',addEventListener(k,f){this[k]=f}, focus(){this.focused=true}}},
            querySelectorAll(s){return s==='.ixrow'?fixture:[]}
          };
          (function () {
        """ + script + """
          assert.deepEqual(fixture.map(r=>r.hidden),[false,true]);
          controls.ixq.value='revision preserve'; controls.ixq.input();
          assert.equal(controls.ixn.textContent,'1/2');
          controls.ixq.value='missing'; controls.ixq.input();
          assert.equal(controls.ixnone.hidden,false);
          controls.ixclear.click();
          assert.equal(controls.ixn.textContent,'2/2');
          assert.equal(location.search,'');
          assert.ok(controls.ixq.focused);
        """)


if __name__ == '__main__':
    unittest.main()
