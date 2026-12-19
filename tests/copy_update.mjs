import assert from 'node:assert/strict';
import fs from 'node:fs';
import { updateDialog, updateNotice } from '../editor/src/copy-update.mjs';

const words = JSON.parse(fs.readFileSync(new URL('../editor/writer.yml', import.meta.url)));
function el(tag, attrs, ...children) {
  const events = {};
  const element = {
    tag, children: children.flat(), ...attrs,
    append(...nodes) { this.children.push(...nodes); },
    addEventListener(name, fn) { events[name] = fn; },
    setAttribute(name, value) { this[name] = value; },
    querySelectorAll(name) {
      return this.children.flatMap(c => c && typeof c === 'object'
        ? [...(c.tag === name ? [c] : []), ...c.querySelectorAll(name)] : []);
    },
    click() { return this.disabled ? undefined : (this.onclick ?? events.click)(); },
    input(value) { this.value = value; events.input(); },
    focus() { this.focused = true; },
    close() { events.close(); },
    remove() { this.removed = true; }
  };
  return element;
}

for (const w of [words.en, words.fa]) {
  const clicked = [];
  const notice = updateNotice(el, w, {update: {changed: 3, both: 1}, undoUpdate: 'save'},
    () => clicked.push('preview'), save => clicked.push(save));
  notice.querySelectorAll('button').forEach(button => button.click());
  assert.deepEqual(clicked, ['preview', 'save']);
  const plan = {mine: [{n: 1, after: 'Kept'}], paper: [{n: 2, after: 'New'}], version: 3,
    both: [{n: 3, mine: 'من', paper: '<b>paper</b>'}, {n: 4, mine: 'B', paper: 'C'}]};
  for (const [label, expected] of [[w.takePaper, 'paper'], [w.keepMine, 'mine'], [w.combine, {text: 'final'}]]) {
    let saved;
    const dialog = updateDialog(el, w, plan, async choices => { saved = choices; }, String, 'Birds · Copy by Maple');
    const heading = dialog.querySelectorAll('h3')[0];
    assert.equal(heading.querySelectorAll('bdi')[0].children[0], 'Birds · Copy by Maple');
    assert.equal(dialog.querySelectorAll('p')[0].children[0], w.copyOnly);
    assert.equal(dialog.querySelectorAll('details').length, 2);
    assert.equal(dialog.querySelectorAll('b').length, 0);
    const buttons = dialog.querySelectorAll('button');
    const go = buttons.find(b => b.children[0] === w.finishUpdate);
    assert.ok(go.disabled);
    assert.equal(buttons.filter(b => b['aria-pressed'] === 'true').length, 0);
    buttons.find(b => b.children[0] === label).click();
    assert.ok(go.disabled);
    buttons.filter(b => b.children[0] === w.keepMine)[1].click();
    const [input] = dialog.querySelectorAll('textarea');
    if (label === w.combine) {
      assert.equal(input.hidden, false);
      assert.equal(input.value, 'من\n<b>paper</b>');
      input.input(' ');
      assert.ok(go.disabled);
      input.input('final');
    } else assert.ok(input.hidden);
    assert.equal(go.disabled, false);
    await go.click();
    assert.deepEqual(saved, [expected, 'mine']);
    assert.ok(dialog.removed);
  }
  const clean = updateDialog(el, w, {...plan, both: []}, async choices => assert.deepEqual(choices, []), String, 'Copy by Maple');
  const finish = clean.querySelectorAll('button').find(b => b.children[0] === w.finishUpdate);
  assert.equal(finish.disabled, false);
  await finish.click();
  assert.ok(clean.removed);
}
