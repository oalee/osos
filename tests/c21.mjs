import assert from 'node:assert/strict';
import { reviewSession } from '../editor/src/review-session.mjs';

import { el, wordParts, focus, ui, key } from './review_dom.mjs';

let packet;
const host = el('section', {});
const item = {revision:'r1', claims:[], paragraphs:[{
  id:'suggestion', n:1, state:'open', after:'New. Other.',
  choices:[{before:'Old.',after:'New.'}, {before:'Last.',after:'Other.'}]
}]};
await reviewSession({order:[{fid:'Paper/test.md', tid:'proposal'}], host, el,
  wordParts, ui, api:async (url, body)=>{
    if (url === 'api/changedecide') { packet = body; return {ok:true}; }
    return packet ? {done:true} : item;
  }});
assert.equal(key(host, 'p'), true);
const box = host.querySelector('form');
const inputs = box.querySelectorAll('input');
const reason = box.querySelector('textarea');
assert.equal(inputs.length,2);
await box.requestSubmit();
assert.equal(focus, inputs[0]);
inputs[0].checked = true;
await box.requestSubmit();
assert.equal(focus, reason);
assert.equal(packet, undefined);
reason.value = '  Needs evidence.  ';
await box.requestSubmit();
assert.deepEqual(packet, {
  id:'Paper/test.md', proposal:'proposal', review_revision:'r1', sentence_revision:'r1',
  status:'partial', tids:['suggestion'], shown:{suggestion:'New. Other.'},
  reason:'Needs evidence.', sentences:[0]
});
