const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const p = await b.newPage();
  p.on('pageerror', (e) => console.log('PAGEERROR', e.message));
  await p.goto('http://127.0.0.1:8130/');
  console.log(await p.evaluate(() => { const ed = window.__osos.rich.editor; const out=[];
    for (const t of ['a {==b c==}{>>x<<} of d', 'a {++b c++} of d', 'a {--b c--} of d', 'a **b c** of d [@w2018] e', 'a {==b c==}{>>x<<}, of']) {
      ed.commands.setContent(t.replace(/\{==(.*?)==\}\{>>(.*?)<<\}/,'<mark data-c="cmt" data-text="x">$1</mark>').replace(/\{\+\+(.*?)\+\+\}/,'<ins data-c="add">$1</ins>').replace(/\{--(.*?)--\}/,'<del data-c="del">$1</del>'), false);
      out.push(JSON.stringify(ed.storage.markdown.serializer.serialize(ed.state.doc)));
    } return out.join('\n'); }));
  await b.close();
})();
