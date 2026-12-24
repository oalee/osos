import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';
import {decisionForm, spec} from '../editor/src/decision.mjs';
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
const choice = work.querySelector('select');
key(true);
assert.equal(choice.value,'');
key(false);
assert.equal(choice.value,'return');
const form = work.querySelector('form');
const confirm = form.querySelector('button');
assert.equal(confirm.children[0], 'Save decision');
await form.onsubmit({preventDefault(){}});
assert.equal(posted,undefined);
const note = work.querySelector('textarea');
note.value = 'Check colour.';
await form.onsubmit({preventDefault(){}});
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
  'renderRevbar()', {S,document,ui,el,isCopy:()=>false,th:id=>threads[id],$:()=>revbar,PHONE:()=>true,renderTip(){},renderPanel(){}});
assert.match(JSON.stringify(revbar), /1 suggestion/);
assert.match(JSON.stringify(revbar), /Review suggestions \(1\)/);
assert.doesNotMatch(JSON.stringify(revbar), /Accept all|Reject all/);
assert.doesNotMatch(JSON.stringify(revbar), /3 suggestions/);

// A signed-out reader should only see an invitation when the account API
// confirms they can make a copy of this particular paper.
for (const allowed of [true, false]) {
  const entry = el('div', {'data-paper':'first'});
  vm.runInNewContext(read('shell/paper-bar.js'), {
    document:{...doc, getElementById:id=>id==='paper-bar'?entry:null}, window:{}, URLSearchParams,
    fetch: async url=>({ok:!url.startsWith('/edit/'), json:async()=>url.startsWith('/api/me') ?
      {may_copy:allowed} : {propose_url:'/edit/#paper=first'}})
  });
  await new Promise(setImmediate);
  assert.equal(JSON.stringify(entry).includes('Join free, edit a private copy'), allowed);
}

const copy = {id:'copy', copy:{label:'Mine',of:'River'}, me:{account:true, proposals:{kind:'paper'}}};
const nodes = Object.fromEntries(['#copybar','#btn-propose','#btn-changes','#copy-nav','#cp-count','#cpstate'].map(id=>[id,el('div')]));
const held = {changes:[],outstanding:[],request:{held:true,paragraphs:[]}};
let feedback;
const ctx = vm.createContext({decision:spec,el,ui,lang:'en',S:{...copy,threads:{}},words:{status:'Proposal status'},
  $:id=>nodes[id], isCopy:()=>true, proposable:()=>true, PHONE:()=>true, throwCopy(){}, showResume(){},
  statusUrl:r=>r.held?'?proposal=fixture':'/changes/1/', flushSave:async()=>true,
  api:async()=>held, toast:msg=>feedback=msg, opening:x=>x, AFFECT_KEYS:[], linkNote:()=>null,
  closeModal(){}, myByline:()=>'Brook', workSlug:()=>null, showModal:form=>ctx.form=form, setTimeout:fn=>fn()});
const fragment = (start,end)=>main.slice(main.indexOf(start),main.indexOf(end,main.indexOf(start)));
vm.runInContext(fragment('const isPlain =','function syncRole()') +
  fragment('function updateProposeUi()', 'function refreshOpenCopy()') +
  fragment('async function refreshCopyState(', 'function updateError(') +
  fragment('async function openSendForm()', 'async function tryReviewing('), ctx);
vm.runInContext('updateProposeUi()',ctx);
await new Promise(setImmediate);
assert.doesNotMatch(JSON.stringify(nodes['#copybar']), /fork/);
assert.equal(nodes['#btn-propose'].textContent,'Check status');
assert.equal(nodes['#cpstate'].children.at(-1).href,'/account/?lang=en#submissions');
await vm.runInContext('openSendForm()',ctx);
assert.match(feedback,/Already sent/);
await vm.runInContext("refreshCopyState({changes:[],outstanding:[],request:{status:'returned',sent:1,paragraphs:[]}})",ctx);
assert.equal(nodes['#btn-propose'].textContent,'Send round 2');
assert.equal(nodes['#cpstate'].children.length,2);

for (const [changes, outstanding, label, progress] of [
  [[], [], 'Propose these changes', '0 changes so far'],
  [['a'], ['a'], 'Propose 1 change', '1 change so far'],
  [['a','b'], ['a','b'], 'Propose 2 changes', '2 changes so far'],
  [['a','b'], ['b'], 'Propose 1 change', '2 changes so far'],
]) {
  await ctx.refreshCopyState({changes, outstanding});
  assert.equal(nodes['#btn-propose'].textContent, label);
  assert.equal(nodes['#cp-count'].textContent, progress);
}
ctx.S.me.features = {proposal_pages:true};
ctx.api = async()=>({changes:[{n:1,key:'a',after:'River'}],outstanding:['a']});
ctx.el = (...args)=>Object.assign(el(...args), {
  addEventListener(event, handler) { this[event]=handler; }
});
await vm.runInContext('openSendForm()',ctx);
const reason = ctx.form.querySelectorAll('label').find(n=>n.for==='fr-summary');
assert.deepEqual(reason.children,['What changed and why does it help?']);
await ctx.form.submit({preventDefault(){}});
assert.match(ctx.form.querySelector('.ferr').textContent,/why it helps/);

// A returning member can reach receipts without opening the editor.
const returning = el('div', {'data-paper':'first'});
me.proposals.copy = 'Private folder';
vm.runInNewContext(read('shell/paper-bar.js'), {
  document:{...doc, getElementById:id=>id==='paper-bar'?returning:null,
    querySelectorAll:s=>s==='a[data-copy]'?[returning.children[0]]:[]}, window:{}, URLSearchParams,
  fetch: async url=>({ok:true,json:async()=>url.startsWith('/edit/')?me:{propose_url:'/edit/#paper=first'}})
});
await new Promise(setImmediate);
assert.equal(returning.querySelectorAll('a').find(a=>a.textContent==='My copies and proposals').href,'/account/#copies');
assert.doesNotMatch(JSON.stringify(returning), /Private folder/);

const changes = el('div');
const cards = ['closed','later','earlier'].map((id,i)=>({
  id, kind:'change', status:i?'open':'accepted', created:['03','02','01'][i], claims:[], affects:[], author:'River'
}));
const suggestions = [1,2,3].map(id=>({id,kind:'suggestion',change:'earlier',status:'open',solo:id===3}));
let prompt, decision;
const review = {decisionForm,decision:spec,el,ui,$:()=>changes, S:{me:{},threads:[...cards,...suggestions]},
  th:id=>suggestions.find(t=>t.id===id), toast:msg=>feedback=msg, avatar:()=>'', fmtShort:x=>x, changeLabel:()=>'', aiTag:()=>'', linkNote:()=>'', claimLines:()=>'',
  sentenceResults:()=>'',workSlug:()=>null, composer:x=>prompt=x, decideChange:(...args)=>decision=args};
vm.runInNewContext(fragment('function changeThreads()', 'function openChanges()')+'paintChanges()',review);
assert.deepEqual(changes.querySelectorAll('section').map(c=>c['data-change']),['earlier','later','closed']);
const group = changes.querySelector('details').querySelector('form');
group.querySelector('select').value='decline';
group.querySelector('textarea').value='Please cite the observation.';
assert.equal(decision,undefined);
await group.onsubmit({preventDefault(){}});
assert.deepEqual(JSON.parse(JSON.stringify(decision)),[[1,2],'rejected','Please cite the observation.']);

decision = undefined;
suggestions[0].solo = true;
await group.onsubmit({preventDefault(){}});
assert.equal(decision,undefined);
assert.match(feedback,/Review them again/);
