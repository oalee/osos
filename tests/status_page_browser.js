// Offline. Run node tests/status_page_browser.js with playwright-core available.
const assert = require('node:assert/strict');
const path = require('node:path');
const { execFileSync } = require('node:child_process');
const { chromium } = require(process.env.PLAYWRIGHT_CORE || 'playwright-core');

async function run() {
  const dist = process.env.STATUS_DIST;
  const pages = dist ? {en:null, fa:null} :
    JSON.parse(execFileSync('python3', ['-B', 'tests/test_status_page.py', '--pages']));
  const browser = await chromium.launch();
  try {
    for (const [lang, html] of Object.entries(pages)) {
      for (const width of [375, 1366]) {
        const page = await browser.newPage({ viewport: { width, height: 900 } });
        await page.route('**/*', route => {
          const url = new URL(route.request().url());
          if (url.origin !== 'https://fixture.invalid') return route.abort();
          const file = url.pathname;
          if (file === '/'+lang+'/projects/osos/') {
            if (dist) return route.fulfill({ path: path.join(dist, file, 'index.html') });
            return route.fulfill({ contentType: 'text/html; charset=utf-8', body: html });
          }
          if (/^\/en\/_app\/(shell|pcards|project|roadmap)\.css$/.test(file)) {
            return route.fulfill({ path: 'shell/'+path.basename(file) });
          }
          if (['/assets/vazirmatn.css', '/assets/fonts/Vazirmatn-Variable.woff2'].includes(file)) {
            return route.fulfill({ path: file.slice(1) });
          }
          if (dist && /^\/assets\/osos-topbar\.(css|js)$/.test(file)) {
            return route.fulfill({ path: path.join(dist, file) });
          }
          return route.abort();
        });
        for (const colorScheme of ['light', 'dark']) {
          await page.emulateMedia({ colorScheme });
          await page.goto('https://fixture.invalid/'+lang+'/projects/osos/');
          await page.evaluate(() => document.fonts.ready);
          const status = page.locator('.platform-status');
          assert.equal(await status.locator('section').count(), 3);
          assert.equal(await status.evaluate(el => getComputedStyle(el).direction), lang === 'fa' ? 'rtl' : 'ltr');
          for (const el of await status.locator('h2, strong, a').all()) assert(await el.isVisible());
          assert(await page.locator('.pw-tabs, .platform-status, .platform-status *').evaluateAll(nodes =>
            nodes.every(el => {
              const box = el.getBoundingClientRect();
              return box.left >= 0 && box.right <= innerWidth && el.scrollWidth <= el.clientWidth + 1;
            })));
          const [first, second] = await status.locator('section').evaluateAll(nodes =>
            nodes.map(el => el.getBoundingClientRect().top));
          assert.equal(first === second, width === 1366);
          if (process.env.STATUS_SHOTS) {
            await page.screenshot({path: process.env.STATUS_SHOTS+'/'+[lang,width,colorScheme].join('-')+'.png', fullPage:true});
          }
          console.log(lang, width, colorScheme, 'passed');
        }
        await page.close();
      }
    }
  } finally {
    await browser.close();
  }
}
run().catch(error => { console.error(error); process.exitCode = 1; });
