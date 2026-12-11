// UX pass 2026-12-11 (docs/UX-PASS-2026-12-11.md): read-only walk of landing, project page, dashboard; frames to dev/shots/2026-12-11/pm/ux-pass
const { chromium } = require('playwright');
const OUT = '/shots/2026-12-11/pm/ux-pass/';
const CODE = /\b(?:[A-Z]-\d{3,4}|[FDMRV]\d{1,2}|CER|TTS)\b/g;
const audit = (page) => page.evaluate((src) => {
  const re = new RegExp(src, 'g'); const vis = (e) => { const r = e.getBoundingClientRect(); const s = getComputedStyle(e); return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none'; };
  const small = [...document.querySelectorAll('a,button,summary,input,select,[role=button]')].filter(vis).map((e) => { const r = e.getBoundingClientRect(); return { t: (e.innerText || e.value || e.getAttribute('aria-label') || '').trim().slice(0, 30), w: Math.round(r.width), h: Math.round(r.height) }; }).filter((x) => x.h < 40 || x.w < 40);
  const txt = document.body.innerText; const codes = {}; (txt.match(re) || []).forEach((c) => codes[c] = (codes[c] || 0) + 1);
  return { h: document.documentElement.scrollHeight, sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth, words: txt.split(/\s+/).length, smallCount: small.length, small: small.slice(0, 25), codes, h1: [...document.querySelectorAll('h1,h2')].filter(vis).map((e) => e.tagName + ':' + e.innerText.trim().slice(0, 60)).slice(0, 40) };
}, CODE.source);
const frames = async (page, name, max = 14) => {
  const vh = page.viewportSize().height; const h = await page.evaluate(() => document.documentElement.scrollHeight);
  const n = Math.min(max, Math.ceil(h / vh));
  for (let i = 0; i < n; i++) { await page.evaluate((y) => window.scrollTo(0, y), i * vh); await page.waitForTimeout(250); await page.screenshot({ path: OUT + name + '-' + String(i).padStart(2, '0') + '.png' }); }
  await page.evaluate(() => window.scrollTo(0, 0));
};
const SURF = { landing: 'https://ososcience.duckdns.org/en/', projprev: 'http://127.0.0.1:8094/en/projects/video-explanations-farsi/', projlive: 'https://ososcience.duckdns.org/en/projects/video-explanations-farsi/', dash: 'http://127.0.0.1:8090/' };
const only = (process.env.ONLY || '').split(',').filter(Boolean);
(async () => {
  const b = await chromium.launch();
  for (const [dev, vp] of [['ph', { width: 375, height: 667 }], ['dt', { width: 1366, height: 800 }]]) for (const scheme of ['light', 'dark']) {
    const ctx = await b.newContext({ viewport: vp, colorScheme: scheme, ...(dev === 'ph' ? { hasTouch: true, isMobile: true, deviceScaleFactor: 1 } : {}) });
    for (const [k, url] of Object.entries(SURF)) {
      if (only.length && !only.includes(k)) continue;
      const page = await ctx.newPage(); page.on('pageerror', (e) => console.log('PAGEERROR', k, e.message));
      try { await page.goto(url, { waitUntil: 'networkidle', timeout: 30000 }); } catch (e) { console.log('GOTO', k, e.message.slice(0, 80)); }
      await page.waitForTimeout(800);
      const tag = k + '-' + dev + '-' + scheme;
      const a = await audit(page); if (scheme === 'light') console.log(tag, JSON.stringify(a));
      const full = scheme === 'light';
      await frames(page, tag, full ? (dev === 'ph' ? 14 : 6) : (dev === 'ph' ? 3 : 1));
      if (k === 'dash' && scheme === 'light') {
        console.log('DASHTEXT', (await page.evaluate(() => document.body.innerText)).slice(0, 2500));
        console.log('DASHNAV', JSON.stringify(await page.evaluate(() => [...document.querySelectorAll('nav a, nav button, [role=tab], header button, header a')].map((e) => e.innerText.trim()))));
      }
      await page.close();
    }
    await ctx.close();
  }
  await b.close();
})();
