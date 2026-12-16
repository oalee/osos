// R18: what a paper needs in the editor. Opens Scratch/features.md in Rich and Source as the author, reports what renders, and
// round-trips (one typed character in Rich) to see that formulas, figures, tables, citations and Persian text survive on disk.
const { chromium } = require('playwright'); const fs = require('fs');
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let fail = 0; const check = (n, ok, x = '') => { console.log((ok ? 'PASS ' : 'FAIL ') + n + (x ? '  ' + x : '')); if (!ok) fail++; };
const SH = '/out/shots'; fs.mkdirSync(SH, { recursive: true });
const FILE = '/scratch/features.md'; const orig = fs.readFileSync(FILE, 'utf8');
(async () => {
  const b = await chromium.launch();
  for (const [w, h, tag] of [[1366, 900, '1366'], [375, 667, '375']]) {
    const c = await b.newContext({ viewport: { width: w, height: h }, hasTouch: w < 500, isMobile: w < 500, deviceScaleFactor: w < 500 ? 2 : 1 });
    await c.addInitScript(() => localStorage.setItem('osos-editor-view', 'rich')); const p = await c.newPage(); p.on('pageerror', (e) => { console.log('PAGEERROR', e.message); fail++; });
    await p.goto(process.env.URL0); await p.waitForSelector('#file-list .file', { state: 'attached', timeout: 20000 });
    await p.evaluate(() => document.querySelector('#file-list .file[data-id="Scratch/features.md"]').click());
    await p.waitForSelector('#rich .ProseMirror p', { timeout: 20000 }); await sleep(2500);
    const d = await p.evaluate(() => {
      const r = document.querySelector('#rich'); const q = (s) => r.querySelectorAll(s).length;
      const img = r.querySelector('figure img');
      const paras = [...r.querySelectorAll('p')].map((x) => ({ t: x.textContent.slice(0, 40), dir: getComputedStyle(x).direction, al: getComputedStyle(x).textAlign, font: getComputedStyle(x).fontFamily.slice(0, 50), fa: /[؀-ۿ]/.test(x.textContent) }));
      return { cites: [...r.querySelectorAll('.cite')].map((x) => x.textContent + (x.classList.contains('missing') ? ' MISSING' : '')), rawBracket: /\[@/.test(r.innerText), katex: q('.katex'), katexDisplay: q('.katex-display'), katexErr: q('.katex-error'), fig: q('figure'), imgOk: img ? img.complete && img.naturalWidth > 0 : null, cap: (r.querySelector('figcaption') || {}).textContent, xrefs: [...r.querySelectorAll('.xref')].map((x) => x.textContent + (x.classList.contains('unresolved') ? ' UNRESOLVED' : '')), tables: q('table'), rows: q('tr'), tcap: (r.querySelector('.tbl figcaption') || {}).textContent, tdir: r.querySelector('table td') ? getComputedStyle(r.querySelector('table td')).direction : null, fa: paras.filter((x) => x.fa), fn: q('.fnref'), refs: !!r.querySelector('.refs'), text: r.innerText.slice(0, 1500) };
    });
    console.log('RICH' + tag, JSON.stringify(d, null, 1));
    await p.screenshot({ path: `${SH}/r18-rich-${tag}.png`, fullPage: false });
    for (const y of [700, 1500]) { await p.evaluate((y) => document.querySelector('#pane-rich .scroll').scrollTo(0, y), y); await sleep(300); await p.screenshot({ path: `${SH}/r18-rich-${tag}-s${y}.png` }); }
    if (w > 500) {
      await p.click('#view-switch [data-view=source]'); await p.waitForSelector('#cm .cm-content'); await sleep(2500);
      const s = await p.evaluate(() => { const v = document.querySelector('#preview'); return { cites: [...v.querySelectorAll('.cite')].map((x) => x.textContent), katex: v.querySelectorAll('.katex').length, imgOk: !!(v.querySelector('figure img') && v.querySelector('figure img').naturalWidth), tables: v.querySelectorAll('table').length, refs: !!v.querySelector('.refs'), fa: [...v.querySelectorAll('p')].filter((x) => /[؀-ۿ]/.test(x.textContent)).map((x) => getComputedStyle(x).direction) }; });
      console.log('SOURCE-PREVIEW', JSON.stringify(s));
      await p.screenshot({ path: `${SH}/r18-source-${tag}.png` });
      await p.click('#view-switch [data-view=rich]'); await p.waitForSelector('#rich .ProseMirror p'); await sleep(1500);
      // round trip: type one character at the start of the first paragraph in Rich
      await p.evaluate(() => { const ed = window.__osos.rich.editor; ed.chain().focus().setTextSelection(1).run(); });
      await p.keyboard.type('Z'); await sleep(6000);
      const now = fs.readFileSync(FILE, 'utf8');
      const a = orig.split('\n'), n = now.split('\n'); const diff = [];
      const set = new Set(a); n.forEach((l) => { if (!set.has(l)) diff.push('+ ' + l.slice(0, 120)); }); const set2 = new Set(n); a.forEach((l) => { if (!set2.has(l)) diff.push('- ' + l.slice(0, 120)); });
      console.log('ROUNDTRIP-DIFF', JSON.stringify(diff, null, 1));
      check('round trip: only the typed letter changed on disk', diff.length === 2 && /Z/.test(diff.join('')));
    }
    await c.close();
  }
  await b.close(); process.exit(0);
})();
