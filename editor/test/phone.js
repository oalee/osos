// Stage 1 collaboration test (docs/COLLAB-UX.md section 7). Runs against the PUBLIC URL with two scratch invite links.
// Setup (never print the links): add a root "Scratch" (a git copy of a chapter) to editor/config.json, create one author and one reviewer
// invite for it with editor/auth.py create(), write {"author": url, "reviewer": url} to a folder mounted as /out, run in the Playwright image
// with /shots mounted (see run.sh). Revoke and delete the scratch invites and the Scratch root afterwards.
// Phone (375 px), "since your last visit" line, change from outside the editor (needs the Scratch folder mounted as /scratch).
const { chromium, devices } = require('playwright');
const U = require('/out/urls.json');
let failed = 0; const check = (n, ok, x = '') => { console.log((ok ? 'PASS ' : 'FAIL ') + n + (x ? '  ' + x : '')); if (!ok) failed++; };
const wait = async (page, fn, arg, ms = 16000) => { const t = Date.now(); try { await page.waitForFunction(fn, arg, { timeout: ms, polling: 300 }); return Date.now() - t; } catch { return -1; } };
(async () => {
  const b = await chromium.launch();
  // author first visit, then leaves (marks "last seen")
  let ac = await b.newContext({ viewport: { width: 1440, height: 900 } }); await ac.addInitScript(() => localStorage.setItem('osos-editor-view', 'rich')); let a = await ac.newPage();   // this test is about Rich text
  await a.goto(U.author); await a.waitForSelector('.rich-doc p'); await a.waitForTimeout(1500); await a.close(); await ac.close();
  await new Promise((r) => setTimeout(r, 1500));
  // reviewer on a phone
  const rc = await b.newContext({ viewport: { width: 375, height: 760 }, hasTouch: true, isMobile: true, deviceScaleFactor: 2 });
  const r = await rc.newPage(); r.on('pageerror', (e) => { console.log('PAGEERROR', e.message); failed++; });
  await r.goto(U.reviewer); await r.waitForSelector('.rich-doc p'); await r.waitForTimeout(1200);
  await r.screenshot({ path: '/shots/collab1-phone-open.png' });
  const ov = await r.evaluate(() => ({ sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth, files: getComputedStyle(document.querySelector('#files')).display }));
  check('375px: no sideways scroll', ov.sw <= ov.cw, JSON.stringify(ov));
  check('375px: file list hidden by default', ov.files === 'none');
  // 2 taps: tap paragraph, tap Comment
  const p = r.locator('.rich-doc p', { hasText: 'This section elucidates' }).first();
  await p.tap();
  await r.locator('#toolbar >> text=Comment').tap();
  await r.waitForSelector('.draft-in');
  check('phone: comment box opens as bottom sheet after 2 taps', await r.evaluate(() => document.querySelector('#sheet').classList.contains('on')));
  await r.screenshot({ path: '/shots/collab1-phone-comment.png' });
  await r.keyboard.type('Please add a reference for this claim.');
  await r.screenshot({ path: '/shots/collab1-phone-comment-typed.png' });
  await r.locator('#sheet >> text=Send').tap();
  await r.waitForTimeout(1500);
  check('phone: thread created', await r.evaluate(() => Object.keys(window.__osos.S.threads).length === 1));
  await r.waitForTimeout(400);
  await r.screenshot({ path: '/shots/collab1-phone-sheet.png' });
  const ov2 = await r.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth);
  check('375px with sheet: no sideways scroll', ov2);
  // Files menu on phone
  await r.locator('#sheet-close').tap(); await r.locator('#btn-files').tap(); await r.waitForTimeout(300);
  await r.screenshot({ path: '/shots/collab1-phone-chapters.png' });
  // second comment from reviewer on desktop-ish: a suggestion
  await rc.close();
  // author returns: since line
  ac = await b.newContext({ viewport: { width: 1440, height: 900 } }); await ac.addInitScript(() => localStorage.setItem('osos-editor-view', 'rich')); a = await ac.newPage();
  await a.goto(U.author); await a.waitForSelector('.rich-doc p'); await a.waitForTimeout(1500);
  const since = await a.evaluate(() => document.querySelector('#revbar .since').textContent);
  check('since line', /Since .*Test Supervisor left 1 comment/.test(since), since);
  await a.click('#revbar .since >> text=Show'); await a.waitForTimeout(800);
  check('Show marks the card', await a.evaluate(() => !!document.querySelector('.card.new')));
  await a.screenshot({ path: '/shots/collab1-since.png' });
  // external change banner: edit file on disk from outside
  require('fs').appendFileSync('/scratch/wlf-paper-5-propaganda-analysis.md', '\nAn outside line.\n');
  const ext = await wait(a, () => document.querySelector('#banner').classList.contains('on') && document.querySelector('#banner').textContent.includes('outside the editor'), null, 12000);
  check('external change shows banner', ext >= 0, ext + 'ms');
  check('external text appears', await a.evaluate(() => window.__osos.rich.commit().includes('An outside line.')));
  await a.screenshot({ path: '/shots/collab1-external.png' });
  await b.close();
  console.log(failed ? 'FAILED ' + failed : 'ALL PASS');
})();
