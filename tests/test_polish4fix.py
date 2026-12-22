"""Offline copy shortcut regression. Run python3 -B tests/test_polish4fix.py."""
import os
from pathlib import Path
import shutil
import subprocess
import unittest

NODE = os.getenv("NODE") or shutil.which("node")


class ReadingStrip(unittest.TestCase):
    @unittest.skipUnless(NODE, "requires Node")
    def test_static_and_runtime_shortcuts(self):
        subprocess.run([NODE, "--input-type=module", "-"], check=True, text=True,
                       cwd=Path(__file__).resolve().parents[1], input="""
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
const source = readFileSync('shell/paper-bar.js', 'utf8');
for (const built of [false, true]) {
  const element = () => ({dataset:{}, setAttribute(){}, append(){}, appendChild(){}});
  const copy = () => ({dataset:{copy:''}, textContent:'Make your copy'});
  let entry = built && copy();
  const links = built ? [copy()] : [];
  const paragraph = {dataset:{copy:'p-one'}, textContent:'Change this paragraph'};
  const strip = {querySelector:()=>links[0], append:a=>links.push(a)};
  const bar = {...element(), getAttribute:k=>k==='data-paper'?'first':null,
    querySelector:()=>entry, prepend:a=>entry=a};
  const document = {documentElement:{lang:'en'}, createElement:element,
    getElementById:()=>bar, querySelector:s=>s==='.read-strip'?strip:null,
    querySelectorAll:s=>s==='a[data-copy]'?[entry, paragraph, ...links]:[]};
  const me = {account:true, features:{open_copies:true}, proposals:{slug:'first', copy:built}};
  const fetch = async path=>({ok:true, json:async()=>path.startsWith('/edit/')?me:
    {propose_url:'/edit/#paper=first'}});
  vm.runInNewContext(source, {document, fetch, window:{}, URLSearchParams});
  await new Promise(setImmediate);
  assert.equal(links.length, 1);
  assert.notEqual(links[0], entry);
  assert.equal(entry.href, '/edit/#fork=first&lang=en&anchor=');
  assert.equal(entry.textContent, built?'Go to my copy':'Make your copy');
  assert.equal(links[0].href, entry.href);
  assert.equal(links[0].textContent, entry.textContent);
  assert.equal(paragraph.href, entry.href+'p-one');
  assert.equal(paragraph.textContent, 'Change this paragraph');
}
""")


if __name__ == "__main__":
    unittest.main()
