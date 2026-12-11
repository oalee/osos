// UX pass 2026-12-11, part 3: arriving on the project page from the dashboard link (read-only)
const { chromium } = require('playwright');
const OUT = '/shots/2026-12-11/pm/ux-pass/';
(async () => {
  const b = await chromium.launch();
  const ctx = await b.newContext({ viewport: { width: 375, height: 667 }, hasTouch: true, isMobile: true });
  const page = await ctx.newPage();
  await page.goto('http://127.0.0.1:8094/en/projects/video-explanations-farsi/#deliverable-F1', { waitUntil: 'networkidle' }); await page.waitForTimeout(1200);
  await page.screenshot({ path: OUT + 'approve-ph-light-arrive.png' });
  console.log(JSON.stringify(await page.evaluate(() => {
    const cw = document.documentElement.clientWidth; const wide = [...document.querySelectorAll('body *')].filter((e) => e.getBoundingClientRect().right > cw + 1).slice(0, 6).map((e) => e.tagName + '.' + e.className + ' ' + Math.round(e.getBoundingClientRect().right) + ' ' + (e.innerText || '').slice(0, 40));
    const btn = [...document.querySelectorAll('button')].filter((x) => /Approve|Request/.test(x.innerText)).map((x) => { const r = x.getBoundingClientRect(); const s = getComputedStyle(x); return x.innerText + ' ' + Math.round(r.width) + 'x' + Math.round(r.height) + ' bg=' + s.backgroundColor + ' y=' + Math.round(r.top + scrollY); });
    const cards = [...document.querySelectorAll('[id^=deliverable-]')].map((e) => e.id + ' top=' + Math.round(e.getBoundingClientRect().top + scrollY) + ' h=' + Math.round(e.getBoundingClientRect().height));
    return { y: Math.round(scrollY), active: document.activeElement.tagName, wide, btn, cards, doors: (document.querySelector('h2') || {}).innerText, h2vis: [...document.querySelectorAll('h2')].map((e) => e.innerText + ':' + Math.round(e.getBoundingClientRect().height) + '@' + Math.round(e.getBoundingClientRect().top + scrollY)), links: [...document.querySelectorAll('[id^=deliverable-] a')].map((a) => a.innerText + '=>' + a.href).slice(0, 10) };
  })));
  await page.evaluate(() => window.scrollTo(0, 560)); await page.waitForTimeout(200); await page.screenshot({ path: OUT + 'approve-ph-light-deliv-head.png' });
  await ctx.close(); await b.close();
})();
