const { chromium } = require('playwright');
const BASE = 'http://127.0.0.1:8121/a/';
const sizes = { desktop: { width: 1366, height: 768 }, phone: { width: 375, height: 667 } };
(async () => {
  const b = await chromium.launch(); let fail = 0;
  const ok = (c, m) => { console.log((c ? 'PASS ' : 'FAIL ') + m); if (!c) fail = 1; };
  for (const [name, vp] of Object.entries(sizes)) {
    for (const scheme of ['light', 'dark']) {
      const ctx = await b.newContext({ viewport: vp, colorScheme: scheme, isMobile: name === 'phone', hasTouch: name === 'phone' });
      const p = await ctx.newPage(); let clicks = 0;
      const click = async (loc) => { await loc.first().click(); clicks++; await p.waitForTimeout(150); };
      const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('console', m => m.type() === 'error' && errs.push(m.text()));
      await p.goto(BASE); await p.waitForSelector('.col');
      const tag = `${name}/${scheme}`;
      // task 1: what is OSOS
      ok(await p.locator('h1').innerText() === 'OSOS: Open Source Open Science', tag + ' task1 name');
      const para = await p.locator('.col').first().innerText();
      ok(/open science put into practice/i.test(para), tag + ' task1 plain text on first screen');
      const inView = await p.evaluate(() => { const r = document.querySelector('.col p').getBoundingClientRect(); return r.bottom <= innerHeight; });
      ok(inView, tag + ' task1 paragraph inside the first screen');
      const h0 = await p.evaluate(() => document.documentElement.scrollHeight);
      ok(h0 <= 3 * vp.height, `${tag} home height ${h0} <= ${3 * vp.height}`);
      if (scheme === 'light') await p.screenshot({ path: `/out/a-${name}-home.png` });
      // task 2
      await click(p.locator('.chips button', { hasText: 'Propaganda' }).first());
      ok(/Deliberate, systematic|push people towards/.test(await p.locator('.col:visible').last().innerText()), tag + ' task2 propaganda paragraph');
      await click(p.locator('section[aria-label="Propaganda"] .rows button', { hasText: 'More detail' }));
      ok(await p.locator('.col:visible summary', { hasText: 'From Wikipedia' }).count() > 0, tag + ' task2 more detail opened');
      // task 3
      await click(p.locator('section[aria-label="Propaganda"] .rows button', { hasText: 'Connected ideas' }));
      ok(await p.locator('.col:visible svg.map .node').count() >= 3 && /Explaining propaganda/.test(await p.locator('.col:visible svg.map').innerHTML()), tag + ' task3 map with neighbours');
      if (scheme === 'light') await p.screenshot({ path: `/out/a-${name}-map.png` });
      // task 4
      await click(p.locator('section[aria-label="Propaganda"] .rows button', { hasText: 'Projects on this' }));
      await click(p.locator('.col:visible .list button', { hasText: 'Woman Life Freedom' }));
      ok(/Woman Life Freedom/.test(await p.locator('.col:visible h2').last().innerText()), tag + ' task4 WLF project open');
      ok(clicks <= 6, `${tag} clicks for tasks 2-4: ${clicks} (<= 6)`);
      const sw = await p.evaluate(() => [document.documentElement.scrollWidth, innerWidth]);
      ok(sw[0] <= sw[1], `${tag} no horizontal scroll (${sw[0]} <= ${sw[1]})`);
      const bar = await p.locator('.bar').innerText();
      ok(/Variant A · switch to B · C · current site/.test(bar), tag + ' bottom bar');
      ok(await p.locator('meta[name=robots]').getAttribute('content') === 'noindex, nofollow', tag + ' noindex');
      ok(errs.length === 0, tag + ' no console errors ' + errs.join('|'));
      if (scheme === 'light') await p.screenshot({ path: `/out/variant-a-${name}.png` });
      if (scheme === 'dark') { await p.screenshot({ path: `/out/a-${name}-dark.png` }); }
      // direct WLF chip path: 1 click
      await p.goto(BASE); await p.waitForSelector('.col');
      await p.locator('.chips button', { hasText: 'WLF project' }).click();
      ok(/Woman Life Freedom/.test(await p.locator('.col:visible h2').last().innerText()), tag + ' WLF via chip in 1 click');
      await ctx.close();
    }
  }
  await b.close(); process.exit(fail);
})();
