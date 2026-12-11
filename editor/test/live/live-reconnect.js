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
  // D: one author reconnects while a second stays; she types a character every few ms from the moment the network is back until the
  // sync answer arrives, then more. Nothing may be held back: both windows and the file must be equal (review blocker 8).
  // widen the window between the server's hello and its sync answer: the server's sync answer (2nd binary frame after hello) is delayed 300 ms
  await a.evaluate(() => { const W = window.WebSocket; window.WebSocket = class extends W { set onmessage(h) { super.onmessage = (ev) => { if (typeof ev.data === 'string' && ev.data.includes('"hello"')) window.__binSeen = 0; if (window.__delay && typeof ev.data !== 'string' && ++window.__binSeen > 1) setTimeout(() => h(ev), 300); else h(ev); }; } }; });
  const baseD = await text(c);
  await a.context().setOffline(true); await a.evaluate(() => window.__osos.S.live.disconnect()); await sleep(1500);
  await a.evaluate(() => { window.__typed = 0; window.__tick = setInterval(() => { const v = window.__osos.source.view, t = v.state.doc.toString(); v.dispatch({ changes: { from: t.indexOf('Third'), insert: 'k' } }); window.__typed++; }, 4); });
  await a.evaluate(() => { window.__delay = true; });
  await a.context().setOffline(false);
  await a.waitForFunction(() => window.__osos.S.live.synced, null, { timeout: 30000, polling: 5 });
  await a.evaluate(() => { clearInterval(window.__tick); window.__delay = false; });
  await typeAt(a, 'beta.', ' [D-after-sync]'); await sleep(3500);
  const nk = await a.evaluate(() => window.__typed);
  const da = await text(a), dc = await text(c);
  check('D: key pressed before the sync answer is not held back', da === dc && disk() === da, `window a ${da.length}, window c ${dc.length}, file ${disk().length}`);
  check('D: exactly the typed characters, once', da.length === baseD.length + nk + ' [D-after-sync]'.length && count(da, '[D-after-sync]') === 1, `${nk} k typed`);
  // E: the live service restarts (new epoch) while she types a character every few ms; the sync answer is delayed 300 ms. Everything typed
  // between the old connection's end and the new sync answer, including the keys after the new hello, must survive once (follow-up of review blocker 8).
  const baseE = await text(a);
  await a.evaluate(() => { window.__typed = 0; window.__delay = true; });
  fs.writeFileSync('/out/restart', '1');
  // she starts typing once the old connection is gone (so no key is in flight to the dying service) and keeps going through the new hello until the sync answer
  await a.waitForFunction(() => !window.__osos.S.live.connected, null, { timeout: 30000, polling: 5 });
  await a.evaluate(() => { window.__tick = setInterval(() => { const v = window.__osos.source.view, t = v.state.doc.toString(); v.dispatch({ changes: { from: t.indexOf('Third'), insert: 'e' } }); window.__typed++; }, 4); });
  await sleep(9000);
  await a.waitForFunction(() => window.__osos.S.live.synced, null, { timeout: 30000, polling: 5 });
  await a.evaluate(() => { clearInterval(window.__tick); window.__delay = false; });
  await typeAt(a, 'beta.', ' [E-after-sync]'); await sleep(3500);
  const ne = await a.evaluate(() => window.__typed);
  const ea = await text(a), ec = await text(c);
  check('E: keys typed across a service restart (new epoch) are kept once', ea.length === baseE.length + ne + ' [E-after-sync]'.length && count(ea, '[E-after-sync]') === 1, `${ne} e typed, ${baseE.length} -> ${ea.length}`);
  check('E: both windows and the file equal', ea === ec && disk() === ea, `a ${ea.length}, c ${ec.length}, file ${disk().length}`);
  // F: she types without a pause (a key every 20 ms) from before the live service dies until after the new sync answer, while the other window
  // watches. Both windows then hold the same keys the dying service never saved or confirmed; each must put back only what it typed itself,
  // so every key ends up once (it used to end up about 1.5 times).
  const baseF = await text(a);
  await a.evaluate(() => { window.__typed = 0; window.__tick = setInterval(() => { const v = window.__osos.source.view, t = v.state.doc.toString(); v.dispatch({ changes: { from: t.indexOf('Third'), insert: 'f' } }); window.__typed++; }, 20); });
  await sleep(4000);   // typing goes on, so the service's save is held back and no "saved" arrives
  fs.writeFileSync('/out/restart', '1');
  await a.waitForFunction(() => !window.__osos.S.live.connected, null, { timeout: 30000, polling: 5 });
  await a.waitForFunction(() => window.__osos.S.live.synced, null, { timeout: 30000, polling: 5 });
  await a.evaluate(() => { clearInterval(window.__tick); });
  await typeAt(a, 'beta.', ' [F-after-sync]'); await sleep(3500);
  const nf = await a.evaluate(() => window.__typed);
  const fa = await text(a), fc = await text(c);
  check('F: continuous typing into a dying service: each key once', fa.length === baseF.length + nf + ' [F-after-sync]'.length && count(fa, '[F-after-sync]') === 1, `${nf} f typed, ${baseF.length} -> ${fa.length}`);
  check('F: both windows and the file equal', fa === fc && disk() === fa, `a ${fa.length}, c ${fc.length}, file ${disk().length}`);
  // G: keys that equal their neighbour (Enter after an empty line, "that " after "that ") typed into a dying service and never confirmed must be put
  // back after the new epoch, not mistaken for already delivered (they used to vanish).
  await typeAt(a, 'beta.', ' that '); await sleep(3500);
  const baseG = await text(a);
  fs.writeFileSync('/out/restart', '1');
  await a.waitForFunction(() => !window.__osos.S.live.connected, null, { timeout: 30000, polling: 5 });
  await a.evaluate(() => { const v = window.__osos.source.view; let t = v.state.doc.toString();
    const i = t.indexOf(' that \n\n') + ' that \n'.length; v.dispatch({ changes: { from: i, insert: '\n' } });   // Enter on the empty line
    t = v.state.doc.toString(); const j = t.indexOf(' that ') + ' that '.length; v.dispatch({ changes: { from: j, insert: 'that ' } }); });   // "that " after "that "
  const expG = (() => { const i = baseG.indexOf(' that \n\n') + ' that \n'.length; let t = baseG.slice(0, i) + '\n' + baseG.slice(i); const j = t.indexOf(' that ') + ' that '.length; return t.slice(0, j) + 'that ' + t.slice(j); })();
  await a.waitForFunction(() => window.__osos.S.live.synced, null, { timeout: 30000, polling: 5 });
  await sleep(3500);
  const ga = await text(a), gc = await text(c);
  check('G: unconfirmed Enter after an empty line and "that " after "that " are kept', ga === expG, `${baseG.length} -> ${ga.length}, expected ${expG.length}`);
  check('G: both windows and the file equal', ga === gc && disk() === ga, `a ${ga.length}, c ${gc.length}, file ${disk().length}`);
  await b.close(); console.log(fail ? 'FAILED ' + fail : 'ALL PASS'); process.exit(fail ? 1 : 0);
})();
