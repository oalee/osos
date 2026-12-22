// Exercise the real send form and both API payloads without a browser.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { runInNewContext } from 'node:vm';
import { el as element, text, ui } from './review_dom.mjs';
import { paperTasks } from '../editor/src/paper-tasks.mjs';

const main = readFileSync(new URL('../editor/src/main.js', import.meta.url), 'utf8');
const source = main.slice(main.indexOf('async function openSendForm()'), main.indexOf('async function tryReviewing()'));
const changes = ['first', 'pending', 'last'].map((key, i) =>
  ({ key, n: i + 1, before: 'Old', after: key, state: i === 1 ? 'waiting' : 'new' }));

async function open(pages, links = false, account = false) {
  const calls = [], controls = {};
  let form, picker;
  const el = (tag, attrs, ...items) => {
    const node = element(tag, attrs, ...items);
    if (node.id) controls[node.id] = node;
    node.addEventListener = (event, fn) => { node['on' + event] = fn; };
    node.before = () => {};
    node.after = field => { picker = field; };
    return node;
  };
  const api = async (url, data) => {
    if (url.startsWith('api/paper-work')) {
      assert.equal(url, 'api/paper-work?list=1&paper=sample&suggest=1');
      return { paragraphs: [{ anchor: 'p', plain: 'Old' }], threads: [
        { item: 'question-key', kind: 'question', state: 'open', text: 'Which bird?',
          anchor: 'p', inline: true, author: 'Elm' }] };
    }
    if (!data) return { changes, outstanding: ['last', 'first'], fingerprint: 'fixture' };
    calls.push(JSON.parse(JSON.stringify(data)));
    return { checks: [{ check: 'privacy', passed: true }] };
  };
  const noop = () => {};
  await runInNewContext(source + '\nopenSendForm()', {
    S: { copy: { label: 'Mine' }, me: { account, features: { proposal_pages: pages, proposal_checks: true, proposal_links: links } } },
    lang: 'en', el, api, ui, isPaper: () => true, isPlain: () => false, flushSave: () => true,
    wordMarks: (_, value) => value, opening: String, WAITING: { waiting: 'Waiting' }, AFFECT_KEYS: [],
    showModal: node => { form = node; }, proposeLabel: () => 'Propose', words: {}, closeModal: noop,
    tasks: paperTasks({ el, api, words: { question: 'Question', fixes: 'What this fixes', noLink: 'None' } }),
    linkNote: noop, myByline: noop, workSlug: () => 'sample', refreshCopyState: noop, toast: noop
  });
  controls['fr-wording'].checked = true;
  controls['fr-summary'].value = 'Clarify the result.';
  const labels = form.querySelectorAll('label').filter(node => text(node).startsWith('Why make change'));
  return { calls, labels, form, picker };
}

assert.equal((await open(false)).labels.length, 0);
const { calls, labels, form } = await open(true);
assert.deepEqual(labels.map(text), ['Why make change 1? (optional)', 'Why make change 3? (optional)']);
const [first, last] = labels.map(label => label.querySelector('input'));
assert.equal(last.maxlength, 300);
first.value = '  ';
last.value = 'First draft';
await form.requestSubmit();
last.value = ' Revised reason ';
form.oninput();
await form.requestSubmit();
await form.requestSubmit();
assert.deepEqual(calls.map(c => c.action), ['check', 'check', 'send']);
assert.deepEqual(calls.map(c => c.paragraph_reasons),
  [{ last: 'First draft' }, { last: 'Revised reason' }, { last: 'Revised reason' }]);

assert.equal((await open(true, true, true)).picker, undefined);
assert.equal((await open(true)).picker, undefined);
const linked = await open(true, true);
await linked.form.requestSubmit();
linked.picker.querySelector('div').querySelector('input').checked = true;
linked.form.oninput();
await linked.form.requestSubmit();
await linked.form.requestSubmit();
assert.deepEqual(linked.calls.map(c => [c.action, c.fixes]),
  [['check', undefined], ['check', 'question-key'], ['send', 'question-key']]);
