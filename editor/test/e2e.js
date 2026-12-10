// End-to-end: Author and Supervisor work on a COPY of a thesis chapter in a scratch Git repo.
const { chromium } = require('playwright');
const FILE = 'Scratch/thesis-sample.md';
const URL = 'http://127.0.0.1:8130/#' + encodeURIComponent(FILE);
const results = []; let failed = 0;
const check = (name, ok, extra = '') => { results.push((ok ? 'PASS ' : 'FAIL ') + name + (extra ? '  ' + extra : '')); if (!ok) failed++; };

const selectText = async (page, str) => { await page.evaluate((str) => {
  const ed = window.__osos.rich.editor; let from = -1;
  ed.state.doc.descendants((n, pos) => { if (from < 0 && n.isText) { const i = n.text.indexOf(str); if (i >= 0) from = pos + i; } });
  if (from < 0) throw new Error('text not found: ' + str);
  ed.chain().focus().setTextSelection({ from, to: from + str.length }).run();
}, str); await page.waitForTimeout(120); };

async function shots(page, name) {
  for (const t of ['light', 'dark']) {
    await page.evaluate((t) => { document.documentElement.dataset.theme = t; }, t);
    await page.waitForTimeout(250);
    await page.screenshot({ path: `/shots/editor-${name}-${t}.png` });
  }
  await page.evaluate(() => { document.documentElement.dataset.theme = 'light'; });
}
async function user(browser, name) {
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 }, colorScheme: 'light' });
  await ctx.addInitScript((n) => { localStorage.setItem('osos-editor-name', n); localStorage.setItem('osos-editor-theme', 'light'); localStorage.setItem('osos-editor-view', 'rich'); }, name);
  const page = await ctx.newPage();
  page.on('pageerror', (e) => { console.log('PAGEERROR', name, e.message); failed++; });
  await page.goto(URL); await page.waitForSelector('.rich-doc p');
  return page;
}
const api = (page, path) => page.evaluate((p) => fetch(p).then((r) => r.json()), path);

