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
      const titleVisible = async (tg, what) => ok(await p.evaluate(() => { const r = document.querySelector('.doc h1').getBoundingClientRect(); return r.top >= document.querySelector('.top').getBoundingClientRect().bottom - 2 && r.bottom <= innerHeight; }), `${tg} title visible after ${what}`);
      const hasVideo = async (tg, what) => { const v = body().locator('video'); ok(await v.count() === 1 && await v.locator('track[kind=captions]').count() === 1 && /p4-best-en\.mp4/.test(await v.locator('source').getAttribute('src')) && await v.getAttribute('poster') !== null, `${tg} ${what} has video + captions track + poster`); ok(/propaganda/i.test(await body().locator('.video details').evaluate(e => e.textContent)), `${tg} ${what} transcript below`); };
      ok(await p.locator('#open-project').innerText() === 'Projects', tag + ' button is called Projects');
      await click(p.locator('#thread-hero'));
      ok(/organised campaigns|manipulate/i.test(await body().innerText()), tag + ' t2 problem'); await titleVisible(tag, 'hero');
      await click(body().locator('.next')); ok(/proposal/i.test(await p.locator('.meta').first().innerText()), tag + ' t2 proposal'); await titleVisible(tag, 'next 1');
      await click(body().locator('.next')); await hasVideo(tag, 'explainer step'); await titleVisible(tag, 'next 2');
      await click(body().locator('.next')); ok(/Deliberate, systematic|push people towards/.test(await body().innerText()), tag + ' t3 propaganda'); await titleVisible(tag, 'next 3');
      await click(body().locator('.next')); ok(/Computational propaganda/.test(await p.locator('h1').innerText()), tag + ' t3 studied on Twitter (not skipped)'); await titleVisible(tag, 'next 4');
      await click(body().locator('.next'));
      ok(/choose your depth/i.test(await body().innerText()) && /Woman Life Freedom/.test(await p.locator('h1').innerText()), tag + ' t4 paper + depth'); await hasVideo(tag, 'paper step');
      ok(clicks <= 6, `${tag} clicks for tasks 1-4: ${clicks} (<= 6)`);
      await p.screenshot({ path: `/out/shot-${name}-${scheme}-paper.png` });
      ok(!/(^|\n)#{2,} /.test(await body().innerText()), tag + ' no raw ### headings');
      await click(body().locator('.next')); ok(/label/i.test(await body().innerText()), tag + ' t5 next proposal');
      await click(body().locator('.next')); await titleVisible(tag, 'next to finances');
      ok(/135\.38/.test(await body().locator('.finbox').innerText()) && /Paid by/.test(await body().locator('.finbox').innerText()), tag + ' t5 finances totals inline');
      ok((await body().locator('.finbox a').first().getAttribute('href')).endsWith('/en/finances/#fin-wlf-propaganda'), tag + ' finances link');
      await p.goto(BASE + '#/wlf-propaganda'); await p.waitForSelector('.doc h1');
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
