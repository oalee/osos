// UX pass 2026-12-11, part 2: the author's task path on the dashboard (read-only: no Use this / Approve taps)
const { chromium } = require('playwright');
const OUT = '/shots/2026-12-11/pm/ux-pass/';
const frames = async (page, name, max = 8) => { const vh = page.viewportSize().height; const h = await page.evaluate(() => document.documentElement.scrollHeight); const n = Math.min(max, Math.ceil(h / vh)); for (let i = 0; i < n; i++) { await page.evaluate((y) => window.scrollTo(0, y), i * vh); await page.waitForTimeout(250); await page.screenshot({ path: OUT + name + '-' + String(i).padStart(2, '0') + '.png' }); } await page.evaluate(() => window.scrollTo(0, 0)); return h; };
(async () => {
  const b = await chromium.launch();
  for (const [dev, vp, scheme] of [['ph', { width: 375, height: 667 }, 'light'], ['ph', { width: 375, height: 667 }, 'dark'], ['dt', { width: 1366, height: 800 }, 'light']]) {
    const ctx = await b.newContext({ viewport: vp, colorScheme: scheme, ...(dev === 'ph' ? { hasTouch: true, isMobile: true } : {}) });
    const page = await ctx.newPage(); page.on('pageerror', (e) => console.log('PAGEERROR', e.message));
    const tag = 'task-' + dev + '-' + scheme;
    await page.goto('http://127.0.0.1:8090/', { waitUntil: 'networkidle' }); await page.waitForTimeout(600);
    const links = await page.evaluate(() => [...document.querySelectorAll('a')].filter((a) => /farsi|Listen/.test(a.innerText)).map((a) => a.innerText + ' => ' + a.getAttribute('href') + ' target=' + a.target));
    console.log(tag, 'LINKS', JSON.stringify(links));
    await page.locator('text=Listen: pick the Farsi voice').first().click(); await page.waitForTimeout(1200);
    console.log(tag, 'URL after Listen', page.url());
    await page.waitForTimeout(1500);
    const land = await page.evaluate(() => ({ y: Math.round(scrollY), h: document.documentElement.scrollHeight, sw: document.documentElement.scrollWidth }));
    console.log(tag, 'LANDED', JSON.stringify(land));
    await page.screenshot({ path: OUT + tag + '-landed.png' });
    const item = await page.evaluate(() => { const a = document.querySelector('audio'); let e = a; while (e && !/Farsi voice for the videos/.test(e.innerText || '')) e = e.parentElement; const r = (e || a).getBoundingClientRect(); return { top: Math.round(r.top + scrollY), h: Math.round(r.height), text: (e || a).innerText.slice(0, 2200) }; });
    console.log(tag, 'ITEM', JSON.stringify(item));
    const vh = vp.height; const n = Math.min(scheme === 'light' ? (dev === 'ph' ? 6 : 2) : 2, Math.ceil(item.h / vh));
    for (let i = 0; i < n; i++) { await page.evaluate((y) => window.scrollTo(0, y), item.top - (dev === 'ph' ? 100 : 70) + i * (vh - 110)); await page.waitForTimeout(250); await page.screenshot({ path: OUT + tag + '-voice-' + String(i).padStart(2, '0') + '.png' }); }
    if (scheme === 'light') { const a = page.locator('audio').first(); await a.scrollIntoViewIfNeeded(); await a.evaluate((el) => el.play().catch((e) => console.log(String(e)))); await page.waitForTimeout(1500); console.log(tag, 'PLAY', JSON.stringify(await a.evaluate((el) => ({ t: el.currentTime, paused: el.paused, rs: el.readyState, err: el.error && el.error.code })))); }
    await ctx.close();
  }
  await b.close();
})();
