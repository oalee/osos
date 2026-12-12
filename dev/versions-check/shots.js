const { chromium } = require('playwright');
const B = 'http://127.0.0.1:8094';
(async () => {
  const b = await chromium.launch(); let fail = 0;
  const ok = (c, m) => { console.log((c ? 'PASS ' : 'FAIL ') + m); if (!c) fail = 1; };
  for (const [name, vp] of [['desk', {width:1366,height:800}], ['phone', {width:375,height:700}]]) {
    const ctx = await b.newContext({ viewport: vp, isMobile: name === 'phone' });
    const p = await ctx.newPage(); const errs = [];
    p.on('pageerror', e => errs.push(e.message));
    // compare: live vs an experiment
    await p.goto(`${B}/versions/compare/?page=landing&a=live&b=five-blocks`); await p.waitForTimeout(3500);
    ok(await p.locator('iframe').count() === 2, name + ' compare: two panes');
    ok(await p.locator('#cmp-diff li.add').count() + await p.locator('#cmp-diff li.del').count() > 0, name + ' compare: diff has lines');
    await p.screenshot({ path: `/out/compare-landing-${name}.png`, fullPage: name === 'desk' });
    if (name === 'phone') {
      for (const v of ['b', 'diff']) { await p.click(`.cmp-tabs [data-v=${v}]`); await p.waitForTimeout(200); await p.screenshot({ path: `/out/compare-landing-phone-${v}.png` }); }
      ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), 'phone compare: no sideways scroll');
    }
    // swap
    await p.goto(`${B}/versions/compare/?page=landing&a=live&b=five-blocks`); await p.waitForTimeout(800);
    await p.click('#swap'); await p.waitForTimeout(500);
    ok(/a=five-blocks&b=live/.test(p.url()), name + ' swap updates the address ' + p.url());
    // app compare
    await p.goto(`${B}/versions/compare/?page=people&a=live&b=2026-12-12-dc1f79d`); await p.waitForTimeout(4000);
    await p.screenshot({ path: `/out/compare-people-${name}.png` });
    // fa
    await p.goto(`${B}/fa/versions/compare/?page=projects&a=live&b=2026-12-12-17b6ad9`); await p.waitForTimeout(3500);
    ok(await p.evaluate(() => document.documentElement.dir) === 'rtl', name + ' fa compare is rtl');
    await p.screenshot({ path: `/out/compare-projects-fa-${name}.png` });
    // versions list + history
    await p.goto(`${B}/versions/`); await p.screenshot({ path: `/out/list-${name}.png` });
    ok(await p.locator('a:has-text("Compare with live")').count() > 0, name + ' list has Compare with live');
    await p.goto(`${B}/versions/#history`); await p.waitForTimeout(300);
    await p.screenshot({ path: `/out/history-${name}.png` });
    await p.click('#hist-every'); await p.waitForTimeout(200);
    await p.focus('#hist li.cm >> nth=0'); await p.keyboard.press('ArrowDown');
    ok(await p.evaluate(() => document.activeElement.matches('li.cm') && document.activeElement !== document.querySelector('#hist li.cm')), name + ' arrow key moves between cards');
    await p.screenshot({ path: `/out/history-all-${name}.png` });
    await p.goto(`${B}/fa/versions/#history`); await p.waitForTimeout(300); await p.screenshot({ path: `/out/history-fa-${name}.png` });
    // version bar with history bar
    await p.goto(`${B}/v/landing/five-blocks/en/`); await p.waitForTimeout(1200);
    ok(await p.locator('#osos-vbar nav a').count() >= 3, name + ' history bar has dots');
    await p.screenshot({ path: `/out/histbar-${name}.png`, clip: { x: 0, y: 0, width: vp.width, height: 260 } });
    await p.locator('#osos-vbar nav a').first().click({ modifiers: ['Shift'] });
    await p.locator('#osos-vbar nav a').nth(1).click({ modifiers: ['Shift'] }); await p.waitForTimeout(800);
    ok(/versions\/compare\/\?page=landing/.test(p.url()), name + ' shift-click two dots opens compare ' + p.url());
    // topbar menu
    await p.goto(`${B}/en/`); await p.waitForTimeout(500);
    await p.click('#ob-vers'); await p.waitForTimeout(500);
    ok(await p.locator('.ob-vcmp').count() > 0, name + ' topbar menu has Compare links');
    await p.screenshot({ path: `/out/topbar-menu-${name}.png` });
    console.log(name, 'page errors:', errs.join('|') || 'none');
  }
  await b.close(); process.exit(fail);
})();
