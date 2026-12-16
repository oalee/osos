// J9: the study-page message box knows an invited reviewer. No server of ours is needed: /say is answered by the test.
//   sg docker -c "docker run --rm --network host -v $PWD:/src:ro -v $PWD/../../../shell:/shell:ro -v OUTDIR:/out -w /tmp mcr.microsoft.com/playwright:v1.49.0-noble sh -c 'npm i -s playwright@1.49.0 >/dev/null 2>&1 && cp /src/say-invited.js . && node say-invited.js'"
const { chromium } = require('playwright'); const fs = require('fs');
let fail = 0; const check = (n, ok, x = '') => { console.log((ok ? 'PASS ' : 'FAIL ') + n + (x ? '  ' + x : '')); if (!ok) fail++; };
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const JS = fs.readFileSync('/shell/say.js', 'utf8');
const PAGE = '<!doctype html><meta name=viewport content="width=device-width,initial-scale=1"><body style="font:16px system-ui;max-width:34em;margin:1em auto"><h2>Say something about this project</h2><div id=box></div><script src="/say.js"></script><script>document.getElementById("box").appendChild(OSOSsay.form({project:"wlf-propaganda",part:"dataset"}))</script>';
async function run(b, { token, sayOn, w }) {
  const c = await b.newContext({ viewport: { width: w, height: 700 } }); const p = await c.newPage(); const posts = [];
  await p.route('http://t.test/**', async (r) => {
    const u = new URL(r.request().url());
    if (u.pathname === '/') return r.fulfill({ contentType: 'text/html', body: PAGE });
    if (u.pathname === '/say.js') return r.fulfill({ contentType: 'text/javascript', body: JS });
    if (u.pathname === '/say') {
      if (!sayOn) return r.fulfill({ status: 404, body: '{}' });
      if (r.request().method() === 'POST') { posts.push(JSON.parse(r.request().postData())); return r.fulfill({ contentType: 'application/json', body: '{"ok":true,"time":"10:11"}' }); }
      if (u.searchParams.get('invite')) return r.fulfill({ contentType: 'application/json', body: u.searchParams.get('invite') === 'T'.repeat(22) ? '{"ok":true,"invite":{"pseudonym":"Ivory Heron","id":"i-1"}}' : '{"ok":true}' });
      return r.fulfill({ contentType: 'application/json', body: '{"ok":true,"open":true}' });
    }
    return r.fulfill({ status: 404, body: '' });
  });
  await p.goto('http://t.test/'); if (token) await p.evaluate((t) => localStorage.setItem('osos-editor-i', t), token), await p.reload();
  await sleep(1200); return { p, posts };
}
(async () => {
  const b = await chromium.launch();
  let { p, posts } = await run(b, { token: 'T'.repeat(22), sayOn: true, w: 1366 });
  check('invited: no name field', await p.locator('input[id$="n"]').count() === 0 && !/Your name/.test(await p.innerText('body')));
  check('invited: "You write as Ivory Heron" and where the answer comes', /You write as Ivory Heron/.test(await p.innerText('.saywho')) && /writing space/.test(await p.innerText('.saywho')));
  await p.screenshot({ path: '/out/j9-invited-1366.png' });
  await p.fill('textarea', 'The follower counts and the card disagree.'); await p.click('.saygo'); await sleep(600);
  check('invited: the invite goes with the message, no name', posts.length === 1 && posts[0].invite === 'T'.repeat(22) && posts[0].name === '', JSON.stringify(posts[0]));
  ({ p, posts } = await run(b, { token: '', sayOn: true, w: 1366 }));
  check('a stranger still sees the name field', /Your name/.test(await p.innerText('body')));
  ({ p, posts } = await run(b, { token: 'X'.repeat(22), sayOn: true, w: 1366 }));
  check('a token that is not valid is treated as a stranger', /Your name/.test(await p.innerText('body')));
  ({ p, posts } = await run(b, { token: 'T'.repeat(22), sayOn: false, w: 375 }));
  const t = await p.innerText('body');
  check('invited, /say closed: no box, a pointer to Discussion in the writing space', !/Send/.test(t) && await p.locator('a[href="/edit/"]').count() === 1, JSON.stringify(t.slice(0, 200)));
  await p.screenshot({ path: '/out/j9-closed-375.png' });
  ({ p, posts } = await run(b, { token: '', sayOn: false, w: 375 }));
  check('a stranger, /say closed: the old words', /opens soon/.test(await p.innerText('body')));
  await b.close(); console.log(fail ? 'FAILED ' + fail : 'ALL PASS'); process.exit(fail ? 1 : 0);
})();
