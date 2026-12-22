// Exercise the private jump and the real list controls without a browser or disk fixtures.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { runInNewContext } from 'node:vm';
import { paperTasks } from '../editor/src/paper-tasks.mjs';
import { destination } from '../editor/src/paper-work.mjs';
import { el, text } from './review_dom.mjs';

const read = file => readFileSync(new URL('../editor/' + file, import.meta.url), 'utf8');
const { openComments } = await import('data:text/javascript,' + encodeURIComponent(read('src/comments.js')));
const main = read('src/main.js');
const jump = main.slice(main.indexOf('async function jump('), main.indexOf('async function fromReading('));
const words = JSON.parse(read('writer.yml')).en;
const id = 'Paper/sample.md';
const me = { features: { issue_lists: true, proposal_links: true, proposal_pages: true },
  paper_work: { [id]: 'sample' }, proposals: { slug: 'sample', of: 'Paper', doc: 'sample.md' } };
const item = { id: 'c12345', item: 'private-key', kind: 'question', state: 'resolved',
  text: 'Which bird?', time: '2026-01-02', author: 'Elm', replies: [],
  changes: [{ id: 'x12345', number: 2, text: 'Clarify the species.' }] };
const other = { ...item, id: 'c12346', text: 'Another question', changes: [] };

async function follow(threads, mode = 'shared', number = '2') {
  const host = el('div'), calls = [], opened = [];
  const api = async path => {
    calls.push(path);
    return path.includes('list=1') ? { combined: true, paragraphs: [], threads } : { mode };
  };
  const { decorate } = paperTasks({ el, api, words });
  const mountComments = options => openComments(options.id, false, api, el, {
    ...options, host, language: 'en', words, dirty: () => false, decorate
  });
  const params = new URLSearchParams({ paper: 'sample', fixes: number });
  await runInNewContext(jump + '\njump(params)', { S: { me }, destination, api, params,
    openFile: async file => opened.push(file), mountComments, el, paperTools: host, words, lang: 'en' });
  await new Promise(resolve => setImmediate(resolve));
  assert.deepEqual(calls, ['api/paper-work?paper=sample', 'api/paper-work?list=1&paper=sample']);
  assert.deepEqual(opened, mode === 'shared' ? [id] : []);
  return host;
}

for (const state of ['open', 'resolved']) {
  const host = await follow([other, { ...item, state }], state === 'open' ? 'copy' : 'shared');
  const cards = host.querySelectorAll('details').filter(card => card.open);
  assert.equal(cards.length, 1);
  assert.match(text(cards[0]), /Which bird/);
  assert.equal(cards[0].querySelector('a').href, '/edit/en/papers/sample/changes/2/');
}
for (const rows of [[other], [item, { ...item, id: 'c99999' }]]) {
  const host = await follow(rows);
  assert.equal(host.querySelector('p').textContent, words.unavailable);
  assert.equal(host.querySelector('details'), undefined);
}

// The list is private. Search locally across open items, including unplaced reports.
const paragraphs = [
  { anchor: 'moved', plain: 'A bird.' },
  { anchor: 'one', plain: 'Repeated.' }, { anchor: 'two', plain: 'Repeated.' },
  { anchor: 'waiting', plain: 'Another bird.' }
];
const report = { ...other, state: 'open', match: 'exact', anchor: 'moved' };
const threads = [
  item,
  { ...report, item: 'a', text: 'Repeated text', anchor: 'one' },
  { ...report, item: 'b', text: 'Check the chart', anchor: null, quote: 'Blue feathers' },
  { ...report, item: 'c', text: 'Which species?' },
  { ...report, item: 'd', text: 'Count again', kind: 'error', inline: true, match: undefined },
  { ...report, item: 'e', text: 'Other edit', anchor: 'waiting' },
  { ...report, item: 'f', text: 'Reworded', match: 'near' },
  { ...report, item: 'g', text: 'Try this', kind: 'idea' }
];
const calls = [];
const tasks = paperTasks({ el, words, api: async url => { calls.push(url); return { threads, paragraphs }; } });
const edits = [{ before: 'A bird.' }, { before: 'Repeated.' }, { before: '', after: 'Another bird.' }];
const picker = await tasks.sendPicker('sample', null, edits);
const { field } = picker;
const options = field.querySelectorAll('div')[0].querySelectorAll('label');
assert.equal(options.length, 7);
assert.deepEqual(options.filter(r => r.querySelector('small')).map(r => r.querySelector('input').value), ['c', 'd']);
assert.match(text(options[0]), /Which species/);
assert.doesNotMatch(text(field), /Which bird|private-key|c12345/);
assert.equal(picker.value, undefined);
const search = field.querySelectorAll('input').find(r => r.type === 'text');
function find(value) {
  search.value = value;
  search.oninput();
  return options.filter(o => !o.hidden).map(o => o.querySelector('input'));
}
assert.deepEqual(find('  FEATHERS ').map(i => i.value), ['b']);
let prevented = false;
search.onkeydown({ key: 'Enter', preventDefault() { prevented = true; } });
assert.ok(prevented);
const [chosen] = find('chart');
chosen.checked = true;
assert.equal(picker.value, 'b');
assert.deepEqual(find('absent'), [chosen]);
assert.match(field.querySelector('p').textContent, /No open items/);
chosen.checked = false;
field.onchange();
assert.ok(options.every(o => o.hidden));
assert.equal(picker.value, undefined);
assert.equal(find('').length, 7);
assert.deepEqual(calls, ['api/paper-work?list=1&paper=sample&suggest=1']);
const linked = await tasks.sendPicker('sample', 'x12345', edits);
assert.match(text(linked.field), /Which bird/);
assert.equal(linked.field.querySelector('input'), undefined);
assert.equal(linked.value, undefined);
assert.equal((await tasks.sendPicker('sample')).field.querySelector('select').tag, 'select');
assert.equal(calls.at(-1), 'api/paper-work?list=1&paper=sample');
threads.splice(1);
assert.equal(await tasks.sendPicker('sample', null, edits), null);
