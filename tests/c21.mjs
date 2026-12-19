import assert from 'node:assert/strict';
import { reviewSession } from '../editor/src/review-session.mjs';

let focus, packet;
const el = (tag, attrs, ...items) => ({
  tag, ...attrs, items, value:'', isConnected:true,
  focus() { focus = this; },
  replaceChildren(...children) { this.items = children; },
  append(...children) { this.items.push(...children); },
});
const host = el('section', {});
const find = (node, tag) => node?.tag ? (node.tag === tag ? [node] :
  node.items.flatMap(child => find(child, tag))) : [];
const item = {revision:'r1', claims:[], paragraphs:[{
  id:'suggestion', n:1, state:'open', after:'New. Other.',
  choices:[{before:'Old.',after:'New.'}, {before:'Last.',after:'Other.'}]
}]};
await reviewSession({order:[{fid:'Paper/test.md', tid:'proposal'}], host, el,
  wordMarks:()=>'', ui:s=>s, api:async (url, body)=>{
    if (url === 'api/changedecide') { packet = body; return {ok:true}; }
    return packet ? {done:true} : item;
  }});
const [box] = find(host,'details');
const inputs = find(box,'input');
const [reason] = find(box,'textarea'), [save] = find(box,'button');
assert.equal(inputs.length,2);
await save.onclick();
assert.equal(focus, inputs[0]);
inputs[0].checked = true;
await save.onclick();
assert.equal(focus, reason);
assert.equal(packet, undefined);
reason.value = '  Needs evidence.  ';
await save.onclick();
assert.deepEqual(packet, {
  id:'Paper/test.md', proposal:'proposal', review_revision:'r1', sentence_revision:'r1',
  status:'partial', tids:['suggestion'], shown:{suggestion:'New. Other.'},
  reason:'Needs evidence.', sentences:[0]
});
