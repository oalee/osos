// KaTeX math, citations, admonitions and figures in the Source preview and in Rich text.
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const ctx = await b.newContext({ viewport: { width: 1440, height: 900 } });
  await ctx.addInitScript(() => { localStorage.setItem('osos-editor-name', 'Author'); localStorage.setItem('osos-editor-view', 'source'); localStorage.setItem('osos-editor-theme', 'light'); });
  const p = await ctx.newPage(); let bad = 0;
  p.on('pageerror', (e) => { console.log('PAGEERROR', e.message); bad++; });
  await p.goto('http://127.0.0.1:8130/#Scratch%2Fmath-sample.md'); await p.waitForSelector('#preview .katex'); await p.waitForTimeout(800);
  const chk = (n, ok) => { console.log((ok ? 'PASS ' : 'FAIL ') + n); if (!ok) bad++; };
  chk('inline + display math', await p.locator('#preview .katex').count() >= 4 && await p.locator('#preview .katex-display').count() === 1);
  const cites = await p.locator('#preview .cite').allTextContents(); console.log(cites);
  chk('cite as (Author Year)', cites.includes('Martino et al. 2020') || cites.some((c) => /\d{4}/.test(c)));
  chk('missing cite flagged', await p.locator('#preview .cite.missing').count() === 1);
  chk('cite hover title', (await p.locator('#preview .cite').first().getAttribute('title')).includes('survey'));
  chk('note + warning boxes', await p.locator('#preview .adm-note').count() === 1 && await p.locator('#preview .adm-warning').count() === 1);
  chk('figure loads', await p.evaluate(() => { const i = document.querySelector('#preview figure img'); return !!i && i.complete && i.naturalWidth > 0; }));
  chk('references list', await p.locator('#preview .refs li').count() >= 2);
  for (const t of ['light', 'dark']) { await p.evaluate((t) => { document.documentElement.dataset.theme = t; }, t); await p.waitForTimeout(200); await p.screenshot({ path: `/shots/editor-preview-math-${t}.png` }); }
  await p.evaluate(() => { document.documentElement.dataset.theme = 'light'; });
  await p.click('#view-switch [data-view=rich]'); await p.waitForSelector('.rich-doc .katex'); await p.waitForTimeout(600);
  chk('rich boxes render math, note, figure', await p.locator('.rich-doc .katex-display').count() === 1 && await p.locator('.rich-doc .adm-note').count() === 1 && await p.locator('.rich-doc figure').count() === 1);
  await p.screenshot({ path: '/shots/editor-rich-math-light.png' });
  await p.evaluate(() => { document.documentElement.dataset.theme = 'dark'; }); await p.waitForTimeout(200); await p.screenshot({ path: '/shots/editor-rich-math-dark.png' });
  console.log(bad ? bad + ' FAILED' : 'ALL PASS'); await b.close();
})();
