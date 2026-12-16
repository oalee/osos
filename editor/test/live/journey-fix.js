// Reviewer journey fixes J1-J7 (docs/REVIEW-2026-12-16-REVIEWER-JOURNEY.md): run on a SCRATCH copy, never on the paper.
//   python3 editor/test/live/run.py journey-fix.js owner bundle bundle --dir DIR      (DIR prepared by the prep script: files, config_extra.json, start.txt, question.txt)
// URL0 = the author, URL1 = reviewer A, URL2 = reviewer B. Shots hold only the scratch text (invented words), never the paper.
const { chromium } = require('playwright'); const fs = require('fs');
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let fail = 0; const check = (n, ok, x = '') => { console.log((ok ? 'PASS ' : 'FAIL ') + n + (x ? '  ' + x : '')); if (!ok) fail++; };
const SH = '/out/shots'; fs.mkdirSync(SH, { recursive: true });
const shot = async (p, name) => { await p.screenshot({ path: `${SH}/${name}.png` }); };
async function person(b, url, w, h, rich) {
  const c = await b.newContext({ viewport: { width: w, height: h }, hasTouch: w < 500, isMobile: w < 500, deviceScaleFactor: w < 500 ? 2 : 1 });
  if (rich) await c.addInitScript(() => { try { localStorage.setItem('osos-editor-view', 'rich'); } catch (e) {} });
  const p = await c.newPage(); p.on('pageerror', (e) => { console.log('PAGEERROR', e.message); fail++; });
  await p.goto(url); await p.waitForSelector('#file-list .file', { state: 'attached', timeout: 20000 });
  return p;
}
const open = async (p, id) => { await p.evaluate((i) => { const f = document.querySelector(`#file-list .file[data-id="${i}"]`); if (f) f.click(); }, id); await p.waitForSelector('#rich .ProseMirror p:not(.md-label)', { timeout: 20000 }); await sleep(1500); };
const post = (p, body) => p.evaluate(async (b) => { const r = await fetch('api/thread', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-OSOS-Editor': '1' }, body: JSON.stringify(b) }); return { status: r.status, j: await r.json().catch(() => ({})) }; }, body);
const get = (p, path) => p.evaluate(async (u) => { const r = await fetch(u); return { status: r.status, j: await r.json().catch(() => ({})) }; }, path);
async function selectPara(p, text) { const loc = p.locator('#rich .ProseMirror p', { hasText: text }).first(); await loc.scrollIntoViewIfNeeded(); await loc.click({ clickCount: 3 }); await sleep(400); }
async function comment(p, para, text) {
  await selectPara(p, para); await p.waitForSelector('#chip.on', { timeout: 5000 }); await p.click('#chip');
  await p.waitForFunction(() => document.activeElement.classList.contains('draft-in'), null, { timeout: 5000 }); await p.keyboard.type(text); await p.keyboard.press('Enter'); await sleep(2500);
}
const doc = () => fs.readFileSync('/scratch/chapter-5.md', 'utf8');
(async () => {
  const b = await chromium.launch();
  // ---------- reviewer A at 1366: J1, J6, J3
  const A = await person(b, process.env.URL1, 1366, 800);
  await A.waitForSelector('#rich .ProseMirror p:not(.md-label)', { timeout: 20000 }); await sleep(2500);
  check('J1 Ask the data shows on the first document (1366)', await A.isVisible('#btn-ask'));
  check('J6 the welcome shows at 1366', await A.isVisible('#welcome:not([hidden])'));
  const wel = await A.evaluate(() => (document.querySelector('#welcome:not([hidden])') || {}).innerText || '');
  check('J6 the welcome has her name, the question and where to start', /You are [A-Z][a-z]+ [A-Z][a-z]+ here/.test(wel) && /Which claim in the paper do you trust least/.test(wel) && /Start with.*Propaganda Analysis/.test(wel), JSON.stringify(wel.slice(0, 160)));
  await shot(A, 'j6-welcome-1366');
  await A.click('#welcome >> text=Start reading'); await sleep(300);
  check('J6 the welcome closes', !(await A.isVisible('#welcome:not([hidden])')));
  await A.click('#btn-name'); await sleep(300); check('J6 the name chip opens it again', await A.isVisible('#welcome:not([hidden])')); await A.keyboard.press('Escape'); await A.click('#welcome >> text=Start reading').catch(() => {});
  const names = await A.evaluate(() => [...document.querySelectorAll('#file-list .file .fname')].map((x) => x.textContent));
  console.log('FILES', JSON.stringify(names));
  check('J3 friendly titles, no file names', names.includes('5. Propaganda Analysis') && names.includes('6. Explaining Persuasion') && !names.some((n) => /\.md$/.test(n)));
  check('J3 the process log and the research notes are not in her list', !names.some((n) => /Process log|Evidence notes|process-log|notes/i.test(n)) && names.length === 2, JSON.stringify(names));
  check('J3 a hidden file answers 403 (process log)', (await get(A, 'api/file?id=' + encodeURIComponent('Scratch/wlf-process-log.md'))).status === 403);
  check('J3 a hidden file answers 403 (research notes)', (await get(A, 'api/file?id=' + encodeURIComponent('Scratch/research/notes.md'))).status === 403);
  check('J3 history of a hidden file answers 403', (await get(A, 'api/history?id=' + encodeURIComponent('Scratch/wlf-process-log.md'))).status === 403);
  check('J3 the header shows the title', /Propaganda Analysis/.test(await A.innerText('#title-name')));
  await shot(A, 'j3-files-1366');
  // ---------- J4: comment, withdraw
  await comment(A, 'Alpha paragraph', 'Is polarized the right word for this?');
  check('J4 the comment mark is in the file', /\{>>c[a-z0-9]+<<\}/.test(doc()));
  const card = A.locator('.card.comment', { hasText: 'right word' });
  check('J4 her own card has Withdraw', await card.locator('.withdraw').count() === 1);
  await shot(A, 'j4-own-card-1366');
  await card.locator('.withdraw').click(); await sleep(300);
  check('J4 it asks once more first', await card.locator('.withdraw-yes').count() === 1); await shot(A, 'j4-confirm-1366');
  await card.locator('.withdraw-yes').click(); await sleep(3500);
  check('J4 the card is gone from her view', await A.locator('.card.comment', { hasText: 'right word' }).count() === 0);
  check('J4 the mark is gone from the file and the words are kept', !/\{>>c[a-z0-9]+<<\}/.test(doc()) && /Alpha paragraph says the groups are polarized/.test(doc()), doc().slice(150, 260));
  const th1 = (await get(A, 'api/file?id=' + encodeURIComponent('Scratch/chapter-5.md'))).j.threads;
  const stub = th1.find((t) => t.status === 'withdrawn');
  check('J4 the thread is a stub: withdrawn, no words', stub && stub.messages.length === 0 && !stub.quote && JSON.stringify(stub).indexOf('right word') < 0, JSON.stringify(stub || {}).slice(0, 200));
  // a comment the author answers: no Withdraw any more, the server refuses
  await comment(A, 'Beta paragraph', 'Is five per week or in all?');
  const B = await person(b, process.env.URL2, 1366, 800); await B.waitForSelector('#rich .ProseMirror p:not(.md-label)', { timeout: 20000 }); await sleep(2500);
  await B.click('#welcome >> text=Start reading').catch(() => {});
  const tid = (await get(A, 'api/file?id=' + encodeURIComponent('Scratch/chapter-5.md'))).j.threads.find((t) => t.status === 'open' && /five per week/.test((t.messages[0] || {}).text || '')).id;
  const bw = await post(B, { id: 'Scratch/chapter-5.md', action: 'withdraw', tid });
  check('J4 another reviewer cannot withdraw it (403)', bw.status === 403, JSON.stringify(bw));
  // ---------- J7: the author replies
  const AU = await person(b, process.env.URL0, 1366, 800, true); await open(AU, 'Scratch/chapter-5.md');
  const auName = await AU.innerText('#btn-name');
  await AU.waitForFunction(() => [...document.querySelectorAll('.card.comment')].some((c) => c.textContent.includes('five per week')), null, { timeout: 20000 });
  const inp = AU.locator('.card.comment', { hasText: 'five per week' }).locator('.reply-in'); await inp.fill('In all, see 5.12.'); await inp.press('Enter'); await sleep(2500);
  await A.waitForFunction(() => [...document.querySelectorAll('.card.comment')].some((c) => c.textContent.includes('In all, see 5.12')), null, { timeout: 20000 });
  await sleep(500);
  const ctext = await A.locator('.card.comment', { hasText: 'five per week' }).innerText();
  check('J7 the author reply shows her pen name and the word author', /Amber Falcon/.test(ctext) && (await A.locator('.card.comment', { hasText: 'five per week' }).locator('.role-tag').count()) === 1, JSON.stringify(ctext.slice(0, 160)));
  check('J7 her own message has no author label', (await A.locator('.card.comment', { hasText: 'five per week' }).locator('.msg').first().locator('.role-tag').count()) === 0);
  check('J7 the author chip is the same pen name', /Amber Falcon/.test(auName), auName);
  await shot(A, 'j7-author-label-1366');
  check('J4 after the author answered, no Withdraw on her card', await A.locator('.card.comment', { hasText: 'five per week' }).locator('.withdraw').count() === 0);
  const aw = await post(A, { id: 'Scratch/chapter-5.md', action: 'withdraw', tid });
  check('J4 the server refuses it too (409)', aw.status === 409, JSON.stringify(aw));
  // ---------- J4: suggestion, withdraw
  await A.evaluate(() => { const ed = window.__osos.rich.editor; let from = -1; ed.state.doc.descendants((n, pos) => { if (from < 0 && n.isText) { const i = n.text.indexOf('September'); if (i >= 0) from = pos + i; } }); ed.chain().focus().setTextSelection({ from, to: from + 9 }).run(); });
  await sleep(300); await A.keyboard.type('October', { delay: 40 }); await sleep(3500);
  check('J4 the suggestion is recorded', /\{~~|\{\+\+|\{--/.test(doc()), doc().slice(280, 420));
  const sc = A.locator('.card.suggest'); await sc.first().waitFor({ timeout: 10000 });
  await shot(A, 'j4-suggestion-1366');
  await sc.first().locator('.withdraw').click(); await sc.first().locator('.withdraw-yes').click(); await sleep(3500);
  check('J4 the suggestion is gone and the original word is back', !/\{~~|\{\+\+|\{--/.test(doc()) && /created in September/.test(doc()) && !/October/.test(doc()), doc().slice(280, 420));
  check('J4 no suggestion card is left', await A.locator('.card.suggest').count() === 0);
  // ---------- J5: who wrote this
  await AU.evaluate(() => { const ed = window.__osos.rich.editor; let end = -1; ed.state.doc.descendants((n, pos) => { if (n.isTextblock && n.textContent.startsWith('Delta')) end = pos + n.nodeSize - 1; }); ed.chain().focus().setTextSelection(end).insertContent(' Added by the author.').run(); });
  await sleep(3000); await AU.evaluate(() => window.__osos.flushSave()); await sleep(1500);
  await AU.evaluate(() => fetch('api/leave', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ id: 'Scratch/chapter-5.md' }) }));
  await sleep(1000);
  const blame = (await get(A, 'api/blame?id=' + encodeURIComponent('Scratch/chapter-5.md'))).j;
  console.log('BLAME', JSON.stringify(blame.paragraphs.map((p) => [p.author, p.role, p.plain.slice(0, 40)])));
  const aName = (await A.innerText('#btn-name')).trim();
  check('J5 nobody who only commented or suggested is credited', !blame.paragraphs.some((p) => p.author === aName), aName);
  check('J5 no raw file header or label line', !blame.paragraphs.some((p) => /made_by|options|provenance|sec:snap|\(sec/.test(p.plain || p.text)), JSON.stringify(blame.paragraphs.map((p) => p.plain.slice(0, 30))));
  check('J5 the paragraph the author changed is credited to the author', blame.paragraphs.some((p) => /Added by the author/.test(p.plain) && p.author === 'Amber Falcon' && p.role === 'author'));
  check('J5 the paragraphs brought in earlier are not credited to anyone', blame.paragraphs.filter((p) => /Alpha|Beta|Gamma/.test(p.plain)).every((p) => p.author === 'Earlier author'));
  await A.click('#btn-history'); await sleep(2500);
  const hh = await A.evaluate(() => ({ heads: [...document.querySelectorAll('.hhead')].map((x) => x.textContent), rows: [...document.querySelectorAll('.hrow')].map((x) => x.innerText.replace(/\n/g, ' | ')) }));
  console.log('HIST', JSON.stringify(hh));
  check('J5 a reviewer reads "Changes", not "Saves"', hh.heads.includes('Changes') && !hh.heads.includes('Saves'));
  check('J5 the first save reads "The text as it was brought in"', hh.rows.some((r) => /^The text as it was brought in/.test(r)), JSON.stringify(hh.rows));
  check('J5 no "init" and no "before the editor"', !hh.rows.some((r) => /\binit\b|before the editor/i.test(r)));
  check('J7 the author row has the word author', await A.locator('.hrow .role-tag').count() >= 1);
  await shot(A, 'j5-history-1366');
  await A.click('#btn-who'); await sleep(2000); await shot(A, 'j5-who-1366');
  const who = await A.evaluate(() => document.querySelector('.whodoc').innerText);
  check('J5 Who wrote this has no header text', !/made_by|provenance|sec:snap/.test(who), JSON.stringify(who.slice(0, 120)));
  // ---------- J2: ask the data, answer, read it
  await A.click('#btn-history ~ *', { trial: true }).catch(() => {});
  await A.evaluate(() => { document.querySelector('#pane-history .hbar .btn').click(); }); await sleep(800);
  await A.click('#btn-ask'); await sleep(600);
  await A.selectOption('.modal.ask select', { index: 1 });
  await A.fill('.modal.ask textarea >> nth=0', 'Per group, the share of accounts that use fewer than 5 hashtags a week.');
  await A.click('.modal.ask >> text=Send the question'); await sleep(2000);
  check('J2 the request shows as waiting', /Asked, waiting/.test(await A.innerText('.ask-mine')));
  await A.click('.ask-open'); await sleep(300);
  check('J2 the row opens to show the table she asked for', /fewer than 5 hashtags/.test(await A.innerText('.ask-detail')));
  await A.click('.modal.ask >> text=Close');
  const files = fs.readdirSync('/requests/requests').filter((f) => /^D-/.test(f)); const rf = '/requests/requests/' + files[0];
  let t = fs.readFileSync(rf, 'utf8');
  t = t.replace('status: "asked"', 'status: "answered"').replace('publish: "no"', 'publish: "yes"\nanswered: "2026-12-17"').replace(/\(The author writes[^\n]*\n/, 'Group A: 40 percent (n = 1,200 accounts). Group B: 12 percent (n = 300). More: https://example.org/totals-table\n');
  fs.writeFileSync(rf, t); await sleep(500);
  await A.reload(); await A.waitForSelector('#rich .ProseMirror p:not(.md-label)', { timeout: 20000 }); await sleep(2500);
  const since = await A.evaluate(() => (document.querySelector('#revbar .since') || {}).innerText || '');
  check('J2 the since-line counts the answered data question', /1 data question answered/.test(since), JSON.stringify(since));
  await shot(A, 'j2-since-1366');
  await A.click('#btn-ask'); await sleep(900);
  check('J2 the answered row is marked new', await A.locator('.ask-new').count() === 1);
  await A.click('.ask-open'); await sleep(400);
  const ans = await A.innerText('.ask-detail');
  check('J2 she reads the answer in the editor', /Group A: 40 percent/.test(ans) && /public page/.test(ans), JSON.stringify(ans.slice(0, 200)));
  check('J2 the link in the answer is a link', await A.locator('.ask-detail a[href="https://example.org/totals-table"]').count() === 1);
  await shot(A, 'j2-answer-1366');
  await sleep(800); await A.click('.modal.ask >> text=Close');
  await A.reload(); await A.waitForSelector('#rich .ProseMirror p:not(.md-label)', { timeout: 20000 }); await sleep(2500);
  const since2 = await A.evaluate(() => (document.querySelector('#revbar .since') || {}).innerText || '');
  check('J2 once read, it is not counted again', !/data question/.test(since2), JSON.stringify(since2));
  // ---------- phone 375: J1, J6, J4 card
  const P = await person(b, process.env.URL2, 375, 667); await P.waitForSelector('#rich .ProseMirror p:not(.md-label)', { timeout: 20000 }); await sleep(2500);
  check('J6 the welcome shows at 375', await P.isVisible('#welcome:not([hidden])')); await shot(P, 'j6-welcome-375');
  await P.click('#welcome >> text=Start reading'); await sleep(300);
  await P.click('#btn-more'); await sleep(400); await shot(P, 'j1-more-375');
  check('J1 phone: Ask the data is in More on the first document', await P.locator('.more-row', { hasText: 'Ask the data' }).count() > 0);
  const ov = await P.evaluate(() => document.documentElement.scrollWidth > innerWidth + 2); check('375 no sideways scroll', !ov);
  await b.close(); console.log(fail ? 'FAILED ' + fail : 'ALL PASS'); process.exit(fail ? 1 : 0);
})();
