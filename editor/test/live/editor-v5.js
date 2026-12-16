// V5: no change line touching text, hidden label line, selection colour, "Decided", reviewer cannot Resolve, guest in Rich + sandbox note.
// run: python3 editor/test/live/run.py editor-v5.js owner reviewer --dir DIR   (shots in DIR/out/shots)
const { chromium } = require('playwright'); const fs = require('fs');
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let fail = 0; const check = (n, ok, x = '') => { console.log((ok ? 'PASS ' : 'FAIL ') + n + (x ? '  ' + x : '')); if (!ok) fail++; };
const SH = '/out/shots'; fs.mkdirSync(SH, { recursive: true });
fs.writeFileSync('/scratch/note.md', '(sec:snap)=\n# Chapter 5: Test\n\nFirst paragraph here about alpha and more words to select.\n\nSecond paragraph about beta.\n');
async function person(b, url, w, h) {
  const c = await b.newContext({ viewport: { width: w, height: h }, hasTouch: w < 500, isMobile: w < 500, deviceScaleFactor: w < 500 ? 2 : 1 });
  const p = await c.newPage(); p.on('pageerror', (e) => { console.log('PAGEERROR', e.message); fail++; });
  await p.goto(url); await p.waitForSelector('#file-list .file, #rich .ProseMirror', { state: 'attached', timeout: 20000 }); return p;
}
const open = async (p) => { await p.evaluate(() => { const f = document.querySelector('#file-list .file[data-id="Scratch/note.md"]'); if (f) f.click(); }); await p.waitForSelector('#rich .ProseMirror p:not(.md-label)', { timeout: 20000 }); await sleep(1500); };
(async () => {
  const b = await chromium.launch();
  for (const [w, h] of [[1366, 768], [375, 700]]) {
    const t = w < 500 ? '375' : '1366';
    const r = await person(b, process.env.URL1, w, h); await open(r);
    const bar = await r.evaluate(() => { const d = document.querySelector('.rich-doc'); const cs = getComputedStyle(d); return { bl: cs.borderLeftWidth, sh: cs.boxShadow }; });
    check(t + ' reviewer: no change line on the text', bar.bl === '0px' && bar.sh === 'none', JSON.stringify(bar));
    const lab = await r.evaluate(() => { const ps = [...document.querySelectorAll('.rich-doc p')].filter((p) => /^\(sec:snap\)=/.test(p.textContent)); return ps.length && getComputedStyle(ps[0]).display; });
    check(t + ' label line hidden', lab === 'none', String(lab));
    await r.screenshot({ path: `${SH}/${t}-reviewer-open.png` });
    await r.locator('#rich .ProseMirror p', { hasText: 'First paragraph' }).first().click({ clickCount: 3 }); await sleep(500);
    await r.screenshot({ path: `${SH}/${t}-selected.png` });
    const sel = await r.evaluate(() => { const p = document.querySelector('.rich-doc p'); const s = getComputedStyle(document.querySelector('.rich-doc p:not(.md-label)'), '::selection'); return s.color + ' on ' + s.backgroundColor; });
    check(t + ' selection colours', /17, 17, 17/.test(sel), sel);
    if (w > 500) {
      await r.click('#chip'); await r.keyboard.type('A note'); await r.keyboard.press('Enter'); await sleep(2000);
      check('reviewer sees no Resolve button', (await r.locator('.card.comment >> text=Resolve').count()) === 0);
      await r.screenshot({ path: `${SH}/${t}-reviewer-comment.png` });
      const tid = await r.evaluate(() => Object.keys(window.__osos.S.threads)[0]);
      const st = await r.evaluate(async (tid) => { const x = await fetch('api/thread', { method: 'POST', headers: { 'X-OSOS-Editor': '1', 'Content-Type': 'application/json' }, body: JSON.stringify({ id: 'Scratch/note.md', action: 'resolve', tid }) }); return x.status; }, tid);
      check('server refuses reviewer Resolve (403)', st === 403, String(st));
      const a = await person(b, process.env.URL0, w, h); await open(a); await sleep(1500);
      check('author sees Resolve', (await a.locator('.card.comment >> text=Resolve').count()) > 0);
      await a.locator('.card.comment button:visible', { hasText: 'Resolve' }).first().click(); await sleep(1500);
      const lbl = await a.innerText('#btn-resolved'); check('button says Decided', /^Decided \(1\)/.test(lbl), lbl);
      await a.click('#btn-resolved'); await sleep(500); await a.screenshot({ path: `${SH}/${t}-author-decided.png` });
      check('panel title Decided', (await a.innerText('#resolved-panel .ptitle')).startsWith('Decided'));
    }
  }
  // sandbox guest
  for (const [w, h] of [[1366, 768], [375, 700]]) {
    const t = w < 500 ? '375' : '1366';
    const c = await b.newContext({ viewport: { width: w, height: h }, hasTouch: w < 500, isMobile: w < 500, deviceScaleFactor: w < 500 ? 2 : 1 });
    const p = await c.newPage(); await p.goto('http://127.0.0.1:8230/'); await p.click('text=Try it as a guest');
    await p.waitForSelector('#rich .ProseMirror p', { state: 'attached', timeout: 25000 }); await sleep(3000);
    check(t + ' guest opens in Rich text', await p.evaluate(() => window.__osos.S.view) === 'rich' && (await p.locator('#view-switch [data-view=rich].on').count()) === 1);
    check(t + ' sandbox note shown', /deleted within a day/.test(await p.innerText('#sandbox-note')));
    await p.screenshot({ path: `${SH}/${t}-guest.png` });
  }
  await b.close(); console.log(fail ? 'FAILED ' + fail : 'ALL PASS'); process.exit(fail ? 1 : 0);
})();
