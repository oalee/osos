import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';
const read = path => readFileSync(new URL('../' + path, import.meta.url), 'utf8');

function el(tag, attrs, ...children) {
  return { tag, dataset: {}, children, ...attrs,
    getAttribute(key) { return this[key]; },
    setAttribute(key, value) { this[key] = value; },
    querySelector(selector) { return this.children.find(x => x.tag === selector); },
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
  await vm.runInNewContext(src.slice(src.indexOf('async function refreshCopyState()'),
    src.indexOf('function updateError(')) + 'refreshCopyState()', {
    $, el, api, ui, S:{copy:{label:'Mine'}}, words:{status:'Status'}, showResume(){},
    proposeLabel:()=>'', isPaper:()=>true, isCopy:()=>true, statusUrl:()=>'/private/',
  });
  const summary = box.querySelector('details').querySelector('summary').textContent;
  assert.ok(summary.includes(expected) && summary.includes(reason), summary);
}
