// Exercise the actual timeline script without sockets, a profile, or a browser.
// The browser suite separately checks real fonts, Tab order and CSS hit boxes.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source = fs.readFileSync(__dirname + '/../shell/timeview.js', 'utf8');
const routes = fs.readFileSync(__dirname + '/../shell/time-explorer.js', 'utf8');
const input = require.main === module ? JSON.parse(fs.readFileSync(0, 'utf8')) : {};

function fixture(data, width, hash = '', stress = 0, design = 'lanes') {
  const selector = new Map(), frames = new Map(), timers = new Map();
  let count = 0;
  class Element {
    constructor(tag) {
      this.tag = tag;
      this.children = [];
      this.attributes = {};
      this.style = {setProperty(k,v){ this[k] = v; }};
      this.dataset = {};
      this.events = {};
      this.capture = new Set();
      this.classes = new Set();
      this.classList = {
        toggle: (k,v) => v ? this.classes.add(k) : this.classes.delete(k),
        add: k => this.classes.add(k),
        remove: k => this.classes.delete(k),
      };
      this.clientWidth = width;
    }
    set id(v) { selector.set('#' + v, this); }
    setAttribute(k,v) { this.attributes[k] = v; }
    append(...elements) { this.children.push(...elements); }
    prepend(node) { this.children.unshift(node); }
    replaceChildren(...elements) { this.children = elements; }
    contains(node) { return this.children.includes(node); }
    closest(sel) { return sel === '.' + this.className?.split(' ')[0] || this.tag === sel ? this : null; }
    querySelector(sel) {
      if (sel === 'canvas') return this.surface ??= new Element('canvas');
      if (sel === 'h4, h3') return {textContent: 'Heading', replaceWith: (h, byline) => {
        this.append(h, byline);
        byline.after = el => this.append(el);
      }};
      return this.children.find(e => e.className === sel.slice(1));
    }
    scrollIntoView() {}
    focus() { document.activeElement = this; }
    setPointerCapture(id) { this.capture.add(id); }
    hasPointerCapture(id) { return this.capture.has(id); }
    getBoundingClientRect() { return {left:0}; }
    addEventListener(type, fn) { this.events[type] = fn; }
    fire(type, extra = {}) { this.events[type]({type, target:this, button:0, preventDefault(){}, ...extra}); }
    getContext() {
      this.bars = [];
      this.dots = [];
      const bars = this.bars, dots = this.dots;
      return {
        beginPath() {}, arc(x,y) { dots.push([x,y]); }, fill() {},
        fillRect(...args) { bars.push(args); },
        measureText(t) {
          const key = this.font.split('px')[0] + ':' + t;
          return {width:input.metrics?.[key] ?? t.length * 8};
        },
      };
    }
  }
  for (const name of ['#list','#tv','#tv-data','.tv-stage','.tv-plot','.tv-axis','.tv-lanes','.tv-canvas',
    '.tv-edges','.tv-card','.tv-scrub','.tv-win','.tv-linear','.tv-tabs','.tv-subject','.tv-routes','.tv-pin','.tv-first','.tv-last','.tv-place',
    '.tv-range','.tv-marks','.tv-wheel','#tv-help','.tv-tools','.tv-empty']) selector.set(name,new Element('div'));
  const $ = sel => selector.get(sel);
  $('#tv').dataset.design = design;
  $('#tv-data').textContent = JSON.stringify(data);
  const tabs = $('.tv-tabs');
  for (const view of ['time','list']) {
    const b = new Element('button');
    b.dataset.view = view;
    tabs.append(b);
  }
  const document = {
    addEventListener(){}, querySelectorAll:() => [], querySelector:$,
    getElementById: id => id.startsWith('m-') && !stress ? new Element('li') : $('#' + id),
    createElement: tag => new Element(tag), createElementNS: (_,tag) => new Element(tag),
    createDocumentFragment: () => new Element('fragment'), fonts: {ready:{then(){}}},
  };
  const location = {hash, search:stress ? '?stress=' + stress : '', pathname:'/'};
  const window = new Element('window');
  let dark = false;
  window.MutationObserver = class {
    constructor(callback) { this.callback = callback; }
    observe(target, options) {
      assert.deepEqual([...options.attributeFilter], ['data-theme']);
      window.flipTheme = () => { dark = !dark; this.callback(); };
    }
  };
  const history = {replaceState(a,b,url){ location.hash = new URL(url,'https://fixture.invalid').hash; }};
  const context = {
    window, MutationObserver:window.MutationObserver, history, document, location, URLSearchParams, matchMedia: () => ({matches:true}),
    getComputedStyle: el => ({position:el.style?.position, fontFamily:'sans',getPropertyValue: key => key.startsWith('--route-') ? (dark ? '#eee00' : '#22200') + key.slice(-1) : '#fff'}),
    requestAnimationFrame: fn => { frames.set(++count,fn); return count; },
    setTimeout: fn => { timers.set(++count,fn); return count; }, clearTimeout: id => timers.delete(id),
  };
  vm.runInNewContext(routes,context);
  vm.runInNewContext(source,context);
  function flush() {
    for (const queue of [frames,timers]) {
      for (const fn of queue.values()) fn();
      queue.clear();
    }
  }
  const stage = $('.tv-stage'), canvas = $('.tv-canvas'), slider = $('.tv-win');
  const buttons = () => canvas.children;
  const key = (key,target=stage) => $('#tv').fire('keydown',{key,target});
  const select = id => {
    $('.tv-subject').value = id;
    $('.tv-subject').fire('change');
  };
  const tap = target => canvas.fire('click',{target,detail:1});
  const pointer = (type,x,id=1,el=stage) => el.fire('pointer'+type,{clientX:x,clientY:100,pointerId:id});
  return {$, location, window, document, stage, canvas, slider, buttons, key, select, tap, pointer, flush};
}

