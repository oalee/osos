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
      const titleVisible = async (tg, what) => ok(await p.evaluate(() => { const hs = [...document.querySelectorAll('.col:not(.hidden) h2')]; const h = hs[hs.length - 1]; const r = h.getBoundingClientRect(); return r.top >= document.querySelector('.top').getBoundingClientRect().bottom - 2 && r.bottom <= innerHeight; }), `${tg} title visible after ${what}`);
      const hasVideo = async (tg, what) => { const v = last().locator('video'); ok(await v.count() === 1 && await v.locator('track[kind=captions]').count() === 1 && /p4-best-en\.mp4/.test(await v.locator('source').getAttribute('src')) && await v.getAttribute('poster') !== null, `${tg} ${what} has video + captions track + poster`); ok(/propaganda/i.test(await last().locator('.video details').evaluate(e => e.textContent)), `${tg} ${what} transcript below`); };
      // tasks 2-4: hero button goes to the problem, then Next x5 reaches the paper (6 clicks)
      await click(p.locator('#thread-hero'));
      ok(/organised campaigns|manipulate/i.test(await last().innerText()), tag + ' t2 problem text'); await titleVisible(tag, 'hero');
      await click(last().locator('.next-btn')); ok(/proposal/i.test(await last().locator('.kind').first().innerText()), tag + ' t2 proposal'); await titleVisible(tag, 'next 1');
      await click(last().locator('.next-btn')); await hasVideo(tag, 'explainer step'); await titleVisible(tag, 'next 2');
      await click(last().locator('.next-btn')); ok(/Deliberate, systematic|push people towards/.test(await last().innerText()), tag + ' t3 what is propaganda'); await titleVisible(tag, 'next 3');
      await click(last().locator('.next-btn')); ok(/Computational propaganda/.test(await last().locator('h2').innerText()), tag + ' t3 how is it studied on Twitter (not skipped)'); await titleVisible(tag, 'next 4');
      await click(last().locator('.next-btn'));
      ok(/choose your depth/i.test(await last().innerText()) && /Woman Life Freedom/.test(await last().innerText()), tag + ' t4 paper with depth choice'); await hasVideo(tag, 'paper step'); await titleVisible(tag, 'next 5');
      ok(clicks <= 6, `${tag} clicks for tasks 1-4: ${clicks} (<= 6)`);
      await p.screenshot({ path: `/out/shot-${name}-${scheme}-paper.png` });
      const rs = await p.evaluate(async () => { const v = document.querySelector('.col:not(.hidden) video'); await new Promise(r => setTimeout(r, 1500)); return [v.readyState, v.error && v.error.code]; });
      console.log(`INFO ${tag} video readyState=${rs[0]} error=${rs[1]} (headless Chromium has no H.264, so 0 is expected here)`);
      // task 5: next proposal, then finances inline
      await click(last().locator('.next-btn')); ok(/label/i.test(await last().innerText()), tag + ' t5 next proposal'); await titleVisible(tag, 'next 6');
      await click(last().locator('.next-btn')); await titleVisible(tag, 'next 7');
      ok(/135\.38/.test(await last().locator('.finbox').innerText()) && /Paid by/.test(await last().locator('.finbox').innerText()), tag + ' t5 finances totals inline');
      ok((await last().locator('.finbox a').first().getAttribute('href')).endsWith('/en/finances/#fin-wlf-propaganda'), tag + ' finances link to the project ledger');
      await p.screenshot({ path: `/out/shot-${name}-${scheme}-fin.png` });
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
