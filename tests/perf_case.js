/* First draw of a case page on a throttled phone: Chromium 375x667, CPU 4x, cold cache.
   Reports, per network profile, when the title, part 1 and the watch link are drawn, and which requests had started by then
   (content.json must not be among them).  Run (the preview must be up):
     sg docker -c "docker run --rm --network host -v $PWD/tests:/out -w /tmp mcr.microsoft.com/playwright:v1.49.0-noble \
        sh -c 'npm i -s playwright@1.49.0 >/dev/null 2>&1 && cp /out/perf_case.js x.js && node x.js'"
   Env: BASE (default http://127.0.0.1:8094), PATHS (comma list, default /en/case/wlf-propaganda/), RUNS (default 3).
   Budget (docs/PLAN-2026-12-11-AFTERNOON.md item 1): <= 2.0 s on slow 4G, <= 6 s on slow 3G. Exit 1 when exceeded. */
const { chromium } = require('playwright');
const BASE = process.env.BASE || 'http://127.0.0.1:8094';
const PATHS = (process.env.PATHS || '/en/case/wlf-propaganda/,/en/case/').split(',');
const RUNS = +(process.env.RUNS || 3);
const PROFILES = [
  { name: 'slow 4G', down: 1.6e6 / 8, up: 750e3 / 8, latency: 562, budget: 2.0 },
  { name: 'slow 3G', down: 400e3 / 8, up: 400e3 / 8, latency: 2000, budget: 6.0 },
];
(async () => {
  const browser = await chromium.launch();
  let fail = false;
  for (const path of PATHS) for (const pr of PROFILES) {
    const times = [];
    let early = [];
    for (let i = 0; i < RUNS; i++) {
      const ctx = await browser.newContext({ viewport: { width: 375, height: 667 }, deviceScaleFactor: 2 });
      const page = await ctx.newPage();
      const errs = []; page.on('pageerror', e => errs.push(String(e))); page.on('console', m => { if (m.type() === 'error' && !/status of 40[34]/.test(m.text())) errs.push(m.text()); });
      const cdp = await ctx.newCDPSession(page);
      await cdp.send('Network.enable'); await cdp.send('Network.setCacheDisabled', { cacheDisabled: true });
      await cdp.send('Emulation.setCPUThrottlingRate', { rate: 4 });
      await cdp.send('Network.emulateNetworkConditions', { offline: false, latency: pr.latency, downloadThroughput: pr.down, uploadThroughput: pr.up });
      await page.addInitScript(() => {
        window.__drawn = null;
        const t = () => { const h = document.querySelector('#story h1'), p = document.querySelector('#story .part') || (document.querySelectorAll('#story .caselist-items li').length >= 2 ? document.querySelector('#story .caselist-items') : null), w = document.querySelector('#story .watchlink');
          if (h && p && (w || !/^\/en\/case\/wlf-propaganda/.test(location.pathname)) && h.getBoundingClientRect().height > 0) { window.__drawn = performance.now(); } else requestAnimationFrame(t); };
        requestAnimationFrame(t);
      });
      await page.goto(BASE + path, { waitUntil: 'commit', timeout: 60000 });
      await page.waitForFunction(() => window.__drawn !== null, null, { timeout: 60000, polling: 50 });
      const r = await page.evaluate(() => ({ t: window.__drawn, res: performance.getEntriesByType('resource').map(e => [e.name.replace(location.origin, ''), Math.round(e.startTime)]) }));
      times.push(r.t / 1000);
      early = r.res.filter(x => x[1] <= r.t).map(x => x[0]);
      if (errs.length) { console.log('  page errors:', errs); fail = true; }
      await ctx.close();
    }
    times.sort((a, b) => a - b);
    const med = times[Math.floor(times.length / 2)];
    const bad = early.some(u => /content\.json/.test(u));
    console.log(`${path} ${pr.name}: first draw ${times.map(x => x.toFixed(2)).join(' / ')} s, median ${med.toFixed(2)} s (budget ${pr.budget}); requests started by then: ${early.join(', ')}${bad ? '  <-- content.json too early' : ''}`);
    if (med > pr.budget || bad) fail = true;
  }
  await browser.close();
  process.exit(fail ? 1 : 0);
})();
