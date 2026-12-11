// A reviewer's comment or suggestion that touches, contains or sits next to a citation must save with every citation byte-identical.
// Phone viewport, Rich text. Run: python3 editor/test/live/run.py cite-review.js reviewer --dir <scratch>
const { chromium } = require('playwright'); const fs = require('fs');
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let fail = 0; const check = (n, ok, x = '') => { console.log((ok ? 'PASS ' : 'FAIL ') + n + (x ? '  ' + x : '')); if (!ok) fail++; };
const NAME = 'cite.md', DISK = '/scratch/' + NAME;
const CITES = ['[@woolley2018]', '[@smith_2020; @lee2019, p. 4]', '[-@jones2021]', '@doe2017', '[@a_b_c; @d*e]'];
const ORIG = '# Cite test\n\n' +
  'Computational propaganda shapes opinion with automated accounts [@woolley2018]. Later studies differ.\n\n' +
  'Two sources agree on this point [@smith_2020; @lee2019, p. 4]. Another follows.\n\n' +
  'The effect was absent in the second sample [-@jones2021]. More text follows here.\n\n' +
  'As @doe2017 argues, the platform matters. Closing sentence.\n\n' +
  'Underscores and stars are legal in keys [@a_b_c; @d*e]. Final sentence of the test.\n\n' +
  '##### Lemmatization\n\n' +
  '1.  **Stop word removal**: eliminating common words.\n2.  Plain second item with spacing.\n\n' +
  '- **21st century:** the platform era.\n\n' +
  '> **RQ1:** *Who is active on the platform?*\n\n' +
  '*Human author, converted by AI (model made-up).*\n';
