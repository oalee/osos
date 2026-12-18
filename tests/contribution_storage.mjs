// No real browser storage, addresses or credentials.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

function storage() {
  const values = new Map(), writes = [];
  return {
    writes, getItem: key => values.get(key),
    setItem(key, value) { writes.push(key); values.set(key, value); },
    removeItem(key) { values.delete(key); }
  };
}
const localStorage = storage();
const fields = {};
const document = { querySelector(selector) {
  return fields[selector] ??= { value: "", addEventListener(event, callback) { this[event] = callback; } };
}};
vm.runInNewContext(readFileSync('shell/receipt.js', 'utf8'), { localStorage, document });
fields['#code'].value = 'K7QD-2MXP-9RTA';
fields['#code'].input();
fields['#lookup'].submit();
assert.deepEqual(localStorage.writes, []);
fields['#remember'].checked = true;
fields['#remember'].change();
assert.equal(localStorage.getItem('osos.receipt'), fields['#code'].value);
fields['#remember'].checked = false;
fields['#remember'].change();
assert.equal(localStorage.getItem('osos.receipt'), undefined);

const pens = storage();
const module = { localStorage: pens };
const source = readFileSync('explorer/src/pen.ts', 'utf8').replaceAll('export function ', 'function ').replace('value: string', 'value');
vm.runInNewContext(source, module);
module.usePen('first');
assert.equal(module.pen(), 'first');
assert.deepEqual(pens.writes, []);
module.usePen('second', true);
assert.equal(pens.getItem('osos.pen'), 'second');
const another = { localStorage: pens };
vm.runInNewContext(source, another);
assert.equal(another.pen(), 'second');
