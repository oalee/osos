// Screenshots + checks of the reader: light and dark, 1280 and 375, no page errors, no horizontal scroll.
// Run in the Playwright image:  docker run --rm --network host -v $PWD/reader/scripts:/work -v $PWD/reader/shots:/shots -e BASE=http://127.0.0.1:8110 mcr.microsoft.com/playwright:v1.49.0-noble node /work/shots.mjs
import { chromium } from 'playwright';
const B = process.env.BASE || 'http://127.0.0.1:8110';
const PAGES = (process.env.PAGES || 'en,what-is-science,vision,wiki-propaganda,wlf-labelling,decisions,wlf-paper-5-propaganda-analysis,fa').split(',');
const br = await chromium.launch();
const report = [];
for (const theme of ['light', 'dark']) for (const [w, h] of [[1280, 900], [375, 740]]) {
  const ctx = await br.newContext({ viewport: { width: w, height: h }, colorScheme: theme });
  const p = await ctx.newPage();
  const errs = []; p.on('console', (m) => m.type() === 'error' && errs.push(m.text())); p.on('pageerror', (e) => errs.push(String(e)));
  for (const pg of PAGES) {
    const url = pg === 'en' ? '/en/' : pg === 'fa' ? '/fa/' : pg.startsWith('/') ? pg : `/en/${pg}/`;
    await p.goto(B + url, { waitUntil: 'load' });
    const o = await p.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
    const name = (pg.replace(/\W+/g, '_') || 'x');
    await p.screenshot({ path: `/shots/${name}-${theme}-${w}.png`, fullPage: false });
    await p.screenshot({ path: `/shots/${name}-${theme}-${w}-full.png`, fullPage: true });
    if (o > 0) report.push(`OVERFLOW ${pg} ${theme} ${w}: ${o}px`);
  }
  report.push(`errors ${theme} ${w}: ${errs.join(' | ') || 'none'}`);
  await ctx.close();
}
await br.close();
console.log(report.join('\n'));
