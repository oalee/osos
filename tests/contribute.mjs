// Exercise mobile and JOIN-01 behaviour without a server or a browser.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { runInNewContext } from 'node:vm';

const source = readFileSync(new URL('../shell/contribute.js', import.meta.url), 'utf8');
for (const slug of ['open-science-civic-tech', 'wlf-propaganda', 'unknown']) {
  const events = {};
  const cards = Array.from({length: 4}, () => ({open: true}));
  const list = {querySelector: () => cards[2], querySelectorAll: () => cards};
  const papers = ['open-science-civic-tech', 'wlf-propaganda'].map((paper, index) => ({
    dataset: {paper}, classList: {add() {}}, querySelector: () => index === 0 ? list : null,
    scrollIntoView() { this.scrolled = true; }
  }));
  const field = {
    after() {}, focus() {this.focused = true;},
    setAttribute(name, value) {this[name] = value;},
    removeAttribute(name) {delete this[name];}
  };
  const join = {
    dataset: {}, after() {}, contains: el => el === field,
    querySelectorAll: () => field['aria-describedby'] ? [field] : [],
    addEventListener(name, fn) {events[name] = fn;}
  };
  const status = {};
  const errors = {children: [{dataset:{error:'pen'}, textContent:'choose a name'}],
    querySelector: () => ({textContent:'unavailable'})};
  const page = {
    querySelectorAll: selector => selector === '.steps' ? [list] : papers,
    querySelector: selector => ({'[data-join]':join, '#join-errors':{content:errors}, '[role=status]':status})[selector]
  };
  const media = {matches:true, addEventListener(name, fn) {events[name] = fn;}};
  runInNewContext(source, {
    document:{querySelector: () => page}, matchMedia: () => media,
    location:{search:'?paper=' + slug, hash:'#paper'}, URLSearchParams,
    window:{addEventListener(name, fn) {events[name] = fn;}}, requestAnimationFrame: fn => fn()
  });
  events.load?.();
  assert.equal(papers.find(p => p.scrolled)?.dataset.paper, slug === 'unknown' ? undefined : slug);
  assert.equal(join.dataset.paper, slug === papers[0].dataset.paper ? slug : undefined);
  assert.deepEqual(cards.map(c => c.open), [false, false, true, false]);
  media.matches = false;
  events.change();
  assert(cards.every(c => c.open));
  events['join-error']({detail:{code:'pen', field}});
  assert.equal(status.textContent, 'choose a name');
  assert.equal(field['aria-describedby'], status.id);
  assert(field.focused);
  events['join-error']({detail:{code:'unexpected'}});
  assert.equal(field['aria-describedby'], undefined);
  assert.equal(status.textContent, 'unavailable');
}
