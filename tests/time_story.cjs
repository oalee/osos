// Run the real story client on the server-rendered controls with no network or disk fixture.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const {fixture} = require('./time_view.cjs');
const source = fs.readFileSync(__dirname + '/../shell/time-story.js', 'utf8');
const input = JSON.parse(fs.readFileSync(0, 'utf8'));

function load(hash = '') {
  class Element {
    constructor([tag, classes = [], id, href, text, kids = []], parent) {
      this.tag = tag;
      this.tags = new Set([tag, '#' + id, ...classes.map(c => '.' + c)]);
      this.parent = parent;
      this.hash = href && href.slice(href.indexOf('#'));
      this.textContent = text;
      this.attributes = {};
      this.events = {};
      this.children = kids.map(t => new Element(t, this));
      this.classList = {
        add: k => this.tags.add('.' + k),
        toggle: (k, v) => v ? this.tags.add('.' + k) : this.tags.delete('.' + k),
      };
    }
    appendChild(n) {
      n.parent.children = n.parent.children.filter(c => c !== n);
      n.parent = this;
      this.children.push(n);
    }
    closest(s) { return s.split(', ').some(k => this.tags.has(k)) ? this : this.parent?.closest(s); }
    contains(n) { return !!n && (n === this || this.contains(n.parent)); }
    querySelectorAll(s) {
      if (s === '.ts-nav a') return this.querySelector('.ts-nav').querySelectorAll('a');
      if (s === '.ob-designs a[data-design]') return [design];
      return this.children.flatMap(n => [...(n.closest(s) === n ? [n] : []), ...n.querySelectorAll(s)]);
    }
    querySelector(s) { return this.querySelectorAll(s)[0]; }
    addEventListener(type, cb) { this.events[type] = cb; }
    setAttribute(k,v) { this.attributes[k] = v; }
    getAttribute(k) { return this.attributes[k]; }
    removeAttribute(k) { delete this.attributes[k]; }
    focus() { document.activeElement = this; }
    click() {
      if (this.events.click) this.events.click({preventDefault() {}});
      else this.followed = true;
    }
  }
  const document = new Element(['doc', [], null, null, '', [input.reader]]);
  const body = document.body = new Element(['body']);
  const window = new Element(['window']);
  const design = new Element(['a']);
  const location = {hash, pathname: '/', search: ''};
  const history = {replaceState(a,b,url){ location.hash = url.slice(url.indexOf('#')); }};
  vm.runInNewContext(source, {document, location, window, history, URLSearchParams});
  function key(key, target = body, mods = {}) {
    let used = false;
    document.events.keydown({key,target,preventDefault(){ used = true; }, ...mods});
    return used;
  }
  return {document, location, window, key, design};
}
const {document, location, window, key, design} = load('#at=unknown');
const $ = s => document.querySelector(s);
const all = s => document.querySelectorAll(s);
const current = (group, i) => {
  const article = all('.ts-story')[group];
  const step = article.querySelectorAll('.ts-step')[i];
  const stop = article.querySelectorAll('.ts-stop')[i];
  assert.deepEqual(all('.ts-nav a').filter(a => a.getAttribute('aria-current')), [all('.ts-nav a')[group]]);
  assert.equal($('#ts-title').textContent, article.querySelector('h2').textContent);
  assert.deepEqual(all('.ts-story').filter(n => !n.hidden), [article]);
  assert.deepEqual(article.querySelectorAll('.ts-step').filter(n => !n.hidden), [step]);
  assert.equal(stop.getAttribute('aria-current'), 'step');
  assert.equal(article.querySelectorAll('.ts-link').filter(n => n.tags.has('.ts-past')).length, i);
  assert.equal(step.querySelector('.ts-exit').hash, location.hash);
  assert.equal(design.hash, location.hash);
  assert.ok($('.ts-status').textContent.includes(step.querySelector('p').textContent));
  assert.equal($('.ts-prev').disabled, i === 0);
  assert.equal($('.ts-next').hidden, i === article.querySelectorAll('.ts-step').length - 1);
};
current(0,0);
const chart = $('.ts-map');
const touch = (type,x,y,primary=true) => chart.events['pointer'+type]({
  pointerType:'touch', pointerId:primary ? 1 : 2, isPrimary:primary, clientX:x, clientY:y,
});
touch('down',220,60);
touch('up',130,63);
all('.ts-stop')[3].events.click({detail:1});
current(0,1);
touch('down',140,12);
touch('up',90,110);
touch('down',200,20);
touch('cancel',150,25);
touch('up',100,20);
touch('down',200,20);
touch('down',150,20,false);
touch('up',100,20);
current(0,1);
touch('down',140,32);
touch('up',214,28);
current(0,0);
const menu = all('.ts-nav a');
for (const mobile of [false, true]) {
  if (mobile) $('.ts-toggle').click();
  menu[0].focus();
  for (const [k,i] of [['ArrowDown',1],['ArrowUp',0],['End',7],['Home',0]]) {
    assert.ok(key(k, document.activeElement));
    assert.equal(document.activeElement, menu[i]);
    current(0,0);
  }
  if (mobile) {
    key('Escape', document.activeElement);
    assert.equal(document.activeElement, $('.ts-toggle'));
  }
}
for (const [s, link] of all('.ts-nav a').entries()) {
  $('.ts-toggle').click();
  link.click();
  assert.equal($('.ts-toggle').getAttribute('aria-expanded'), 'false');
  assert.equal(document.activeElement, $('.ts-toggle'));
  const stops = all('.ts-story')[s].querySelectorAll('.ts-stop');
  key('ArrowLeft');
  current(s,0);
  for (let i = 0; i < stops.length; i++) {
    if (i) assert.ok(key('ArrowRight'));
    current(s,i);
    // Every exit restores a real record and a working map at both widths.
    for (const w of [351,1200]) {
      const map = fixture(input.map,w,location.hash);
      assert.equal(map.$('#tv-selected').textContent,
        input.map.nodes.find(n => n.id === location.hash.slice(4)).n);
      map.key('Escape');
      assert.equal(map.$('.tv-card').hidden,true);
    }
  }
  key('ArrowRight');
  current(s,stops.length-1);
  $('.ts-restart').click();
  current(s,0);
  $('.ts-next').focus();
  $('.ts-next').click();
  current(s,1);
  assert.equal(document.activeElement,$('.ts-next'));
  $('.ts-prev').click();
  current(s,0);
  stops[1].focus();
  stops[1].click();
  key('ArrowLeft',stops[1]);
  assert.equal(document.activeElement,stops[0]);
  current(s,0);
}
location.hash = '#subject=sky&at=kepler';
window.events.hashchange();
current(1,2);
assert.equal(load('#at=jenner').location.hash, '#at=jenner');
assert.equal(key('ArrowLeft',document.body,{ctrlKey:true}), false);
assert.equal(key('ArrowRight',$('details')), false);
assert.equal(key('ArrowLeft',design), false);
current(1,2);
$('.ts-toggle').click();
key('Escape');
assert.equal($('.ts-toggle').getAttribute('aria-expanded'), 'false');
key('End');
current(1,3);
key('Home');
current(1,0);
key('Escape');
assert.ok(all('.ts-story')[1].querySelector('.ts-exit').followed);
