import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { runInNewContext } from 'node:vm';

const read = path => readFileSync(new URL('../' + path, import.meta.url), 'utf8');
const reader = read('shell/paper-bar.js');
const { commentPaper, openComments } = await import('data:text/javascript,' + encodeURIComponent(read('editor/src/comments.js')));
const id = 'Paper/sample.md';
const me = { role: 'reviewer', roots: ['Paper'], comment_papers: [id], proposals: { of: 'Paper' } };
assert.equal(commentPaper({ me, id: 'Copy/sample.md', copy: { label: 'Copy' } }), id);
assert.equal(commentPaper({ me, id: 'Other/sample.md' }), null);

class Element {
  children = [];
  style = {};
  dataset = {};
  append(...items) { this.children.push(...items); }
  appendChild(item) { this.append(item); }
  replaceChildren(...items) { this.children = items; }
  querySelector() { return null; }
  setAttribute() {}
  getAttribute(k) { return k === 'data-paper' ? 'sample' : ''; }
  showModal() {}
}
const el = (tag, attrs, ...items) => {
  const e = Object.assign(new Element(), attrs);
  e.append(...items);
  return e;
};
const tick = () => new Promise(resolve => setImmediate(resolve));
for (const signed of [false, true]) {
  const p = Object.assign(new Element(), { id: 'p-intro-1', textContent: 'Short paragraph.' });
  const calls = [];
  const document = { documentElement: {}, getElementById: el, createElement: el,
    createTextNode: x => x, querySelectorAll: () => [p] };
  const fetch = async path => {
    calls.push(path);
    const data = path.includes('activity') ? { propose_url: '/edit/#Paper/sample.md' }
      : path === '/edit/api/me?paper=sample' ? (signed ? me : null) : { counts: { [p.id]: 2 } };
    return { ok: !!data, json: () => data };
  };
  runInNewContext(reader, { document, fetch, window: {}, URLSearchParams });
  await tick();
  assert.equal(calls.includes('/edit/api/comments?paper=sample'), signed);
  assert.equal(p.children.some(x => x.textContent?.includes('2 open threads')), signed);
}

for (const signed of [false, true]) {
  const bar = el();
  const links = ['', 'p-intro-1'].map(anchor => {
    const next = '/edit/?do=copy&paper=sample&lang=en' + (anchor ? '#' + anchor : '');
    return el('a', { dataset: { copy: anchor }, href: '/account/?' + new URLSearchParams({ next }),
      textContent: anchor ? 'Change this paragraph in your copy' : 'Make your copy' });
  });
  const original = links.map(link => link.href);
  bar.append(links[0]);
  bar.querySelector = selector => selector === '[data-copy]' ? links[0] : null;
  const document = { documentElement: {}, getElementById: () => bar, createElement: el,
    querySelectorAll: selector => selector === 'a[data-copy]' ? links : [] };
  const fetch = async path => {
    const data = path.includes('activity') ? { propose_url: '/edit/#paper=sample' }
      : path === '/edit/api/me?paper=sample'
        ? (signed ? { account: 'reader', features: { open_copies: true },
          proposals: { slug: 'sample', copy_only: true, kind: 'paper', copy: 'Private label' } } : null)
        : { signup: 'open', may_copy: true };
    return { ok: !!data, json: () => data };
  };
  runInNewContext(reader, { document, fetch, window: {}, URLSearchParams });
  await tick();
  assert.equal(links[0].textContent, signed ? 'Go to my copy' : 'Make your copy');
  assert.deepEqual(links.map(link => link.href), signed
    ? ['/edit/#fork=sample&lang=en&anchor=', '/edit/#fork=sample&lang=en&anchor=p-intro-1'] : original);
}

globalThis.document = { body: el() };
const api = async () => ({ paragraphs: [], threads: [{ match: 'lost', quote: 'Old', state: 'open',
  kind: 'idea', time: '2026-01-01', text: '<script>', author: 'Pen', replies: [] }] });
openComments(id, false, api, el, {dirty: () => false, words: JSON.parse(read('editor/writer.yml')).en});
await tick();
const content = JSON.stringify(document.body);
assert.match(content, /Lost its place/);
assert.match(content, /Reply/);
assert.doesNotMatch(content, /Resolve/);

// A single toolbar command, including when paragraph comments are disabled.
const main = read('editor/src/main.js');
assert.doesNotMatch(main, /Paragraph comments/);
const toolbar = main.slice(main.indexOf('function buildToolbar()'), main.indexOf('function setSuggesting('));
const start = main.slice(main.indexOf('function startComment('), main.indexOf('function cancelDraft('));
const words = JSON.parse(read('editor/writer.yml')).en;
for (const [reviewer, copy] of [[false,false], [true,false], [false,true]]) for (const allowed of [false, true]) {
  const tb = el();
  const S = { id, reviewer, view: 'source', me: allowed ? me : {} };
  const source = { get: () => 'Water flows.', selection: () => ({ from: 0, to: 5 }) };
  let panels = 0;
  runInNewContext(toolbar + start + '\nbuildToolbar()', { S, commentPaper, words, el, ui: s => s,
    isPaper: () => false, isCopy: () => copy, btn: (label, title, onclick) => el('button', {label, onclick}),
    paperPanel: () => panels++, source, newId: () => 'c12345', WIDE: () => true,
    renderMargin() {}, $: selector => selector === '#toolbar' ? tb : {classList: {remove() {}}} });
  assert.equal(tb.children.some(x => x.label === 'Review'), !copy);
  const commands = tb.children.filter(x => x.label === words.comment);
  assert.equal(commands.length, 1);
  commands[0].onclick({type: 'click'});
  assert.equal(panels, Number(allowed));
  assert.equal(S.draft?.quote, allowed ? undefined : 'Water');
  if (!allowed) {
    S.draft = null;
    source.selection = () => ({ from: 0, to: 0 });
    commands[0].onclick({type: 'click'});
    assert.equal(S.draft.quote, 'Water flows.');
  }
}

const held = async (_, data) => data ? {held:true} :
  {paragraphs:[{id:'one', text:'Water flows.'}], threads:[]};
openComments(id, false, held, el, {words, cursor:{paragraph:'Water flows.'},
  language:'en', translate:s=>s, dirty:()=>false});
await tick();
const panel = document.body.children.at(-1);
await panel.children.at(-1).children.at(-1).onclick();
assert.match(panel.children[2].textContent, /Waiting for a first look by a moderator/);
