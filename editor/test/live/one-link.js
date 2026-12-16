// R4: one invite link. The editor is reached through /edit/ (as behind the site), the link is a bundle invite.
const { chromium } = require('playwright'); const fs = require('fs');
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let fail = 0; const check = (n, ok, x = '') => { console.log((ok ? 'PASS ' : 'FAIL ') + n + (x ? '  ' + x : '')); if (!ok) fail++; };
const SH = '/out/shots'; fs.mkdirSync(SH, { recursive: true });
(async () => {
  const b = await chromium.launch();
  const c = await b.newContext({ viewport: { width: 1366, height: 800 } });
  const origin = 'http://127.0.0.1:8230';
  await c.route(origin + '/edit/**', async (route) => {
    const u = new URL(route.request().url()); const rest = u.pathname.replace(/^\/edit/, '') || '/';
    const r = await route.fetch({ url: origin + rest + u.search, headers: { ...route.request().headers(), 'x-forwarded-prefix': '/edit', 'x-forwarded-host': 'ososcience.duckdns.org', 'x-forwarded-proto': 'https' }, maxRedirects: 0 });
    console.log('ROUTE', u.pathname, '->', rest, r.status());
    if (r.status() === 302) { const h = r.headers(); await route.fulfill({ status: 200, headers: { 'set-cookie': h['set-cookie'], 'content-type': 'text/html' }, body: `<script>location.replace(${JSON.stringify(h.location)})</script>` }); return; }
    await route.fulfill({ response: r });
  });
  const p = await c.newPage(); p.on('pageerror', (e) => { console.log('PAGEERROR', e.message); fail++; });
  p.on('response', async (r) => { console.log('RESP', r.status(), r.url().replace(origin, '').slice(0, 60)); if (r.status() === 404) console.log('BODY', (await r.text()).slice(0, 200)); }); p.on('console', (m) => m.type() === 'error' && console.log('CONSOLE', m.text().slice(0, 150)));
  const tok = new URL(process.env.URL0).pathname.split('/').pop();
  await p.goto(origin + '/edit/i/' + tok); await p.waitForSelector('#file-list .file', { state: 'attached', timeout: 20000 }); await sleep(1500);
  const st = await p.evaluate(() => ({ hash: location.hash, s: sessionStorage.getItem('osos.chipin'), l: localStorage.getItem('osos-editor-i') }));
  check('the token is kept for the ideas workspace and removed from the address', st.s === tok && st.l === tok && !/osos-i/.test(st.hash), JSON.stringify({ hash: st.hash }));
  const links = await p.evaluate(() => ({ ideas: document.querySelector('#bar-ideas').hidden ? null : document.querySelector('#bar-ideas').href.replace(/i=[^#]*/, 'i=TOKEN'), data: document.querySelector('#bar-data').hidden ? null : document.querySelector('#bar-data').href }));
  console.log('LINKS', JSON.stringify(links));
  check('J10: the bar shows Ideas (the ideas of THIS paper, with the same token) and Data', /\/explore\/\?i=TOKEN#\/r\/wlf-propaganda$/.test(links.ideas || '') && /\/#dataset$/.test(links.data || ''));
  await p.screenshot({ path: SH + '/r4-bar-1366.png' });
  await b.close(); console.log(fail ? 'FAILED ' + fail : 'ALL PASS'); process.exit(fail ? 1 : 0);
})();
