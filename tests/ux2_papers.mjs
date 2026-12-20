// Run the real version action against a private copy with a pending edit.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
const src = fs.readFileSync('editor/src/main.js', 'utf8');
const section = (start, end) => src.slice(src.indexOf(start), src.indexOf(end, src.indexOf(start)));
for (const live of [null, {ytext: 'Revised'}]) {
  const calls = [], notices = [];
  let click, dialog;
  const S = {id: 'My copy/paper.md', saved: 'Earlier', dirty: true, live};
  const context = {
    S, ui: s => s, isCopy: () => true, composer: spec => {dialog = spec;},
    $: () => ({addEventListener: (_, fn) => {click = fn;}}),
    status() {}, fmtShort: () => '', refreshCopyState() {}, clearTimeout, saveTimer: null,
    textForSave: () => 'Revised', getText: () => 'Revised', liveFlush: async () => true,
    toast: msg => notices.push(msg),
    api: async (path, data) => {
      calls.push({path, ...data});
      return data.named ? {commit: {subject: 'Version: First pass'}} : {version: 'next'};
    }
  };
  vm.runInNewContext(section('const savedWord =', 'function markSaved') +
    section('function showVersion(', '/** Show text that came') +
    section("$('#btn-version').addEventListener", '// ---- Ask the data'), context);
  click();
  assert.equal(dialog.title, 'Name this version');
  assert.match(dialog.hint, /automatically.*History.*without sending a proposal/);
  await dialog.submit('First pass');
  assert.deepEqual(calls.map(c => c.named), live ? [true] : [false, true]);
  assert.ok(calls.every(c => c.path === 'api/save' && c.id === S.id && c.text === 'Revised'));
  assert.equal(calls.at(-1).message, 'First pass');
  assert.match(notices.at(-1), /Nothing sent/);
}

// The initial form sends a proposal, while a requested revision keeps its round number.
for (const reply of [false, true]) {
  const button = vm.runInNewContext(section('const sendLabel =', 'const checked = isPlain()') + 'go', {
    heading: reply ? 'Send round 2' : 'Propose these changes', lang: 'en', reply,
    ui: s => s, el: (tag, attrs, label) => ({...attrs, label}),
  });
  assert.equal(button.type, 'submit');
  assert.equal(button.label, reply ? 'Send round 2' : 'Send proposal');
}
