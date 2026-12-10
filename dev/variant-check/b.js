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
      const titleVisible = async (tg, what) => ok(await p.evaluate(() => { const r = document.querySelector('#card h2').getBoundingClientRect(); return r.top >= document.querySelector('.top').getBoundingClientRect().bottom - 2 && r.bottom <= innerHeight; }), `${tg} card title visible after ${what}`);
      const hasVideo = async (tg, what) => { const v = card().locator('video'); ok(await v.count() === 1 && await v.locator('track[kind=captions]').count() === 1 && /p4-best-en\.mp4/.test(await v.locator('source').getAttribute('src')) && await v.getAttribute('poster') !== null, `${tg} ${what} has video + captions track + poster`); ok(/propaganda/i.test(await card().locator('.video details').evaluate(e => e.textContent)), `${tg} ${what} transcript below`); };
      await click(p.locator('#thread-hero'));
      ok(/organised campaigns|manipulate/i.test(await card().innerText()), tag + ' t2 problem'); await titleVisible(tag, 'hero');
      await click(card().locator('.btn.next')); ok(/proposal/i.test(await card().locator('.k').innerText()), tag + ' t2 proposal'); await titleVisible(tag, 'next 1');
      await click(card().locator('.btn.next')); await hasVideo(tag, 'explainer step'); await titleVisible(tag, 'next 2');
      await click(card().locator('.btn.next')); ok(/Deliberate, systematic|push people towards/.test(await card().innerText()), tag + ' t3 propaganda'); await titleVisible(tag, 'next 3');
      await click(card().locator('.btn.next')); ok(/Computational propaganda/.test(await card().locator('h2').innerText()), tag + ' t3 studied on Twitter (not skipped)'); await titleVisible(tag, 'next 4');
      await click(card().locator('.btn.next')); ok(/Woman Life Freedom/.test(await card().innerText()), tag + ' t4 paper'); await hasVideo(tag, 'paper step'); await titleVisible(tag, 'next 5');
      ok(clicks <= 6, `${tag} clicks for tasks 1-4: ${clicks} (<= 6)`);
      await click(card().locator('.btn.primary'));
      ok(/choose your depth/i.test(await card().innerText()), tag + ' t4 depth choice after Open project');
      ok(await card().locator('h3, h4', { hasText: /^#/ }).count() === 0 && !/(^|\n)#{2,} /.test(await card().innerText()), tag + ' no raw ### headings in the opened project');
      await p.screenshot({ path: `/out/shot-${name}-${scheme}-paper.png` });
      await p.goto(BASE + '#/wlf-propaganda'); await p.waitForSelector('#card h2');
      await click(card().locator('.btn.next')); ok(/label/i.test(await card().innerText()), tag + ' t5 next proposal');
      await click(card().locator('.btn.next')); await titleVisible(tag, 'next to finances');
      ok(/135\.38/.test(await card().locator('.finbox').innerText()), tag + ' t5 finances totals inline');
      ok((await card().locator('.finbox a').first().getAttribute('href')).endsWith('/en/finances/#fin-wlf-propaganda'), tag + ' finances link');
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
