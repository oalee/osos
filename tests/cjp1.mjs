import assert from 'node:assert/strict';
import {forYou} from '../editor/src/inbox.mjs';

function el(tag, attrs, ...children) {
  return {tag, value:'', ...attrs, children, dataset:{}, isConnected:true,
    replaceChildren(...kids) { this.children = kids; },
    setAttribute(k,v) { this[k] = v; },
    prepend(...kids) { this.children.unshift(...kids); },
    append(...kids) { this.children.push(...kids); },
    showModal() { this.open = true; }, scrollIntoView() {}, focus() {},
    click() { return this.onclick(); },
    querySelectorAll(s) {
      return this.children.flatMap(c => typeof c === 'object' ?
        [...(c.tag === s || '.' + c.className === s ? [c] : []),...c.querySelectorAll(s)] : []);
    },
    querySelector(s) { return this.querySelectorAll(s)[0]; }
  };
}
globalThis.document = {body:el('body')};
const queue = {journeys:true, admin:true, yours:[], errors:[], undo:[], lanes:['Quick'], reasons:['advertisement'],
  waiting:['one','two'].map(group => ({group, ai:group === 'one' ? 1 : 0, kind:'wording', size:1, title:group, lane:'Quick', batch:['accept']}))};
let posted;
const api = async (path, body) => {
  if (body) posted = body;
  if (path === 'api/inbox') return queue;
  return {items:[{old:'tyop',new:'typo'}], opened:'proof', actions:['accept'], reasons:[]};
};
await forYou({api, el, count:()=>{}, fa:false}).load(true);
const work = document.body.querySelector('dialog').querySelector('section').children[0];
const key = k => work.onkeydown({key:k,target:{matches:()=>false}});
const find = text => work.querySelectorAll('button').find(b => (b.textContent || b.children[0]).startsWith(text));
await find('AI-assisted only').click();
assert.equal(work.querySelectorAll('.for-you-row').length,1);
assert.ok(work.querySelector('.for-you-row').children[0].includes('AI-assisted 1'));
await find('All groups').click();
assert.equal(work.querySelectorAll('.for-you-row').length,2);
for (const k of 'jxjx') { key(k); await Promise.resolve(); }
await find('Review selected (2)').click();
assert.equal(work.querySelectorAll('del').length,2);
assert.equal(work.querySelectorAll('ins').length,2);
key('a');
assert.equal(posted,undefined);
await find('Confirm').click();
assert.equal(posted.batch.length,2);
assert.equal(posted.action,'accept');

const links = ['What is OSOS?', 'What can I do?', 'Where?', 'What else?', 'What now?'].map(textContent => ({textContent}));
const box = {querySelectorAll:()=>links};
let update;
const input = {addEventListener:(_, fn)=>{update=fn;}};
document.querySelector = s => s === '#matches' ? box : input;
await import('../shell/question-match.js');
input.value='what';
update();
assert.equal(links.filter(l=>!l.hidden).length,3);
input.value='what is OSOS?';
update();
assert.equal(links[0].hidden,false);

queue.pauses = {idea:'2026-12-26', error:''};
await forYou({api, el, count:()=>{}, fa:false}).load(true);
const controls = document.body.querySelector('details');
const kind = controls.querySelector('select');
const day = controls.querySelector('input');
kind.value = 'idea';
kind.onchange();
assert.equal(day.value, '2026-12-26');
day.value = '2026-12-30';
await controls.querySelector('button').click();
assert.deepEqual(posted, {pause:'idea', until:'2026-12-30'});
