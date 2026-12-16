// G3: the Raise menu, typed items in the margin, filter chips, "Lost its place", reviewer limits, 375 and 1366. Roles: author, reviewer (URL0, URL1).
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
const select = async (p, word) => {
  await p.evaluate(() => document.activeElement && document.activeElement.blur());
  await p.locator('#rich .ProseMirror p', { hasText: word }).first().click({ position: { x: 150, y: 6 } });
  await p.evaluate((word) => { const ed = window.__osos.rich.editor; let from = -1; ed.state.doc.descendants((n, pos) => { if (from < 0 && n.isText) { const i = n.text.indexOf(word); if (i >= 0) from = pos + i; } }); if (from < 0) throw new Error('not found ' + word); ed.chain().focus().setTextSelection({ from, to: from + word.length }).run(); }, word);
  await sleep(500);
};
const raise = async (p, word, label, text, extra) => {
  await select(p, word); await p.waitForSelector('#chip-raise.on', { timeout: 5000 }); await p.click('#chip-raise');
  await p.waitForSelector('#raise-menu'); await p.click(`#raise-menu >> text=${label}`);
  await p.waitForFunction(() => document.activeElement.classList.contains('draft-in'), null, { timeout: 5000 });
  if (extra) { await p.fill('.draft-extra', extra); await p.click('.draft-in'); }
  await p.keyboard.type(text); await p.keyboard.press('Enter'); await sleep(2200);
};
(async () => {
  const b = await chromium.launch();
  const A = await person(b, process.env.URL0, 1366, 800), a = A.p; const R = await person(b, process.env.URL1, 1366, 800), r = R.p;
  // the menu itself
  await select(r, 'alpha'); await r.waitForSelector('#chip-raise.on'); await r.click('#chip-raise'); await r.waitForSelector('#raise-menu');
  const items = await r.$$eval('#raise-menu .ritem', (x) => x.map((i) => i.textContent.replace(/\s+/g, ' ').trim()));
  console.log('MENU', JSON.stringify(items)); check('the Raise menu has the four verbs', items.length === 4 && /question/.test(items[0]) && /error/.test(items[1]) && /evidence/.test(items[2]) && /idea/.test(items[3]));
  await r.screenshot({ path: SH + '/01-raise-menu-1366.png' }); await r.keyboard.press('Escape'); await sleep(300);
  check('Escape closes the menu', !(await r.$('#raise-menu')));
  // typed margin signs
  await raise(r, 'alpha', 'Ask a question', 'Is alpha counted per week or in all?');
  await raise(r, 'beta', 'This needs evidence', 'Where does this come from?', 'A table of beta by week.');
  await raise(r, 'gamma', 'Report an error', 'Gamma should be delta.', 'delta');
  await raise(r, 'Third', 'Propose an idea', 'Split this paragraph in two.');
  await select(r, 'First'); await r.click('#chip'); await r.waitForFunction(() => document.activeElement.classList.contains('draft-in')); await r.keyboard.type('A plain comment.'); await r.keyboard.press('Enter'); await sleep(2200);
  const tags = await r.$$eval('.card .ttag', (x) => x.map((i) => i.textContent.replace(/\s+/g, ' ').trim()));
  console.log('TAGS', JSON.stringify(tags));
  check('each kind has its sign and word', ['? Question', '! Needs evidence', '× Error', '* Idea', '“ Comment'].every((t) => tags.includes(t)));
  await r.screenshot({ path: SH + '/02-margin-typed-1366.png' });
  await a.waitForFunction(() => document.querySelectorAll('.card .ttag').length >= 5, null, { timeout: 25000 });
  const extra = await a.$$eval('.card .extra', (x) => x.map((i) => i.textContent));
  console.log('EXTRA', JSON.stringify(extra)); check('the second line shows on error and claim', extra.some((t) => /What would show it: A table/.test(t)) && extra.some((t) => /What it should say: delta/.test(t)));
  // filters
  const chips = await a.$$eval('#typebar .fchip', (x) => x.map((i) => i.textContent));
  console.log('CHIPS', JSON.stringify(chips)); check('filter chips with counts', chips[0] === 'All 5' && chips.includes('Questions 1') && chips.includes('Errors 1') && chips.includes('Claims 1'));
  await a.click('#typebar .fchip[data-filter="claim"]'); await sleep(500);
  check('the claim filter shows one card', (await a.$$eval('#rich-margin .card:not(.check)', (x) => x.length)) === 1);
  await a.screenshot({ path: SH + '/03-filter-claims-1366.png' });
  await a.click('#typebar .fchip[data-filter=""]'); await sleep(400);
  // reviewer cannot close; the server refuses too
  check('a reviewer has no close button', (await r.$$eval('.card .row .btn', (x) => x.filter((i) => /Resolve|Close|settled/.test(i.textContent)).length)) === 0);
  const tid = await r.evaluate(() => Object.values(JSON.parse(JSON.stringify(window.__osos ? {} : {}))).length, null);
  const refused = await r.evaluate(async () => { const th = (await (await fetch('api/file?id=' + encodeURIComponent('Scratch/note.md'))).json()).threads.find((t) => t.type === 'question');
    const x = await fetch('api/thread', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-OSOS-Editor': '1' }, body: JSON.stringify({ id: 'Scratch/note.md', action: 'resolve', tid: th.id }) }); return x.status; });
  check('the server refuses a reviewer closing a question', refused === 403, String(refused));
  // author answers and closes the question
  await a.locator('.card.type-question .reply-in').fill('Per week, see table 2.'); await a.locator('.card.type-question .reply-in').press('Enter'); await sleep(2200);
  check('the question is Answered', await r.waitForFunction(() => [...document.querySelectorAll('.card.type-question .state')].some((x) => x.textContent === 'Answered'), null, { timeout: 15000 }).then(() => true, () => false));
  await a.locator('.card.type-question >> text=Close').first().click(); await sleep(2500);
  check('the author closed the question', (await a.$$eval('.card.type-question', (x) => x.length)) === 0);
  // lost its place: the author replaces the words under the idea
  await a.evaluate(() => { const ed = window.__osos.rich.editor; let at = -1, end = 0; ed.state.doc.descendants((n, pos) => { if (at < 0 && n.isTextblock && n.textContent.startsWith('Third')) { at = pos + 1; end = pos + n.nodeSize - 1; } return at < 0; }); ed.chain().focus().setTextSelection({ from: at, to: end }).run(); });
  await a.keyboard.type('Third paragraph rewritten completely.'); await a.waitForSelector('.card.lost', { timeout: 20000 }).catch(() => {}); await sleep(500);
  const lost = await a.$$eval('.card.lost', (x) => x.map((i) => i.querySelector('.sghead').textContent));
  console.log('LOST', JSON.stringify(lost)); check('"Lost its place" is listed first', lost.length === 1 && /Lost its place \(2\)/.test(lost[0]));
  await a.screenshot({ path: SH + '/04-lost-its-place-1366.png' });
  // Farsi direction
  await raise(r, 'Second', 'Ask a question', 'این عدد در هر هفته است؟');
  await a.waitForFunction(() => [...document.querySelectorAll('.card .text')].some((x) => /[؀-ۿ]/.test(x.textContent)), null, { timeout: 20000 });
  check('a Farsi message takes its own direction', await a.evaluate(() => { const x = [...document.querySelectorAll('.card .text')].find((x) => /[؀-ۿ]/.test(x.textContent)); return getComputedStyle(x).direction === 'rtl'; }));
  // phone
  const P = await person(b, process.env.URL1, 375, 667), p = P.p; await sleep(800);
  await select(p, 'alpha'); await sleep(600);
  await p.screenshot({ path: SH + '/05-phone-strip-375.png' });
  await p.locator('#toolbar .tb.raise').click(); await p.waitForSelector('#raise-menu.sheet'); await sleep(300);
  await p.screenshot({ path: SH + '/06-phone-raise-375.png' });
  await p.click('#raise-menu >> text=This needs evidence'); await p.waitForSelector('#sheet.on .draft-in'); await sleep(500);
  await p.screenshot({ path: SH + '/07-phone-claim-box-375.png' });
  await p.fill('#sheet .draft-in', 'Phone claim: source?'); await p.fill('#sheet .draft-extra', 'The link.'); await p.keyboard.press('Enter'); await sleep(2500);
  await p.evaluate(() => { document.querySelector('#btn-more'); }); await p.screenshot({ path: SH + '/08-phone-after-375.png' });
  check('phone: no sideways scroll', await p.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1 && document.body.scrollWidth <= window.innerWidth + 1));
  const sheetW = await p.evaluate(() => { const s = document.querySelector('#sheet'); return s ? s.scrollWidth <= s.clientWidth + 1 : true; }); check('phone: sheet has no sideways scroll', sheetW);
  await b.close(); console.log(fail ? 'FAILED ' + fail : 'ALL PASS'); process.exit(fail ? 1 : 0);
})();