function boxes(f,width) {
  const rects = f.buttons().map(b => {
    const x = parseFloat(b.style.left), y = parseFloat(b.style.top), w = parseFloat(b.style.width);
    assert.ok(x >= 0 && x + w <= width + .01, 'clipped ' + b.dataset.id);
    assert.ok(w >= 44 && y >= 32, 'small hit area ' + b.dataset.id);
    return [x,y,x+w,y+44,b.dataset.id];
  });
  for (const [i,[x,y,r,b,n]] of rects.entries()) {
    for (const [a,t,c,d,m] of rects.slice(i+1))
      assert.ok(x>=c || a>=r || y>=d || t>=b, n+' overlaps '+m);
  }
  const axis = f.$('.tv-axis').children[0].children.filter(e => e.className === 'tv-year');
  let edge = 0;
  for (const tick of axis) {
    const x = parseFloat(tick.style.left);
    assert.ok(x >= edge && (edge = x + parseFloat(tick.style.width)) <= width + .01,'axis collision');
  }
  assert.ok(axis.length);
}
function exercise(data,width) {
  const dates = fixture(data,width,'#list');
  const tabs = dates.$('.tv-tabs');
  assert.equal(dates.$('#tv').hidden,true);
  assert.equal(tabs.children[1].attributes['aria-pressed'],'true');
  assert.equal(dates.location.hash,'#list');
  tabs.fire('click',{target:tabs.children[0]});
  assert.equal(dates.$('#tv').hidden,false);
  assert.equal(dates.$('#list').hidden,true);
  dates.location.hash = '#m-' + data.nodes[0].id;
  dates.window.fire('hashchange');
  assert.equal(dates.$('#list').hidden,false);
  assert.equal(dates.$('#tv').hidden,true);
  assert.equal(dates.location.hash,'#m-' + data.nodes[0].id);
  tabs.fire('click',{target:tabs.children[0]});
  assert.equal(dates.location.hash,'');
  dates.location.hash='#list';
  dates.window.fire('hashchange');
  assert.equal(dates.$('#tv').hidden,true);
  assert.equal(tabs.children[0].attributes['aria-pressed'],'false');
  const f = fixture(data,width);
  const {$, buttons, key, location, document, stage, slider, pointer, flush, select} = f;
  assert.equal($('.tv-subject').value, '');
  assert.equal($('.tv-edges').children.length,1);
  assert.equal(buttons().filter(b => b.attributes['aria-current']).length,1);
  assert.equal(buttons().filter(b => b.classes.has('rel')).length,1);
  assert.equal(buttons().length, 6);
  assert.equal(buttons().at(-1).dataset.id, data.nodes.at(-1).id);
  assert.equal(buttons()[0].dataset.id, data.nodes[0].id);
  assert.ok($('.tv-marks').dots.length && $('.tv-marks').dots.length + buttons().length < data.nodes.length);
  assert.equal($('#tv-help').textContent, data.words.instruction);
  stage.fire('wheel',{clientX:80,deltaY:-90,deltaX:0});
  assert.equal($('.tv-wheel').hidden, false);
  flush();
  assert.equal(slider.style.width, '100%');
  assert.equal($('.tv-wheel').hidden, true);
  boxes(f,width);
  buttons()[0].focus();
  key('ArrowRight', document.activeElement);
  assert.equal(document.activeElement.dataset.id,data.nodes.filter(n => n.lane === data.nodes[0].lane)[1].id);
  f.tap(document.activeElement);
  assert.equal($('.tv-card').hidden,false);
  if (width === 375) {
    const sheet = $('.tv-card');
    sheet.style.position = 'fixed';
    const bar = sheet.children[0];
    for (const end of ['pointercancel', 'pointerup']) {
      bar.fire('pointerdown', {pointerId:1, clientY:300});
      bar.fire('pointermove', {pointerId:1, clientY:380});
      assert.equal(sheet.style.translate, '0 80px');
      bar.fire(end, {pointerId:1, clientY:380});
      assert.equal(sheet.style.translate, '');
      assert.equal(sheet.hidden, end === 'pointerup');
    }
    sheet.style.position = '';
    f.tap(document.activeElement);
  }
  key('Escape');
  assert.equal($('.tv-card').hidden,true);
  assert.ok(document.activeElement.dataset.id);
  // Opening close neighbours can zoom to their dates. Count each subject at full span.
  $('.tv-tools').children.at(-1).fire('click');
  assert.equal(slider.style.width, '100%');
  for (const l of data.lanes) {
    select(l.id);
    boxes(f,width);
    assert.ok(buttons().length);
    assert.ok($('.tv-marks').dots.length + buttons().length <= data.nodes.filter(n => n.lane === l.id).length);
    assert.ok(buttons().every(b => data.nodes.find(n => n.id===b.dataset.id).lane === l.id));
  }
  select('earth');
  key('+');
  key('ArrowRight',slider);
  assert.equal(slider.style.left,'37.5%');
  const restored = fixture(data,width,location.hash);
  assert.equal(restored.location.hash, location.hash);
  assert.equal(restored.slider.style.left,slider.style.left);
  assert.deepEqual(restored.buttons().map(b=>b.dataset.id),buttons().map(b=>b.dataset.id));
  select('');
  $('.tv-tools').children.at(-1).fire('click');
  stage.fire('focusin');
  const at = .3;
  stage.fire('wheel',{clientX:16+at*(width-32),deltaY:-90,deltaX:0});
  flush();
  const pos = () => parseFloat(slider.style.left)/100, span = () => parseFloat(slider.style.width)/100;
  assert.ok(span()<1 && Math.abs(pos()+at*span()-at)<.00001);
  const before = pos();
  pointer('down',180); pointer('move',145); pointer('up',145); flush();
  assert.ok(pos()>before);
  pointer('down',110);pointer('down',190,2);pointer('move',245,2);pointer('up',245,2);pointer('up',110);flush();
  assert.ok(span()<.6);
  const r = $('.tv-scrub');
  pointer('down',width*.3,3,r);pointer('move',width*.7,3,r);pointer('up',width*.7,3,r);flush();
  assert.ok(Math.abs(pos()+span()/2-.7)<.00001);
  for (let i=0;i<6;i++) {
    key('+');
    key('Home',slider);
    for(let j=0;j<12;j++) { boxes(f,width); key('ArrowRight',slider); }
  }
  key('End',slider);
  assert.ok(Math.abs(pos()+span()-1)<.00001);
  const chosen = fixture(data,width,'#at=wegener');
  boxes(chosen,width);
  assert.ok(chosen.$('.tv-edges').children.some(e=>e.attributes.class.includes('tv-e-accepted_later')));
  assert.ok(chosen.buttons().some(e=>e.classes.has('rel')));
  assert.ok(!chosen.$('.tv-card').hidden);
  assert.ok(fixture(data,width,'#v=list').$('#tv').hidden);
  assert.equal(fixture(data,width,'#subject=unknown&z=NaN&at=unknown').location.hash, '');
  for (const n of data.nodes) {
    location.hash = '#at='+n.id;
    f.window.fire('hashchange');
    boxes(f,width);
    assert.ok(buttons().some(b => b.dataset.id === n.id && b.attributes['aria-pressed'] === 'true'), n.id);
    const connections = data.links.filter(l => l.f === n.id || l.t === n.id);
    for (const el of $('.tv-edges').children)
      assert.ok(connections.some(c => el.attributes.class.includes('tv-e-'+c.k)));
    for (const b of buttons().filter(b => b.classes.has('rel')))
      assert.ok(connections.some(l => l.f === b.dataset.id || l.t === b.dataset.id));
  }
  select('matter');
  for (let i=0; i<5; i++) {
    key('+');
    assert.ok(buttons().length, 'empty button zoom');
  }
  $('.tv-tools').children.at(-1).fire('click');
  const firstView = buttons().map(b=>b.dataset.id);
  select('');
  const landmarks = new Set(buttons().map(b=>b.dataset.id));
  assert.ok(landmarks.size >= firstView.length);
  key('+');
  key('End');
  assert.ok(buttons().some(b => !landmarks.has(b.dataset.id)), 'zoom must reveal new moments');
  const earth = fixture(data,width,'#subject=earth&at=wegener');
  boxes(earth,width);
  assert.ok(earth.buttons().some(b => b.classes.has('rel')));
  const stress = fixture(data,width,'',4000);
  stress.stage.fire('focusin');
  stress.key('+');
  const startPos = stress.slider.style.left;
  stress.pointer('down',150);
  for (let dx=0;dx<100;dx+=5) {
    stress.pointer('move',150-dx);
    stress.flush();
    boxes(stress,width);
  }
  stress.pointer('up',50);
  assert.notEqual(stress.slider.style.left,startPos);
  let largest=0;
  const start = performance.now();
  for(let i=0;i<100;i++) {
    stress.stage.fire('wheel',{clientX:width*.65,deltaX:0,deltaY:i%40<20 ? -38 : 38});
    stress.flush();
    boxes(stress,width);
    largest=Math.max(largest,stress.buttons().length);
  }
  const elapsed = performance.now() - start;
  console.log(data.lang,width,'4000 moments, 100 simulated frames',Math.round(elapsed)+'ms, peak buttons',largest);
  assert.ok(largest < 100 && elapsed < 1600);
}
module.exports = {fixture, boxes};
if (require.main === module && !input.shot) {
  for (const width of [296,351,366,375,650,1034,1200,1366])
    exercise(input.data,width);
}
