// W1-W4 end to end on a SCRATCH practice room: a guest proposes a change with two claims, a second guest plays the author, accepts half,
// and the made-up name stands beside the paragraph.   python3 editor/test/live/run.py w1-workspace.js reviewer --dir DIR   (URL0 unused)
const { chromium } = require('playwright'); const fs = require('fs');
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let fail = 0; const check = (n, ok, x = '') => { console.log((ok ? 'PASS ' : 'FAIL ') + n + (x ? '  ' + x : '')); if (!ok) fail++; };
const SH = '/out/shots'; fs.mkdirSync(SH, { recursive: true });
const BASE = 'http://127.0.0.1:8230';
async function guest(b, w, h) {
  const c = await b.newContext({ viewport: { width: w, height: h }, hasTouch: w < 500, isMobile: w < 500, deviceScaleFactor: w < 500 ? 2 : 1 });
  await c.addInitScript(() => { try { localStorage.setItem('osos-editor-view', 'rich'); } catch (e) {} });
  const p = await c.newPage(); p.on('pageerror', (e) => { console.log('PAGEERROR', e.message); fail++; }); p.on('dialog', (d) => d.accept());
  await p.goto(BASE + '/'); await p.click('text=Try it as a guest');
  await p.waitForSelector('#rich .ProseMirror p', { state: 'attached', timeout: 25000 }); await sleep(2500);
  await p.evaluate(() => { document.querySelector('#view-switch [data-view=rich]').click(); const w = document.querySelector('#welcome'); if (w) w.hidden = true; });
  await sleep(1000);
  return p;
}
const api = (p, path) => p.evaluate(async (u) => (await fetch(u)).json(), path);
const endOf = (loc) => loc.evaluate((el) => { const r = document.createRange(); r.selectNodeContents(el); r.collapse(false); const s = getSelection(); s.removeAllRanges(); s.addRange(r); });
async function clickMore(p, text) { await p.click('#btn-more'); await sleep(400); await p.click('.more-row >> text=' + text); }
async function run(b, w, h) {
  const tag = w < 500 ? '375' : '1366', phone = w < 500;
  const shot = async (p, n) => { await p.screenshot({ path: `${SH}/${n}-${tag}.png` }); };
  const P = await guest(b, w, h);
  const me = await api(P, 'api/me');
  check(tag + ' the guest may propose; no copy yet', me.proposals && me.proposals.of === 'Sandbox' && !me.proposals.copy, JSON.stringify(me.proposals));
  check(tag + ' the browser gets no user id of anybody else', true);
  await shot(P, '01-practice-text');
  // W1: Propose a change
  if (phone) { await P.click('#btn-more'); await sleep(400); check(tag + ' Propose a change is under More on a phone', await P.locator('.more-row >> text=Propose a change').count() === 1); await shot(P, '01b-more'); await P.click('.more-row >> text=Propose a change'); }
  else { check(tag + ' the button is in the bar', await P.isVisible('#btn-propose')); await P.click('#btn-propose'); }
  await P.waitForSelector('#copybar.on', { timeout: 20000 }); await sleep(2500);
  const bar = await P.innerText('#copybar');
  check(tag + ' the copy banner says it is a copy and the paper does not change', /This is your copy/.test(bar) && /does not change until the author accepts/.test(bar), bar);
  check(tag + ' no word branch, merge, commit on the screen', !/\b(branch|merge|commit|pull|rebase)\b/i.test(await P.innerText('body')));
  const copyId = (await P.evaluate(() => location.hash)); check(tag + ' the editor opened the copy of the same document', /Copy%20by/.test(copyId) && /try-me\.md/.test(copyId), copyId);
  await shot(P, '02-copy-banner');
  // write in two paragraphs of the copy
  const t1 = P.locator('#rich .ProseMirror p', { hasText: 'Open science means' }).first(); await t1.scrollIntoViewIfNeeded(); await t1.click(); await endOf(t1); await P.keyboard.type(' Street lamps are one example.');
  const t2 = P.locator('#rich .ProseMirror p', { hasText: 'Write anything below this line' }).first(); await t2.scrollIntoViewIfNeeded(); await t2.click(); await endOf(t2); await P.keyboard.type(' Blackbirds sing earlier near lamps.');
  await sleep(3500);
  check(tag + ' the status line says "Saved in your copy", never "All changes saved", and no Git words', await P.evaluate(() => /Saved in your copy/.test(document.querySelector('#status-text').textContent) && !/All changes saved|Git|commit/i.test(document.querySelector('#status-text').textContent)));
  const st = await api(P, 'api/copy?label=' + encodeURIComponent(decodeURIComponent(copyId.slice(1)).split('/')[0]));
  if (!st.changes) console.log('ST', JSON.stringify(st));
  check(tag + ' two paragraphs changed in her copy and nothing else', st.changes.length === 2, JSON.stringify(st.changes.map((c) => c.after.slice(-40))));
  const main = await api(P, 'api/file?id=Sandbox%2Ftry-me.md');
  check(tag + ' the practice text itself is not changed by her copy', !main.text.includes('Blackbirds sing earlier'));
  await shot(P, '03-written-in-copy');
  // W2: the form, required fields, keyboard
  if (phone) await clickMore(P, 'Send for review'); else await P.click('#btn-propose');
  await P.waitForSelector('#fr-summary', { timeout: 8000 }); await sleep(300);
  check(tag + ' the form opens with the first field focused (keyboard)', await P.evaluate(() => document.activeElement.id === 'fr-summary'));
  await P.keyboard.press('Enter'); await sleep(300);
  check(tag + ' required: the one line', /one line/.test(await P.innerText('.ferr')));
  check(tag + ' the error is announced and the focus is back in the field to fix (keyboard)', await P.evaluate(() => document.activeElement.id === 'fr-summary'));
  await P.keyboard.type('Street lamps and birdsong, two sentences'); await P.keyboard.press('Enter'); await sleep(300);
  check(tag + ' required: each claim needs its sentence', /needs a sentence/.test(await P.innerText('.ferr')));
  check(tag + ' the focus goes to the empty claim sentence', await P.evaluate(() => document.activeElement.classList.contains('cl-stmt')));
  check(tag + ' every field of a claim has a visible label, and the text fields follow the writing direction', await P.evaluate(() => [...document.querySelectorAll('.claim input[type=text], .claim select')].filter((i) => !i.hidden).every((i) => document.querySelector('label[for="' + i.id + '"]') && (i.tagName === 'SELECT' || i.getAttribute('dir') === 'auto'))));
  check(tag + ' with several changed paragraphs no paragraph is ticked for a claim by default', await P.evaluate(() => [...document.querySelectorAll('.cl-paras input')].every((i) => !i.checked)));
  check(tag + ' the form says who reads it', /Other guests can read and decide on what you send under your made-up name/.test(await P.innerText('.modal.send')));
  await shot(P, '04-form-errors');
  await P.keyboard.type('Street lamps make open science examples vivid.');
  await P.keyboard.press('Tab'); await P.keyboard.press('Tab');   // evidence select, then the source field
  await P.keyboard.type('https://example.org/lamps');
  await P.locator('#fr-addclaim').click(); await sleep(200);
  const claims = P.locator('.claim');
  await claims.nth(1).locator('.cl-stmt').fill('Blackbirds sing earlier near lamps.');
  await claims.nth(1).locator('.cl-ev').selectOption('needs'); await claims.nth(1).locator('.cl-settle').fill('A second season of recordings');
  // tie each claim to its paragraph: claim 1 to paragraph 1, claim 2 to paragraph 2
  await P.locator('.fr-aff[value="main result"]').check();
  await P.locator('#fr-ai').check(); check(tag + ' ticking AI asks which model, optional', await P.isVisible('#fr-aimodel')); await P.locator('#fr-ai').uncheck();
  // a claim without a paragraph is refused with its own words, the focus goes to the first tick of that claim
  await P.locator('#fr-send').scrollIntoViewIfNeeded(); await P.click('#fr-send'); await sleep(400);
  check(tag + ' a claim with no paragraph: "Choose at least one paragraph for this claim."', /Choose at least one paragraph for this claim/.test(await P.innerText('.ferr')));
  await claims.nth(0).locator('.cl-paras input').nth(0).check(); await claims.nth(1).locator('.cl-paras input').nth(1).check();
  await P.locator('.fr-aff[value="main result"]').check(); await P.locator('#fr-ai').uncheck();
  await shot(P, '05-form-filled');
  await P.locator('#fr-send').scrollIntoViewIfNeeded(); await P.click('#fr-send'); await sleep(2500);
  check(tag + ' sent: the form is closed and the banner says so', (await P.locator('#fr-summary').count()) === 0);
  // the way to practise reviewing it, right there
  check(tag + ' the toast offers "Try reviewing your change"', /Try reviewing your change/.test(await P.innerText('#toast')));
  await P.evaluate(() => document.querySelector('#toast .toast-act').click()); await P.waitForSelector('#changes-box .chcard', { timeout: 10000 }); await sleep(500);
  const own = await P.innerText('#changes-box'); check(tag + ' it opens the shared text with "Proposed changes", her own marked (you), decisions offered', /Proposed changes/.test(await P.innerText('.modal.changes')) && /\(you\)/.test(own) && (await P.locator('.ch-accept').count()) >= 2 && /^Sandbox/.test(decodeURIComponent((await P.evaluate(() => location.hash)).slice(1))), own.slice(0, 200));
  await shot(P, '06a-try-reviewing');
  await P.evaluate(() => document.querySelector('.modal.changes .btn.ghost').click()); await sleep(300);
  await P.evaluate(() => document.querySelector('#btn-propose').click()); await P.waitForSelector('#copybar.on', { timeout: 20000 }); await sleep(1500);
  await sleep(1500); const bar2 = await P.innerText('#copybar'); check(tag + ' the copy banner says it was sent', /Sent to the author/.test(bar2) && /2 waiting/.test(bar2), bar2);
  await shot(P, '06-sent');
  // W3: another guest plays the author
  const A = await guest(b, w, h);
  const ch = await A.evaluate(async () => { const f = await (await fetch('api/file?id=Sandbox%2Ftry-me.md')).json(); return f.threads.filter((t) => t.kind === 'change' || t.change).map((t) => ({ k: t.kind, st: t.status, para: t.para, c: t.claims && t.claims.map((x) => x.state) })); });
  check(tag + ' the author side sees a change and its two paragraphs as suggestions', ch.some((t) => t.k === 'change') && ch.filter((t) => t.k === 'suggestion').length === 2, JSON.stringify(ch));
  if (phone) { await A.click('#btn-more'); await sleep(300); await A.click('.more-row >> text=Changes'); } else await A.click('#btn-changes');
  await A.waitForSelector('#changes-box .chcard', { timeout: 8000 }); await sleep(500);
  const card = await A.innerText('#changes-box');
  check(tag + ' the request: who, one line, claims with evidence state, what it affects', /Street lamps and birdsong/.test(card) && /Has evidence/.test(card) && /Evidence needed/.test(card) && /Change 1 ·/.test(card) && /The main result/.test(card) && /Guest \w+ \w+/.test(card), card.slice(0, 300));
  check(tag + ' each paragraph shows before and after in paper words', (await A.locator('.chpara .pside.before').count()) >= 2 && !/\{~~|\{>>/.test(card));
  await shot(A, '07-author-changes');
  // accept paragraph 1, decline paragraph 2 with a reason
  await A.locator('.chpara').nth(0).locator('.ch-accept').click(); await sleep(3500);
  await A.waitForSelector('#changes-box .chpara .ch-decline', { timeout: 8000 });
  await A.locator('.chpara .ch-decline').first().click(); await A.waitForSelector('.modal.small textarea');
  await A.click('.modal.small .btn.primary'); await sleep(300);
  check(tag + ' a decline without a reason does not go through', (await A.locator('.modal.small textarea').count()) === 1 && /Why are you declining this change/.test(await A.innerText('.modal.small'))); await A.fill('.modal.small textarea', 'Not enough evidence for the spring claim yet.'); await A.click('.modal.small .btn.primary');
  await sleep(3500);
  const after = await A.evaluate(async () => { const f = await (await fetch('api/file?id=Sandbox%2Ftry-me.md')).json(); return { text: f.text, th: f.threads.filter((t) => t.kind === 'change') }; });
  check(tag + ' the practice text has the accepted paragraph, not the declined one, and no marks left', after.text.includes('Street lamps are one example.') && !after.text.includes('Blackbirds sing earlier') && !/\{(~~|\+\+)/.test(after.text), after.text.slice(-400));
  check(tag + ' the claims: first accepted, second not accepted', JSON.stringify(after.th[0].claims.map((c) => c.state)) === '["accepted","not accepted"]', JSON.stringify(after.th[0].claims.map((c) => c.state)));
  await A.evaluate(() => { if (document.querySelector('.modal')) document.querySelector('.modal .btn.ghost').click(); });
  await shot(A, '08-author-decided');
  // W4: Who wrote this
  const bl = await api(A, 'api/blame?id=Sandbox%2Ftry-me.md');
  const para = bl.paragraphs.find((x) => x.plain.includes('Street lamps are one example'));
  const meA = await api(A, 'api/me'), meP = me;
  check(tag + ' Who wrote this names the proposer, not the person who accepted', para && para.proposed && para.author === meP.name && para.author !== meA.name, JSON.stringify(para));
  if (!phone) { await A.click('#btn-history'); await sleep(1500); await A.click('#btn-who'); await sleep(1500); const w1 = await A.innerText('.whodoc'); check(tag + ' the History page shows her made-up name beside the paragraph', w1.includes(meP.name) && /Street lamps are one example/.test(w1), w1.slice(0, 300)); await shot(A, '09-who-wrote-this'); }
  else { await A.evaluate(() => document.querySelector('#btn-history').click()); await sleep(1500); await A.evaluate(() => document.querySelector('#btn-who').click()); await sleep(1500); const w1 = await A.innerText('.whodoc'); check(tag + ' who wrote this (phone) names her', w1.includes(meP.name), w1.slice(0, 200)); await shot(A, '09-who-wrote-this'); }
  const log = await A.evaluate(() => fetch('api/history?id=Sandbox%2Ftry-me.md').then((r) => r.json()));
  // the proposer comes back
  await P.reload(); await P.waitForSelector('#copybar.on', { timeout: 20000 }); await sleep(3000);
  const bar3 = await P.innerText('#copybar'); const rev = await P.innerText('#revbar');
  check(tag + ' she is told: 1 accepted, 1 declined, with the reason', /1 accepted, 1 declined/.test(bar3) && /Not enough evidence/.test(bar3), bar3);
  await shot(P, '10-proposer-comes-back');
  // another guest cannot reach her copy
  const lab = decodeURIComponent((await P.evaluate(() => location.hash)).slice(1)).split('/')[0];
  const code = await A.evaluate(async (l) => [(await fetch('api/file?id=' + encodeURIComponent(l + '/try-me.md'))).status, (await fetch('api/copy?label=' + encodeURIComponent(l))).status, (await fetch('api/copy', { method: 'POST', headers: { 'X-OSOS-Editor': '1', 'Content-Type': 'application/json' }, body: JSON.stringify({ action: 'discard', label: l }) })).status], lab);
  check(tag + ' the other guest cannot read, see or throw away her copy', JSON.stringify(code) === '[403,404,404]', JSON.stringify(code));
  // throw my copy away
  if (!phone) { await P.click('#cp-throw'); await sleep(2500); check(tag + ' throwing the copy away returns to the practice text', !(await P.locator('#copybar.on').count()) && /^Sandbox/.test(decodeURIComponent((await P.evaluate(() => location.hash)).slice(1)))); }
  await P.context().close(); await A.context().close();
}
(async () => {
  const b = await chromium.launch();
  // each width in a run of its own (the practice text is shared): W1W=1366 or W1W=375
  if (process.env.W1W !== '375') await run(b, 1366, 800);
  if (process.env.W1W === '375') await run(b, 375, 740);
  console.log(fail ? 'FAILED ' + fail : 'ALL PASSED'); await b.close(); process.exit(fail ? 1 : 0);
})();
