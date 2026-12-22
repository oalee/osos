import assert from 'node:assert/strict';
import { reviewSession } from '../editor/src/review-session.mjs';

import { el, wordParts, text, focus, ui } from './review_dom.mjs';

let onReturn;
globalThis.addEventListener = (name, fn, {signal}) => {
  assert.equal(name, 'focus');
  onReturn = fn;
  signal.addEventListener('abort', () => { onReturn = null; });
};
const host = el('section', {});
const button = label => host.querySelectorAll('button').find(node => text(node) === label);
const click = label => button(label).onclick();
const accept = async () => {
  const choice = host.querySelector('select');
  assert.equal(choice.items.find(item => item.value === 'accept').items[0], 'Accept');
  choice.value = 'accept';
  choice.onchange();
  await host.querySelector('form').requestSubmit();
  assert.equal(host.querySelector('textarea').value,'');
  assert.equal(focus.tag, 'textarea');
  assert.equal(host.querySelector('select').value, 'accept');
  focus.value = 'This corrects the number.';
  return host.querySelector('form').requestSubmit();
};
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
await reviewSession({order, host, api, el, ui, wordParts,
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
    assert.ok(!host.querySelector('form') && !host.querySelector('select'));
    await click('Refresh this change');
    expectFocus('Change 7 of 100');
    stale = true;
    await accept();
    expectFocus('The text or decision changed');
    assert.ok(!host.querySelector('form') && !host.querySelector('select'));
    stale = false;
    await click('Refresh this change');
    expectFocus('Change 7 of 100');
  }
  if (i === 12) {
    items.get('13').paragraphs.push({id:'extra', state:'open', n:2, before:'Old', after:'Changed', conflict:true});
    items.get('13').claims.push({state:'open', statement:'Why?'});
  }
  const previousFocus = onReturn;
  if (i === 8 || i === 9) await click('Skip for now'); else await accept();
  // Older engines may deliver a focus callback even after its signal aborted.
  const currentFocus = onReturn;
  await previousFocus();
  assert.equal(onReturn, currentFocus);
  assert.equal(typeof host.onkeydown, 'function');
}
assert.equal(decisions.length, 10);
expectFocus('Change 13 of 100 · 10 done · 2 skipped · 90 remaining');
await accept();
expectFocus('Change 13 of 100 · 10 done');
assert.match(text(host), /Conflict/);
const decline = host.querySelector('select');
assert.equal(decline.items.find(item => item.value === 'decline').items[0], 'Decline');
decline.value = 'decline';
decline.onchange();
await host.querySelector('form').requestSubmit();
assert.equal(focus.tag, 'textarea');
focus.value = 'Missing evidence';
await host.querySelector('form').requestSubmit();
assert.match(text(host), /Unresolved claim/);
assert.equal(decisions.at(-1).reason, 'Missing evidence');
assert.ok(!button('Save decision'));
items.get('14').done = true; // Another tab.
await click('Skip for now');
expectFocus('Change 15 of 100 · 11 done');
for (let i=15; i<=100; ++i) await click('Skip for now');
expectFocus('End of this list · 11 done · 89 skipped · 89 remaining');
await click('Back to the list');
assert.ok(returned);

// A decided proposal has a separate, explicit evidence action and no edit shortcuts.
const assessed = [];
const claim = {statement:'Only the pilot.', source:'Field guide', evidence:'source',
  state:'open', can_assess:true, edits:[{text:'Only here.', status:'rejected'}]};
await reviewSession({order:[{fid:'Paper/text.md', tid:'one'}], host, el, ui, wordParts,
  api:async (url, data) => {
    if (data) { assessed.push({url, data}); return; }
    return assessed.length ? {done:true} : {sent:1, revision:'pinned', paragraphs:[], claims:[claim]};
  }});
assert.match(text(host), /rejected.*Only here/);
const evidenceForm = host.querySelector('form');
await evidenceForm.requestSubmit();
assert.equal(assessed.length, 0);
evidenceForm.querySelector('select').value = 'unsupported';
await evidenceForm.requestSubmit();
assert.equal(assessed.length, 0);
evidenceForm.querySelector('textarea').value = 'The source studied a different site.';
await evidenceForm.requestSubmit();
assert.deepEqual(assessed, [{url:'api/claim-assess', data:{id:'Paper/text.md', proposal:'one',
  review_revision:'pinned', claim:0, verdict:'unsupported', reason:'The source studied a different site.'}}]);
expectFocus('End of this list');
