// R5: Ask the data. The reviewer fills the form; one file per request lands in the private requests root; the author sees it there.
const { chromium } = require('playwright'); const fs = require('fs');
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let fail = 0; const check = (n, ok, x = '') => { console.log((ok ? 'PASS ' : 'FAIL ') + n + (x ? '  ' + x : '')); if (!ok) fail++; };
const SH = '/out/shots'; fs.mkdirSync(SH, { recursive: true });
async function person(b, url, w, h) {
  const c = await b.newContext({ viewport: { width: w, height: h }, hasTouch: w < 500, isMobile: w < 500, deviceScaleFactor: w < 500 ? 2 : 1 });
  const p = await c.newPage(); p.on('pageerror', (e) => { console.log('PAGEERROR', e.message); fail++; });
  await p.goto(url); await p.waitForSelector('#file-list .file', { state: 'attached', timeout: 20000 });
  await p.evaluate(() => document.querySelector('#file-list .file[data-id="Scratch/note.md"]').click());
  await p.waitForSelector('#rich .ProseMirror p', { timeout: 20000 }); await sleep(2500); return p;
}
(async () => {
  const b = await chromium.launch();
  const r = await person(b, process.env.URL1, 1366, 800);
  check('the button shows for a reviewer', await r.isVisible('#btn-ask'));
  await r.click('#btn-ask'); await sleep(500); await r.screenshot({ path: SH + '/r5-form-1366.png' });
  await r.selectOption('.modal.ask select', { index: 1 });
  await r.fill('.modal.ask textarea >> nth=0', 'Per group, the share of users who use fewer than 5 labelled hashtags.');
  await r.fill('.modal.ask textarea >> nth=1', 'print("hello")');
  await r.click('.modal.ask >> text=Send the question'); await sleep(2000);
  const rows = await r.evaluate(() => document.querySelector('.ask-mine').innerText);
  check('the request is listed as waiting', /Asked, waiting/.test(rows) && /1 waiting/.test(rows), JSON.stringify(rows));
  await r.screenshot({ path: SH + '/r5-sent-1366.png' });
  const a = await person(b, process.env.URL0, 1366, 800);
  await a.evaluate(() => { const s = document.querySelector('#root-pick'); if (s) { s.value = 'Requests'; s.dispatchEvent(new Event('change')); } }); await sleep(1500);
  const names = await a.evaluate(() => [...document.querySelectorAll('#file-list .file')].map((f) => f.dataset.id));
  console.log('AUTHOR FILES', JSON.stringify(names));
  check('the author finds one request file in the private root', names.filter((n) => /Requests\/requests\/D-/.test(n)).length === 1);
  const ph = await person(b, process.env.URL1, 375, 667);
  await ph.click('#btn-more'); await sleep(400); await ph.screenshot({ path: SH + '/r5-phone-more-375.png' });
  check('phone: Ask the data is in More', await ph.locator('.more-row', { hasText: 'Ask the data' }).count() > 0);
  await b.close(); console.log(fail ? 'FAILED ' + fail : 'ALL PASS'); process.exit(fail ? 1 : 0);
})();
