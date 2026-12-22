import assert from 'node:assert/strict';
import { reviewSession } from '../editor/src/review-session.mjs';
import { forYou } from '../editor/src/inbox.mjs';
import { el, wordParts, text, focus, ui, key } from './review_dom.mjs';

const order = [{fid:'Paper/notes.md', tid:'one'}];
const item = {
  revision:'r1', author:'Rowan', sent:1, summary:'Fix the date', previous:0, can_return:true,
  target:{due:'2026-03-04', days:7, late:true}, test_account:true, ai:true, claims:[],
  paragraphs:[{state:'open', id:'edit', n:5, before:'In May.', after:'In June.'},
    {state:'open', id:'second', n:6, before:'One.', after:'Two.', unplaced:true}]
};
const sent = [];
const api = async (url, body) => {
  if (!body) return structuredClone(item);
  assert.equal(url, 'api/changedecide');
  sent.push(body);
};
const host = el('section', {});
const run = () => reviewSession({order, host, api, el, ui,
  wordParts});
await run();
assert.match(text(host), /First proposal on this paper.*Test account.*Written with AI/);
assert.match(text(host), /Past target 2026-03-04 · 7 days/);
assert.equal(text(host.querySelector('del')), 'In May.');
assert.equal(text(host.querySelector('ins')), 'In June.');
for (const extra of [{repeat:true}, {ctrlKey:true}, {shiftKey:true}, {altKey:true}, {metaKey:true},
  {isComposing:true}, {target:el('input')}, {target:el('textarea')}, {target:el('select')}]) {
  assert.equal(key(host, 'a', extra), false);
}
assert.equal(key(host, 'n'), true);
assert.match(text(host), /Lost its place/);
assert.equal(key(host, 'a'), false);
assert.equal(key(host, 'p'), false);
key(host, 'n');
key(host, 'a');
assert.equal(focus.tag, 'textarea');
assert.equal(host.querySelector('select').value, 'accept');
assert.equal(sent.length, 0);
key(host, 'Escape');
assert.equal(focus, host.querySelector('select'));
assert.equal(focus.value, '');
host.querySelector('h3').focus();
key(host, 'd');
assert.equal(key(host, 's'), false);
const decline = host.querySelector('form');
await decline.requestSubmit();
assert.equal(focus.tag, 'textarea');
assert.equal(sent.length, 0);
key(host, 'Escape');
host.querySelector('h3').focus();
key(host, 'r');
const form = host.querySelector('form');
assert.equal(focus, form.querySelector('textarea'));
assert.match(text(form), /whole proposal/);
focus.value = 'Please check the year.';
assert.equal(form.querySelector('select').value, 'return');
const select = form.querySelectorAll('select')[1];
select.value = select.items[1].value;
select.onchange();
assert.match(focus.value, /^Please check the year. Please add a source/);
const reason = focus.value;
assert.equal(key(host, 'Enter', {ctrlKey:true}), true);
await form.requestSubmit();
assert.deepEqual(sent, [{
  id:'Paper/notes.md', proposal:'one', review_revision:'r1', status:'returned', reason
}]);
assert.match(text(host), /End of this list · 1 done/);
item.previous = 2;
item.can_return = false;
item.target = null;
await run();
assert.match(text(host), /2 earlier proposals on this paper/);
assert.match(text(host), /No response target set/);
assert.equal(key(host, 'r'), false);

globalThis.document = {body:el('body')};
const queue = {review_available:true, waiting:[], yours:[], errors:[]};
const app = forYou({api:async () => queue, el, count:()=>{}, fa:false, review:run});
await app.load(true);
assert.match(text(document.body), /Nothing waiting for review/);
queue.errors = ['reviews'];
await app.load(true);
assert.doesNotMatch(text(document.body), /Nothing waiting/);
queue.errors = [];
queue.review_order = order;
await app.load(true);
assert.match(text(document.body), /Read proposals one at a time \(1\)/);
assert.doesNotMatch(text(document.body), /Nothing waiting/);
