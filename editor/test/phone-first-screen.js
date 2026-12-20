// The supervisor's first screen on a phone (docs/PLAN-2026-12-11-AFTERNOON.md, item 2). Run on the SCRATCH service:
//   python3 editor/test/live/run-stage1.py phone-first-screen.js --shots dev/shots/2026-12-11/pm/editor
// Checks: the first line of chapter text starts at 130 px or less from the top of a 375x667 screen (reviewer and author),
// the file name is readable, the More sheet holds the rest, a reviewer comments in two taps, the author sees the card,
// status lines sit under the bar, the desktop layout still has its buttons. Shots go to /shots.
const { chromium } = require('playwright'); const fs = require('fs');
const U = require('/out/urls.json');
let failed = 0; const check = (n, ok, x = '') => { console.log((ok ? 'PASS ' : 'FAIL ') + n + (x ? '  ' + x : '')); if (!ok) failed++; };
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const CH = '/scratch/wlf-paper-5-propaganda-analysis.md';
const person = async (b, url, w, h, extra = {}) => {
  const c = await b.newContext({ viewport: { width: w, height: h }, hasTouch: w < 500, isMobile: w < 500, deviceScaleFactor: w < 500 ? 2 : 1, ...extra });
  const p = await c.newPage(); p.on('pageerror', (e) => { console.log('PAGEERROR', e.message); failed++; });
  await p.goto(url); await p.waitForSelector('.rich-doc p, #cm .cm-content', { state: 'attached', timeout: 20000 }); await sleep(1500); return p;
};
const firstTop = (p) => p.evaluate(() => { const e = document.querySelector('#pane-rich.on .rich-doc h1, #pane-rich.on .rich-doc p, #pane-source.on .cm-line'); return e ? Math.round(e.getBoundingClientRect().top) : -1; });
const nameOk = (p) => p.evaluate(() => { const n = document.querySelector('#title-name'); return { text: n.textContent, w: n.getBoundingClientRect().width, clipped: n.scrollHeight > n.clientHeight + 1 }; });
(async () => {
  const b = await chromium.launch();
  // 1. reviewer lands (Rich text), light
  const r = await person(b, U.reviewer, 375, 667);
  const top = await firstTop(r), nm = await nameOk(r);
  await r.screenshot({ path: '/shots/e-reviewer-landing-375.png' });
  check('reviewer: first line of text at 130 px or less', top > 0 && top <= 130, top + ' px');
  check('reviewer: the file name is readable', nm.w >= 60 && !nm.clipped && nm.text.length > 3, JSON.stringify(nm));
  const bar = await r.evaluate(() => ({ more: !!document.querySelector('#btn-more').offsetParent, hidden: ['btn-sheet', 'btn-guest', 'btn-version', 'btn-history'].every((i) => !document.getElementById(i).offsetParent), tb: getComputedStyle(document.querySelector('#toolbar')).display, tip: document.querySelector('#tip').textContent, sw: document.documentElement.scrollWidth }));
  check('reviewer: one row with More, the other buttons are away, no strip before touching text', bar.more && bar.hidden && bar.tb === 'none' && bar.sw <= 375, JSON.stringify(bar));
  check('reviewer: a one-line tip says what to do', /tap Comment/.test(bar.tip));
  // 2. author invite on the phone (lands in Source)
  const a = await person(b, U.author, 375, 667); await a.waitForSelector('#cm .cm-content', { timeout: 15000 }).catch(() => {});
  await a.waitForFunction(() => window.__osos.S.live && window.__osos.S.live.synced, null, { timeout: 20000 }).catch(() => {}); await sleep(800);
  const topA = await firstTop(a), nmA = await nameOk(a);
  await a.screenshot({ path: '/shots/e-author-landing-375.png' });
  check('author: first line of text at 130 px or less', topA > 0 && topA <= 130, topA + ' px');
  check('author: the file name is readable', nmA.w >= 60 && nmA.text.length > 3, JSON.stringify(nmA));
  // 3. the More sheet (author)
  await a.locator('#btn-more').tap(); await a.waitForSelector('.modal.more'); await sleep(300);
  await a.screenshot({ path: '/shots/e-more-sheet-375.png' });
  const rows = await a.locator('.more-row').allInnerTexts();
  check('author: More holds Comments, Decided, History, Name this version, Invite a guest', ['Comments', 'Decided', 'History', 'Name this version', 'Invite a guest'].every((w) => rows.some((x) => x.startsWith(w))), JSON.stringify(rows));
  await a.locator('.more-row.close').tap();
  await r.locator('#btn-more').tap(); await r.waitForSelector('.modal.more');
  const rrows = await r.locator('.more-row').allInnerTexts();
  check('reviewer: More has no Invite or Name this version', !rrows.some((x) => /Invite|Name this version/.test(x)) && rrows.some((x) => x.startsWith('Comments')), JSON.stringify(rrows));
  await r.locator('.more-row.close').tap();
  // 4. the reviewer comments in two taps
  await r.evaluate(() => { const ed = window.__osos.rich.editor; let at = null; ed.state.doc.descendants((n, pos) => { if (at === null && n.isText && n.text.includes('Earlier work focused on bots')) at = pos + n.text.indexOf('Earlier work focused on bots'); }); ed.chain().focus().setTextSelection({ from: at, to: at + 'Earlier work focused on bots'.length }).run(); });
  await sleep(500);
  await r.screenshot({ path: '/shots/e-comment-two-taps-375-a.png' });
  const strip = await r.evaluate(() => ({ disp: getComputedStyle(document.querySelector('#toolbar')).display, y: Math.round(document.querySelector('#toolbar').getBoundingClientRect().top) }));
  check('reviewer: the Comment strip shows while words are selected', strip.disp === 'flex', JSON.stringify(strip));
  await r.locator('#toolbar >> text=Comment').tap();            // tap 1
  await r.waitForSelector('.draft-in'); await r.keyboard.type('Which studies say this?'); await sleep(300);
  await r.screenshot({ path: '/shots/e-comment-two-taps-375-b.png' });
  await r.locator('#sheet >> text=Send').tap();                  // tap 2
  await sleep(1500);
  await r.screenshot({ path: '/shots/e-comment-two-taps-375-c.png' });
  check('reviewer: comment sent with two taps and a sentence', await r.evaluate(() => Object.values(window.__osos.S.threads).some((t) => t.messages[0].text === 'Which studies say this?')));
  // 5. the author's window (1366) shows the card
  const w = await person(b, U.author, 1366, 768); await w.waitForSelector('#cm .cm-content', { timeout: 15000 }).catch(() => {});
  await w.screenshot({ path: '/shots/e-landing-1366.png' });
  const dk = await w.evaluate(() => ['btn-version', 'btn-history', 'btn-guest', 'btn-theme'].every((i) => !!document.getElementById(i).offsetParent) && !document.getElementById('btn-more').offsetParent && !!document.querySelector('#view-switch').offsetParent);
  check('desktop 1366: the buttons are all in the bar, no More', dk);
  let seen = false; for (let i = 0; i < 20 && !seen; i++) { seen = await w.evaluate(() => /Which studies say this/.test(document.body.innerText)); if (!seen) await sleep(1000); }
  await sleep(500); await w.screenshot({ path: '/shots/e-comment-seen-1366.png' });
  check('author at 1366 sees the reviewer\'s card', seen);
  // 6. status lines under the bar (author phone): an uncommitted file, then a change from outside
  fs.appendFileSync(CH, '\nAn uncommitted line.\n'); await sleep(500);
  const sc = await b.newContext({ viewport: { width: 375, height: 667 }, hasTouch: true, isMobile: true, deviceScaleFactor: 2 }); const s = await sc.newPage();
  await s.goto(U.author); await s.waitForFunction(() => /Earlier edits/.test(document.querySelector('#banner').innerText), null, { timeout: 15000, polling: 50 }).catch(() => {});
  const git = await s.evaluate(() => { const bn = document.querySelector('#banner'), t = document.querySelector('#toast'); const r = bn.getBoundingClientRect(), bar = document.querySelector('#top').getBoundingClientRect(); return { on: bn.classList.contains('on'), text: bn.innerText, h: Math.round(r.height), underBar: r.top >= bar.bottom - 1, toast: t.className }; });
  await s.screenshot({ path: '/shots/e-status-line-375.png' });
  check('author phone: the Git line is one line under the bar, no toast over the text', /Earlier edits/.test(git.text) && git.h <= 40 && git.underBar && !/show/.test(git.toast), JSON.stringify(git));
  fs.appendFileSync(CH, '\nAn outside line.\n');
  let ext = false; for (let i = 0; i < 20 && !ext; i++) { ext = await s.evaluate(() => /outside the editor/.test(document.querySelector('#banner').innerText)); if (!ext) await sleep(1000); }
  await s.screenshot({ path: '/shots/e-status-changed-375.png' });
  check('author phone: "Changed outside the editor." shows as one line', ext && await s.evaluate(() => document.querySelector('#banner').getBoundingClientRect().height <= 40));
  const rv = await r.evaluate(() => !document.querySelector('#banner').classList.contains('on') || !/Earlier edits/.test(document.querySelector('#banner').innerText));
  check('reviewer: never sees the Git line', rv);
  // 7. dark
  const d = await person(b, U.reviewer, 375, 667, { colorScheme: 'dark' }); await d.screenshot({ path: '/shots/e-reviewer-landing-dark-375.png' });
  await b.close(); console.log(failed ? 'FAILED ' + failed : 'ALL PASS');
})();
