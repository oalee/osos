import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';
const read = path => readFileSync(new URL('../' + path, import.meta.url), 'utf8');

function el(tag, attrs, ...children) {
  return { tag, dataset: {}, children, ...attrs,
    getAttribute(key) { return this[key]; },
    setAttribute(key, value) { this[key] = value; },
    querySelector(selector) { return this.children.find(x => x.tag === selector); },
    append(...items) { this.children.push(...items); },
    appendChild(child) { this.children.push(child); },
    prepend(child) { this.children.unshift(child); },
    replaceChildren(...kids) { this.children = kids; },
    get textContent() { return this.children.map(x => x.textContent ?? x).join(''); },
    set textContent(value) { this.children = [value]; },
  };
}

const barScript = read('shell/paper-bar.js').replace('/*WRITER_WORDS*/null', read('editor/writer.yml'));
for (const enabled of [true, false]) for (const built of [true, false]) {
  const bar = el('div', {'data-paper':'first'});
  const old = built ? el('a', {href:'static', remove() { bar.children.shift(); }}) : null;
  if (old) bar.prepend(old);
  bar.querySelector = () => old;
  const document = { documentElement:{lang:'en'}, getElementById: id => id === 'paper-bar' ? bar : null,
    createElement:el, querySelectorAll: s => s === 'a[data-copy]' && old ? [old] : [] };
  const fetch = async path => ({ok:true, json:async () => path.includes('activity')
    ? {propose_url:built ? '/edit/#paper=first' : '/edit/#First%2Fpaper.md&go=propose'} : path.startsWith('/edit/') ? null
    : {features:{open_copies:enabled}, may_copy:enabled}});
  vm.runInNewContext(barScript, {document, fetch, window:{}, URLSearchParams});
  await new Promise(setImmediate);
  const links = bar.children.filter(x => x.tag === 'a');
  assert.equal(links.length, Number(enabled));
  if (enabled && !built) {
    assert.equal(links[0].textContent, 'Make your copy');
    const target = new URL(links[0].href, 'https://test.invalid');
    assert.equal(target.pathname, '/account/');
    assert.equal(target.searchParams.get('next'), '/edit/?do=copy&paper=first&lang=en');
  }
}

const src = read('editor/src/main.js');
const ui = (s,...args) => typeof s === 'string' ? s : String.raw({raw:s}, ...args);
// The first edit might be halfway through the paper. Its number is local to the proposal.
{
  const body = el('body');
  const request = {id:'held', held:true, summary:'Question mark', paragraphs:[
    {n:1, state:'open', before:'Why.', after:'Why?'}]};
  await vm.runInNewContext(src.slice(src.indexOf('async function proposalPage('),
    src.indexOf('const paperTools =')) + "proposalPage('held')", {
    el, ui, document:{body}, $:()=>({style:{}}), words:JSON.parse(read('editor/writer.yml')).en,
    S:{me:{proposals:{slug:'first'}}}, lang:'en', isPaper:()=>true, isPlain:()=>false,
    api:async()=>request, renderProseDiff:()=>'', sentenceResults:()=>'',
  });
  const status = body.querySelector('main');
  assert.match(status.querySelector('strong').textContent, /first look/);
  assert.match(status.querySelector('p').textContent, /decide on each paragraph/);
  assert.equal(status.children.find(x=>x.href?.includes('#submissions')).href, '/account/?lang=en#submissions');
  assert.match(status.querySelector('section').querySelector('h3').textContent, /^Change 1 · Waiting/);
}
const reason = 'Please supply a source.';
const row = {key:'sent', state:'declined', reason, after:'Edited text'};
for (const [paragraphs, expected] of [
  [[row], '0 accepted, 1 declined, 0 waiting'],
  [[row, {state:'accepted'}, {state:'open'}], '1 accepted, 1 declined, 1 waiting'],
  [[{...row, state:'partial', sentences:[{state:'accepted'}, {state:'declined'}]}],
    '1 accepted, 1 declined, 0 waiting'],
]) {
  const box = el('span');
  const $ = s => s === '#cpstate' ? box : s.includes('notice') ? null : el('button');
  const api = async () => ({request:{paragraphs}, changes:[{key:'unsent', state:'new'}]});
  await vm.runInNewContext(src.slice(src.indexOf('async function refreshCopyState('),
    src.indexOf('function updateError(')) + 'refreshCopyState()', {
    $, el, api, ui, S:{copy:{label:'Mine'}}, words:{status:'Status'}, showResume(){},
    proposeLabel:()=>'', isPaper:()=>true, isCopy:()=>true, statusUrl:()=>'/private/',
  });
  const summary = box.querySelector('details').querySelector('summary').textContent;
  assert.ok(summary.includes(expected) && summary.includes(reason), summary);
}

// Both conflict choices that keep the original must wait for a written reason.
for (const unplaced of [true, false]) {
  const calls = [];
  let submit;
  const keep = vm.runInNewContext(src.slice(src.indexOf('const decline = () => askReason'),
    src.indexOf("const row = el('div', { class: 'chpara")) + 'buttons[0]', {
    t: { id: 'edit', conflict: true, unplaced }, ui, el,
    askReason: (_, callback) => { submit = callback; },
    decideChange: (...args) => calls.push(args),
  });
  keep.onclick();
  assert.equal(calls.length, 0);
  submit(reason);
  assert.equal(calls[0][0][0], 'edit');
  assert.deepEqual(calls[0].slice(1), ['rejected', reason]);
}

const omitted = {...row, omitted:true, n:2};
const notice = await vm.runInNewContext(src.slice(src.indexOf('async function openSendForm()'),
  src.indexOf('  const title = isPaper() && S.me.features?.proposal_pages')) + '} openSendForm()', {
  ui, el, S:{copy:{label:'Mine'}}, flushSave:async () => true, opening:s => s, toast:s => s,
  api:async () => ({changes:[omitted], outstanding:[]}),
});
assert.match(notice, /Left out.*Change 2.*Edited text/);
