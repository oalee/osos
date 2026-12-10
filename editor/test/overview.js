// Real file copy: change one sentence in Rich text, save; the commit must touch exactly that line (checked with git on the host).
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1440, height: 900 } });
  p.on('pageerror', (e) => console.log('PAGEERROR', e.message));
  await p.addInitScript(() => { localStorage.setItem('osos-editor-name', 'Author'); localStorage.setItem('osos-editor-view', 'rich'); });
  await p.goto('http://127.0.0.1:8130/#Scratch%2Fwlf-overview.md'); await p.waitForSelector('.rich-doc p');
  await p.evaluate(() => { const ed = window.__osos.rich.editor; let from = -1; const s = 'hashtags and word patterns';
    ed.state.doc.descendants((n, pos) => { if (from < 0 && n.isText) { const i = n.text.indexOf(s); if (i >= 0) from = pos + i; } });
    ed.chain().focus().setTextSelection({ from, to: from + s.length }).run(); });
  await p.waitForTimeout(150); await p.keyboard.type('hashtags, word patterns and retweets');
  await p.click('#btn-version'); await p.fill('.modal input', 'Edit one sentence in overview'); await p.keyboard.press('Enter'); await p.waitForFunction(() => document.querySelector('#toast').textContent.includes('Version saved'));
  console.log('saved'); await b.close();
})();
