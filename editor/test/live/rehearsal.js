// Rehearsal of the supervisor's first session on a SCRATCH service (run: python3 editor/test/live/run.py rehearsal.js owner author --dir DIR).
// URL0 = the author (non-guest, "Test Owner"), URL1 = the supervisor as a guest author. Scratch root "Scratch" is double-blind.
// Writes screenshots to /out/shots (1366x768 for both people, 375x667 for the supervisor's phone) and prints PASS/FAIL per step.
const { chromium } = require('playwright'); const fs = require('fs');
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let fail = 0; const check = (n, ok, x = '') => { console.log((ok ? 'PASS ' : 'FAIL ') + n + (x ? '  ' + x : '')); if (!ok) fail++; };
const FILE = '/scratch/note.md', disk = () => fs.readFileSync(FILE, 'utf8');
const SH = '/out/shots'; fs.mkdirSync(SH, { recursive: true });
const shot = async (p, name) => { await p.screenshot({ path: `${SH}/${name}.png` }); console.log('SHOT ' + name); };
const NAMES = (process.env.NAMES || '').split(',');
const text = (p) => p.evaluate(() => window.__osos.source.get());
const count = (t, s) => t.split(s).length - 1;
const typeAt = async (p, marker, str) => { await p.evaluate((marker) => { const v = window.__osos.source.view; const t = v.state.doc.toString(); v.focus(); v.dispatch({ selection: { anchor: t.indexOf(marker) + marker.length } }); }, marker); await p.keyboard.type(str, { delay: 25 }); };
const selSource = (p, str) => p.evaluate((str) => { const v = window.__osos.source.view; const t = v.state.doc.toString(); const i = t.indexOf(str); v.focus(); v.dispatch({ selection: { anchor: i, head: i + str.length } }); }, str);
const live = (p) => p.waitForFunction(() => window.__osos.S.live && window.__osos.S.live.synced, null, { timeout: 30000 });
async function person(b, url, w, h, view) {
  const c = await b.newContext({ viewport: { width: w, height: h }, hasTouch: w < 500, isMobile: w < 500, deviceScaleFactor: w < 500 ? 2 : 1 });
  if (view) await c.addInitScript((v) => localStorage.setItem('osos-editor-view', v), view);
  const p = await c.newPage(); p.on('pageerror', (e) => { console.log('PAGEERROR', e.message); fail++; });
  await p.goto(url); await p.waitForSelector('#file-list .file, #pane-rich .rich-doc, #cm .cm-content', { state: 'attached', timeout: 20000 });
  return p;
}
const openNote = async (p) => { await p.evaluate(() => { const f = document.querySelector('#file-list .file[data-id="Scratch/note.md"]'); if (f) f.click(); }); };
(async () => {
  const b = await chromium.launch(); const start = disk();
  // 1. the author opens the chapter (an author lands in Source when live typing works; here: the scratch note)
  const a = await person(b, process.env.URL0, 1366, 768); await openNote(a); await a.waitForSelector('#cm .cm-content', { timeout: 15000 }); await live(a);
  await shot(a, '01-author-open-1366'); check('01 author opens the document', true);
  // 2. the supervisor opens her invite link on the phone: she lands in Source (live), not in Rich
  const sp = await person(b, process.env.URL1, 375, 667); await openNote(sp); await sp.waitForSelector('#cm .cm-content', { timeout: 15000 }); await live(sp); await sleep(800);
  await shot(sp, '02-supervisor-phone-landing-375');
  const ind = await sp.evaluate(() => (document.querySelector('#live-ind') || {}).textContent || '');
  check('02 supervisor on the phone lands in Source and the line says Live', ind === 'Live', JSON.stringify(ind));
  const s = await person(b, process.env.URL1, 1366, 768); await openNote(s); await s.waitForSelector('#cm .cm-content', { timeout: 15000 }); await live(s);
  await shot(s, '02b-supervisor-landing-1366');
  // 3. both click Source and type in the same paragraph
  for (const p of [a, s]) { await p.click('#view-switch [data-view=source]'); await p.waitForSelector('#cm .cm-content'); await live(p); }
  await sleep(1500);
  const both = (p) => p.waitForFunction(() => document.querySelectorAll('#people .av').length >= 2, null, { timeout: 15000 }).then(() => true, () => false);
  check('03 both see the other in the people row', (await both(a)) && (await both(s)));
  await Promise.all([typeAt(a, 'alpha.', ' Author types here.'), typeAt(s, 'alpha.', ' Supervisor types here.')]);
  await sleep(2500);
  const ta = await text(a), ts = await text(s);
  check('03 typing together: both windows equal, both sentences once', ta === ts && count(ta, 'Author types here.') === 1 && count(ta, 'Supervisor types here.') === 1);
  const flags = await a.evaluate(() => [...document.querySelectorAll('.cm-ySelectionInfo')].map((e) => e.textContent));
  check('03 the other person\'s cursor flag shows a pseudonym', flags.some((f) => NAMES.includes(f)) && !flags.some((f) => /Test Owner/.test(f)), JSON.stringify(flags));
  await shot(a, '03-two-cursors-1366'); await shot(s, '03b-supervisor-source-1366');
  const sp2 = await person(b, process.env.URL1, 375, 667, 'source'); await openNote(sp2); await sp2.waitForSelector('#cm .cm-content'); await live(sp2); await sleep(1200);
  await shot(sp2, '03c-supervisor-phone-source-375'); check('03 phone Source shows the shared text', (await text(sp2)) === ta);
  await sp2.context().close();
  await sp.context().close();
  // 4. the author comments on a sentence
  await selSource(a, 'First paragraph here about alpha'); await a.waitForSelector('#chip.on'); await a.click('#chip'); await a.waitForFunction(() => document.activeElement.classList.contains('draft-in'));
  await a.keyboard.type('Is this the right word?'); await a.keyboard.press('Enter'); await sleep(2500);
  const seen = await s.waitForFunction(() => [...document.querySelectorAll('.card.comment')].some((c) => c.textContent.includes('right word')), null, { timeout: 16000 }).then(() => true, () => false);
  check('04 comment: the supervisor sees the card', seen); await shot(s, '04-comment-seen-1366');
  // 5. she replies
  await s.fill('.card.comment .reply-in', 'Yes, I will change it.'); await s.press('.card.comment .reply-in', 'Enter'); await sleep(1500);
  const rep = await a.waitForFunction(() => [...document.querySelectorAll('.card.comment')].some((c) => c.textContent.includes('I will change it')), null, { timeout: 16000 }).then(() => true, () => false);
  check('05 reply: the author sees it', rep); await shot(a, '05-reply-seen-1366');
  // 6. the author resolves
  await a.click('.card.comment >> text=Resolve'); await sleep(2000);
  check('06 resolve: thread kept, text back to plain', await a.evaluate(() => !window.__osos.source.get().includes('{==') && Object.values(window.__osos.S.threads).some((t) => t.status === 'resolved')));
  await shot(a, '06-resolved-1366');
  // 7. the supervisor suggests a change (Rich view, Suggesting), the author accepts
  await s.click('#view-switch [data-view=rich]'); await s.waitForSelector('.rich-doc p'); await sleep(1500);
  await s.click('#mode-switch [data-mode=suggest]');
  await s.evaluate(() => { const ed = window.__osos.rich.editor; let from = -1; ed.state.doc.descendants((n, pos) => { if (from < 0 && n.isText) { const i = n.text.indexOf('gamma'); if (i >= 0) from = pos + i; } }); ed.chain().focus().setTextSelection({ from, to: from + 5 }).run(); });
  await sleep(300); await s.keyboard.type('delta', { delay: 60 }); await sleep(2500);
  const sug = await a.waitForFunction(() => document.querySelectorAll('#preview-margin .card.suggest').length >= 1, null, { timeout: 20000 }).then(() => true, () => false);
  check('07 suggestion: the author sees a card', sug); await shot(a, '07-suggestion-seen-1366'); await shot(s, '07b-suggesting-rich-1366');
  // 8. accept
  if (sug) { await a.click('#preview-margin .card.suggest >> text=Accept'); await sleep(2500); }
  const ta2 = await text(a);
  check('08 accept: text has delta, no leftover markup', /about delta/.test(ta2) && !/\{\+\+|\{--|\{~~/.test(ta2), JSON.stringify(ta2.slice(-60)));
  await shot(a, '08-accepted-1366');
  // back to Source for the supervisor
  await s.click('#view-switch [data-view=source]'); await s.waitForSelector('#cm .cm-content'); await live(s); await sleep(1000);
  // 9. she saves a named version
  await s.click('#btn-version'); await s.fill('.modal input', 'Before the session'); await shot(s, '09a-version-dialog-1366'); await s.keyboard.press('Enter');
  const tv = await s.waitForFunction(() => document.querySelector('#toast').textContent.includes('Before the session'), null, { timeout: 10000 }).then(() => true, () => false);
  check('09 named version saved (toast)', tv); await shot(s, '09-version-saved-1366');
  // 10. a dropped connection: she goes offline, both type, she comes back
  await s.context().setOffline(true); await s.evaluate(() => window.__osos.S.live.disconnect()); await sleep(2500);
  await typeAt(s, 'beta.', ' [typed offline]'); await typeAt(a, 'beta.', ' [typed meanwhile]'); await sleep(1500);
  const st = await s.evaluate(() => (document.querySelector('#status-text') || {}).textContent + ' | ' + ((document.querySelector('#live-ind') || {}).textContent || ''));
  check('10 offline: the window says so and keeps the text', /ffline|kept/i.test(st) && (await text(s)).includes('[typed offline]'), JSON.stringify(st)); await shot(s, '10-offline-1366');
  await s.context().setOffline(false); await live(s); await sleep(4000);
  const tA = await text(a), tS = await text(s);
  check('10 back online: windows equal, file equal, each edit once', tA === tS && disk() === tA && count(tA, '[typed offline]') === 1 && count(tA, '[typed meanwhile]') === 1);
  await shot(s, '10b-back-online-1366');
  // 11. History shows pseudonyms
  await s.click('#btn-history'); await sleep(2500);
  const hist = await s.evaluate(() => (document.querySelector('#pane-history') || {}).innerText || '');
  check('11 History lists pseudonyms and no real name', NAMES.some((n) => hist.includes(n)) && !/Test Owner/.test(hist), JSON.stringify(hist.slice(0, 160)));
  const det = await s.evaluate(() => (document.querySelector('#pane-history') || {}).innerText || '');
  check('11 the version saved with nothing changed opens with a date and its message', !/Invalid Date/.test(det) && /Before the session/.test(det.split('Restore')[0]), JSON.stringify(det.slice(150, 330)));
  await shot(s, '11-history-1366');
  check('11 History lists the named version "Before the session" (saved with nothing changed)', hist.includes('Before the session'), JSON.stringify(hist.slice(0, 200)));
  check('11 the file does not start with an empty line after Source -> Rich -> Source', !disk().startsWith('\n'), JSON.stringify(disk().slice(0, 20)));
  check('12 nothing doubled or lost overall', count(disk(), 'Author types here.') === 1 && count(disk(), 'Supervisor types here.') === 1 && disk().length >= start.length);
  await b.close(); console.log(fail ? 'FAILED ' + fail : 'ALL PASS'); process.exit(fail ? 1 : 0);
})();
