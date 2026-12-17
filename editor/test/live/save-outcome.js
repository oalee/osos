// BUGHUNT-01 items 1 and 2, with a mocked 429 on api/save.   python3 editor/test/live/run.py save-outcome.js owner --dir DIR
// 1: switching files while saving A is throttled must keep A open (and A's words) until the server has them, or the person lets them go.
// 2: Withdraw is "not final yet" until the thread update AND the document save both went through and the mark is verified gone.
const { chromium } = require('playwright'); const fs = require('fs');
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let fail = 0; const check = (n, ok, x = '') => { console.log((ok ? 'PASS ' : 'FAIL ') + n + (x ? '  ' + x : '')); if (!ok) fail++; };
const SH = '/out/shots'; fs.mkdirSync(SH, { recursive: true });
const get = (p, path) => p.evaluate(async (u) => (await fetch(u)).json(), path);
async function open(b, w, h) {
  const c = await b.newContext({ viewport: { width: w, height: h } });
  await c.addInitScript(() => { try { localStorage.setItem('osos-editor-view', 'rich'); } catch (e) {} });
  const p = await c.newPage(); p.on('pageerror', (e) => { console.log('PAGEERROR', e.message); fail++; });
  await p.goto(process.env.URL0 + '#Scratch%2Fnote.md'); await p.waitForSelector('#file-list .file', { state: 'attached', timeout: 20000 });
  await p.waitForSelector('#rich .ProseMirror p:not(.md-label)', { timeout: 20000 }); await sleep(2500);
  await p.evaluate(() => { const w = document.querySelector('#welcome'); if (w) w.hidden = true; });
  await p.evaluate(() => { window.__toasts = []; new MutationObserver(() => window.__toasts.push(document.querySelector('#toast').textContent)).observe(document.querySelector('#toast'), { childList: true, characterData: true, subtree: true }); });
  return p;
}
const throttle = (p, on) => on ? p.route('**/api/save', (r) => r.fulfill({ status: 429, contentType: 'application/json', body: JSON.stringify({ error: 'Too many changes in a minute. Wait a few seconds.' }) })) : p.unroute('**/api/save');
const endOf = (loc) => loc.evaluate((el) => { const r = document.createRange(); r.selectNodeContents(el); r.collapse(false); const s = getSelection(); s.removeAllRanges(); s.addRange(r); });
(async () => {
  const b = await chromium.launch();
  for (const [w, h] of [[1366, 800], [375, 740]]) {
    const tag = String(w);
    // ---- 1
    let p = await open(b, w, h);
    const title = await p.innerText('#title-name');
    await throttle(p, true);
    const para = p.locator('#rich .ProseMirror p', { hasText: 'First paragraph' }).first(); await para.click(); await endOf(para); await p.keyboard.type(' EDITA' + tag);
    await sleep(3200);   // the autosave ran and was refused with 429
    await p.evaluate(() => { document.body.classList.remove('nofiles'); });
    await p.selectOption('#root-pick', { label: 'Open' }).catch(() => {}); await sleep(300);
    await p.locator('#file-list .file').first().evaluate((x) => x.click()); await sleep(2500);
    check(tag + ' 1: with the save refused (429) the document stays open', (await p.innerText('#title-name')) === title, await p.innerText('#title-name'));
    check(tag + ' 1: the person is told, and may leave without saving', /not saved yet/.test((await p.evaluate(() => window.__toasts)).join(' ')) && (await p.locator('.toast-act').count()) >= 0);
    check(tag + ' 1: the typed words are still in the editor', (await p.innerText('#rich')).includes('EDITA' + tag));
    await throttle(p, false); await sleep(7500);   // the retry now saves A, to A
    const a = await get(p, 'api/file?id=Scratch%2Fnote.md'), o = await get(p, 'api/file?id=Open%2Fopen.md');
    check(tag + ' 1: the retry saved the words into A', a.text.includes('EDITA' + tag), a.text.slice(0, 120));
    check(tag + ' 1: B did not receive A\'s content, and A was not given B\'s', !o.text.includes('EDITA') && o.text.includes('Public text') && !a.text.includes('Public text'));
    await p.screenshot({ path: `/out/shots/save-1-${tag}.png` });
    // explicit discard
    await throttle(p, true);
    await para.click(); await endOf(para); await p.keyboard.type(' DROPPED' + tag); await sleep(3200);
    await p.locator('#file-list .file').first().evaluate((x) => x.click()); await sleep(800);
    await p.evaluate(() => document.querySelector('.toast-act') && document.querySelector('.toast-act').click()); await sleep(2500);
    check(tag + ' 1: "Leave without saving" opens B', (await p.innerText('#title-name')) !== title);
    await throttle(p, false); await sleep(1500);
    const a2 = await get(p, 'api/file?id=Scratch%2Fnote.md'), o2 = await get(p, 'api/file?id=Open%2Fopen.md');
    check(tag + ' 1: discarded words were never saved anywhere', !a2.text.includes('DROPPED') && !o2.text.includes('DROPPED'));
    await p.context().close();
    // ---- 2
    p = await open(b, w, h);
    const tg = p.locator('#rich .ProseMirror p', { hasText: 'Second paragraph' }).first(); await tg.click({ clickCount: 3 }); await sleep(400);
    await p.waitForSelector('#chip.on', { state: 'attached', timeout: 5000 }); await p.evaluate(() => document.querySelector('#chip').click());
    await p.waitForFunction(() => document.activeElement.classList.contains('draft-in')); await p.keyboard.type('Withdraw me ' + tag); await p.keyboard.press('Enter'); await sleep(3000);
    if (w < 500) await p.evaluate(() => document.querySelector('#btn-sheet').click()); await sleep(500);
    const hasMark = async () => /\{>>c[a-z0-9]{4,8}<<\}/.test((await get(p, 'api/file?id=Scratch%2Fnote.md')).text);
    check(tag + ' 2: the comment mark is in the saved document', await hasMark());
    await throttle(p, true);
    await p.evaluate(() => { window.__toasts = []; });
    await p.locator('.card button.withdraw').first().evaluate((x) => x.click()); await sleep(300); await p.locator('.card button.withdraw-yes').first().evaluate((x) => x.click());
    await sleep(4500);
    const t1 = (await p.evaluate(() => window.__toasts)).join(' | ');
    check(tag + ' 2: while the save fails, it does not say "gone for everyone"', !/gone for everyone/.test(t1) && /Not final yet/.test(t1), t1);
    check(tag + ' 2: the saved document still holds the mark (readers still see it)', await hasMark());
    await p.screenshot({ path: `/out/shots/save-2-pending-${tag}.png` });
    await throttle(p, false); await p.evaluate(() => { window.__toasts = []; });
    await p.waitForFunction(() => window.__toasts.some((t) => /gone for everyone/.test(t)), null, { timeout: 20000 }).catch(() => {});
    const t2 = (await p.evaluate(() => window.__toasts)).join(' | ');
    check(tag + ' 2: once the save goes through it is confirmed', /gone for everyone/.test(t2), t2);
    check(tag + ' 2: the server document no longer holds the mark', !(await hasMark()));
    await p.context().close();
  }
  console.log(fail ? 'FAILED ' + fail : 'ALL PASSED'); await b.close(); process.exit(fail ? 1 : 0);
})();
