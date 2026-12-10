const { chromium } = require('playwright');
const BASE = 'http://127.0.0.1:8121/c/';
const sizes = { desktop: { width: 1366, height: 768 }, phone: { width: 375, height: 667 } };
(async () => {
  const b = await chromium.launch(); let fail = 0;
  const ok = (c, m) => { console.log((c ? 'PASS ' : 'FAIL ') + m); if (!c) fail = 1; };
  for (const [name, vp] of Object.entries(sizes)) {
    for (const scheme of ['light', 'dark']) {
      const ctx = await b.newContext({ viewport: vp, colorScheme: scheme, isMobile: name === 'phone', hasTouch: name === 'phone' });
      const p = await ctx.newPage(); let clicks = 0; const tag = `${name}/${scheme}`;
      const click = async (loc) => { await loc.first().click(); clicks++; await p.waitForTimeout(200); };
      const body = () => p.locator('.doc .body');
      const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('console', m => m.type() === 'error' && errs.push(m.text()));
      await p.goto(BASE); await p.waitForSelector('.rows button');
      ok(await p.locator('h1').innerText() === 'OSOS: Open Source Open Science', tag + ' t1 name');
      ok(await p.locator('.rows button[data-id=osos]').count() === 1, tag + ' t1 OSOS row with sentence on home');
      ok(await p.evaluate(() => document.querySelector('.rows button').getBoundingClientRect().top < innerHeight), tag + ' t1 list starts in first screen');
      const h0 = await p.evaluate(() => document.documentElement.scrollHeight);
      ok(h0 <= 3 * vp.height, `${tag} home height ${h0} <= ${3 * vp.height}`);
      await p.screenshot({ path: `/out/shot-${name}-${scheme}-home.png` });
      await click(p.locator('.rows button[data-id=osos]'));
      ok(/open science put into practice/i.test(await body().innerText()), tag + ' t1 plain paragraph (doc opened)');
      await click(p.locator('#app .tabs button', { hasText: 'The first case' }));
      ok(/organised campaigns|manipulate/i.test(await body().innerText()), tag + ' t2 problem');
      await click(body().locator('.next'));
      ok(/proposal/i.test(await p.locator('.meta').first().innerText()), tag + ' t2 proposal');
      await click(body().locator('.next'));
      ok(/Video coming: script and storyboard/.test(await body().innerText()), tag + ' t3 video slot');
      await click(body().locator('.next'));
      ok(/Deliberate, systematic|push people towards/.test(await body().innerText()), tag + ' t3 propaganda');
      await click(body().locator('.next'));
      ok(/choose your depth/i.test(await body().innerText()) && /Woman Life Freedom/.test(await p.locator('h1').innerText()), tag + ' t4 paper + depth');
      ok(clicks <= 6, `${tag} clicks for tasks 1-4: ${clicks} (<= 6)`);
      await p.screenshot({ path: `/out/shot-${name}-${scheme}-paper.png` });
      await click(body().locator('.next'));
      ok(/label/i.test(await body().innerText()) && await body().locator('.next[href$="/en/finances/"]').count() === 1, tag + ' t5 next proposal + finances');
      await p.locator('.tabs button', { hasText: 'Edit' }).click(); await p.waitForTimeout(150);
      ok(/Editor coming/.test(await body().innerText()) && await body().locator('textarea').count() === 1, tag + ' edit tab placeholder + source pane');
      await p.screenshot({ path: `/out/shot-${name}-${scheme}-edit.png` });
      await p.locator('.tabs button', { hasText: 'History' }).click(); await p.waitForTimeout(150);
      ok(/Version slider coming/.test(await body().innerText()), tag + ' history tab');
      const sw = await p.evaluate(() => [document.documentElement.scrollWidth, innerWidth]);
      ok(sw[0] <= sw[1], `${tag} no horizontal scroll (${sw[0]} <= ${sw[1]})`);
      ok(/Variant C · switch to A · B · current site/.test(await p.locator('.bar').innerText()), tag + ' bottom bar');
      ok(await p.locator('meta[name=robots]').getAttribute('content') === 'noindex, nofollow', tag + ' noindex');
      ok(errs.length === 0, tag + ' no console errors ' + errs.join('|'));
      await ctx.close();
    }
  }
  await b.close(); process.exit(fail);
})();
