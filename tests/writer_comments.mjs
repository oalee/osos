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
      : path.endsWith('me') ? (signed ? me : null) : { counts: { [p.id]: 2 } };
    return { ok: !!data, json: () => data };
  };
  runInNewContext(reader, { document, fetch, window: {} });
  await tick();
  assert.equal(calls.includes('/edit/api/comments?paper=sample'), signed);
  assert.equal(p.children.some(x => x.textContent?.includes('2 open threads')), signed);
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

// More is hidden above 699px. Both roles need a toolbar entry on desktop.
const main = read('editor/src/main.js');
const toolbar = main.slice(main.indexOf('function buildToolbar()'), main.indexOf('function setSuggesting('));
for (const allowed of [false, true]) {
  const tb = el();
  let opened;
  const S = { id, reviewer: true, me: allowed ? me : {} };
  runInNewContext(toolbar + '\nbuildToolbar()', { S, commentPaper, el, ui: text => text, words: {comment: "Comment"}, $: () => tb,
    isPaper: () => false, startComment() {}, btn: (label, title, onclick) => ({label, onclick}),
    paperPanel: list => { opened = {list}; }, api });
  const button = tb.children.find(x => x.label === 'Paragraph comments');
  assert.equal(!!button, allowed);
  if (button) {
    button.onclick();
    assert.equal(opened.list, false);
  }
}
