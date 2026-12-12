const { chromium } = require('playwright');
(async () => { const b = await chromium.launch(); const p = await (await b.newContext({viewport:{width:375,height:700}})).newPage();
await p.goto('http://127.0.0.1:8094/v/landing/five-blocks/en/'); await p.waitForTimeout(1000);
console.log(await p.evaluate(()=>{const o=document.querySelector('#osos-vbar ol');const r=o.getBoundingClientRect();const l=o.firstChild.getBoundingClientRect();return JSON.stringify({sl:o.scrollLeft,sw:o.scrollWidth,cw:o.clientWidth,r:[r.left,r.width],l:[l.left,l.width], pw: o.parentElement.getBoundingClientRect().left})}));
await b.close(); })();
