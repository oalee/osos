import { chromium } from 'playwright';
const B = 'http://127.0.0.1:8102';
const out = '/work/shots';
const br = await chromium.launch();
const report = [];
for (const [w, h] of [[1280, 900], [375, 740]]) {
  const ctx = await br.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: 1 });
  const p = await ctx.newPage();
  const errs = []; p.on('console', (m) => m.type() === 'error' && errs.push(m.text())); p.on('pageerror', (e) => errs.push(String(e)));
  const shot = async (name, full = true) => { await p.screenshot({ path: `${out}/${name}-${w}.png`, fullPage: full }); };
  const overflow = async (name) => { const o = await p.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth); report.push(`${name} @${w}: horizontal overflow ${o}px`); };
  await p.goto(B + '/'); await overflow('landing'); await shot('landing');
  // search
  await p.fill('#q-big', 'propaganda'); await p.waitForSelector('#r-big .row'); await shot('landing-search', false);
  await p.goto(B + '/topic/propaganda/'); await overflow('topic'); await shot('topic-plain');
  await p.click('#reading-btn'); await shot('topic-panel', false);
  await p.check('input[name=diff][value=expert]'); await p.keyboard.press('Escape'); await shot('topic-expert');
  const label = await p.textContent('#reading-btn'); report.push(`topic after expert: button "${label.trim()}"`);
  await p.reload(); report.push('after reload: ' + (await p.textContent('#reading-btn')).trim());
  await p.goto(B + '/topic/propaganda/?reading=standard&length=short'); report.push('link standard,short: ' + (await p.textContent('#reading-btn')).trim() + ' | ' + (await p.textContent('#reading-notice')).trim().slice(0, 90));
  await shot('topic-link-standard-short', false);
  await p.evaluate(() => localStorage.clear());
  await p.goto(B + '/bug/manipulation/'); await overflow('bug'); await shot('bug');
  await p.goto(B + '/proposal/wlf-research-methodology/'); await overflow('proposal'); await shot('proposal');
  await p.click('#reading-btn'); await p.check('input[name=diff][value=standard]'); await p.keyboard.press('Escape'); await shot('proposal-standard', false);
  await p.evaluate(() => localStorage.clear());
  await p.goto(B + '/osos/D-008/'); await overflow('record'); await shot('record');
  await p.goto(B + '/fa/topic/propaganda/'); await overflow('farsi'); await shot('farsi');
  await p.click('#reading-btn'); await shot('farsi-panel', false);
  report.push(`errors @${w}: ${errs.join(' | ') || 'none'}`);
  await ctx.close();
}
await br.close();
console.log(report.join('\n'));
