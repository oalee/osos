// UX gate on the depth ladder (docs/UX-PASS-2026-12-11.md section 6): read-only walk; frames to dev/shots/2026-12-11/pm/ux-ladder
const { chromium } = require('playwright');
const OUT = '/shots/2026-12-11/pm/ux-ladder/' + (process.env.TAG || '');
const B = 'http://127.0.0.1:8094';
const CODE = /\b(?:[A-Z]-\d{3,4}|[FDMRV]\d{1,2}|CER|TTS|commits?|rungs?|ladder|doors?|package|chain)\b/gi;
const PAGES = { land: '/en/', osos: '/en/projects/osos/', farsi: '/en/projects/video-explanations-farsi/', depth: '/en/projects/levels-of-depth/' };
const only = (process.env.ONLY || '').split(',').filter(Boolean);
(async () => {
  const b = await chromium.launch();
  for (const [dev, vp] of [['ph', { width: 375, height: 667 }], ['dt', { width: 1366, height: 800 }]]) for (const scheme of ['light', 'dark']) {
    const ctx = await b.newContext({ viewport: vp, colorScheme: scheme, ...(dev === 'ph' ? { hasTouch: true, isMobile: true, deviceScaleFactor: 1 } : {}) });
    for (const [k, path] of Object.entries(PAGES)) {
      if (only.length && !only.includes(k)) continue;
      const page = await ctx.newPage(); const tag = k + '-' + dev + '-' + scheme;
      page.on('pageerror', (e) => console.log('PAGEERROR', tag, e.message));
      page.on('response', (r) => { if (r.status() >= 400) console.log('HTTP', r.status(), tag, r.url().slice(0, 120)); });
      await page.goto(B + path, { waitUntil: 'networkidle', timeout: 30000 }).catch((e) => console.log('GOTO', tag, e.message.slice(0, 80)));
      await page.waitForTimeout(600);
      const a = await page.evaluate((src) => {
        const vis = (e) => { const r = e.getBoundingClientRect(); const s = getComputedStyle(e); return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none'; };
        const lad = document.querySelector('.ladder') || document.body; const scope = document.querySelector('main') || document.body;
        const txt = scope.innerText; const codes = {}; (txt.match(new RegExp(src, 'gi')) || []).forEach((c) => codes[c] = (codes[c] || 0) + 1);
        const small = [...scope.querySelectorAll('.lad-rung a,.lad-rung button,.lad-rung summary,.lad-go a,.rung1 a,.hero a')].filter(vis).map((e) => { const r = e.getBoundingClientRect(); return (e.innerText || '').trim().slice(0, 28) + ' ' + Math.round(r.width) + 'x' + Math.round(r.height); }).filter((x) => +x.split('x').pop() < 40);
        const rungs = [...document.querySelectorAll('.lad-h, .steps-h, h1')].filter(vis).map((e) => e.innerText.replace(/\s+/g, ' ').trim().slice(0, 60) + ' @' + Math.round(e.getBoundingClientRect().top + scrollY));
        const gos = [...document.querySelectorAll('.lad-next,.lad-btn')].map((e) => { const r = e.getBoundingClientRect(); const t = document.querySelector(e.getAttribute('href').startsWith('#') ? '[id="' + e.getAttribute('href').slice(1) + '"]' : 'nope'); return { t: e.innerText.trim(), cls: e.className, vis: vis(e), y: Math.round(r.top + scrollY), h: Math.round(r.height), w: Math.round(r.width), href: e.getAttribute('href'), targetY: t ? Math.round(t.getBoundingClientRect().top + scrollY) : null }; });
        return { h: document.documentElement.scrollHeight, sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth, focus: document.activeElement && document.activeElement.tagName, scrollY, codes, small, rungs, gos, players: document.querySelectorAll('.lad-player').length };
      }, CODE.source);
      console.log(tag, JSON.stringify(a));
      const vh = vp.height; const n = Math.min(scheme === 'light' ? (dev === 'ph' ? 12 : 5) : (dev === 'ph' ? 6 : 3), Math.ceil(a.h / vh));
      for (let i = 0; i < n; i++) { await page.evaluate((y) => window.scrollTo(0, y), i * vh); await page.waitForTimeout(200); await page.screenshot({ path: OUT + tag + '-' + String(i).padStart(2, '0') + '.png' }); }
      // click through every Go deeper / Next
      const cnt = await page.locator('.lad-next').count();
      for (let i = 0; i < cnt; i++) {
        const el = page.locator('.lad-next').nth(i); if (!(await el.isVisible())) { console.log('GO', tag, i, 'hidden'); continue; }
        const t = (await el.innerText()).trim(); const href = await el.getAttribute('href');
        await el.scrollIntoViewIfNeeded(); const before = await page.evaluate(() => scrollY);
        await el.click(); await page.waitForTimeout(700);
        const r = await page.evaluate((h) => { const e = h.startsWith('#') ? document.getElementById(h.slice(1)) : null; return { y: scrollY, url: location.pathname + location.hash, top: e ? Math.round(e.getBoundingClientRect().top) : null, head: e ? (e.innerText || '').trim().slice(0, 50) : null }; }, href);
        console.log('GO', tag, i, JSON.stringify(t), href, 'scroll', before, '->', r.y, 'targetTop', r.top, JSON.stringify(r.head), r.url);
        if (scheme === 'light') await page.screenshot({ path: OUT + tag + '-go' + i + '.png' });
        if (!href.startsWith('#')) await page.goBack({ waitUntil: 'networkidle' }).catch(() => {});
      }
      await page.close();
    }
    await ctx.close();
  }
  await b.close();
})();
