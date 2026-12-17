// K1-K10 (docs/REVIEW-2026-12-17-REVIEWER-JOURNEY-2.md): scratch only, invented text.
//   python3 editor/test/live/run.py k-fix.js owner bundle --dir DIR
const { chromium } = require('playwright'); const fs = require('fs');
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let fail = 0; const check = (n, ok, x = '') => { console.log((ok ? 'PASS ' : 'FAIL ') + n + (x ? '  ' + x : '')); if (!ok) fail++; };
const SH = '/out/shots'; fs.mkdirSync(SH, { recursive: true });
async function person(b, url, w, h) {
  const c = await b.newContext({ viewport: { width: w, height: h }, hasTouch: w < 500, isMobile: w < 500, deviceScaleFactor: w < 500 ? 2 : 1 });
  await c.addInitScript(() => { try { localStorage.setItem('osos-editor-view', 'rich'); } catch (e) {} });
  const p = await c.newPage(); p.on('pageerror', (e) => { console.log('PAGEERROR', e.message); fail++; });
  await p.goto(url); await p.waitForSelector('#file-list .file', { state: 'attached', timeout: 20000 });
  await p.waitForSelector('#rich .ProseMirror p:not(.md-label)', { timeout: 20000 }); await sleep(2000);
  return p;
}
const get = (p, path) => p.evaluate(async (u) => { const r = await fetch(u); return { status: r.status, j: await r.json().catch(() => ({})), t: '' }; }, path);
(async () => {
  const b = await chromium.launch();
  for (const w of [1366, 375]) {
    const A = await person(b, process.env.URL1, w, w > 500 ? 800 : 667);
    await A.evaluate(() => { const w = document.querySelector('#welcome'); if (w) { w.hidden = true; } });
    const names = await A.evaluate(() => [...document.querySelectorAll('#file-list .file .fname')].map((x) => x.textContent));
    console.log(w, 'FILES', JSON.stringify(names));
    check(`K4 ${w} chapters first, appendices, then project pages, no full draft`, names.length === 4 && /^1\./.test(names[0]) && /^5\./.test(names[1]) && /Appendices/.test(names[2]) && /About/.test(names[3]), JSON.stringify(names));
    const bar = await A.evaluate(() => ({ ideas: !document.querySelector('#bar-ideas').hidden, data: document.querySelector('#bar-data').hidden, hover: [...document.querySelectorAll('#file-list .file')].some((f) => f.title) }));
    check(`K2 ${w} Ideas link hidden for the reviewer`, !bar.ideas);
    check(`K6 ${w} no file-name hover for the reviewer`, !bar.hover);
    const st = await A.innerText('#status-text');
    check(`K6 ${w} no "before the editor" in the status`, !/before the editor/i.test(st), st);
    // comments: placeholder hint
    const para = A.locator('#rich .ProseMirror p', { hasText: 'Alpha paragraph' }).first(); await para.click({ clickCount: 3 }); await sleep(400);
    await A.waitForSelector('#chip.on', { state: 'attached', timeout: 5000 }); await A.evaluate(() => document.querySelector('#chip').click());
    await A.waitForFunction(() => document.activeElement.classList.contains('draft-in'), null, { timeout: 5000 });
    const ph = await A.evaluate(() => document.activeElement.placeholder);
    console.log(w, 'PLACEHOLDER', ph);
    check(`K9 ${w} placeholder ${w < 500 ? 'has no key hint on a phone' : 'has the hint before a first comment'}`, w < 500 ? !/Enter to send/.test(ph) : /Enter to send/.test(ph));
    await A.keyboard.type('Is polarized the right word?'); await A.keyboard.press('Enter'); await sleep(2500);
    if (w > 500) {
      // second comment: no hint any more
      const p2 = A.locator('#rich .ProseMirror p', { hasText: 'Beta paragraph' }).first(); await p2.click({ clickCount: 3 }); await sleep(400);
      await A.waitForSelector('#chip.on', { state: 'attached' }); await A.evaluate(() => document.querySelector('#chip').click()); await A.waitForFunction(() => document.activeElement.classList.contains('draft-in'));
      const ph2 = await A.evaluate(() => document.activeElement.placeholder);
      check('K9 1366 the hint is gone after a comment was sent', !/Enter to send/.test(ph2), ph2);
      await A.keyboard.press('Escape'); await sleep(300);
    }
    check(`K10 ${w} Decided is not shown at zero`, (await A.locator('#btn-resolved').count()) === 0);
    // K6: who-wrote-this; no option line, no 'Before the editor'
    await A.screenshot({ path: `${SH}/k-bar-${w}.png` });
    if (w > 500) await A.click('#btn-history'); await sleep(800);
    const wb = A.locator('button', { hasText: 'Who wrote' }).first(); if (w > 500 && await wb.count()) { await wb.click(); await sleep(1200); }
    const hist = await A.evaluate(() => (document.querySelector('.modal') || document.body).innerText);
    if (w > 500) check(`K6 ${w} history: no ":name:" line, no "Before the editor"`, !/:name:/.test(hist) && !/Before the editor/i.test(hist) && /As brought in|brought in/.test(hist), hist.slice(0, 300));
    await A.screenshot({ path: `${SH}/k-history-${w}.png` }); await A.keyboard.press('Escape');
    const bl = await get(A, 'api/blame?id=' + encodeURIComponent('Scratch/chapter-5.md')); check(`K6 ${w} blame has no option line`, bl.j.paragraphs.length > 0 && !JSON.stringify(bl.j).includes(':name:'), JSON.stringify(bl.j.paragraphs.map((x) => x.text)).slice(0, 200));
    // K6 ids
    const f = await get(A, 'api/file?id=' + encodeURIComponent('Scratch/chapter-5.md'));
    const raw = JSON.stringify(f.j.threads); const me = await get(A, 'api/me');
    check(`K6 ${w} no internal user id in the threads`, !raw.includes(me.j.id) && f.j.threads.length >= 1 && f.j.threads.every((t) => t.uid && t.uid.length === 10), raw.slice(0, 160));
    const pl = await get(A, 'api/poll?id=' + encodeURIComponent('Scratch/chapter-5.md'));
    check(`K6 ${w} no internal id in the people list`, !JSON.stringify(pl.j.presence).includes(me.j.id) && pl.j.presence.every((p) => p.id.length === 10), JSON.stringify(pl.j.presence).slice(0, 160));
    if (w > 500) {
      const card = A.locator('.card.comment', { hasText: 'polarized' }); check('K6 her Withdraw still shows (own handle matches)', (await card.locator('.withdraw').count()) === 1);
    }
    await A.screenshot({ path: `${SH}/k-main-${w}.png` });
    // K5: data link in a new tab
    const dt = await A.evaluate(() => { const d = document.querySelector('#bar-data'); return d.hidden ? 'hidden' : d.target; });
    console.log(w, 'DATA target', dt);
    await A.close();
  }
  await b.close(); process.exit(fail ? 1 : 0);
})();
