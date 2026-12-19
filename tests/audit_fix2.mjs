import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { forYou } from '../editor/src/inbox.mjs';

function el(tag, attrs, ...children) {
  return {tag, ...attrs, children, append(...kids) { this.children.push(...kids); },
    replaceChildren(...kids) { this.children = kids; },
    setAttribute(k,v) { this[k] = v; }, showModal() { this.open = true; }};
}
globalThis.document = {body:el('body')};
const outcome = {kind:'change', number:1, state:'partial', at:Date.now()/1000, read:true};
const view = {waiting:[], yours:[outcome], errors:[]};
const app = forYou({api:async () => view, el, count:n=>assert.equal(n,0)});
await app.load(true);
const [,tabs,list] = document.body.children[0].children;
assert.equal(tabs.children[1]['aria-pressed'], true);
assert.match(list.children[1].children[0], /Accepted in part/);

const main = readFileSync(new URL('../editor/src/main.js', import.meta.url), 'utf8');
const code = main.slice(main.indexOf("    if (location.hash.startsWith('#copy=')"),
  main.indexOf("    if (location.hash.startsWith('#review=')"));
const grant = {slug:'birds', copy:'Copy by Maple', doc:'text.md'};
const location = {hash:'#copy=birds', search:'?lang=en&update=1'};
const S = {me:{features:{copy_updates:true}}};
const openFile = async id => { S.id = id; location.search = '?do=copy'; };
const updateMyCopy = () => 'preview', isCopy = () => true, slug = grant.slug;
const start = eval('(async () => {' + code + '})');
assert.equal(await start(), 'preview');
assert.equal(S.id, 'Copy by Maple/text.md');
location.search = '?update=1';
S.me.features.copy_updates = false;
assert.equal(await start(), undefined);
