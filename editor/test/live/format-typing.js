// An author's bold, italic and a typed star in Rich text must reach the file (never a lost mark, never "2 \ 3").
// Run: python3 editor/test/live/run.py format-typing.js author --dir <scratch>
const { chromium } = require('playwright'); const fs = require('fs');
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let fail = 0; const check = (n, ok, x = '') => { console.log((ok ? 'PASS ' : 'FAIL ') + n + (x ? '  ' + x : '')); if (!ok) fail++; };
const NAME = 'fmt.md', DISK = '/scratch/' + NAME;
const ORIG = '# Fmt\n\nFirst paragraph about alpha.\n\nSecond paragraph about beta.\n';
(async () => {
  const b = await chromium.launch();
  const typed = [
    ['bold', async (p) => { await p.keyboard.press('Control+b'); await p.keyboard.type('BOLDWORD'); await p.keyboard.press('Control+b'); }, /\*\*BOLDWORD\*\*/],
    ['italic', async (p) => { await p.keyboard.press('Control+i'); await p.keyboard.type('ITALWORD'); await p.keyboard.press('Control+i'); }, /(^|[^*])\*ITALWORD\*([^*]|$)|_ITALWORD_/m],
    ['a typed star "2 * 3"', async (p) => { await p.keyboard.type('2 * 3'); }, /2 (\\)?\* 3/],
  ];
  for (const [name, act, re] of typed) {
    fs.writeFileSync(DISK, ORIG); await sleep(1500);
    const c = await b.newContext({ viewport: { width: 1280, height: 720 } });
    await c.addInitScript(() => localStorage.setItem('osos-editor-view', 'rich'));
    const p = await c.newPage(); p.on('pageerror', (e) => { console.log('PAGEERROR', e.message); fail++; });
    await p.goto(process.env.URL0); await p.waitForSelector('#file-list .file'); await p.click(`#file-list .file[data-id="Scratch/${NAME}"]`);
    await p.waitForSelector('.rich-doc p', { timeout: 15000 }); await sleep(1000);
    await p.click('.rich-doc p >> nth=-1'); await p.keyboard.press('End'); await p.keyboard.type(' '); await act(p); await sleep(4000);
    const disk = fs.readFileSync(DISK, 'utf8');
    check(`author types ${name}: the file has it`, re.test(disk) && !/2 \\ 3/.test(disk), JSON.stringify(disk.slice(-80)));
    await c.close();
  }
  await b.close(); console.log(fail ? 'FAILED ' + fail : 'ALL PASS'); process.exit(fail ? 1 : 0);
})();
