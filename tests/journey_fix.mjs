import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';
import { forYou } from '../editor/src/inbox.mjs';

const read = file => readFileSync(new URL('../' + file, import.meta.url), 'utf8');
function el(tag, attrs, ...children) {
  return {tag, ...attrs, value:'', children, childNodes:children, dataset:{}, isConnected:true,
    replaceChildren(...kids) { this.children = kids; },
    setAttribute(k,v) { this[k] = v; },
    getAttribute(k) { return this[k]; },
    prepend(...kids) { this.children.unshift(...kids); },
    append(...kids) { this.children.push(...kids); },
    appendChild(child) { this.append(child); },
    showModal() { this.open = true; }, focus() {},
    click() { return this.onclick(); },
    querySelectorAll(s) {
      return this.children.flatMap(c => c?.tag ?
        [...(c.tag === s || '.' + (c.className || c.class) === s ? [c] : []),...c.querySelectorAll(s)] : []);
    },
    querySelector(s) { return this.querySelectorAll(s)[0]; }
  };
}
globalThis.document = {body:el('body'), createDocumentFragment:()=>el('fragment')};
const queue = {first_looks:[{slug:'first',count:1}],yours:[], errors:[], undo:[], lanes:['Changes'], next_day:'2026-12-20', next:'06:00',
  waiting:[{group:'one',kind:'change',size:1,title:'Bird',lane:'Changes'}]};
let posted;
const api = async (path, body) => {
  if (body) posted = body;
  if (path === 'api/inbox') return queue;
  return {source:'editor', items:[{paragraphs:[{before:'A blue bird.',after:'A red bird.'}]}],
    opened:'proof', actions:['return'], reasons:[]};
};
const wordParts = (before, after) => {
  assert.deepEqual([before,after], ['A blue bird.','A red bird.']);
  return [{value:'A '},{value:'blue',removed:true},{value:'red',added:true},{value:' bird.'}];
};
await forYou({api, el, wordParts, count:()=>{}, fa:false}).load(true);
assert.equal(document.body.querySelector('a').href, '/edit/en/papers/first/copies/look/');
const work = document.body.querySelector('.fy-work');
await work.querySelector('.for-you-row').click();
assert.deepEqual(work.querySelector('del').children, ['blue']);
assert.deepEqual(work.querySelector('ins').children, ['red']);
assert.match(work.querySelector('footer').children[0], /2026-12-20 06:00 UTC/);
const key = typing => work.onkeydown({key:'r',target:{matches:()=>typing}});
key(true);
assert.equal(work.querySelector('textarea'), undefined);
key(false);
const confirm = work.querySelectorAll('button').find(b => b.children[0].startsWith('Confirm'));
assert.match(confirm.children[0], /Ask for changes/);
assert.equal(confirm.disabled,true);
assert.equal(posted,undefined);
const note = work.querySelector('textarea');
note.value = 'Check colour.';
note.oninput();
await confirm.click();
assert.equal(posted.action,'return');
assert.equal(posted.note,note.value);

const bar = el('div', {'data-paper':'first'});
const me = {account:'brook', features:{open_copies:true}, proposals:{slug:'first',copy_only:true}};
const doc = {documentElement:{lang:'en'}, getElementById:id=>id==='paper-bar'?bar:null,
  createElement:el, querySelectorAll:s=>s==='a[data-copy]'?bar.querySelectorAll('a'):[]};
vm.runInNewContext(read('shell/paper-bar.js'), {document:doc,window:{},URLSearchParams,
  fetch: async url=>({ok:true,json:async()=>url.startsWith('/edit/')?me:{propose_url:'/edit/#paper=first'}})});
await new Promise(setImmediate);
assert.equal(bar.dataset.memberAccess, 'yes');
assert.match(read('shell/paper-bar.css'), /data-member-access.*rp-invitation.*display:none/);
assert.equal(bar.children[0].textContent,'Make your copy');
assert.match(bar.children[0].href,/^\/edit\/#fork=first&/);
assert.doesNotMatch(JSON.stringify(bar), /invitation/);

const main = read('editor/src/main.js');
const threads = Object.fromEntries(['open','returned','withdrawn'].map(status => [status,{status,kind:'suggestion'}]));
const S = {id:'paper',threads,highlight:[],me:{},since:{ids:Object.keys(threads),counts:{suggestions:3},who:['Brook']}};
const revbar = el('div');
const ui = (strings,...args)=>typeof strings==='string'?strings:String.raw({raw:strings}, ...args);
vm.runInNewContext(main.slice(main.indexOf('function renderRevbar()'), main.indexOf('function showSince()')) +
  'renderRevbar()', {S,document,ui,el,th:id=>threads[id],$:()=>revbar,PHONE:()=>true,renderTip(){},renderPanel(){}});
assert.match(JSON.stringify(revbar), /1 suggestion/);
assert.match(JSON.stringify(revbar), /Review suggestions \(1\)/);
assert.doesNotMatch(JSON.stringify(revbar), /Accept all|Reject all/);
assert.doesNotMatch(JSON.stringify(revbar), /3 suggestions/);
