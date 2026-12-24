"""Offline WRITER-01 checks. Run with python3 -B tests/test_writer01.py and Node on PATH."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import paper_workspace

NODE = os.environ.get("NODE") or shutil.which("node")


class Writer(unittest.TestCase):
    def test_build(self):
        with tempfile.TemporaryDirectory() as work:
            dist = Path(work)
            (dist / "en/_app").mkdir(parents=True)
            (dist / "api").mkdir()
            (dist / "api/papers.json").write_text('{"papers": {}}')
            paper_workspace.main(dist)
            script = dist / "en/_app/paper-bar.js"
            words = json.loads((ROOT / "editor/writer.yml").read_text())
            self.assertIn(json.dumps(words), script.read_text())
            self.assertNotIn("/*WRITER_WORDS*/", script.read_text())
            if NODE:
                subprocess.run([NODE, "--check", script], check=True)
                subprocess.run([NODE, "--input-type=module", "-", script], check=True, text=True, input="""
import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
const source = fs.readFileSync(process.argv[2], 'utf8');
async function link(slug, grant, guide) {
  function node() {
    return {dataset:{}, children:[], setAttribute(){}, append(...xs){ this.children.push(...xs); },
      appendChild(x){this.append(x);}, getAttribute(k){return k === 'data-paper' ? slug : null;}};
  }
  const p = Object.assign(node(), {id:'p-method-1', textContent:'The first & second.'});
  const bar = node();
  bar.querySelector = s => guide && s === '.rp-contribute' ? {getAttribute:()=>guide} : null;
  const document = {getElementById:()=>bar, documentElement:{lang:'en'}, createElement:node,
    createTextNode:x=>x, querySelectorAll:s=>s.startsWith('#reading p[') ? [p] : []};
  const me = {role:'reviewer', roots:['*'], proposals:grant};
  const fetch = async path => ({ok:true, json:async()=>path.includes('activity') ?
    {propose_url:'/edit/#Paper&go=propose'} : me});
  vm.runInNewContext(source, {document, window:{}, fetch, URLSearchParams});
  await new Promise(resolve=>setImmediate(resolve));
  return p.children[0]?.children[1]?.href;
}
const grant = {kind:'paper', slug:'study'};
const href = await link('study', grant);
assert.ok(href.startsWith('/edit/#suggest=study&anchor=p-method-1'));
assert.equal(new URLSearchParams(href.split('#')[1]).get('quote'), 'The first & second.');
assert.equal(await link('other', grant), '/en/contribute/?do=wording&on=%2Fen%2Fpapers%2Fother%2F%23p-method-1');
assert.equal(await link('study', null), '/en/contribute/?do=wording&on=%2Fen%2Fpapers%2Fstudy%2F%23p-method-1');
const civic = '/en/contribute/?paper=open-science-civic-tech#paper';
// The civic reader already has native paragraph actions. Never duplicate them.
assert.equal(await link('open-science-civic-tech', null, civic), undefined);
assert.equal(await link('wlf-propaganda', {...grant, slug:'wlf-propaganda'}, civic), undefined);
""")

    @unittest.skipUnless(NODE, "Node required for browser module")
    def test_mapping(self):
        subprocess.run([NODE, "--input-type=module", "--check"], check=True,
                       input=(ROOT / "editor/src/main.js").read_bytes())
        subprocess.run([NODE, "--input-type=module"], cwd=ROOT, check=True, text=True, input="""
import assert from 'node:assert/strict';
import { matchParagraph as find } from './editor/src/anchor.mjs';
const p = textContent => ({ tagName: 'P', textContent });
const h = textContent => ({ tagName: 'H2', textContent });
const quote = 'All public records should be available for inspection by anyone.';
const target = p(quote), other = p('Other text.');
assert.equal(find([other, h('2. Method'), target], 'p-2-1', quote), target);
assert.equal(find([h('Findings'), other, target], 'p-results-2', quote), target);
assert.equal(find([h('Results'), other, target], 'p-results-1', quote), target);
assert.equal(find([h('New heading'), other, target], 'p-results-1', quote.replace('public', 'published')), target);
assert.equal(find([h('Results'), other], 'p-results-1', quote), null);
assert.equal(find([target, p(quote)], 'p-results-2', quote), null);
assert.equal(find([other], 'p-intro-1', ''), null);
assert.equal(find([target, h('A section'), {tagName:'H3'}, p(quote)], 'p-intro-1', quote), target);
""")


if __name__ == "__main__":
    unittest.main()
