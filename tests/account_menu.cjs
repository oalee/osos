// Exercise the shipped account control with a small, network-free DOM.
const assert = require('node:assert/strict');
const script = require('node:fs').readFileSync('shell/topbar.js', 'utf8').replaceAll('BrandNameEn', 'Example Press');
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
const window = {addEventListener(key, callback) { this[key] = callback; }};
const bar = {insertBefore() {}}, versSheet = {}, location = {pathname:'/en/papers/'}, ROOT = '/en';
let state, credits;
const edit = new Element('a'), live = new Element('div');
document.querySelector = selector => selector === '[data-profile-edit]' ? edit : live;
const fetch = async (path, options) => {
  if (path === '/edit/api/profile-credits?handle=robin') {
    assert.equal(options.cache, 'no-store');
    return {ok:true, json:() => ({credits})};
  }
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
  assert.equal(guest.lastChild['aria-label'], 'Join Example Press');
  assert.equal(guest.lastChild.firstChild.textContent, 'Join Example Press');
  assert.equal(guest.lastChild.lastChild.textContent, 'Join');
  const restricted = await open({signed_in:false, signup:'invite'});
  assert.equal(restricted.children.length, 1);
  assert.equal(restricted.firstChild.textContent, 'Sign in');
  const owner = {signed_in:true, handle:'robin', display_name:'Blue Robin', test_account:true,
    dashboard:true, invitations:true, for_you:true, profile_ready:true, logout_csrf:'fixture'};
  for (const waiting of [0,5,null]) {
    const control = await open({...owner, waiting});
    const menu = control.firstChild, summary = menu.firstChild, links = menu.lastChild;
    assert.ok(summary.textContent.includes('Test account'));
    assert.equal(links.lastChild.action, '/account/logout/');
    assert.ok(links.textContent.includes('Paper invitations'));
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
  for (const unread of [0, 3, 104, null]) {
    const control = await open({...owner, unread, waiting:2});
    const summary = control.firstChild.firstChild;
    assert.match(summary['aria-label'], /Notifications/);
    assert.equal(control.lastChild.role, 'status');
    assert.ok(control.lastChild.textContent.includes(unread === null ? 'Count unavailable' : unread + ' unread'));
    if (unread) assert.equal(summary.lastChild.textContent, unread > 99 ? '99+' : String(unread));
    summary.focus();
    control.events.keydown({key:'ArrowDown', preventDefault() {}});
    assert.equal(document.activeElement.href, '/account/notifications/');
  }
  location.pathname = '/en/people/robin/';
  credits = [{text:'Accepted passage', url:'/en/papers/river/', private:true},
    {text:'Reported an error', url:'/en/papers/river/#p-intro-1', private:false},
    {text:'Ignored', url:'//evil.invalid', private:false}];
  const features = {profile_credits:true};
  const page = await open({...owner, features, profile_ready:false});
  assert.equal(edit.hidden, false);
  assert.match(page.textContent, /Your credit/);
  assert.match(live.textContent, /Accepted passage/);
  assert.doesNotMatch(live.textContent, /Ignored/);
  state = {signed_in:false, features};
  window.pageshow({persisted:true});
  assert.ok(edit.hidden && live.hidden);
  await new Promise(resolve => setImmediate(resolve));
  assert.match(live.textContent, /Reported an error/);
  assert.doesNotMatch(live.textContent, /Accepted/);
  await open({...owner, handle:'somebody-else', features});
  assert.ok(edit.hidden);
  assert.doesNotMatch(live.textContent, /Accepted/);
  await open(owner);
  assert.equal(edit.hidden, false);
  assert.equal(live.hidden, true);

  const slot = new Element('p'), heading = new Element('h1'), article = new Element('main');
  article.appendChild(heading);
  const paper = '/en/papers/first/';
  const discussion = {signed_in:false, features:{discuss:[paper]}};
  location.pathname = '/en/questions/shade/';
  document.querySelector = s => s === '[data-member-discussion]' ? slot : null;
  await open({signed_in:false});
  assert.equal(slot.children.length, 0);
  await open(discussion);
  assert.equal(slot.firstChild.href, '/account/discuss/?on=%2Fen%2Fquestions%2Fshade%2F');
  document.querySelector = s => s === 'main h1' ? heading : null;
  const paragraph = [], menu = new Element('details');
  document.querySelectorAll = selector => {
    assert.equal(selector, '#reading p[id^="p-"]');
    return [{id:'p-intro-1', nextElementSibling:{
      matches:s => s === '.rp-note', querySelector:s => s === '.rp-options' ? menu : null,
      insertBefore(a, before) { assert.equal(before, menu); paragraph.push(a); }
    }}, {id:'p-results-2', after(action) {
      assert.equal(action.className, 'pb-jump');
      paragraph.push(action);
    }}];
  };
  location.pathname = '/en/projects/wlf/';
  await open(discussion);
  assert.equal(article.children.length, 1);
  location.pathname = paper;
  await open({signed_in:false, features:{discuss:[]}});
  assert.equal(paragraph.length, 0);
  await open(discussion);
  assert.equal(article.lastChild.firstChild.textContent, 'Discussion');
  assert.equal(paragraph.length, 2);
  assert.equal(paragraph[0].textContent, 'Discuss');
  assert.equal(paragraph[0].href, '/account/discuss/?on=%2Fen%2Fpapers%2Ffirst%2F&at=p-intro-1');
  assert.equal(paragraph[1]['aria-label'], 'Discuss paragraph 2');
  assert.ok(paragraph[1].href.endsWith('&at=p-results-2'));
})().catch(err => { console.error(err); process.exitCode = 1; });
