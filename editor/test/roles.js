// Inline MyST roles and [](#label) links: shown as chips in the Rich view, Markdown unchanged on save,
// chips selectable in a comment/suggestion range without breaking CriticMarkup.
const { chromium } = require('playwright');
// Runs on the SCRATCH service (python3 editor/test/live/run-stage1.py FILE): the author invite from /out/urls.json, else http://127.0.0.1:8230/. Never the real editor.
const START = (() => { try { return require('/out/urls.json').author; } catch { return process.env.BASE || 'http://127.0.0.1:8230/'; } })();
(async () => {
  const b = await chromium.launch(); const p = await b.newPage();
  p.on('pageerror', (e) => console.log('PAGEERROR', e.message));
  await p.addInitScript(() => { localStorage.setItem('osos-editor-name', 'Tester'); localStorage.setItem('osos-editor-view', 'rich'); });   // pinned: a first visit lands in Source
  await p.goto(START);
  const text = `# Chapter 5: Test\n\n(sec-y)=\n## Methods\n\nShown in {numref}\`fig-x\` and {ref}\`sec-y\`, also {cite}\`nokey\`, {eq}\`e1\`, {term}\`bot\`, [](#fig-x), [](#tab-t) and [](#other:file). Note[^a] and $x^2$ and {sub}\`2\`.\n\n:::{figure} a.png\n:label: fig-x\n:::\n\n:::{table}\n:label: tab-t\n:::\n\n[^a]: A note.\n`;
  const r = await p.evaluate((text) => {
    const rich = window.__osos.rich; const out = {};
    out.ok = rich.load(text);
    out.same = rich.commit() === text;
    out.chips = [...document.querySelectorAll('.rich-doc .xref')].map((c) => c.textContent);
    const ed = rich.editor; let from = 0, to = 0;
    ed.state.doc.descendants((n, pos) => { if (n.isTextblock && n.textContent.includes('Shown')) { from = pos + 1; to = pos + n.nodeSize - 1; } });
    ed.commands.setTextSelection({ from: from + 6, to: from + 30 });
    window.__osos.rich.editor.chain().setMark('comment', { text: 'c1' }).run();
    const c = rich.commit();
    out.commented = /\{==[^=]*⟦|\{==in \{numref\}`fig-x`/.test(c) || c.includes('{=='); out.line = c.split('\n').find((l) => l.includes('Shown'));
    return out;
  }, text);
  console.log(JSON.stringify(r, null, 1));
  const bad = !r.ok || !r.same || r.chips.length < 7 || !r.line.includes("{==in {numref}`fig-x`") || !r.line.includes('{numref}`fig-x`');
  console.log(bad ? 'FAIL' : 'ALL OK'); await b.close();
})();
