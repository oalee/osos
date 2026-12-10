const { chromium } = require('playwright');
const BASE = 'http://127.0.0.1:8121/b/';
const sizes = { desktop: { width: 1366, height: 768 }, phone: { width: 375, height: 667 } };
(async () => {
  const b = await chromium.launch(); let fail = 0;
  const ok = (c, m) => { console.log((c ? 'PASS ' : 'FAIL ') + m); if (!c) fail = 1; };
  for (const [name, vp] of Object.entries(sizes)) {
    for (const scheme of ['light', 'dark']) {
      const ctx = await b.newContext({ viewport: vp, colorScheme: scheme, isMobile: name === 'phone', hasTouch: name === 'phone' });
      const p = await ctx.newPage(); let clicks = 0; const tag = `${name}/${scheme}`;
      const click = async (loc) => { await loc.first().click(); clicks++; await p.waitForTimeout(200); };
      const card = () => p.locator('#card');
      const errs = []; p.on('pageerror', e => errs.push(e.message)); p.on('console', m => m.type() === 'error' && errs.push(m.text()));
      await p.goto(BASE); await p.waitForSelector('#card h2');
      ok(await p.locator('h1').innerText() === 'OSOS: Open Source Open Science', tag + ' t1 name');
      ok(/open science put into practice/i.test(await card().innerText()), tag + ' t1 plain text');
      ok(await p.evaluate(() => document.querySelector('#card p.s').getBoundingClientRect().bottom <= innerHeight), tag + ' t1 sentence in first screen');
      const nodes = await p.evaluate(() => document.querySelectorAll('#list li').length);
      ok(nodes <= 25 && nodes === 12, tag + ' list has ' + nodes + ' items (<= 25)');
      if (name === 'desktop') {
        ok(await p.locator('#map .node').count() === nodes, tag + ' map shows the same items as the list');
        ok(await p.evaluate(() => { const r = document.querySelector('#map').getBoundingClientRect(); return r.top < innerHeight - 200; }), tag + ' map in first screen');
      }
      const h0 = await p.evaluate(() => document.documentElement.scrollHeight);
      ok(h0 <= 3 * vp.height, `${tag} home height ${h0} <= ${3 * vp.height}`);
      await p.screenshot({ path: `/out/shot-${name}-${scheme}-home.png` });
      await click(p.locator('#thread-hero'));
      ok(/organised campaigns|manipulate/i.test(await card().innerText()), tag + ' t2 problem');
      await click(card().locator('.btn.next'));
      ok(/proposal/i.test(await card().locator('.k').innerText()), tag + ' t2 proposal');
      await click(card().locator('.btn.next'));
      ok(/Video coming: script and storyboard/.test(await card().innerText()), tag + ' t3 video slot');
      await click(card().locator('.btn.next'));
      ok(/Deliberate, systematic|push people towards/.test(await card().innerText()), tag + ' t3 propaganda');
      await click(card().locator('.btn.next'));
      ok(/Woman Life Freedom/.test(await card().innerText()), tag + ' t4 paper');
      await click(card().locator('.btn.primary'));
      ok(/choose your depth/i.test(await card().innerText()), tag + ' t4 depth choice after Open project');
      // clicks counted incl. Open project -> subtract it for the 6-click budget check
      ok(clicks - 1 <= 6, `${tag} clicks for tasks 1-4: ${clicks - 1} (+1 optional Read) (<= 6)`);
      await p.screenshot({ path: `/out/shot-${name}-${scheme}-paper.png` });
      await card().locator('.btn.next').click(); await p.waitForTimeout(200);
      ok(/label/i.test(await card().innerText()) && await card().locator('.btn.next[href$="/en/finances/"]').count() === 1, tag + ' t5 next proposal + finances');
      // focus view on the map
      await p.goto(BASE + '#/propaganda/focus'); await p.waitForSelector('#card h2');
      if (name === 'phone') await p.locator('#tabs button', { hasText: 'Map' }).click();
      await p.waitForTimeout(200);
      ok(await p.locator('#map .node').count() === 12, tag + ' map renders 12 nodes');
      await p.screenshot({ path: `/out/shot-${name}-${scheme}-map.png` });
      const sw = await p.evaluate(() => [document.documentElement.scrollWidth, innerWidth]);
      ok(sw[0] <= sw[1], `${tag} no horizontal scroll (${sw[0]} <= ${sw[1]})`);
      ok(/Variant B · switch to A · C · current site/.test(await p.locator('.bar').innerText()), tag + ' bottom bar');
      ok(await p.locator('meta[name=robots]').getAttribute('content') === 'noindex, nofollow', tag + ' noindex');
      ok(errs.length === 0, tag + ' no console errors ' + errs.join('|'));
      await ctx.close();
    }
  }
  await b.close(); process.exit(fail);
})();
