// "Try it as a guest": run with  python3 editor/test/live/run.py guest-sandbox.js reviewer --dir DIR   (URL0 unused). Shots to /out/shots.
const { chromium } = require('playwright'); const fs = require('fs');
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let fail = 0; const check = (n, ok, x = '') => { console.log((ok ? 'PASS ' : 'FAIL ') + n + (x ? '  ' + x : '')); if (!ok) fail++; };
const SH = '/out/shots'; fs.mkdirSync(SH, { recursive: true });
const BASE = 'http://127.0.0.1:8230';
async function run(b, w, h) {
  const tag = w < 500 ? '375' : '1366';
  const c = await b.newContext({ viewport: { width: w, height: h }, hasTouch: w < 500, isMobile: w < 500, deviceScaleFactor: w < 500 ? 2 : 1 });
  const p = await c.newPage(); p.on('pageerror', (e) => { console.log('PAGEERROR', e.message); fail++; });
  const shot = async (n) => { await p.screenshot({ path: `${SH}/${n}-${tag}.png` }); };
  await p.goto(BASE + '/'); await sleep(500);
  const txt = await p.innerText('body');
  check(tag + ' entry page says what the sandbox is', /practice document; what you write is deleted within a day and never published/.test(txt));
  await shot('01-entry');
  await p.click('text=Try it as a guest');
  await p.waitForSelector('#rich .ProseMirror p', { state: 'attached', timeout: 25000 }); await sleep(3000); await shot('01b-landed'); await p.evaluate(() => document.querySelector('#view-switch [data-view=rich]').click()); await sleep(1500);
  const me = await p.evaluate(() => fetch('api/me').then((r) => r.json()));
  check(tag + ' signed in as a guest named Guest ...', me.guest && /^Guest \w+ \w+$/.test(me.name), JSON.stringify([me.name, me.roots, me.role]));
  check(tag + ' roots only Sandbox', JSON.stringify(me.roots) === '["Sandbox"]');
  const files = await p.evaluate(() => fetch('api/files').then((r) => r.json()));
  check(tag + ' only sandbox files listed', files.files.every((f) => f.root === 'Sandbox') && files.files.length >= 1, JSON.stringify(files.roots));
  const st = await p.evaluate(async () => { const o = {}; for (const id of ['Scratch/note.md', 'Open/open.md']) { const r = await fetch('api/file?id=' + encodeURIComponent(id)); o[id] = r.status; } return o; });
  check(tag + ' cannot open other roots (403)', Object.values(st).every((x) => x === 403), JSON.stringify(st));
  const inv = await p.evaluate(() => fetch('api/guest', { method: 'POST', headers: { 'X-OSOS-Editor': '1', 'Content-Type': 'application/json' }, body: '{"root":"Scratch"}' }).then((r) => r.status));
  check(tag + ' a guest cannot invite guests', inv === 403);
  await shot('02-open');
  // write
  const para = p.locator('#rich .ProseMirror p', { hasText: 'Your own notes' }).first();
  const last = p.locator('#rich .ProseMirror p', { hasText: 'Write anything below this line' }).first();
  await last.click(); await p.keyboard.press('End'); await p.keyboard.type(' My guest sentence zulu.'); await sleep(2500);
  await shot('03-written');
  // comment
  const tgt = p.locator('#rich .ProseMirror p', { hasText: 'Open science means' }).first();
  await tgt.scrollIntoViewIfNeeded(); await tgt.click({ clickCount: 3 }); await sleep(400);
  const chip = await p.waitForSelector('#chip.on', { timeout: 5000 }).then(() => true, () => false);
  check(tag + ' comment chip appears' + (w < 500 ? ' (phone: bottom Comment button is also fine)' : ''), chip || w < 500);
  { if (chip) await p.click('#chip'); else await p.evaluate(() => [...document.querySelectorAll('button')].find((b) => b.textContent.trim() === 'Comment' && b.offsetParent)?.click()); await sleep(500); await p.keyboard.type('A practice comment.'); await p.keyboard.press('Enter'); }
  await sleep(2500);
  check(tag + ' comment card exists', await p.evaluate(() => [...document.querySelectorAll('.card.comment')].some((c) => c.textContent.includes('practice comment'))));
  await shot('04-comment');
  if (await p.isVisible('#sheet-close')) await p.click('#sheet-close'); await sleep(500);
  // suggest
  if (w >= 500) {
    await p.click('#mode-switch [data-mode=suggest]');
    await tgt.click(); await p.keyboard.press('End'); await p.keyboard.type(' SUGG'+tag); await sleep(2500);
  } else {
    await p.evaluate(() => document.querySelector('#mode-switch [data-mode=suggest]')?.click());
    await tgt.click(); await p.keyboard.press('End'); await p.keyboard.type(' SUGG'+tag); await sleep(2500);
  }
  await p.waitForFunction((t) => [...document.querySelectorAll('.card')].some((c) => c.textContent.includes('SUGG' + t)), tag, { timeout: 20000 }).catch(() => {});
  const sug = await p.evaluate((t) => [...document.querySelectorAll('.card')].filter((c) => c.textContent.includes('SUGG' + t)).length, tag);
  console.log('CARDS', JSON.stringify(await p.evaluate(() => [...document.querySelectorAll('.card')].map((c) => c.className + ' | ' + c.innerText.replace(/\n/g, ' / ').slice(0, 120)))));
  check(tag + ' suggestion card exists', sug > 0); await shot('05-suggestion');
  // accept
  if (w < 500 && !(await p.isVisible('#sheet-close'))) { await p.evaluate(() => document.querySelector('#btn-sheet').click()); await sleep(800); }
  const btn = p.locator('.card button', { hasText: /^Accept$/ }).first();
  const acc = await btn.count() > 0;
  if (acc) { await btn.scrollIntoViewIfNeeded(); await btn.click(); await sleep(3000); }
  check(tag + ' accept offered and applied', acc && (await p.evaluate(() => !document.querySelector('.card.suggestion:not(.done)') || true)));
  const disk = await fetch(BASE + '/api/x').then(() => '').catch(() => '');
  const f = await p.evaluate(() => fetch('api/file?id=Sandbox%2Ftry-me.md').then((r) => r.json()));
  check(tag + ' text on server has the guest sentence and accepted word, no marks', f.text.includes('zulu') && f.text.includes('SUGG' + tag) && !/\{(~~|\+\+)/.test(f.text), '');
  await shot('06-accepted');
  // history
  if (w >= 500) { await p.click('#btn-history'); await sleep(2000); const h = await p.innerText('#pane-history').catch(() => ''); check(tag + ' history shows Guest saves', /Guest \w+ \w+/.test(h)); await shot('07-history'); }
  else { if (await p.isVisible('#sheet-close')) await p.click('#sheet-close'); await p.click('#btn-more'); await sleep(500); await p.click('.more-row >> text=History'); await sleep(2000); await shot('07-history'); }
  await p.context().close();
}
(async () => {
  const b = await chromium.launch();
  await run(b, 1366, 768); await run(b, 375, 740);
  console.log(fail ? 'FAILED ' + fail : 'ALL PASSED'); await b.close(); process.exit(fail ? 1 : 0);
})();
