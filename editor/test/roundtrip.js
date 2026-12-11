// Opens every file of the first root in the Rich view: untouched text must come back byte-identical,
// and one changed word must change exactly one line.
const { chromium } = require('playwright');
// Runs on the SCRATCH service (python3 editor/test/live/run-stage1.py FILE): the author invite from /out/urls.json, else http://127.0.0.1:8230/. Never the real editor.
const START = (() => { try { return require('/out/urls.json').author; } catch { return process.env.BASE || 'http://127.0.0.1:8230/'; } })();
(async () => {
  const b = await chromium.launch(); const p = await b.newPage();
  p.on('pageerror', (e) => console.log('PAGEERROR', e.message));
  await p.addInitScript(() => { localStorage.setItem('osos-editor-name', 'Tester'); localStorage.setItem('osos-editor-view', 'rich'); });   // pinned: a first visit lands in Source
  await p.goto(START);
  const files = await p.evaluate(() => fetch('/api/files').then((r) => r.json()).then((j) => j.files.map((f) => f.id)));
  let bad = 0;
  for (const id of files) {
    const r = await p.evaluate(async (id) => {
      const f = await (await fetch('/api/file?id=' + encodeURIComponent(id))).json();
      const rich = window.__osos.rich;
      const ok = rich.load(f.text);
      const same = rich.commit() === f.text;
      // change one word in the first long paragraph
      let done = false;
      const ed = rich.editor;
      ed.state.doc.descendants((node, pos) => {
        if (done || node.type.name !== 'paragraph') return;
        const t = node.textContent; const m = t.match(/\b([a-z]{6,})\b/);
        if (!m || t.length < 80 || node.childCount !== 1) return;
        const at = pos + 1 + m.index;
        ed.commands.insertContentAt({ from: at, to: at + m[1].length }, 'ZZEDITED'); done = true;
      });
      const out = rich.commit();
      const A = f.text.split('\n'), B = out.split('\n');
      let diffs = 0; const n = Math.max(A.length, B.length);
      if (A.length !== B.length) diffs = 999; else for (let i = 0; i < n; i++) if (A[i] !== B[i]) diffs++;
      return { ok, same, done, diffs, edited: out.includes('ZZEDITED') };
    }, id);
    const flag = !r.ok || !r.same || (r.done && (r.diffs !== 1 || !r.edited));
    if (flag) bad++;
    console.log((flag ? 'FAIL ' : 'ok   ') + id, JSON.stringify(r));
  }
  console.log(bad ? `${bad} problem(s)` : 'ALL OK'); await b.close();
})();
