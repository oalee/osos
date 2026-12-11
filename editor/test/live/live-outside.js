// Live: saved status, outside change (an agent edits the file on disk) in both windows with a banner, outside change while typing, Rich <-> Source, guest invite button.
const { chromium } = require('playwright'); const fs = require('fs');
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let fail = 0; const check = (n, ok, x = '') => { console.log((ok ? 'PASS ' : 'FAIL ') + n + (x ? '  ' + x : '')); if (!ok) fail++; };
async function open(b, url) {
  const c = await b.newContext({ viewport: { width: 1366, height: 768 } });
  await c.addInitScript(() => localStorage.setItem('osos-editor-view', 'source'));
  const p = await c.newPage(); p.on('pageerror', (e) => { console.log('PAGEERROR', e.message); fail++; });
  await p.goto(url); await p.waitForSelector('#file-list .file'); await p.click('#file-list .file[data-id="Scratch/note.md"]');
  await p.waitForFunction(() => window.__osos.S.live && window.__osos.S.live.synced, null, { timeout: 15000 });
  return p;
}
(async () => {
  const b = await chromium.launch(); const a = await open(b, process.env.URL0), c = await open(b, process.env.URL1);
  // saved status
  await a.evaluate(() => { const v = window.__osos.source.view; v.focus(); v.dispatch({ selection: { anchor: v.state.doc.length - 1 } }); });
  await a.keyboard.type(' Typed by A.'); await sleep(3500);
  check('status line: all changes saved', /All changes saved/.test(await a.innerText('#status-text')), await a.innerText('#status-text'));
  check('file on disk has the text (no Save button)', fs.readFileSync('/scratch/note.md', 'utf8').includes('Typed by A.'));
  // outside change: an agent edits the file on disk
  const t0 = Date.now();
  fs.writeFileSync('/scratch/note.md', fs.readFileSync('/scratch/note.md', 'utf8').replace('First paragraph here about alpha.', 'First paragraph here about alpha. AGENT-EDIT-ONE.'));
  const w = async (p) => { for (let i = 0; i < 100; i++) { if ((await p.evaluate(() => window.__osos.source.get())).includes('AGENT-EDIT-ONE')) return Date.now() - t0; await sleep(100); } return -1; };
  const ta = await w(a), tc = await w(c);
  check('outside change appears in both windows', ta >= 0 && tc >= 0, ta + 'ms / ' + tc + 'ms');
  check('banner shown in both', /outside the editor/.test(await a.innerText('#banner')) && /outside the editor/.test(await c.innerText('#banner')), await a.innerText('#banner'));
  check('A\'s earlier typing survived', (await a.evaluate(() => window.__osos.source.get())).includes('Typed by A.'));
  await a.screenshot({ path: '/out/d-live-outside.png' });
  // outside change while B is typing in another paragraph (merge, nothing lost)
  await c.evaluate(() => { const v = window.__osos.source.view; const t = v.state.doc.toString(); v.focus(); v.dispatch({ selection: { anchor: t.indexOf('gamma') } }); });
  const t1 = Date.now();
  const typing = (async () => { for (let i = 0; i < 40; i++) { await c.keyboard.type('g'); await sleep(50); } })();
  await sleep(700);
  fs.writeFileSync('/scratch/note.md', fs.readFileSync('/scratch/note.md', 'utf8').replace('Second paragraph about beta.', 'Second paragraph about beta. AGENT-EDIT-TWO.'));
  await typing; await sleep(4000);
  const xa = await a.evaluate(() => window.__osos.source.get()), xc = await c.evaluate(() => window.__osos.source.get());
  check('typing + outside change: identical, nothing lost', xa === xc && xa.includes('AGENT-EDIT-TWO') && (xa.match(/g/g) || []).length > 40 && xa.includes('Typed by A.'));
  await sleep(1500);
  const disk = fs.readFileSync('/scratch/note.md', 'utf8'); check('disk equals the shared text', disk === xa);
  // Rich text still works (stage 1 autosave) and Source returns live
  await a.click('#view-switch button[data-view="rich"]'); await a.waitForSelector('.rich-doc p'); await sleep(500);
  check('Rich view shows live text, not live-connected', (await a.evaluate(() => window.__osos.rich.editor.getText())).includes('AGENT-EDIT-TWO') && !(await a.evaluate(() => !!window.__osos.S.live)));
  await a.click('#view-switch button[data-view="source"]'); await a.waitForFunction(() => window.__osos.S.live && window.__osos.S.live.synced, null, { timeout: 15000 });
  check('back in Source: live again', true);
  // guests button
  await a.click('#btn-guest'); await a.click('text=Create guest link'); await a.waitForSelector('.guest-out b');
  const g = await a.innerText('.guest-out b'); check('author can invite a guest, gets a random name', /^[A-Z][a-z]+ [A-Z][a-z]+$/.test(g), g);
  await a.screenshot({ path: '/out/d-guest-invite.png' });
  await b.close(); process.exit(fail ? 1 : 0);
})();
