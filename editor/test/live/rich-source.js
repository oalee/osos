// Rich -> Source must not change the file: no empty first line, with or without front matter, with or without a Rich edit before the switch.
const { chromium } = require('playwright'); const fs = require('fs');
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let fail = 0; const check = (n, ok, x = '') => { console.log((ok ? 'PASS ' : 'FAIL ') + n + (x ? '  ' + x : '')); if (!ok) fail++; };
const FM = '---\ntitle: Test\nauthors: [x]\n---\n\n# Heading\n\nFirst paragraph about alpha.\n\nSecond paragraph about beta.\n';
const FM0 = '---\ntitle: Test\n---\n# Heading right after\n\nFirst paragraph about alpha.\n\nSecond paragraph about beta.\n';
const PLAIN = '# Plain\n\nFirst paragraph about alpha.\n\nSecond paragraph about beta.\n';
(async () => {
  fs.writeFileSync('/scratch/fm0.md', FM0); fs.writeFileSync('/scratch/plain.md', PLAIN);
  const b = await chromium.launch();
  for (const [name, orig] of [['fm.md', FM], ['fm0.md', FM0], ['plain.md', PLAIN]]) for (const edit of [false, true]) {
    fs.writeFileSync('/scratch/' + name, orig);
    const c = await b.newContext({ viewport: { width: 1280, height: 720 } });
    await c.addInitScript(() => localStorage.setItem('osos-editor-view', 'rich'));
    const p = await c.newPage(); p.on('pageerror', (e) => { console.log('PAGEERROR', e.message); fail++; });
    await p.goto(process.env.URL0); await p.waitForSelector('#file-list .file'); await p.click(`#file-list .file[data-id="Scratch/${name}"]`);
    await p.waitForSelector('.rich-doc p', { timeout: 15000 }); await sleep(1000);
    let want = orig;
    if (edit) { await p.click('.rich-doc p >> nth=-1'); await p.keyboard.press('End'); await p.keyboard.type(' EDIT'); want = orig.replace('beta.', 'beta. EDIT'); await sleep(3500); }
    await p.click('#view-switch [data-view=source]');
    await p.waitForFunction(() => window.__osos.S.live && window.__osos.S.live.synced, null, { timeout: 20000 }); await sleep(4000);
    const win = await p.evaluate(() => window.__osos.source.get()), disk = fs.readFileSync('/scratch/' + name, 'utf8');
    check(`${name}${edit ? ' (after a Rich edit)' : ''}: Source text equals the file, nothing added`, win === want && disk === want, JSON.stringify({ win: win.slice(0, 30), disk: disk.slice(0, 30), lenWant: want.length, win_len: win.length, disk_len: disk.length }));
    await c.close();
  }
  await b.close(); console.log(fail ? 'FAILED ' + fail : 'ALL PASS'); process.exit(fail ? 1 : 0);
})();
