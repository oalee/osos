const { chromium } = require('playwright');
(async () => {
  const base = process.env.BASE || 'http://127.0.0.1:8199';
  const b = await chromium.launch();
  const shots = JSON.parse(process.env.SHOTS);
  for (const s of shots) {
    const ctx = await b.newContext({ viewport: { width: s.w, height: s.h || 800 }, extraHTTPHeaders: {} });
    if (s.cookie) await ctx.addCookies([{ name: 'osos_version', value: s.cookie, url: base }]);
    const p = await ctx.newPage();
    await p.goto(base + s.url, { waitUntil: 'networkidle' }).catch(()=>{});
    await p.waitForTimeout(s.wait || 1500);
    if (s.click) { await p.click(s.click); await p.waitForTimeout(500); }
    if (s.type) { await p.fill(s.type[0], s.type[1]); await p.waitForTimeout(1500); }
    if (s.eval) console.log(s.out, JSON.stringify(await p.evaluate(s.eval)));
    await p.screenshot({ path: '/out/' + s.out, fullPage: !!s.full });
    await ctx.close();
  }
  await b.close();
})();
