import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { runInNewContext } from 'node:vm';
import { matchParagraph } from '../editor/src/anchor.mjs';
import { destination, readerURL, resumeState, publishedParagraph, focusParagraph } from '../editor/src/paper-work.mjs';

const read = file => readFileSync(file, 'utf8');
const words = JSON.parse(read('editor/writer.yml'));
const { filtered, openComments, selection, target } = await import('data:text/javascript,' +
  encodeURIComponent(read('editor/src/comments.js')));
const id = 'Paper/sample.md', paper = 'study';
const me = { features: { issue_lists: true }, paper_work: { [id]: paper } };
const reviewer = { ...me, proposals: { slug: paper, of: 'Paper', copy: 'Private', doc: 'sample.md' } };
assert.equal(destination(me, paper, 'shared').id, id);
assert.equal(destination(reviewer, paper, 'copy').id, 'Private/sample.md');
assert.equal(destination(reviewer, 'wrong', 'copy'), null);
assert.equal(destination({ ...me, features: {} }, paper, 'shared'), null);
assert.equal(destination(me, 'wlf', 'shared'), null);
assert.equal(readerURL('wlf-propaganda-1'), '/en/wlf-paper-1-introduction/');
assert.equal(readerURL('wlf-propaganda-9', 'fa'), '/fa/wlf-paper/source/');
assert.equal(destination({...me, paper_work: {[id]: 'wlf-propaganda'}}, 'wlf-propaganda', 'shared').id, id);
assert.equal(destination({...me, paper_work: {[id]: 'wlf-data'}}, 'wlf-data', 'shared'), null);
const p = {tagName: 'P', textContent: 'These words belong in this paragraph.'};
assert.equal(matchParagraph([p], 'p-intro-1', p.textContent, true), p);
assert.equal(matchParagraph([p, {...p}], 'p-intro-1', p.textContent, true), null);
assert.equal(await publishedParagraph('study', 'unknown'), '');

class Element {
  children = [];
  dataset = {};
  constructor(tag, attrs, ...items) { this.tag = tag; Object.assign(this, attrs); this.append(...items); }
  append(...items) { this.children.push(...items); }
  appendChild(x) { this.append(x); }
  replaceChildren(...items) { this.children = items; }
  setAttribute(k,v) { this[k] = v; }
  getAttribute(k) { return this[k]; }
  showModal() {}
  focus() {this.focused = true;}
  querySelector() {return null;}
  all(tag) { return [this,...this.children.flatMap(x => x instanceof Element ? x.all(tag) : [])].filter(x=>x.tag===tag); }
}
const el = (...args) => new Element(...args);
const tick = () => new Promise(resolve => setImmediate(resolve));
const tools = el('div');
focusParagraph({view:{dom:{children:[p,{...p}]}}},'p-intro-1',p.textContent,tools,el,words.en);
assert.ok(tools.all('input')[0].focused);
assert.ok(JSON.stringify(tools).includes('select it again'));
const script = read('shell/paper-bar.js').replace('/*WRITER_WORDS*/null',JSON.stringify(words));
async function bar(mode, resume, lang='en') {
  const box = el('div', {'data-paper':paper}), para = el('p', {id:'p-intro-1', textContent:'Private name'});
  const document = { documentElement:{lang}, createElement:el, getElementById:k=>k==='paper-bar'?box:null,
    querySelectorAll:k=>k.startsWith('#reading')?[para]:[] };
  const fetch = async url => ({ok:true, json:async()=>url.includes('activity')?{propose_url:'/edit/#paper=study'}:
    url === '/edit/api/me?paper=study'?me:{mode,resume}});
  runInNewContext(script,{document,fetch,window:{},URLSearchParams});
  await tick();
  assert.equal(para.all('a').length,1);
  const a = para.all('a')[0];
  assert.equal(a.textContent, !mode ? words.en.takePart : mode==='copy'?words.en.proposeHere:words.en.editHere);
  if (mode) assert.equal(a.href,'/edit/#paper=study&lang=en&anchor=p-intro-1');
  return JSON.stringify(box);
}
await bar(null);
await bar('shared');
const states = [
  [{saved:2},{changes:[{state:'new'},{state:'new'}]},'send'],
  [{open:1},{changes:[],request:{paragraphs:[{state:'open'}]}},'paragraph'],
  [{accepted:1,declined:1},{changes:[],request:{paragraphs:[{state:'accepted'},{state:'declined'}]}},'reason']
];
for (const [resume,status,action] of states) {
  const rendered = await bar('copy',resume);
  const state = resumeState(status,words.en);
  assert.equal(state.action,action);
  assert.ok(rendered.includes(state.text) && rendered.includes(state.label) && rendered.includes('resume='+action));
  assert.ok(resumeState(status,words.fa).text.match(/[آ-ی]/u));
}
const saved = { id:'one', text:p.textContent, anchor:'p-intro-1' };
const cursor = selection('source', null, {selection:()=>({from:0,to:5}),get:()=>saved.text});
assert.equal(cursor.quote,'These');
assert.equal(target([saved],cursor),saved);
assert.equal(target([saved,saved],cursor),null);
const item = {id:'old',inline:true,author:'Lake',time:'2026-01-01',text:'Question',anchor:saved.anchor,
  quote:'These',kind:'question',state:'open',replies:[]};
const threads = [item,{...item,id:'new',inline:false,mine:true,kind:'error',text:'Report'},
  {...item,kind:'error',anchor:null,text:'Moved'}, {...item,kind:'error',state:'resolved',text:'Fixed'}];
for (const [key,label] of [['mine','Report'],['lost','Moved'],['resolved','Fixed']])
  assert.deepEqual(filtered(threads,'error',key).map(x=>x.text),[label]);
globalThis.document = {body:el('body')};
const sent = [];
const api = async (path,data) => {
  if (data) sent.push([path,data]);
  return {paragraphs:[saved],threads:threads.map(t=>({...t}))};
};
for (const quote of ['These','']) {
  const dialog = openComments(id,false,api,el,{words:words.en,language:'en',cursor:{...cursor,quote},dirty:()=>true});
  await tick();
  assert.equal(dialog.all('article').length,3);
  const button = dialog.all('button').find(x=>x.children.includes(words.en.post));
  globalThis.confirm = ()=>false;
  const n = sent.length;
  await button.onclick();
  assert.equal(sent.length,n);
  globalThis.confirm = ()=>true;
  await button.onclick();
  assert.equal(sent.at(-1)[1].quote,quote||saved.text);
  assert.equal(sent.at(-1)[1].id,id);
  await dialog.all('button').find(x=>x.children.includes('Reply')).onclick();
  assert.equal(sent.at(-1)[0],'api/thread');
}
const list = openComments(id,false,api,el,{words:words.en,language:'en',list:true,paper,dirty:()=>false});
await tick();
for (const [label,expected] of [['Questions','Question'],['Errors','Report'],['Lost its place','Moved'],['Resolved','Fixed']]) {
  list.all('button').find(x=>x.children.includes(label)).onclick();
  assert.ok(JSON.stringify(list.all('article')).includes(expected));
}
