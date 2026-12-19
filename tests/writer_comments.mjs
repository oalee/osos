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
  const document = { documentElement: {}, getElementById: () => bar, createElement: el,
    querySelectorAll: () => [] };
  const fetch = async path => {
    const data = path.includes('activity') ? { propose_url: '/edit/#paper=sample' }
      : path === '/edit/api/me?paper=sample'
        ? (signed ? { proposals: { slug: 'sample', copy_only: true, kind: 'paper' } } : null)
        : { signup: 'open', may_copy: true };
    return { ok: !!data, json: () => data };
  };
  runInNewContext(reader, { document, fetch, window: {}, URLSearchParams });
  await tick();
  const link = bar.children[0].children[0];
  assert.equal(link.textContent, 'Make your copy');
  const next = signed ? link.href : new URL(link.href, 'https://test.invalid').searchParams.get('next');
  assert.equal(next, '/edit/#fork=sample&lang=en');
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
for (const reviewer of [false, true]) for (const allowed of [false, true]) {
  const tb = el();
  const S = { id, reviewer, view: 'source', me: allowed ? me : {} };
  const source = { get: () => 'Water flows.', selection: () => ({ from: 0, to: 5 }) };
  let panels = 0;
  runInNewContext(toolbar + start + '\nbuildToolbar()', { S, commentPaper, words, el, ui: text => text,
    isPaper: () => false, btn: (label, title, onclick) => ({label, onclick}),
    paperPanel: () => panels++, source, newId: () => 'c12345', WIDE: () => true,
    renderMargin() {}, $: selector => selector === '#toolbar' ? tb : {classList: {remove() {}}} });
  const commands = tb.children.filter(x => x.label === words.comment);
  assert.equal(commands.length, 1);
  commands[0].onclick({type: 'click'});
  assert.equal(panels, Number(allowed));
  assert.equal(S.draft?.quote, allowed ? undefined : 'Water');
}
