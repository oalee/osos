// Exercise the shipped account control with a small, network-free DOM.
const assert = require('node:assert/strict');
const script = require('node:fs').readFileSync('shell/topbar.js', 'utf8');
class Element {
  constructor(tag) { this.tag = tag; this.children = []; this.events = {}; }
  setAttribute(k,v) { this[k] = v; }
  addEventListener(k,f) { this.events[k] = f; }
  get firstChild() { return this.children.at(0); }
  get lastChild() { return this.children.at(-1); }
  set textContent(value) { this.replaceChildren(Object.assign(new Element('#text'), {value})); }
  get textContent() { return this.tag === '#text' ? this.value : this.children.map(c => c.textContent).join(''); }
  appendChild(c) { c.parent = this; this.children.push(c); }
  replaceChildren(...kids) { this.children = []; kids.forEach(c => this.appendChild(c)); }
  append(s) { this.textContent += s; }
  prepend(c) { this.replaceChildren(c, ...this.children); }
  insert(offset, remove, child) {
    const siblings = this.parent.children;
    child.parent = this.parent;
    siblings.splice(siblings.indexOf(this) + offset, remove, child);
  }
  after(c) { this.insert(1,0,c); }
  before(c) { this.insert(0,0,c); }
  replaceWith(c) { this.insert(0,1,c); }
  focus() { document.activeElement = this; }
  querySelector() { return this.firstChild.firstChild; }
  querySelectorAll() { return this.firstChild.lastChild.children.filter(c => c.tag === 'a'); }
}
const document = {createElement: tag => new Element(tag), addEventListener() {}};
const window = {addEventListener() {}};
const bar = {insertBefore() {}}, versSheet = {}, location = {pathname:'/en/papers/'}, ROOT = '/en';
let state;
const fetch = async path => {
  assert.equal(path, '/api/me');
  return {ok:true, json:() => state};
};
const code = script.slice(script.indexOf('  function el('), script.indexOf('  var root =')) +
  script.slice(script.indexOf('  var accountLang'), script.indexOf('  if (NAV.contribute)'));
async function open(info) {
  state = info;
  const control = eval(code + '\naccount');
  await new Promise(resolve => setImmediate(resolve));
  return control;
}
(async () => {
  const guest = await open({signed_in:false, signup:'open'});
  assert.equal(guest.children.length, 2);
  assert.match(guest.lastChild.href, /signup.*next=%2Fen%2Fpapers%2F/);
  const owner = {signed_in:true, handle:'robin', display_name:'Blue Robin', test_account:true,
    dashboard:true, invitations:true, for_you:true, profile_ready:true, logout_csrf:'fixture'};
  for (const waiting of [0,5,null]) {
    const control = await open({...owner, waiting});
    const menu = control.firstChild, summary = menu.firstChild, links = menu.lastChild;
    assert.ok(summary.textContent.includes('Test account'));
    assert.equal(links.lastChild.action, '/account/logout/');
    assert.ok(links.textContent.includes('Invites'));
    assert.ok(links.textContent.includes('Dashboard'));
    assert.equal(links.textContent.includes('Count unavailable'), waiting === null);
    assert.equal(summary.textContent.includes('5'), waiting === 5);
    assert.ok(!summary.textContent.includes('0'));
    const key = key => control.events.keydown({key, preventDefault() {}});
    summary.focus();
    key('ArrowDown');
    assert.equal(document.activeElement.href, '/account/for-you/');
    key('ArrowDown');
    assert.equal(document.activeElement.href, '/en/people/robin/');
    key('Escape');
    assert.equal(document.activeElement, summary);
    assert.equal(menu.open, false);
  }
})().catch(err => { console.error(err); process.exitCode = 1; });
