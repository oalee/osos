// Stage 1 collaboration test (docs/COLLAB-UX.md section 7). Runs against the PUBLIC URL with two scratch invite links.
// Setup (never print the links): add a root "Scratch" (a git copy of a chapter) to editor/config.json, create one author and one reviewer
// invite for it with editor/auth.py create(), write {"author": url, "reviewer": url} to a folder mounted as /out, run in the Playwright image
// with /shots mounted (see run.sh). Revoke and delete the scratch invites and the Scratch root afterwards.
// Rate limits, revoked links (the host revokes the reviewer when /out/ready appears, then writes /out/revoked).
const { chromium } = require('playwright');
const U = require('/out/urls.json');
let failed = 0; const check = (n, ok, x = '') => { console.log((ok ? 'PASS ' : 'FAIL ') + n + (x ? '  ' + x : '')); if (!ok) failed++; };
(async () => {
  const b = await chromium.launch();
  const rc = await b.newContext(); await rc.addInitScript(() => localStorage.setItem('osos-editor-view', 'rich')); const r = await rc.newPage();
  await r.goto(U.reviewer); await r.waitForSelector('.rich-doc p');
  const ac = await b.newContext(); await ac.addInitScript(() => localStorage.setItem('osos-editor-view', 'rich')); const a = await ac.newPage();
  await a.goto(U.author); await a.waitForSelector('.rich-doc p');
  // rate limit: 70 writes in a minute from the author
  const codes = await a.evaluate(async () => { const out = []; for (let i = 0; i < 70; i++) { const x = await fetch('api/thread', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-OSOS-Editor': '1' }, body: JSON.stringify({ id: window.__osos.S.id, action: 'flush' }) }); out.push(x.status); } return out; });
  check('60 writes a minute, then 429', codes.filter((c) => c === 429).length >= 8 && codes.filter((c) => c === 200).length <= 61, JSON.stringify({ ok: codes.filter((c) => c === 200).length, limited: codes.filter((c) => c === 429).length }));
  await new Promise((r) => setTimeout(r, 1000));
  // invite tries
  const v = await b.newContext(); const tries = []; for (let i = 0; i < 12; i++) { const x = await v.request.get(new URL(U.reviewer).origin + '/i/AAAAAAAAAAAAAAAAAAAAAA'); tries.push(x.status()); }
  check('bad invite tries are limited', tries.includes(429) && tries[0] === 410, tries.join(','));
  // after revoke (done from the host between the two parts)
  require('fs').writeFileSync('/out/ready', '1');
  for (let i = 0; i < 60 && !require('fs').existsSync('/out/revoked'); i++) await new Promise((r) => setTimeout(r, 500));
  const st = await r.evaluate(async () => (await fetch('api/files')).status);
  check('revoked person is out at once (401)', st === 401, String(st));
  await r.reload(); await r.waitForTimeout(800);
  check('revoked session shows only the notice', /invite only|personal link/.test(await r.innerText('body')) && !(await r.$('.rich-doc')));
  await new Promise((r) => setTimeout(r, 62000));
  const x = await (await b.newContext()).request.get(U.reviewer);
  check('revoked link says it no longer works', x.status() === 410 && /no longer works/.test(await x.text()), String(x.status()));
  await b.close(); console.log(failed ? 'FAILED ' + failed : 'ALL PASS');
})();
