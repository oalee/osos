const { chromium } = require('playwright');
const BASE = 'http://127.0.0.1:8121/a/';
const sizes = { desktop: { width: 1366, height: 768 }, phone: { width: 375, height: 667 } };
(async () => {
  const b = await chromium.launch(); let fail = 0;
  const ok = (c, m) => { console.log((c ? 'PASS ' : 'FAIL ') + m); if (!c) fail = 1; };
  for (const [name, vp] of Object.entries(sizes)) {
    for (const scheme of ['light', 'dark']) {
      const ctx = await b.newContext({ viewport: vp, colorScheme: scheme, isMobile: name === 'phone', hasTouch: name === 'phone' });
      const p = await ctx.newPage(); let clicks = 0; const tag = `${name}/${scheme}`;
      const click = async (loc) => { await loc.first().click(); clicks++; await p.waitForTimeout(150); };
      const last = () => p.locator('.col:visible').last();
      const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('console', m => m.type() === 'error' && errs.push(m.text()));
      await p.goto(BASE); await p.waitForSelector('.col');
      // task 1: what is OSOS (0 clicks)
      ok(await p.locator('h1').innerText() === 'OSOS: Open Source Open Science', tag + ' t1 name');
      ok(/open science put into practice/i.test(await p.locator('.col').first().innerText()), tag + ' t1 plain text');
      ok(await p.evaluate(() => document.querySelector('.col p').getBoundingClientRect().bottom <= innerHeight), tag + ' t1 paragraph in first screen');
      const h0 = await p.evaluate(() => document.documentElement.scrollHeight);
      ok(h0 <= 3 * vp.height, `${tag} home height ${h0} <= ${3 * vp.height}`);
      await p.screenshot({ path: `/out/shot-${name}-${scheme}-home.png` });
      // task 2: the problem, and the proposal that answers it
      await click(p.locator('#thread-hero'));
      await click(p.locator('.list.steps button', { hasText: 'Problem' }));
      ok(/organised campaigns|manipulate/i.test(await last().innerText()), tag + ' t2 problem text');
      await click(last().locator('.next-btn'));
      ok(/Proposal|methodology/i.test(await last().locator('.kind').first().innerText()), tag + ' t2 proposal opened');
      // task 3: video slot and prerequisite
      await click(last().locator('.next-btn'));
      ok(/Video coming: script and storyboard/.test(await last().innerText()), tag + ' t3 video slot');
      await click(last().locator('.next-btn'));
      ok(/Deliberate, systematic|push people towards/.test(await last().innerText()), tag + ' t3 propaganda prerequisite');
      // task 4: the paper at a chosen depth
      await click(last().locator('.next-btn'));
      ok(/choose your depth/i.test(await last().innerText()) && /Woman Life Freedom/.test(await last().innerText()), tag + ' t4 paper with depth choice');
      ok(clicks <= 6, `${tag} clicks for tasks 1-4: ${clicks} (<= 6)`);
      await p.screenshot({ path: `/out/shot-${name}-${scheme}-paper.png` });
      // task 5: next proposal and the finances link
      await click(last().locator('.next-btn'));
      ok(/label/i.test(await last().innerText()) && await last().locator('.next-btn[href$="/en/finances/"]').count() === 1, tag + ' t5 next proposal + finances link');
      // connections of propaganda (map)
      await p.goto(BASE + '#/propaganda/propaganda~map'); await p.waitForSelector('svg.map');
      ok(await p.locator('svg.map .node').count() >= 3, tag + ' map renders');
      await p.screenshot({ path: `/out/shot-${name}-${scheme}-map.png` });
      const sw = await p.evaluate(() => [document.documentElement.scrollWidth, innerWidth]);
      ok(sw[0] <= sw[1], `${tag} no horizontal scroll (${sw[0]} <= ${sw[1]})`);
      ok(/Variant A · switch to B · C · current site/.test(await p.locator('.bar').innerText()), tag + ' bottom bar');
      ok(await p.locator('meta[name=robots]').getAttribute('content') === 'noindex, nofollow', tag + ' noindex');
      ok(errs.length === 0, tag + ' no console errors ' + errs.join('|'));
      await ctx.close();
    }
  }
  await b.close(); process.exit(fail);
})();
