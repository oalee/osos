const { chromium } = require('playwright');
const B = 'http://127.0.0.1:8094';
(async () => {
  const b = await chromium.launch(); let fail = 0;
  const ok = (c, m) => { console.log((c ? 'PASS ' : 'FAIL ') + m); if (!c) fail = 1; };
  for (const [key, id, hash] of [['people','2026-12-12-92f60f7','people'],['knowledge','2026-12-12-dc1f79d','knowledge'],['platform','2026-12-12-cc4c67f','osos'],['ideas','2026-12-12-84521c1','ideas']]) {
    for (const [name, vp] of [['desk', {width:1366,height:800}], ['phone', {width:375,height:700}]]) {
      const p = await (await b.newContext({ viewport: vp })).newPage();
      const reqs = [], bad = [];
      p.on('request', r => { const u = new URL(r.url()); if (u.origin === B) reqs.push(u.pathname); });
      p.on('response', r => { if (r.status() >= 400 && r.url().startsWith(B)) bad.push(r.status() + ' ' + r.url()); });
      await p.goto(`${B}/v/${key}/${id}/`); await p.waitForTimeout(2500);
      const api = reqs.filter(x => x.startsWith('/api/') && x !== '/api/doors.json'), own = reqs.filter(x => x.startsWith(`/v/${key}/${id}/api/`));
      ok(api.length === 0, `${key} ${name}: no request to the live /api/ (${api.slice(0,3)})`);
      ok(own.length > 0, `${key} ${name}: ${own.length} data files from its own folder`);
      ok(bad.length === 0, `${key} ${name}: no failed requests ${bad.slice(0,3)}`);
      ok(await p.locator('#osos-vbar').count() === 1, `${key} ${name}: version bar`);
      await p.screenshot({ path: `/out/app-${key}-${name}.png` });
    }
  }
  await b.close(); process.exit(fail);
})();
