"""Offline Rich + Y.Text fixtures. Requires editor dependencies and Playwright Chromium."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
import sys
from types import SimpleNamespace
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
MODULES = Path(os.environ.get("NODE_PATH") or ROOT / "editor/node_modules").resolve()


class Suggestions(unittest.TestCase):
    def test_attribution(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {
            "OSOS_EDITOR_USERS": str(Path(tmp) / "users.json"),
            "OSOS_PRIVACY_LISTS": str(Path(tmp) / "fixture.txt"),
        }), patch.dict(sys.modules, {"privacy_scan": None}):
            sys.path.insert(0, str(ROOT / "editor"))
            import server
            import review
            store = object.__new__(server.Store)
            threads = {}
            store.threads = SimpleNamespace(update=lambda fid, fn, *args: fn(threads))
            store.nm = lambda u, fid: u["name"]
            store.pending = {}
            text = "{~~old~>new~~}{>>sabcd<<} words{++!++}{>>sefgh<<}"
            owners = {"sabcd": "b", "sefgh": "a"}
            for uid, name in [("a", "Cedar"), ("b", "Oak")]:
                store.note_threads("Fixture/page.md", "old words", text, {"id": uid, "name": name}, owners)
            self.assertEqual(threads["sabcd"]["author"], "Oak")
            self.assertEqual(threads["sefgh"]["author"], "Cedar")
            self.assertTrue(all(t["created"] for t in threads.values()))
            self.assertEqual(review.strip(text), "old words")
            self.assertEqual(review.strip(text, accept=True), "new words!")

    def test_transactions(self):
        # tests/ is a sibling of editor/, so esbuild needs its module path explicitly.
        bundle = subprocess.check_output(
            [MODULES / ".bin/esbuild", ROOT / "tests/suggest.mjs", "--bundle",
             "--platform=node", "--loader:.css=empty"],
            env=dict(os.environ, NODE_PATH=str(MODULES)))
        subprocess.run([os.environ.get("NODE", "node")], input=bundle, check=True)

    @unittest.skipUnless(os.environ.get("OSOS_BROWSER_TEST"), "set OSOS_BROWSER_TEST=1 with Playwright")
    def test_rich(self):
        from playwright.sync_api import sync_playwright
        with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
            bundle = Path(tmp) / "fixture.js"
            subprocess.run([MODULES / ".bin/esbuild", "--bundle", "--loader:.css=empty",
                            "--outfile=" + str(bundle)], cwd=ROOT / "editor", check=True, text=True,
                           env=dict(os.environ, NODE_PATH=str(MODULES)), input="""
                import {createRich, collectItems, resolveSuggestion} from './src/rich.js';
                import {paragraphButtons} from './src/suggest.js';
                import * as Y from 'yjs';
                Object.assign(window, {createRich, collectItems, resolveSuggestion, paragraphButtons, Y});
            """)
            browser = pw.chromium.launch()
            page = browser.new_page()
            page.route("**/*", lambda route: route.abort())
            page.add_script_tag(path=bundle)
            page.evaluate(r"""() => {
              const assert = (ok, msg) => { if (!ok) throw Error(msg); };
              const prefix = '---\ntitle: Fixture\n---\n\n# Title\n\n';
              const suffix = '\n\n*   untouched  math $x$\n\n```js\n{++literal++}\n```\n';
              const initial = prefix + 'Old words here.\n\nNext paragraph.' + suffix;
              function make(text) {
                const r = createRich(document.body.appendChild(document.createElement('div')), {});
                assert(r.load(text), 'block mapping');
                assert(r.commit() === text, 'round trip');
                r.setSuggesting(true);
                return r;
              }
              const a = make(initial), b = make(initial);
              const x = new Y.Doc(), y = new Y.Doc();
              x.getText('t').insert(0, initial);
              const send = (u,v) => Y.applyUpdate(v,Y.encodeStateAsUpdate(u,Y.encodeStateVector(v)));
              send(x,y);
              a.bind(x.getText('t')); b.bind(y.getText('t'));
              function select(r, word, len) {
                let from;
                r.editor.state.doc.descendants((n,p) => {
                  if(n.isText && n.text.includes(word)) from = p + n.text.indexOf(word);
                });
                assert(from, word);
                r.editor.commands.setTextSelection({from,to:from+len});
              }
              const key = (r, key) => r.editor.view.dom.dispatchEvent(new KeyboardEvent('keydown',{key,bubbles:true,cancelable:true}));
              const type = (r, data) => r.editor.view.dom.dispatchEvent(new InputEvent('beforeinput',{data,inputType:'insertText',bubbles:true,cancelable:true}));
              select(a,'Old',3);
              for(const c of 'New') type(a,c);
              assert(a.commit().includes('{~~Old~>New~~}{>>s'), a.commit());
              select(b,'Next',4);
              key(b,'Backspace');
              send(x,y); send(y,x);
              assert(a.commit() === b.commit() && a.commit() === x.getText('t').toString(), a.commit());
              assert(a.commit().includes('{--Next--}') && a.commit().includes('{~~Old~>New~~}'), a.commit());
              select(a,'here',0);
              const data = new DataTransfer(); data.setData('text/plain','also ');
              a.editor.view.dom.dispatchEvent(new ClipboardEvent('paste',{clipboardData:data,bubbles:true,cancelable:true}));
              const text = a.commit();
              assert(text.startsWith(prefix) && text.endsWith(suffix) && text.includes('{++also ++}'), text);
              const r = make(text);
              const changes = () => collectItems(r.editor).filter(i => i.kind === 'suggest');
              const all = changes();
              assert(all.length === 3 && all.every(i => i.id), JSON.stringify(all));
              const card = document.createElement('div');
              paragraphButtons(r.editor, all, all[0], card, (status,ids) => {
                assert(ids.length === 2 && !ids.includes(all[2].id), ids);
                for(const it of changes().reverse()) if(ids.includes(it.id)) resolveSuggestion(r.editor,it,status === 'accepted' ? 'accept':'reject');
              }, () => true);
              card.querySelector('button').click();
              assert(changes().length === 1, r.commit());
              resolveSuggestion(r.editor,changes()[0],'reject');
              assert(r.commit() === initial.replace('Old words','New words also'), r.commit());
              for(const ed of [a,b,r]) ed.destroy();
            }""")
            browser.close()


if __name__ == "__main__":
    unittest.main()