(async () => {
  const browser = await chromium.launch();
  const author = await user(browser, 'Author');
  const sup = await user(browser, 'Supervisor');   // both open the same version

  // 1. views: Source and back; MyST blocks and front matter are visible/kept
  await author.click('#view-switch [data-view=source]');
  await author.waitForSelector('#cm .cm-content');
  check('source view shows front matter', (await author.textContent('#cm .cm-content')).includes('title: Chapter 2'));
  check('preview shows note box', await author.locator('#preview .adm-note').count() === 1);
  await author.click('#view-switch [data-view=rich]');
  check('rich view has raw MyST block', await author.locator('.raw-b').count() >= 2);

  // 2. author edits in Rich text (replace words), adds a comment, saves
  await selectText(author, 'later studies');
  await author.keyboard.type('newer studies');
  await selectText(author, 'effect size');
  await author.click('#toolbar >> text=Comment');
  await author.fill('.modal textarea', 'Please add the confidence interval here.');
  await author.click('.modal button.primary');
  await author.waitForSelector('.card.comment');
  check('comment card in margin', (await author.textContent('.card.comment')).includes('Please add'));
  await author.fill('#msg', 'Reword studies, comment on effect size');
  await author.click('#btn-save');
  await author.waitForSelector('#toast.show.ok');
  check('author save gives commit', (await author.textContent('#toast')).includes('by Author'));
  const t1 = (await api(author, '/api/file?id=' + encodeURIComponent(FILE))).text;
  check('file has only the edit + comment', t1.includes('newer studies') && t1.includes('{==effect size==}{>>Author: Please add the confidence interval here.<<}') && t1.includes('---\ntitle: Chapter 2') && t1.includes(':::{note}') && t1.includes('$$\nP(\\text{spread})') && t1.includes('| Pro-regime | 1,204 | 31% |') && t1.includes('```python'));

  if (!results[results.length-1].startsWith('PASS')) console.log(t1);
  // 3. supervisor (stale copy) works in Suggesting mode
  await sup.click('#mode-switch [data-mode=suggest]');
  await selectText(sup, 'organised persuasion');
  await sup.keyboard.type('deliberate persuasion');
  await selectText(sup, 'Bots post at a steady rate.');
  await sup.keyboard.press('Backspace');
  await selectText(sup, 'Cyborg accounts');
  await sup.click('#toolbar >> text=Comment');
  await sup.fill('.modal textarea', 'Define cyborg accounts before using the term.');
  await sup.click('.modal button.primary');
  await sup.waitForTimeout(500); console.log(await sup.evaluate(() => window.__osos.rich.commit()));
  await sup.waitForSelector('.card.suggest');
  check('suggestion cards', await sup.locator('.card.suggest').count() >= 2, 'count=' + await sup.locator('.card.suggest').count());
  await sup.fill('#msg', 'Suggestions on definitions');
  await sup.click('#btn-save');
  await sup.waitForSelector('.modal.wide');         // author saved first: the file changed on disk
  check('merge view shown (file changed on disk)', (await sup.textContent('.modal.wide')).includes('Someone else changed'));
  check('merge offers automatic combine', await sup.locator('.modal.wide >> text=Combine both').count() === 1);
  await shots(sup, 'merge');
  await sup.click('.modal.wide >> text=Combine both');
  await sup.waitForSelector('#toast.show.ok');
  await sup.waitForSelector('.card.suggest');
  check('merged text has author edit and supervisor suggestion', await sup.evaluate(() => { const t = window.__osos.rich.commit(); return t.includes('newer studies') && t.includes('{~~**organised persuasion**~>deliberate persuasion~~}'); }));
  await sup.click('#btn-save');
  await sup.waitForSelector('#toast.show.ok');
  const t2 = (await api(sup, '/api/file?id=' + encodeURIComponent(FILE))).text;
  check('supervisor markup in file', t2.includes('{~~**organised persuasion**~>deliberate persuasion~~}') && t2.includes('{--Bots post at a steady rate.--}') && t2.includes('{>>Supervisor: Define cyborg accounts before using the term.<<}'), '');

  // 4. author reloads, sees comments and suggestions, accepts one suggestion and rejects the other
  await author.reload(); await author.waitForSelector('#rich-margin .card.suggest');
  check('author sees suggestion + 2 comments', await author.locator('#rich-margin .card.suggest').count() === 2 && await author.locator('#rich-margin .card.comment').count() === 2);
  await author.waitForTimeout(300);
  await author.click('#view-switch [data-view=source]'); await author.waitForSelector('#preview .sg-add'); await author.waitForTimeout(300);
  check('source preview shows suggestions and cards', await author.locator('#preview-margin .card').count() >= 4, 'cards=' + await author.locator('#preview-margin .card').count());
  await shots(author, 'source');
  await author.click('#view-switch [data-view=rich]'); await author.waitForSelector('#rich-margin .card.suggest'); await author.waitForTimeout(300);
  await shots(author, 'rich');
  await author.evaluate(() => document.querySelector('.card.suggest').scrollIntoView());
  await shots(author, 'suggest');
  const first = author.locator('#rich-margin .card.suggest').first();
  await first.locator('text=Accept').click();
  await author.locator('#rich-margin .card.suggest').first().locator('text=Reject').click();
  await author.waitForTimeout(300);
  check('no suggestions left after accept/reject', await author.locator('#rich-margin .card.suggest').count() === 0, 'left=' + await author.locator('#rich-margin .card.suggest').count());
  if (await author.locator('#rich-margin .card.suggest').count()) console.log(await author.evaluate(() => window.__osos.rich.commit()));
  const t3 = await author.evaluate(() => window.__osos.rich.commit());
  check('accept applied, reject kept original', t3.includes('deliberate persuasion') && !t3.includes('{~~') && t3.includes('Bots post at a steady rate.') && !t3.includes('{--'));
  await author.fill('#msg', 'Accept wording, keep bots sentence');
  await author.click('#btn-save'); await author.waitForSelector('#toast.show.ok');

  // 5. history shows the commits with names; diff has word-level marks
  const h = await api(author, '/api/history?id=' + encodeURIComponent(FILE));
  const names = h.commits.map((c) => c.author);
  check('history authors', names.slice(0, 3).join() === 'Author,Supervisor,Author', names.join());
  await author.click('#btn-history'); await author.waitForSelector('.hrow');
  await author.locator('.hrow').nth(1).click(); await author.waitForSelector('.dl.add mark');
  check('diff shows word-level change', await author.locator('.dl.add mark').count() > 0);
  await shots(author, 'history');
  await author.click('text=Back to writing');

  // 6. Source view shows the same file with preview + margin
  await author.click('#view-switch [data-view=source]'); await author.waitForSelector('#cm .cm-content');
  await author.waitForTimeout(300);
  await shots(author, 'source-markup');
  console.log(results.join('\n')); console.log(failed ? failed + ' FAILED' : 'ALL PASS');
  await browser.close(); process.exit(failed ? 1 : 0);
})().catch((e) => { console.log(results.join('\n')); console.error(e); process.exit(1); });
