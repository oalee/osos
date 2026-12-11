// Regression: a returning or restarted live connection must never double or lose text. (review of collab-stage2, fix 1)
// Scenarios: (A) a sole author drops and returns; (B) the live service restarts while a window is open; (C) two authors both offline at once.
// Pass = after each, window text == file on disk, and equals the starting text plus exactly what was typed, once.
const { chromium } = require('playwright'); const fs = require('fs');
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let fail = 0; const check = (n, ok, x = '') => { console.log((ok ? 'PASS ' : 'FAIL ') + n + (x ? '  ' + x : '')); if (!ok) fail++; };
const FILE = '/scratch/note.md';
const disk = () => fs.readFileSync(FILE, 'utf8');
async function open(b, url) {
  const c = await b.newContext({ viewport: { width: 1280, height: 720 } });
  await c.addInitScript(() => localStorage.setItem('osos-editor-view', 'source'));
  const p = await c.newPage(); p.on('pageerror', (e) => { console.log('PAGEERROR', e.message); fail++; });
  await p.goto(url); await p.waitForSelector('#file-list .file'); await p.click('#file-list .file[data-id="Scratch/note.md"]');
  await p.waitForFunction(() => window.__osos.S.live && window.__osos.S.live.synced, null, { timeout: 15000 });
  return p;
}
const text = (p) => p.evaluate(() => window.__osos.source.get());
const typeAt = async (p, marker, str) => { await p.evaluate((marker) => { const v = window.__osos.source.view; const t = v.state.doc.toString(); v.focus(); v.dispatch({ selection: { anchor: t.indexOf(marker) + marker.length } }); }, marker); await p.keyboard.type(str); };
const count = (t, s) => t.split(s).length - 1;
const live = (p) => p.waitForFunction(() => window.__osos.S.live && window.__osos.S.live.synced, null, { timeout: 30000 });
const settle = async (p) => { await sleep(3500); };
(async () => {
  const b = await chromium.launch(); const start = disk();
  // A: sole author drops and returns (the server forgets the document when the last person leaves)
  const a = await open(b, process.env.URL0);
  await typeAt(a, 'alpha.', ' [A1]'); await settle();
  await a.context().setOffline(true); await a.evaluate(() => window.__osos.S.live.disconnect()); await sleep(2500);
  await typeAt(a, 'beta.', ' [A2-offline]'); await sleep(1500);
  await a.context().setOffline(false); await live(a); await settle();
  let t = await text(a);
  check('A: sole author returns: no doubling', t.length === start.length + ' [A1]'.length + ' [A2-offline]'.length && count(t, 'Second paragraph about beta.') === 1, `${start.length} -> ${t.length}`);
  check('A: file equals window', disk() === t);
  check('A: both edits once', count(t, '[A1]') === 1 && count(t, '[A2-offline]') === 1);
  // B: the live service restarts with the window open
  const before = await text(a);
  fs.writeFileSync('/out/restart', '1'); for (let i = 0; i < 100 && !fs.existsSync('/out/restarted'); i++) await sleep(200);
  await typeAt(a, 'gamma.', ' [B1-during-restart]'); await sleep(1000);
  await live(a); await settle();
  t = await text(a);
  check('B: after service restart: no doubling', t.length === before.length + ' [B1-during-restart]'.length && count(t, 'Third paragraph about gamma.') === 1, `${before.length} -> ${t.length}`);
  check('B: file equals window', disk() === t);
  // C: two authors, both offline at once, typing in different places and the same paragraph
  const c = await open(b, process.env.URL1); await sleep(1500);
  const base = await text(a);
  await Promise.all([a, c].map(async (p) => { await p.context().setOffline(true); await p.evaluate(() => window.__osos.S.live.disconnect()); }));
  await sleep(2000);
  await typeAt(a, 'First paragraph', ' [C-A1]'); await typeAt(a, 'beta.', ' [C-A2]');
  await typeAt(c, 'beta.', ' [C-B1]'); await typeAt(c, 'Third', ' [C-B2]');
  await sleep(1500);
  await a.context().setOffline(false); await live(a); await sleep(1500);
  await c.context().setOffline(false); await live(c); await settle(); await sleep(3000);
  const ta = await text(a), tc = await text(c);
  const typed = ' [C-A1]'.length + ' [C-A2]'.length + ' [C-B1]'.length + ' [C-B2]'.length;
  check('C: both offline then back: identical', ta === tc);
  check('C: exactly the typed characters added', ta.length === base.length + typed, `${base.length} + ${typed} = ${ta.length}`);
  check('C: each edit present once', ['[C-A1]', '[C-A2]', '[C-B1]', '[C-B2]'].every((s) => count(ta, s) === 1) && count(ta, 'Second paragraph about beta.') === 1);
  check('C: file equals window', disk() === ta);
  await b.close(); console.log(fail ? 'FAILED ' + fail : 'ALL PASS'); process.exit(fail ? 1 : 0);
})();
