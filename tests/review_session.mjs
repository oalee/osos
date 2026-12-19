import assert from 'node:assert/strict';
import { reviewSession } from '../editor/src/review-session.mjs';

let focus, onReturn;
globalThis.addEventListener = (name, fn, {signal}) => {
  assert.equal(name, 'focus');
  onReturn = fn;
  signal.addEventListener('abort', () => { onReturn = null; });
};
const el = (tag, attrs, ...items) => ({
  tag, ...attrs, items, value:'', isConnected:true,
  focus() { focus = this; },
  replaceChildren(...children) { this.items = children; },
  append(...children) { this.items.push(...children); },
});
const text = node => typeof node === 'string' ? node : node.items.map(text).join(' ');
const host = el('section', {});
const button = label => host.items.find(node => node.tag === 'button' && text(node) === label);
const click = label => button(label).onclick();
const expectFocus = label => {
  assert.equal(focus.tag, 'h3');
  assert.equal(focus, host.items[0]);
  assert.ok(text(focus).startsWith(label), text(focus));
};
const order = Array.from({length:100}, (_, i) => ({fid:'Paper ' + i % 5 + '/text.md', tid:String(i + 1)}));
const items = new Map(order.map(({tid}) => [tid, {
  author:'Meadow', sent:1, summary:'Wording', revision:'paper-revision-' + tid,
  paragraphs:[{state:'open', id:'s' + tid, n:1, before:'It is 1', after:'It is not 2'}], claims:[]
}]));
const decisions = [];
let stale = false, returned = false;
async function api(url, data) {
  if (!data) return structuredClone(items.get(new URLSearchParams(url.split('?')[1]).get('review')));
  assert.equal(url, 'api/changedecide');
  if (stale) throw Object.assign(Error(), {status:409});
  const item = items.get(data.proposal);
  assert.equal(item.revision, data.review_revision);
  assert.equal(data.tids.length, 1);
  const edit = item.paragraphs.find(p => p.id === data.tids[0]);
  assert.equal(data.shown[edit.id], edit.after);
  assert.equal(edit.state, 'open');
  edit.state = data.status;
  decisions.push(data);
  if (!item.paragraphs.some(p => p.state === 'open') && !item.claims.length) item.done = true;
}
await reviewSession({order, host, api, el, wordMarks:(a,b,c,side) => side === 'removed' ? a : b,
  back:() => { returned = true; }});
for (let i=1; i<=12; ++i) {
  expectFocus('Change ' + i + ' of 100');
  if (i === 7) {
    order.unshift({fid:'New/text.md',tid:'new'});
    expectFocus('Change 7 of 100 · 6 done');
    assert.match(text(host), /It is 1.*It is not 2/);
    assert.ok(!button('Accept all'));
    items.get('7').revision = 'updated';
    await onReturn();
    assert.ok(!button('Accept 1 edit') && !button('Decline 1 edit'));
    await click('Refresh this change');
    expectFocus('Change 7 of 100');
    stale = true;
    await click('Accept 1 edit');
    expectFocus('The text or decision changed');
    assert.ok(!button('Accept 1 edit') && !button('Decline 1 edit'));
    stale = false;
    await click('Refresh this change');
    expectFocus('Change 7 of 100');
  }
  if (i === 12) {
    items.get('13').paragraphs.push({id:'extra', state:'open', n:2, before:'Old', after:'Changed', conflict:true});
    items.get('13').claims.push({state:'open', statement:'Why?'});
  }
  await click(i === 8 || i === 9 ? 'Skip for now' : 'Accept 1 edit');
}
assert.equal(decisions.length, 10);
expectFocus('Change 13 of 100 · 10 done · 2 skipped · 90 remaining');
await click('Accept 1 edit');
expectFocus('Change 13 of 100 · 10 done');
assert.match(text(host), /Conflict/);
await click('Decline 1 edit');
assert.equal(focus.tag, 'textarea');
focus.value = 'Missing evidence';
await click('Decline 1 edit');
assert.match(text(host), /Unresolved claim/);
assert.equal(decisions.at(-1).reason, 'Missing evidence');
assert.ok(!button('Accept 1 edit'));
items.get('14').done = true; // Another tab.
await click('Skip for now');
expectFocus('Change 15 of 100 · 11 done');
for (let i=15; i<=100; ++i) await click('Skip for now');
expectFocus('End of this list · 11 done · 89 skipped · 89 remaining');
await click('Back to the list');
assert.ok(returned);
