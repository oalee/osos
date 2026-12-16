// R3: open checks of the study register beside the paragraph they touch; "Answer" starts a comment there.
const { chromium } = require('playwright'); const fs = require('fs');
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let fail = 0; const check = (n, ok, x = '') => { console.log((ok ? 'PASS ' : 'FAIL ') + n + (x ? '  ' + x : '')); if (!ok) fail++; };
const SH = '/out/shots'; fs.mkdirSync(SH, { recursive: true });
async function person(b, url, w, h) {
  const c = await b.newContext({ viewport: { width: w, height: h }, hasTouch: w < 500, isMobile: w < 500, deviceScaleFactor: w < 500 ? 2 : 1 });
  const p = await c.newPage(); p.on('pageerror', (e) => { console.log('PAGEERROR', e.message); fail++; });
  await p.goto(url); await p.waitForSelector('#file-list .file', { state: 'attached', timeout: 20000 });
  await p.evaluate(() => document.querySelector('#file-list .file[data-id="Scratch/note.md"]').click());
  await p.waitForSelector('#rich .ProseMirror p', { timeout: 20000 }); await sleep(3000); return p;
}
(async () => {
  const b = await chromium.launch();
  const a = await person(b, process.env.URL0, 1366, 800), r = await person(b, process.env.URL1, 1366, 800);
  const ids = await r.evaluate(() => [...document.querySelectorAll('.card.check')].map((c) => c.dataset.check));
  console.log('CHECKS', JSON.stringify(ids));
  check('reviewer sees 9 open checks in the margin', ids.length === 9, String(ids.length));
  check('no settled or context check shown', !ids.includes('unigram-filter') && !ids.includes('cross-faction-context'));
  const aids = await a.evaluate(() => document.querySelectorAll('.card.check').length); check('the author sees them too', aids === 9, String(aids));
  await r.evaluate(() => document.querySelector('.card.check[data-check="misplaced-users"]').scrollIntoView({ block: 'center' })); await sleep(800);
  await r.screenshot({ path: SH + '/r3-checks-margin-1366.png' });
  await r.click('.card.check[data-check="misplaced-users"] >> text=Answer'); await sleep(1200); console.log('DRAFT', JSON.stringify(await r.evaluate(() => ({ d: !!window.__osos.S.draft, ae: document.activeElement.className, toast: document.querySelector('#toast').textContent, cards: document.querySelectorAll('.card.draft').length }))));
  await r.keyboard.type('Swap 10 percent of users at random and compare the top phrases.'); await r.screenshot({ path: SH + '/r3-answer-draft-1366.png' }); await r.keyboard.press('Enter'); await sleep(3000);
  const seen = await a.waitForFunction(() => [...document.querySelectorAll('.card.comment')].some((c) => c.textContent.includes('On the check') && c.textContent.includes('Swap 10 percent')), null, { timeout: 20000 }).then(() => true, () => false);
  console.log('AUTHORCARDS', JSON.stringify(await a.evaluate(() => [...document.querySelectorAll('.card.comment')].map((c) => c.textContent.slice(0, 160)))), 'REVIEWER', JSON.stringify(await r.evaluate(() => [...document.querySelectorAll('.card')].map((c) => c.className + ':' + c.textContent.slice(0, 60)).slice(0, 6))), fs.readdirSync('/scratch').join());
  check('the answer is a comment the author sees, tied to the check', seen); await a.screenshot({ path: SH + '/r3-author-sees-answer-1366.png' });
  const ph = await person(b, process.env.URL1, 375, 667);
  await ph.click('#btn-more').catch(() => {}); await sleep(300); await ph.locator('.more-row', { hasText: /omment/ }).first().click().catch(() => {}); await sleep(800);
  const n = await ph.evaluate(() => document.querySelectorAll('#sheet-list .card.check').length); check('phone: checks are in the comments sheet', n >= 8, String(n));
  await ph.screenshot({ path: SH + '/r3-phone-sheet-375.png' });
  await b.close(); console.log(fail ? 'FAILED ' + fail : 'ALL PASS'); process.exit(fail ? 1 : 0);
})();
