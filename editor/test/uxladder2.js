// UX gate on the depth ladder, part 2: one school video played (frames at set times), and the state when a video file is not published
const { chromium } = require('playwright');
const OUT = '/shots/2026-12-11/pm/ux-ladder/';
const B = 'http://127.0.0.1:8094';
(async () => {
  const b = await chromium.launch({ channel: 'chromium', args: ['--autoplay-policy=no-user-gesture-required'] });
  for (const scheme of ['light', 'dark']) {
    const ctx = await b.newContext({ viewport: { width: 375, height: 667 }, colorScheme: scheme, hasTouch: true, isMobile: true });
    const page = await ctx.newPage(); page.on('pageerror', (e) => console.log('PAGEERROR', e.message));
    await page.goto(B + '/en/', { waitUntil: 'networkidle' });
    const ser = page.locator('.lad-series'); await ser.scrollIntoViewIfNeeded();
    await ser.screenshot({ path: OUT + 'series-' + scheme + '-poster.png' });
    if (scheme === 'light') {
      const row = page.locator('.lad-row').nth(1); const stem = await row.getAttribute('data-stem'); await row.tap(); await page.waitForTimeout(2500);
      const st = await page.evaluate(() => { const v = document.querySelector('.lad-series video'); return { src: v.currentSrc, dur: v.duration, t: v.currentTime, paused: v.paused, err: v.error && v.error.code, tracks: v.textTracks.length, mode: v.textTracks[0] && v.textTracks[0].mode, w: v.videoWidth, h: v.videoHeight, title: document.querySelector('.lad-playing').innerText, top: Math.round(v.getBoundingClientRect().top) }; });
      console.log('PLAY', stem, JSON.stringify(st));
      if (st.dur) for (const f of [0.02, 0.2, 0.4, 0.6, 0.8, 0.97]) {
        await page.evaluate((t) => new Promise((res) => { const v = document.querySelector('.lad-series video'); v.pause(); v.onseeked = () => res(); v.currentTime = t; }), st.dur * f);
        await page.waitForTimeout(300); await page.locator('.lad-series .lad-player').screenshot({ path: OUT + 'video-' + stem + '-' + Math.round(f * 100) + '.png' });
      }
      await page.screenshot({ path: OUT + 'series-playing-ph.png' });
    }
    await page.close();
    // not published: every video file answers 404
    const p2 = await ctx.newPage(); await p2.route(/\/variants\/video\/.*\.(mp4|jpg|vtt)$/, (r) => r.fulfill({ status: 404, body: '' }));
    await p2.goto(B + '/en/', { waitUntil: 'networkidle' }); await p2.waitForTimeout(500);
    for (const sel of ['#ideaplay', '.rung1 .lad-play', '.lad-series .lad-play']) { const e = p2.locator(sel); if (await e.count() && await e.isVisible()) { await e.scrollIntoViewIfNeeded(); await e.tap(); await p2.waitForTimeout(900); } }
    const s2 = await p2.evaluate(() => { const vis = (e) => { if (!e) return null; const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; }; return { idea: vis(document.querySelector('.idea-video')), v1: vis(document.querySelector('.rung1 .lad-video')), stage: vis(document.querySelector('.lad-stage')), rows: [...document.querySelectorAll('.lad-row')].filter(vis).length, reads: [...document.querySelectorAll('.lad-reads a')].filter(vis).length }; });
    console.log('UNPUBLISHED', scheme, JSON.stringify(s2));
    if (s2.rows) { await p2.locator('.lad-row').nth(2).tap(); await p2.waitForTimeout(900); console.log('UNPUB after row tap', JSON.stringify(await p2.evaluate(() => ({ stageHidden: document.querySelector('.lad-stage').hidden, rowsOn: document.querySelectorAll('.lad-row.on').length })))); }
    await p2.evaluate(() => window.scrollTo(0, 0)); await p2.screenshot({ path: OUT + 'unpub-' + scheme + '-00.png' });
    await p2.locator('.lad-series').scrollIntoViewIfNeeded(); await p2.screenshot({ path: OUT + 'unpub-' + scheme + '-series.png' });
    await ctx.close();
  }
  await b.close();
})();
