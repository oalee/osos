// Test every selected record, both layouts and the real control handlers offline.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const {network, layout} = require('../shell/time-explorer.js');
const source = fs.readFileSync(__dirname + '/../shell/time-explorer.js', 'utf8');
const json = fs.readFileSync(0,'utf8');
const graph = network(JSON.parse(json));

function geometry(metro, width) {
  const view = (node, z) => layout(graph, metro, node, null, z, width, text => text.length * 9);
  for (const n of graph.nodes) {
    for (const zoom of [1,2,4,8,16]) {
      const {labels, height, paths} = view(n, zoom);
      assert.ok(labels.some(b => b.n === n), 'missing selection ' + n.id);
      for (const [i,b] of labels.entries()) {
        assert.ok(b.a >= 0 && b.w >= 44 && b.a + b.w <= width);
        assert.ok(b.y >= 24 && b.y + 44 <= height);
        for (const c of labels.slice(i+1)) {
          assert.ok(Math.abs(c.y - b.y) >= 44 || b.a >= c.a + c.w || c.a >= b.a + b.w,
            b.n.id + ' overlaps ' + c.n.id);
        }
      }
      assert.equal(paths.filter(p => p.cls === 'tx-route').length, graph.lanes.length);
      assert.ok(paths.every(p => !/NaN|undefined|Infinity/.test(p.path)));
    }
  }
  const first = graph.nodes[0];
  const wide = view(first, 1).paths;
  if (metro) {
    const transfers = graph.edges.filter(edge => edge.a.field !== edge.b.field);
    assert.ok(transfers.length);
    assert.equal(wide.filter(p => p.cls === 'tx-transfer').length, transfers.length);
    assert.equal(new Set(wide.filter(p => p.cls === 'tx-route').map(p => p.ink)).size, graph.lanes.length);
  } else {
    const branches = paths => paths.filter(p => p.cls.includes('tx-branch')).length;
    assert.ok(branches(wide) > 0);
    assert.ok(branches(view(first, 2).paths) > branches(wide));
    assert.equal(branches(view(first, 2).paths), graph.edges.length);
  }
}

function controls(metro) {
  class Element {
    constructor() {
      this.children = [];
      this.style = {};
      this.dataset = {};
      this.events = {};
      this.clientWidth = 370;
      this.classList = {contains: k => metro && k === 'tx-metro'};
    }
    appendChild(n) { this.children.push(n); }
    prepend(n) { this.children.unshift(n); }
    replaceChildren(...nodes) { this.children = nodes; }
    setAttribute(k,v) { this[k] = v; }
    getContext() { return {measureText: t => ({width:t.length*9})}; }
    contains() { return false; }
    closest() { return null; }
    addEventListener(k,f) { this.events[k] = f; }
    querySelector(s) { return get(s); }
  }
  const elements = new Map();
  function get(s) {
    if (!elements.has(s)) elements.set(s, new Element());
    return elements.get(s);
  }
  const document = new Element();
  document.createElement = document.createElementNS = () => new Element();
  document.getElementById = get;
  get('#tv-data').textContent = json;
  vm.runInNewContext(source,{document,window:new Element(),location:{hash:''},URLSearchParams,
    getComputedStyle: () => ({fontFamily:'sans'})});
  const slider = get('.tx-base input'), stops = get('.tx-stops'), plot = get('.tx-plot');
  const key = key => document.events.keydown({target:plot,key,preventDefault(){}});
  const click = k => get('[data-act="' + k + '"]').onclick();
  const i = slider.value;
  key('ArrowRight'); assert.equal(slider.value, i+1);
  click('prev'); assert.equal(slider.value, i);
  key('ArrowLeft'); assert.equal(slider.value, i-1);
  click('next'); assert.equal(slider.value, i);
  const tick = () => stops.children.filter(c => c.className === 'tx-year').map(c => c.textContent);
  const overview = tick();
  click('in'); assert.equal(plot.dataset.zoom, '2');
  assert.notDeepEqual(tick(), overview);
  key('+'); assert.equal(plot.dataset.zoom, '4');
  click('out'); key('-'); assert.deepEqual(tick(), overview);
  get('.tx-fields').children[1].onclick();
  assert.equal(slider.max, graph.lanes[0].nodes.length - 1);
  slider.value = 0; slider.oninput(); click('next');
  assert.ok(slider['aria-valuetext'].includes(graph.lanes[0].nodes[1].n));
  plot.events.pointerdown({button:0,clientX:240});
  plot.events.pointerup({clientX:196});
  assert.equal(slider.value, 2);
}

for (const metro of [false,true]) {
  for (const w of [296,372,650,1202]) geometry(metro,w);
  controls(metro);
}
