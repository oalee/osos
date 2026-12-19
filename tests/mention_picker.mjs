import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
const source = readFileSync(new URL('../editor/src/comments.js', import.meta.url), 'utf8');
const { mentionPicker } = await import('data:text/javascript,' + encodeURIComponent(source));

const el = (tag, attrs, ...items) => ({
  tag, ...attrs, items, addEventListener(key, fn) { this[key] = fn; }
});
assert.equal(mentionPicker(el, {}, [], 'en'), null);
for (const lang of ['en', 'fa']) {
  const people = [{ name: 'Blue Elm', draft: false }, { name: 'Finch', draft: true }];
  const field = {
    value: 'Hi', selectionStart: 2, selectionEnd: 2,
    setRangeText(value, a, b) { this.value = this.value.slice(0, a) + value + this.value.slice(b); },
    dispatchEvent(e) { this.event = e.type; }, focus() { this.focused = true; }
  };
  const picker = mentionPicker(el, field, people, lang);
  assert.equal(picker.tag, 'select');
  assert.equal(picker.items.length, 3);
  assert.equal(picker.items[2].value, '@draft[Finch]');
  picker.value = picker.items[1].value;
  picker.change();
  assert.equal(field.value, 'Hi @[Blue Elm] ');
  assert.equal(field.event, 'input');
  assert.equal(field.focused, true);
}
