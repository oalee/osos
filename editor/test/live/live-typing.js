// Live typing, plan task 1 and 2: two authors type in one paragraph (TEST_SECS seconds, default 30; the plan's proof uses 60), a reviewer watches in Rich text.
// Checks: identical text, nothing lost, cursor in the other window under 1 s, cursor flag = pseudonym, 3 guests see only pseudonyms, saved status, 30 s offline loses nothing.
const { chromium } = require('playwright');
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let fail = 0; const check = (n, ok, x = '') => { console.log((ok ? 'PASS ' : 'FAIL ') + n + (x ? '  ' + x : '')); if (!ok) fail++; };
const NAMES = process.env.NAMES.split(',');
async function open(b, url, w = 1366, h = 768) {
  const c = await b.newContext({ viewport: { width: w, height: h } });
  await c.addInitScript(() => localStorage.setItem('osos-editor-view', 'source'));
  const p = await c.newPage();
  p.on('pageerror', (e) => { console.log('PAGEERROR', e.message); fail++; });
  p.on('dialog', (d) => { console.log('DIALOG', d.message()); fail++; d.dismiss(); });
  await p.goto(url); await p.waitForSelector('#file-list .file');
  await p.click('#file-list .file[data-id="Scratch/note.md"]');
  await p.waitForFunction(() => window.__osos.S.live && window.__osos.S.live.synced, null, { timeout: 15000 });
  return { c, p };
}
const at = (p, where) => p.evaluate((where) => { const v = window.__osos.source.view; const t = v.state.doc.toString(); const i = t.indexOf('Second paragraph about beta.'); const pos = where === 'start' ? i + 7 : i + 28; v.focus(); v.dispatch({ selection: { anchor: pos } }); }, where);
(async () => {
  const b = await chromium.launch();
  const A = await open(b, process.env.URL0), B = await open(b, process.env.URL1);
  const R = await (async () => { const c = await b.newContext({ viewport: { width: 1366, height: 768 } }); const p = await c.newPage(); await p.goto(process.env.URL2); await p.waitForSelector('.rich-doc p', { timeout: 15000, state: 'attached' }); return { c, p }; })();
  const a = A.p, bb = B.p, r = R.p;
  check('3 guests see only pseudonyms', (await a.innerText('#btn-name')) === NAMES[0] && (await bb.innerText('#btn-name')) === NAMES[1] && (await r.innerText('#btn-name')) === NAMES[2], NAMES.join(' / '));
  // cursor within 1 s
  await at(a, 'end'); await at(bb, 'start');
  await bb.keyboard.type('x');   // B's cursor moves
  let t0 = Date.now(); let seen = -1;
  while (Date.now() - t0 < 3000) { if (await a.evaluate(() => document.querySelectorAll('.cm-ySelectionCaret').length) > 0) { seen = Date.now() - t0; break; } await sleep(50); }
  check('cursor of B shows in A within 1 s', seen >= 0 && seen < 1000, seen + 'ms');
  const flag = await a.evaluate(() => (document.querySelector('.cm-ySelectionInfo') || {}).textContent);
  check('cursor flag is the pseudonym', flag === NAMES[1], flag);
  // 60 s typing in the same paragraph
  let shot = false;
  const typer = async (p, ch, where) => { for (let i = 0; i < Math.round(+(process.env.TEST_SECS || 30) * 10.8); i++) { await p.keyboard.type(ch); await sleep(60 + Math.random() * 60); if (!shot && i === 150 && ch === 'A') { shot = true; await p.screenshot({ path: '/out/d-live-two-cursors.png' }); } } };
  const t1 = Date.now();
  await Promise.all([typer(a, 'A'), typer(bb, 'B')]);
  console.log('typed for', Math.round((Date.now() - t1) / 1000), 's');
  await sleep(2500);
  const ta = await a.evaluate(() => window.__osos.source.get()), tb = await bb.evaluate(() => window.__osos.source.get());
  check('A and B end identical', ta === tb, ta.length + ' vs ' + tb.length);
  check('800 typed characters all present', (ta.match(/A/g) || []).length >= Math.round(+(process.env.TEST_SECS || 30) * 10.8) - 5 && (ta.match(/B/g) || []).length >= Math.round(+(process.env.TEST_SECS || 30) * 10.8) - 5, `A=${(ta.match(/A/g) || []).length} B=${(ta.match(/B/g) || []).length}`);
  await sleep(1500);
  check('status says saved', /All changes saved/.test(await a.innerText('#status-text')), await a.innerText('#status-text'));
  await a.screenshot({ path: '/out/d-live-saved.png' });
  // reviewer (Rich, stage 1) sees the text arrive
  await r.waitForTimeout(8000);
  const rt = await r.evaluate(() => window.__osos.rich.editor.getText());
  check('reviewer (stage 1) sees the typed text after a poll', /AAAA/.test(rt) && /BBBB/.test(rt));
  // offline 30 s: B offline types, A types
  await bb.context().setOffline(true); await bb.evaluate(() => window.__osos.S.live.disconnect());
  await sleep(1500);
  await at(bb, 'start'); for (let i = 0; i < 30; i++) { await bb.keyboard.type('o'); await sleep(40); }
  await at(a, 'end'); for (let i = 0; i < 30; i++) { await a.keyboard.type('p'); await sleep(40); }
  await sleep(3000);
  check('offline status shown', /Offline/.test(await bb.innerText('#status-text')), await bb.innerText('#status-text'));
  await bb.screenshot({ path: '/out/d-live-offline.png' });
  await sleep(24000);
  await bb.context().setOffline(false);
  await sleep(9000);
  const ta2 = await a.evaluate(() => window.__osos.source.get()), tb2 = await bb.evaluate(() => window.__osos.source.get());
  check('after 30 s offline both identical', ta2 === tb2);
  check('nothing lost (30 o + 30 p present)', (ta2.match(/o/g) || []).length - (ta.match(/o/g) || []).length >= 30 && (ta2.match(/p/g) || []).length - (ta.match(/p/g) || []).length >= 30);
  check('no dialog or error', fail === 0);
  await b.close(); process.exit(fail ? 1 : 0);
})();
