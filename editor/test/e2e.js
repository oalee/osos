// Stage 1 collaboration test (docs/COLLAB-UX.md section 7). Runs against the PUBLIC URL with two scratch invite links.
// Setup (never print the links): add a root "Scratch" (a git copy of a chapter) to editor/config.json, create one author and one reviewer
// invite for it with editor/auth.py create(), write {"author": url, "reviewer": url} to a folder mounted as /out, run in the Playwright image
// with /shots mounted (see run.sh). Revoke and delete the scratch invites and the Scratch root afterwards.
const { chromium } = require('playwright');
const U = require('/out/urls.json');
const BASE = 'https://ososcience.duckdns.org/edit/';
let failed = 0; const check = (n, ok, x = '') => { console.log((ok ? 'PASS ' : 'FAIL ') + n + (x ? '  ' + x : '')); if (!ok) failed++; };
const sel = (page, str) => page.evaluate((str) => {
  const ed = window.__osos.rich.editor; let from = -1;
  ed.state.doc.descendants((n, pos) => { if (from < 0 && n.isText) { const i = n.text.indexOf(str); if (i >= 0) from = pos + i; } });
  if (from < 0) throw new Error('text not found: ' + str);
  ed.chain().focus().setTextSelection({ from, to: from + str.length }).run();
}, str);
const wait = async (page, fn, arg, ms = 16000) => { const t = Date.now(); try { await page.waitForFunction(fn, arg, { timeout: ms, polling: 300 }); return Date.now() - t; } catch { return -1; } };
async function ctx(b, url, w = 1440, h = 900) {
  const c = await b.newContext({ viewport: { width: w, height: h }, hasTouch: w < 500 });
  await c.addInitScript(() => localStorage.setItem('osos-editor-view', 'rich'));   // this test is about Rich text (an author's first visit now lands in Source)
  const p = await c.newPage();
  p.on('pageerror', (e) => { console.log('PAGEERROR', e.message); failed++; });
  await p.goto(url); await p.waitForSelector('.rich-doc p', { timeout: 20000 });
  return { c, p };
}
(async () => {
  const b = await chromium.launch();
  const A = await ctx(b, U.author), R = await ctx(b, U.reviewer);
  const a = A.p, r = R.p;
  check('reviewer link opens the chapter, no file list needed', (await r.innerText('#title-name')).includes('Propaganda Analysis'), await r.url());
  check('reviewer: no Save button, no view switch, no history', await r.evaluate(() => !document.querySelector('#btn-save') && getComputedStyle(document.querySelector('#view-switch')).display === 'none' && document.querySelector('#btn-history').hidden));
  await r.waitForTimeout(2000);
  // ---- presence
  const pa = await wait(a, () => document.querySelectorAll('#people .av').length >= 2);
  const pr = await wait(r, () => document.querySelectorAll('#people .av').length >= 2);
  check('author sees reviewer circle', pa >= 0, pa + 'ms'); check('reviewer sees author circle', pr >= 0);
  // paragraph bar: reviewer cursor in a paragraph
  await sel(r, 'intricate interplay'); await r.waitForTimeout(500);
  await r.evaluate(() => window.__osos.pollOnce());
  const bar = await wait(a, () => document.querySelectorAll('.pbar').length >= 1);
  check('author sees reviewer paragraph bar', bar >= 0);
  await a.screenshot({ path: '/shots/collab1-presence-author.png' });
  // ---- comment: select -> 1 click -> type -> Enter
  await sel(r, 'intricate interplay of propaganda');
  await r.waitForSelector('#chip.on', { timeout: 3000 }).catch(() => {});
  check('chip appears at selection', await r.evaluate(() => document.querySelector('#chip').classList.contains('on')));
  await r.click('#chip');
  await r.waitForSelector('.draft-in');
  await r.keyboard.type('Is this backed by chapter 4?');
  await r.screenshot({ path: '/shots/collab1-comment-draft-reviewer.png' });
  await r.keyboard.press('Enter');
  const t0 = Date.now();
  const seen = await wait(a, () => [...document.querySelectorAll('.card.comment')].some((c) => c.textContent.includes('backed by chapter 4')));
  check('author sees the comment card within 15 s without reload', seen >= 0 && seen < 15000, seen + 'ms');
  check('card shows name', await a.evaluate(() => [...document.querySelectorAll('.card.comment')].some((c) => c.textContent.includes('Test Supervisor'))));
  await a.screenshot({ path: '/shots/collab1-thread-author.png' });
  // ---- reply (author), resolve, reviewer reopens
  await a.fill('.card.comment .reply-in', 'Yes, see 4.2'); await a.press('.card.comment .reply-in', 'Enter');
  const rep = await wait(r, () => [...document.querySelectorAll('.card.comment')].some((c) => c.textContent.includes('see 4.2')));
  check('reviewer sees reply', rep >= 0, rep + 'ms');
  await a.click('.card.comment >> text=Resolve');
  await a.waitForTimeout(1500);
  check('resolve keeps thread: author Decided (1)', (await a.innerText('#btn-resolved')).includes('Decided (1)'));
  check('mark removed from text but quote kept', await a.evaluate(() => !document.querySelector('.rich-doc mark.cm-hl') && window.__osos.rich.commit().includes('intricate interplay of propaganda') && !window.__osos.rich.commit().includes('{>>c')));
  const rres = await wait(r, () => document.querySelector('#btn-resolved') && document.querySelector('#btn-resolved').textContent.includes('Decided (1)'));
  check('reviewer sees it resolved', rres >= 0);
  await r.click('#btn-resolved'); await r.screenshot({ path: '/shots/collab1-resolved-panel.png' });
  await r.click('#resolved-panel >> text=Reopen');
  const reo = await wait(a, () => document.querySelectorAll('.card.comment').length >= 1 && document.querySelectorAll('.rich-doc mark.cm-hl').length >= 1);
  check('reviewer reopens; author sees card and mark again', reo >= 0, reo + 'ms');
  // ---- suggestions by reviewer
  const typeSugg = async (target, word) => { await sel(r, target); await r.keyboard.type(word); };
  await typeSugg('Tweetersphere', 'Twittersphere');
  await r.waitForTimeout(500); await typeSugg('subsequent sections', 'later sections');
  await r.waitForTimeout(500); await typeSugg('socio-political', 'political');
  await r.waitForTimeout(500); await typeSugg('statistical', 'statistic');
  const sug = await wait(a, () => document.querySelectorAll('.card.suggest').length >= 4);
  check('author sees 4 named suggestions', sug >= 0, sug + 'ms');
  check('suggestion cards carry name and date', await a.evaluate(() => [...document.querySelectorAll('.card.suggest')].every((c) => c.textContent.includes('Test Supervisor') && /suggests/.test(c.textContent))));
  await a.screenshot({ path: '/shots/collab1-suggestions-author.png' });
  // accept one, reject one
  await a.click('.card.suggest >> nth=0 >> text=Accept'); await a.waitForTimeout(1200);
  await a.click('.card.suggest >> nth=0 >> text=Reject'); await a.waitForTimeout(1200);
  const left = await a.evaluate(() => document.querySelectorAll('.card.suggest').length);
  check('accept one + reject one leaves 2', left === 2, String(left));
  check('Accept all shown', (await a.innerText('#revbar')).includes('Accept all (2)'));
  await a.click('#revbar >> text=Accept all'); await a.waitForTimeout(2000);
  check('accept all clears the rest', (await a.evaluate(() => document.querySelectorAll('.card.suggest').length)) === 0);
  const txt = await a.evaluate(() => window.__osos.rich.commit());
  check('accepted text is in the document', txt.includes('later sections') || txt.includes('statistic'), '');
  check('no leftover id marks of suggestions', !/\{>>s[a-z0-9]{4,8}<<\}/.test(txt));
  await a.waitForTimeout(2500);
  // reviewer received the changes
  const rtext = await wait(r, () => window.__osos.rich.commit().includes('later sections') || window.__osos.rich.commit().includes('statistic'));
  check('reviewer sees accepted text', rtext >= 0);
  // ---- server-side role enforcement
  const forged = await r.evaluate(async () => {
    const f = await fetch('api/file?id=' + encodeURIComponent(window.__osos.S.id)).then((x) => x.json());
    const x = await fetch('api/save', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-OSOS-Editor': '1' }, body: JSON.stringify({ id: window.__osos.S.id, text: f.text.replace('Chapter 5', 'CHAPTER FIVE'), base_version: f.version }) });
    const d = await fetch('api/decide', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-OSOS-Editor': '1' }, body: JSON.stringify({ id: window.__osos.S.id, items: [] }) });
    return [x.status, d.status];
  });
  check('reviewer direct text change refused (403)', forged[0] === 403, String(forged));
  check('reviewer cannot decide suggestions (403)', forged[1] === 403);
  const other = await r.evaluate(async () => (await fetch('api/file?id=' + encodeURIComponent('Site/index.md'))).status);
  check('reviewer cannot open files outside her project', other === 403 || other === 404, String(other));
  await b.close();
  console.log(failed ? 'FAILED ' + failed : 'ALL PASS');
})();
