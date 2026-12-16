// R6: thread states and the "Since your last visit" line. Reviewer comments and suggests; author replies, accepts one suggestion, declines another with a reason;
// the reviewer opens the document again and sees the states and the line.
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
const suggest = async (p, word, to) => {
  await p.evaluate((word) => { const ed = window.__osos.rich.editor; let from = -1; ed.state.doc.descendants((n, pos) => { if (from < 0 && n.isText) { const i = n.text.indexOf(word); if (i >= 0) from = pos + i; } }); if (from < 0) throw new Error('not found ' + word); ed.chain().focus().setTextSelection({ from, to: from + word.length }).run(); }, word);
  await sleep(300); await p.keyboard.type(to, { delay: 40 }); await sleep(2500);
};
(async () => {
  const b = await chromium.launch();
  const a = (await person(b, process.env.URL0, 1366, 800)).p; const R = await person(b, process.env.URL1, 1366, 800); const r = R.p;
  // reviewer: one comment, two suggestions
  await r.locator('#rich .ProseMirror p', { hasText: 'Conover et al.' }).first().click({ clickCount: 3 }); await r.waitForSelector('#chip.on'); await r.click('#chip');
  await r.keyboard.type('Is polarization the right word?'); await r.keyboard.press('Enter'); await sleep(2000);
  await suggest(r, 'Guarino', 'Guarino and co-authors'); await suggest(r, 'Alieva', 'Alieva and colleagues');
  await a.waitForFunction(() => document.querySelectorAll('.card.suggest').length >= 2, null, { timeout: 25000 });
  check('reviewer sees her comment as Open', await r.evaluate(() => [...document.querySelectorAll('.card.comment .state')].some((x) => x.textContent === 'Open')));
  await r.screenshot({ path: SH + '/r6-reviewer-open-1366.png' });
  // reviewer leaves (visit ends), author answers, accepts one, declines one with a reason
  await r.evaluate(() => navigator.sendBeacon && 0); await R.c.close(); await sleep(1500);
  await a.fill('.card.comment .reply-in', 'Fair point, changed to association.'); await a.press('.card.comment .reply-in', 'Enter'); await sleep(2000);
  await a.locator('.card.suggest >> text=Accept').first().click(); await sleep(2500);
  await a.locator('.card.suggest >> text=Reject').first().click(); await a.waitForSelector('.modal.small textarea', { timeout: 5000 });
  await a.fill('.modal.small textarea', 'Her name stays in the text as the source writes it.'); await a.click('.modal.small >> text=OK'); await sleep(3500);
  await a.screenshot({ path: SH + '/r6-author-decided-1366.png' });
  // reviewer comes back
  const R2 = await person(b, process.env.URL1, 1366, 800); const r2 = R2.p; await sleep(1500);
  const line = await r2.evaluate(() => (document.querySelector('#revbar .since') || {}).innerText || '');
  console.log('LINE', JSON.stringify(line));
  check('the line says what happened to her threads', /Since your last visit: 1 answered, 1 accepted, 1 declined/.test(line));
  await r2.screenshot({ path: SH + '/r6-reviewer-back-1366.png' });
  const st = await r2.evaluate(() => [...document.querySelectorAll('.card .state')].map((x) => x.textContent));
  console.log('STATES', JSON.stringify(st)); check('the comment card says Answered', st.includes('Answered'));
  await r2.click('#btn-resolved'); await sleep(600); await r2.screenshot({ path: SH + '/r6-reviewer-panel-1366.png' });
  const panel = await r2.evaluate(() => document.querySelector('#resolved-panel').innerText);
  console.log('PANEL', JSON.stringify(panel));
  check('the panel lists Accepted and Declined with the reason', /Accepted by/.test(panel) && /Declined by/.test(panel) && /Reason: Her name stays/.test(panel));
  const ph = await person(b, process.env.URL1, 375, 667); await sleep(1000); await ph.p.screenshot({ path: SH + '/r6-phone-375.png' });
  await b.close(); console.log(fail ? 'FAILED ' + fail : 'ALL PASS'); process.exit(fail ? 1 : 0);
})();
