// Stage 1 collaboration test (docs/COLLAB-UX.md section 7). Runs against the PUBLIC URL with two scratch invite links.
// Setup (never print the links): add a root "Scratch" (a git copy of a chapter) to editor/config.json, create one author and one reviewer
// invite for it with editor/auth.py create(), write {"author": url, "reviewer": url} to a folder mounted as /out, run in the Playwright image
// with /shots mounted (see run.sh). Revoke and delete the scratch invites and the Scratch root afterwards.
// Source view: comment from a selection, resolve, autosave, named version.
const { chromium } = require('playwright');
const U = require('/out/urls.json');
let failed = 0; const check = (n, ok, x = '') => { console.log((ok ? 'PASS ' : 'FAIL ') + n + (x ? '  ' + x : '')); if (!ok) failed++; };
(async () => {
  const b = await chromium.launch();
  const c = await b.newContext({ viewport: { width: 1440, height: 900 } }); await c.addInitScript(() => { try { localStorage.setItem('osos-editor-view', 'rich'); } catch (e) {} }); const a = await c.newPage();   // pinned: the test switches to Source itself
  a.on('pageerror', (e) => { console.log('PAGEERROR', e.message); failed++; });
  await a.goto(U.author); await a.waitForSelector('.rich-doc p');
  await a.click('#view-switch [data-view=source]'); await a.waitForSelector('#cm .cm-content');
  await a.evaluate(() => { const v = window.__osos.source.view; const t = v.state.doc.toString(); const i = t.indexOf('elucidates the core'); v.focus(); v.dispatch({ selection: { anchor: i, head: i + 19 } }); });
  await a.waitForSelector('#chip.on'); await a.click('#chip'); await a.waitForFunction(() => document.activeElement.classList.contains('draft-in'));
  await a.keyboard.type('Source-view comment'); await a.keyboard.press('Enter'); await a.waitForTimeout(2500);
  check('source: comment mark with id in text', await a.evaluate(() => /\{==elucidates the core==\}\{>>c[a-z0-9]{5}<<\}/.test(window.__osos.source.get())));
  check('source: card in preview margin', await a.evaluate(() => [...document.querySelectorAll('#preview-margin .card')].some((c) => c.textContent.includes('Source-view comment'))));
  await a.screenshot({ path: '/shots/collab1-source-author.png' });
  await a.click('#preview-margin .card >> text=Resolve'); await a.waitForTimeout(2000);
  check('source: resolve keeps thread, text back', await a.evaluate(() => !window.__osos.source.get().includes('{==') && Object.values(window.__osos.S.threads).some((t) => t.status === 'resolved')));
  // plain edit then leave -> commit on leaving
  await a.evaluate(() => { const v = window.__osos.source.view; v.dispatch({ changes: { from: 0, insert: '' } }); const t = v.state.doc.toString(); const i = t.indexOf('Chapter 5'); v.dispatch({ changes: { from: i, to: i + 9, insert: 'Chapter Five' } }); });
  await a.waitForFunction(() => document.querySelector('#status-text').textContent.startsWith('All changes saved'), null, { timeout: 8000 });
  check('autosave status line', true);
  await a.click('#btn-version'); await a.fill('.modal input', 'Draft sent to committee'); await a.keyboard.press('Enter'); await a.waitForFunction(() => document.querySelector('#toast').textContent.includes('Draft sent to committee'));
  check('named version toast', (await a.innerText('#toast')).includes('Draft sent to committee'));
  await a.goto('about:blank'); await a.waitForTimeout(1500);
  await b.close(); console.log(failed ? 'FAILED ' + failed : 'ALL PASS');
})();
