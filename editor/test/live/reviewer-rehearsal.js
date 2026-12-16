// R1: a reviewer's session on a SCRATCH copy of chapter 5 (run: python3 editor/test/live/run.py reviewer-rehearsal.js owner reviewer --dir DIR).
// URL0 = the author, URL1 = the reviewer. Desktop 1366 and phone 375. Prints PASS/FAIL; shots to /out/shots.
const { chromium } = require('playwright'); const fs = require('fs');
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let fail = 0; const check = (n, ok, x = '') => { console.log((ok ? 'PASS ' : 'FAIL ') + n + (x ? '  ' + x : '')); if (!ok) fail++; };
const SH = '/out/shots'; fs.mkdirSync(SH, { recursive: true });
const shot = async (p, name) => { await p.screenshot({ path: `${SH}/${name}.png` }); console.log('SHOT ' + name); };
async function person(b, url, w, h) {
  const c = await b.newContext({ viewport: { width: w, height: h }, hasTouch: w < 500, isMobile: w < 500, deviceScaleFactor: w < 500 ? 2 : 1 });
  const p = await c.newPage(); p.on('pageerror', (e) => { console.log('PAGEERROR', e.message); fail++; });
  p.on('console', (m) => { if (m.type() === 'error') console.log('CONSOLE', m.text().slice(0, 160)); });
  await p.goto(url); await p.waitForSelector('#file-list .file, #pane-rich .rich-doc, #rich .ProseMirror', { state: 'attached', timeout: 20000 });
  return p;
}
const openNote = async (p) => { await p.evaluate(() => { const f = document.querySelector('#file-list .file[data-id="Scratch/note.md"]'); if (f) f.click(); }); await p.waitForSelector('#rich .ProseMirror p', { timeout: 20000 }); await sleep(1500); };
// select a paragraph by its text with the mouse (triple click), as a person does
async function selectPara(p, text) {
  const loc = p.locator('#rich .ProseMirror p', { hasText: text }).first();
  await loc.scrollIntoViewIfNeeded(); await loc.click({ clickCount: 3 }); await sleep(400);
}
(async () => {
  const b = await chromium.launch();
  const a = await person(b, process.env.URL0, 1366, 768); await openNote(a); await shot(a, 'r1-01-author-open-1366');
  const r = await person(b, process.env.URL1, 1366, 768); await sleep(1000);
  await shot(r, 'r1-02-reviewer-landing-1366');
  const info = await r.evaluate(() => ({ view: window.__osos.S.view, files: document.querySelectorAll('#file-list .file').length, rev: window.__osos.S.reviewer, hist: !document.querySelector('#btn-history').offsetParent, bar: document.querySelector('#title').innerText, people: document.querySelector('#people').innerText }));
  console.log('INFO', JSON.stringify(info));
  await openNote(r); await shot(r, 'r1-03-reviewer-chapter-1366');
  // comment
  await selectPara(r, 'Conover et al.');
  const chipOn = await r.waitForSelector('#chip.on', { timeout: 5000 }).then(() => true, () => false);
  check('comment: chip appears after selecting a paragraph', chipOn); await shot(r, 'r1-04-selected-1366');
  if (chipOn) { await r.click('#chip'); await r.waitForFunction(() => document.activeElement.classList.contains('draft-in'), null, { timeout: 5000 }).catch(() => {}); await r.keyboard.type('Is polarization the right word for this finding?'); await shot(r, 'r1-05-comment-typed-1366'); await r.keyboard.press('Enter'); }
  await sleep(2500);
  const seen = await a.waitForFunction(() => [...document.querySelectorAll('.card.comment')].some((c) => c.textContent.includes('right word')), null, { timeout: 20000 }).then(() => true, () => false);
  check('comment: the author sees the card', seen); await shot(a, 'r1-06-author-sees-comment-1366');
  // author replies, reviewer sees
  if (seen) { const inp = a.locator('.card.comment .reply-in').first(); await inp.fill('Good question, see 5.12.'); await inp.press('Enter'); await sleep(2500); }
  const rep = await r.waitForFunction(() => [...document.querySelectorAll('.card.comment')].some((c) => c.textContent.includes('see 5.12')), null, { timeout: 20000 }).then(() => true, () => false);
  check('reply: the reviewer sees the author\'s reply', rep); await shot(r, 'r1-07-reviewer-sees-reply-1366');
  // suggestion
  check('reviewer has no Editing/Suggesting switch (always suggests)', !(await r.$('#mode-switch')));
  await r.evaluate(() => { const ed = window.__osos.rich.editor; let from = -1; ed.state.doc.descendants((n, pos) => { if (from < 0 && n.isText) { const i = n.text.indexOf('Gu et al.'); if (i >= 0) from = pos + i; } }); if (from < 0) throw new Error('Gu et al. not found'); ed.chain().focus().setTextSelection({ from: from, to: from + 9 }).run(); });
  await sleep(300); await r.keyboard.type('Gu and colleagues', { delay: 40 }); await sleep(3000);
  await shot(r, 'r1-08-reviewer-suggests-1366');
  const sug = await a.waitForFunction(() => document.querySelectorAll('.card.suggest').length >= 1, null, { timeout: 20000 }).then(() => true, () => false);
  check('suggest: the author sees a suggestion card', sug); await shot(a, 'r1-09-author-sees-suggestion-1366');
  const txt = await a.evaluate(() => (document.querySelector('.card.suggest') || {}).innerText || '');
  console.log('SUGCARD', JSON.stringify(txt.slice(0, 200)));
  if (sug) { await a.locator('.card.suggest >> text=Accept').first().click(); await sleep(6000); }
  const doc = fs.readFileSync('/scratch/note.md', 'utf8');
  check('accept: text changed, no leftover marks', /Gu and colleagues \[@gu2017/.test(doc) && !/\{\+\+|\{--|\{~~/.test(doc), JSON.stringify((doc.match(/.{20}Gu and colleagues.{20}/) || [''])[0]));
  await shot(a, 'r1-10-author-accepted-1366');
  // history (author)
  await a.click('#btn-history'); await sleep(2500); await shot(a, 'r1-11-author-history-1366');
  const hist = await a.evaluate(() => (document.querySelector('#pane-history') || {}).innerText || '');
  console.log('HIST', JSON.stringify(hist.slice(0, 300)));
  check('history: lists pseudonym, no real name', /[A-Z][a-z]+ [A-Z][a-z]+/.test(hist) && !/Test Owner/.test(hist));
  // PHONE
  const ph = await person(b, process.env.URL1, 375, 667); await sleep(1000); await shot(ph, 'r1-12-phone-landing-375');
  await openNote(ph); await shot(ph, 'r1-13-phone-chapter-375');
  await selectPara(ph, 'Alieva et al.');
  const chip2 = await ph.waitForSelector('#toolbar >> text=Comment', { timeout: 5000 }).then(() => true, () => false);
  check('phone: the Comment button shows after selecting a paragraph', chip2); await shot(ph, 'r1-14-phone-selected-375');
  if (chip2) { await ph.click('#toolbar >> text=Comment'); await sleep(600); await shot(ph, 'r1-15-phone-draft-375'); await ph.keyboard.type('Which month was this?'); await ph.keyboard.press('Enter'); await sleep(2500); }
  await ph.click('#btn-more').catch(() => {}); await sleep(400); await shot(ph, 'r1-15b-phone-more-375'); await ph.locator('.more-row', { hasText: /omment/ }).first().click().catch(() => {}); await sleep(600); await shot(ph, 'r1-16-phone-sheet-375');
  const sheet = await ph.evaluate(() => (document.querySelector('#sheet-list') || {}).innerText || '');
  check('phone: the comment is in the list', /Which month/.test(sheet), JSON.stringify(sheet.slice(0, 120)));
  const ov = await ph.evaluate(() => document.documentElement.scrollWidth > innerWidth + 2);
  check('phone: no sideways scroll', !ov);
  await b.close(); console.log(fail ? 'FAILED ' + fail : 'ALL PASS'); process.exit(fail ? 1 : 0);
})();
