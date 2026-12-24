import assert from 'node:assert/strict';
import { gitPanel } from '../editor/src/git-sync.mjs';

function el(tag, attrs, ...items) {
  return { setAttribute(k,v) { this[k] = v; }, removeAttribute(k) { delete this[k]; },
    focus() { globalThis.document.activeElement = this; }, tag, ...attrs, items, append(...kids) { this.items.push(...kids); },
    replaceChildren(...kids) { this.items = kids; } };
}
const ui = (text, ...vals) => typeof text === 'string' ? text.replace('{brand}', 'Example Press') : String.raw(text, ...vals);
const calls = [];
const panel = gitPanel(el, ui, { url: 'https://git.example.test/sky/river.git', author: 'Sky', external: true },
  async (...args) => {
    calls.push(args);
    return args.length > 1 ? { version: 'saved' } : { count: 2, paper: [], mine: [],
      both: [{ n: 2, mine: '<new>', paper: 'Old' }], preview: 'preview' };
  });
const [summary, steps, check, external, output] = panel.items;
assert.equal(summary.items[0], 'Work on this outside Example Press');
assert.equal(steps.items.length, 3);
assert.match(JSON.stringify(steps), /git clone https:\/\/git.example.test\/sky\/river.git/);
const click = button => button.onclick({ currentTarget: button });
await click(check);
assert.match(JSON.stringify(output), /both changed paragraph 2/);
assert.match(JSON.stringify(output), /<new>/);
globalThis.document = { activeElement: output.items.at(-1) };
await click(document.activeElement);
assert.equal(document.activeElement, check);
assert.equal(check['aria-disabled'], undefined);
assert.deepEqual(calls, [['copy'], ['copy', 'preview']]);
const url = 'https://git.example.org/sky/river.git';
external.items[0].items.at(-1).value = url;
await click(external.items[1]);
assert.deepEqual(calls.at(-1), [url]);
