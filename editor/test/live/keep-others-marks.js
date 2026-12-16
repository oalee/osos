// H1: a reviewer cannot remove someone else's comment mark by editing. Run: python3 editor/test/live/run.py keep-others-marks.js owner reviewer reviewer --dir DIR
const { chromium } = require('playwright'); const fs = require('fs');
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let fail = 0; const check = (n, ok, x = '') => { console.log((ok ? 'PASS ' : 'FAIL ') + n + (x ? '  ' + x : '')); if (!ok) fail++; };
const SH = '/out/shots'; fs.mkdirSync(SH, { recursive: true });
async function person(b, url, w, h) {
  const c = await b.newContext({ viewport: { width: w, height: h }, hasTouch: w < 500, isMobile: w < 500, deviceScaleFactor: w < 500 ? 2 : 1 });
  const p = await c.newPage(); p.on('pageerror', (e) => { console.log('PAGEERROR', e.message); fail++; });
  await p.goto(url); await p.waitForSelector('#file-list .file', { state: 'attached', timeout: 20000 });
  await p.evaluate(() => document.querySelector('#file-list .file[data-id="Scratch/note.md"]').click());
  await p.waitForSelector('#rich .ProseMirror p', { timeout: 20000 }); await sleep(2500); return { p, c };
}
(async () => {
  const b = await chromium.launch();
  for (const [w, h] of [[1366, 800], [375, 667]]) {
    const a = (await person(b, process.env.URL1, w, h)).p; const r = (await person(b, process.env.URL2, w, h)).p;   // a = the first reviewer, r = the second
    const para = a.locator('#rich .ProseMirror p', { hasText: w > 500 ? 'First paragraph' : 'Second paragraph' }).first();
    if (w > 500) { await para.click({ clickCount: 3 }); await a.waitForSelector('#chip.on'); await a.click('#chip'); await sleep(500); await a.keyboard.type('Reviewer note ' + w); await a.keyboard.press('Enter'); }
    else { await para.tap(); await a.locator('#toolbar >> text=Comment').tap(); await a.waitForSelector('.draft-in'); await a.keyboard.type('Reviewer note ' + w); await a.keyboard.press('Enter'); }
    await sleep(2500);
    await r.evaluate(() => window.__osos.pollOnce && window.__osos.pollOnce()); await sleep(4000);
    const n0 = await r.evaluate(() => document.querySelectorAll('#rich mark.cm-hl').length);
    check(w + ' the reviewer sees the author\'s highlighted comment', n0 >= 1, 'marks ' + n0);
    // the reviewer removes the highlight by editing
    await r.evaluate(() => { const ed = window.__osos.rich.editor; ed.state.doc.descendants((n, pos) => { if (n.isText && n.marks.some((m) => m.type.name === 'comment')) { ed.view.dispatch(ed.state.tr.removeMark(pos, pos + n.nodeSize, ed.schema.marks.comment)); return false; } }); window.__osos.S.dirty = true; });
    await sleep(500); await r.evaluate(() => window.__osos.flushSave()); await sleep(2500);
    const toast = await r.evaluate(() => [...document.querySelectorAll('#toast')].map((x) => x.innerText).join('|'));
    console.log('DBG', await r.evaluate(() => JSON.stringify({ live: !!window.__osos.S.live, st: document.querySelector('#status') && document.querySelector('#status').innerText, refused: window.__osos.S.refused, dirty: window.__osos.S.dirty })));
    const n1 = await r.evaluate(() => document.querySelectorAll('#rich mark.cm-hl').length);
    await r.screenshot({ path: SH + '/h1-reviewer-' + w + '.png' });
    check(w + ' the reviewer is told it was not saved', /belongs to someone else/.test(toast), toast);
    check(w + ' the mark is back in the editor', n1 === n0, n0 + ' -> ' + n1);
    const disk = fs.readFileSync('/scratch/note.md', 'utf8'); check(w + ' the file still has the comment mark', /\{>>c[a-z0-9]{4,8}<<\}/.test(disk));
    await a.close(); await r.close();
  }
  await b.close(); console.log(fail ? 'FAILED ' + fail : 'ALL PASS'); process.exit(fail ? 1 : 0);
})();
