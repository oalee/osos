// Exercise the real paper bar with only the HTTP transport and DOM replaced.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';

const {feed, labels} = JSON.parse(readFileSync(0, 'utf8'));
const script = readFileSync(new URL('../shell/paper-bar.js', import.meta.url), 'utf8');
const slug = 'open-science-civic-tech';

function element(tag) {
  return {tag, dataset:{}, children:[], append(...children) { this.children.push(...children); },
    appendChild(child) { this.append(child); }, removeAttribute(){}, addEventListener(){},
    setAttribute(){}, getAttribute(name){ if (name === 'data-paper') return slug; }};
}
for (const current of [true, false]) {
  const links = element('div'), bar = element('div'), tab = element('a');
  links.dataset = labels;
  const document = {documentElement: {lang:'en'}, createElement: element,
    getElementById(id) {
      if (id === 'paper-bar') return bar;
      if (id === 'p-intro-1') return {nextElementSibling: element('button')}; // Paragraph history
      if (id === 'report-p-intro-1') return links;
    },
    querySelector(s) {
      if (s.startsWith('.rp-note')) return links;
      if (s === '[data-tab="errors"]') return tab;
    }, querySelectorAll: () => []};
  const activity = {version: {number: current ? feed.version : feed.version - 1}};
  const fetch = async path => ({ok:true, json:async () => path === '/edit/api/error-fixes' ? feed : activity});
  vm.runInNewContext(script, {document, location:{hash:'', search:''}, window:{}, URLSearchParams, fetch});
  await new Promise(setImmediate);
  assert.equal(links.children.length, current ? 1 : 0);
  if (!current) continue;
  const [message, byline] = links.children[0].children;
  assert.ok(message.includes(feed.fixes[0].answer));
  assert.equal(byline.textContent, feed.fixes[0].credit || 'a reader');
  assert.equal(tab.href, '#paper-errors');
  assert.match(JSON.stringify(bar.children), /#p-intro-1/);
}