// whole-block comments: the block's own marker and spacing must stay as written
const WHOLE = ['Lemmatization', 'Stop word removal: eliminating common words.', 'Plain second item with spacing.', '21st century: the platform era.', 'RQ1: Who is active on the platform?', 'Human author, converted by AI (model made-up).'];
// where to act: the paragraph index and what the selection covers, relative to the first citation of that paragraph
const CASES = [
  ['comment containing the citation', 0, 'comment', (c) => [c - 12, c + CITES[0].length + 1]],
  ['comment ending 1 char before the citation', 0, 'comment', (c) => [c - 25, c - 1]],
  ['comment ending right after the citation', 0, 'comment', (c) => [c - 12, c + CITES[0].length]],
  ['comment starting inside the citation text range (whole citation only)', 0, 'comment', (c) => [c, c + CITES[0].length]],
  ['comment on a multi-key citation', 1, 'comment', (c) => [c - 10, c + CITES[1].length + 1]],
  ['comment ending 1 char before a multi-key citation', 1, 'comment', (c) => [c - 20, c - 1]],
  ['comment on a [-@key] citation', 2, 'comment', (c) => [c - 15, c + CITES[2].length]],
  ['comment on an @key citation', 3, 'comment', (c) => [c - 3, c + CITES[3].length + 8]],
  ['comment on a citation with _ and * in the keys', 4, 'comment', (c) => [c - 10, c + CITES[4].length + 1]],
  ['suggestion two words before the citation', 0, 'suggest', (c) => [c - 40, c - 30]],
  ['suggestion right before the citation', 0, 'suggest', (c) => [c - 1, c - 1]],
  ['suggestion right after a multi-key citation', 1, 'suggest', (c) => [c + CITES[1].length, c + CITES[1].length]],
  ['suggestion next to an @key citation', 3, 'suggest', (c) => [c + CITES[3].length + 2, c + CITES[3].length + 5]],
  ['suggestion next to an underscore citation', 4, 'suggest', (c) => [c - 10, c - 6]],
];
(async () => {
  const b = await chromium.launch();
  fs.writeFileSync(DISK, ORIG); await sleep(1500);
  { // item 3: a phone reviewer without a start file lands on the file list
    const c = await b.newContext({ viewport: { width: 375, height: 667 }, hasTouch: true, isMobile: true, deviceScaleFactor: 2 });
    const p = await c.newPage(); await p.goto(process.env.URL0); await p.waitForSelector('#file-list .file', { state: 'attached', timeout: 20000 }); await sleep(1200);
    const v = await p.evaluate(() => ({ list: getComputedStyle(document.querySelector('#files')).display !== 'none' && document.querySelector('#file-list .file').getBoundingClientRect().width > 100, text: document.querySelector('#pane-empty').textContent }));
    check('phone, no start file: the file list is shown, no tap needed', v.list, JSON.stringify(v));
    check('phone, no start file: the empty text no longer says "on the left"', !/on the left/.test(v.text));
    await p.screenshot({ path: '/out/phone-no-start.png' }); await c.close();
  }
  for (const [name, para, kind, sel] of CASES) {
    fs.writeFileSync(DISK, ORIG); await sleep(1500);
    const c = await b.newContext({ viewport: { width: 375, height: 667 }, hasTouch: true, isMobile: true });
    await c.addInitScript(() => localStorage.setItem('osos-editor-view', 'rich'));
    const p = await c.newPage(); const bad = []; const errs = [];
    p.on('pageerror', (e) => errs.push(e.message));
    p.on('response', (r) => { if (/\/api\//.test(r.url()) && r.status() >= 400 && !/asset/.test(r.url())) bad.push(r.status() + ' ' + r.url().replace(/.*\/api\//, '')); });
    await p.goto(process.env.URL0); await p.waitForSelector('#file-list .file', { state: 'attached', timeout: 20000 }); await sleep(1000);
    if (!(await p.locator('#file-list .file').first().isVisible())) { await p.locator('#title').tap(); await sleep(400); }
    await p.locator(`#file-list .file[data-id="Scratch/${NAME}"]`).tap(); await p.waitForSelector('.rich-doc p', { timeout: 15000 }); await sleep(1500); await p.locator('.rich-doc p').first().tap(); await sleep(500);
    const f = await p.evaluate(([para, cite]) => { const ed = window.__osos.rich.editor; let r = null, k = 0;
      ed.state.doc.descendants((nd, pos) => { if (nd.isTextblock) { if (k === para + 0) { /* heading is block 0 */ } k++; } });
      const blocks = []; ed.state.doc.forEach((ch, off) => blocks.push({ off, ch }));
      const bl = blocks[para + 1]; const t = bl.ch.textContent; const i = t.indexOf(cite); return { start: bl.off + 1, cite: i, text: t }; }, [para, CITES[para]]);
    check(name + ': citation found in Rich text', f.cite > 0, JSON.stringify(f));
    const [from, to] = sel(f.cite).map((x) => f.start + x);
    await p.evaluate(([a, z]) => window.__osos.rich.editor.chain().focus().setTextSelection({ from: a, to: z }).run(), [from, to]); await sleep(500);
    if (kind === 'comment') {
      await p.locator('#toolbar >> text=Comment').first().tap({ timeout: 5000 }); await p.waitForSelector('.draft-in', { timeout: 5000 }); await p.keyboard.type('A comment.'); await p.locator('#sheet >> text=Send').tap();
    } else { await p.keyboard.type('zz'); await sleep(500); await p.evaluate(() => window.__osos.flushSave()); }
    await sleep(4000);
    const disk = fs.readFileSync(DISK, 'utf8');
    const st = await p.evaluate(() => document.querySelector('#status-text').innerText);
    const th = await p.evaluate(() => Object.values(window.__osos.S.threads).map((t) => t.id + ':' + t.anchored));
    check(name + ': no refused request', bad.length === 0 && !errs.length, JSON.stringify({ bad, errs }));
    check(name + ': every citation is byte-identical on disk', CITES.every((x) => disk.includes(x)) && !/\\[\[\]_*]/.test(disk.replace(/\\\$/g, '')), '');
    check(name + ': the change reached the file', disk !== ORIG && /\{==|\{\+\+|\{~~/.test(disk), '');
    if (kind === 'comment') check(name + ': a thread exists, anchored, and status is not a false "sent"', (() => { const mine = th.filter((x) => disk.includes('{>>' + x.split(':')[0] + '<<}')); return mine.length >= 1 && mine.every((x) => /true$/.test(x)); })() && /Comment sent|saved/i.test(st), JSON.stringify({ st, th }));
    await c.close();
  }
  for (const quote of WHOLE) {
    fs.writeFileSync(DISK, ORIG); await sleep(1500);
    const c = await b.newContext({ viewport: { width: 375, height: 667 }, hasTouch: true, isMobile: true });
    await c.addInitScript(() => localStorage.setItem('osos-editor-view', 'rich'));
    const p = await c.newPage(); const bad = [];
    p.on('response', (r) => { if (/\/api\//.test(r.url()) && r.status() >= 400 && !/asset/.test(r.url())) bad.push(r.status() + ' ' + r.url().replace(/.*\/api\//, '')); });
    await p.goto(process.env.URL0); await p.waitForSelector('#file-list .file', { state: 'attached', timeout: 20000 }); await sleep(1000);
    if (!(await p.locator('#file-list .file').first().isVisible())) { await p.locator('#title').tap(); await sleep(400); }
    await p.locator(`#file-list .file[data-id="Scratch/${NAME}"]`).tap(); await p.waitForSelector('.rich-doc p', { timeout: 15000 }); await sleep(1500); await p.locator('.rich-doc p').first().tap(); await sleep(500);
    const ok = await p.evaluate((q) => { const ed = window.__osos.rich.editor; let r = null; ed.state.doc.descendants((nd, pos) => { if (!r && nd.isTextblock && nd.textContent === q) r = { from: pos + 1, to: pos + 1 + nd.content.size }; }); if (!r) return false; ed.chain().focus().setTextSelection(r).run(); return true; }, quote);
    check('whole block "' + quote.slice(0, 24) + '": found', ok);
    await sleep(500); await p.locator('#toolbar >> text=Comment').first().tap({ timeout: 5000 }); await p.waitForSelector('.draft-in'); await p.keyboard.type('A comment.'); await p.locator('#sheet >> text=Send').tap(); await sleep(3500);
    const disk = fs.readFileSync(DISK, 'utf8'), st = await p.evaluate(() => document.querySelector('#status-text').innerText);
    check('whole block "' + quote.slice(0, 24) + '": saved, marker and spacing kept', bad.length === 0 && /Comment sent/.test(st) && /\{==/.test(disk) && disk.replace(/\{==|==\}\{>>c[a-z0-9]+<<\}/g, '') === ORIG, JSON.stringify({ bad, st }));
    // resolving it must give back the file byte for byte (fix 2)
    const tid = (fs.readFileSync(DISK, 'utf8').match(/\{>>(c[a-z0-9]+)<<\}/) || [])[1];
    const clicked = await p.evaluate((t) => { const bt = document.querySelector(`.card[data-tid="${t}"] .row button`); if (bt) bt.click(); return bt ? 'ok' : JSON.stringify({ cards: [...document.querySelectorAll('.card')].map((x) => x.dataset.tid), threads: Object.keys(window.__osos.S.threads), t }); }, tid);
    if (clicked !== 'ok') console.log('NO CARD', clicked); await sleep(3500);
    const disk2 = fs.readFileSync(DISK, 'utf8');
    check('whole block "' + quote.slice(0, 24) + '": after Resolve the file is byte-identical to before the comment', disk2 === ORIG, JSON.stringify({ bad, diff: disk2 === ORIG ? '' : disk2.slice(0, 300) }));
    await c.close();
  }
  // a refused save must never read "Comment sent"
  fs.writeFileSync(DISK, ORIG); await sleep(1500);
  { // the server refuses one save (simulated): one line, one refused save, and the next plain comment in the same file saves without a reload
    const c = await b.newContext({ viewport: { width: 375, height: 667 }, hasTouch: true, isMobile: true });
    await c.addInitScript(() => localStorage.setItem('osos-editor-view', 'rich'));
    const p = await c.newPage(); let refused = 0, saves = 0, deny = true;
    await p.route(/api\/save/, (r) => { saves++; if (deny) { deny = false; refused++; r.fulfill({ status: 403, contentType: 'application/json', body: JSON.stringify({ error: 'Reviewers can only comment and suggest. test' }) }); } else r.continue(); });
    await p.goto(process.env.URL0); await p.waitForSelector('#file-list .file', { state: 'attached' }); await sleep(1000);
    if (!(await p.locator('#file-list .file').first().isVisible())) { await p.locator('#title').tap(); await sleep(400); }
    await p.locator(`#file-list .file[data-id="Scratch/${NAME}"]`).tap(); await p.waitForSelector('.rich-doc p', { timeout: 15000 }); await sleep(1500);
    const comment = async (from, to, text) => { await p.locator('.rich-doc p').first().tap(); await sleep(400);
      await p.evaluate(([a, z]) => window.__osos.rich.editor.chain().focus().setTextSelection({ from: a, to: z }).run(), [from, to]); await sleep(500);
      await p.locator('#toolbar >> text=Comment').first().tap(); await p.waitForSelector('.draft-in'); await p.keyboard.type(text); await p.locator('#sheet >> text=Send').tap(); await sleep(3500); };
    const ui = () => p.evaluate(() => ({ st: document.querySelector('#status-text').innerText, toast: document.querySelector('#toast').className.includes('on') ? document.querySelector('#toast').innerText : '' }));
    const before = await p.evaluate(() => Object.keys(window.__osos.S.threads).length);
    await comment(20, 40, 'First.'); const u1 = await ui();
    await p.screenshot({ path: '/out/e-comment-refused-375.png' });
    check('after a refusal: one refused save, one plain line, no red message', refused === 1 && saves === 1 && /^Not sent\. Select a shorter piece/.test(u1.st) && !u1.toast, JSON.stringify({ refused, saves, ...u1 }));
    check('after a refusal: no card is left behind without its place', await p.evaluate((n) => Object.keys(window.__osos.S.threads).length === n, before));
    await comment(60, 80, 'Second.'); const u2 = await ui(); const disk = fs.readFileSync(DISK, 'utf8');
    check('the next plain comment saves without a reload', /Comment sent/.test(u2.st) && /\{==/.test(disk) && refused === 1, JSON.stringify({ ...u2, saves }));
    await c.close(); }
  { // fix 2: a refused resolve leaves the thread open
    fs.writeFileSync(DISK, ORIG); await sleep(1500);
    const c = await b.newContext({ viewport: { width: 375, height: 667 }, hasTouch: true, isMobile: true });
    await c.addInitScript(() => localStorage.setItem('osos-editor-view', 'rich'));
    const p = await c.newPage(); let deny = false, resolves = 0;
    await p.route(/api\/save/, (r) => { if (deny) r.fulfill({ status: 403, contentType: 'application/json', body: JSON.stringify({ error: 'Reviewers can only comment and suggest. test' }) }); else r.continue(); });
    p.on('request', (r) => { if (/api\/thread/.test(r.url()) && /"resolve"/.test(r.postData() || '')) resolves++; });
    await p.goto(process.env.URL0); await p.waitForSelector('#file-list .file', { state: 'attached' }); await sleep(1000);
    if (!(await p.locator('#file-list .file').first().isVisible())) { await p.locator('#title').tap(); await sleep(400); }
    await p.locator(`#file-list .file[data-id="Scratch/${NAME}"]`).tap(); await p.waitForSelector('.rich-doc p', { timeout: 15000 }); await sleep(1500);
    await p.locator('.rich-doc p').first().tap(); await sleep(400);
    await p.evaluate(() => window.__osos.rich.editor.chain().focus().setTextSelection({ from: 20, to: 40 }).run()); await sleep(500);
    await p.locator('#toolbar >> text=Comment').first().tap(); await p.waitForSelector('.draft-in'); await p.keyboard.type('Open me.'); await p.locator('#sheet >> text=Send').tap(); await sleep(3500);
    const tid = (fs.readFileSync(DISK, 'utf8').match(/\{>>(c[a-z0-9]+)<<\}/) || [])[1];
    deny = true;
    await p.evaluate((t) => document.querySelector(`.card[data-tid="${t}"] .row button`).click(), tid); await sleep(3500);
    const st = await p.evaluate(() => document.querySelector('#status-text').innerText), th = await p.evaluate((t) => window.__osos.S.threads[t] && window.__osos.S.threads[t].status, tid);
    check('refused resolve: thread stays open, one plain status line, no resolve sent', resolves === 0 && (th === 'open' || th === undefined ? th === 'open' : false) && /^Not resolved/.test(st), JSON.stringify({ resolves, th, st }));
    await c.close(); }
  await b.close(); console.log(fail ? 'FAILED ' + fail : 'ALL PASS'); process.exit(fail ? 1 : 0);
})();
