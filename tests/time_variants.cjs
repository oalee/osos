// Exercise all three clients with the same records, keys and pointer events.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const {fixture, boxes} = require('./time_view.cjs');
const data = JSON.parse(fs.readFileSync(0,'utf8'));
const byId = new Map(data.nodes.map(n => [n.id,n]));

for (const design of ['lanes', 'tree', 'metro']) {
  for (const width of [296,351,650,1034,1202, ...(design === "tree" ? [375,1366] : [])]) {
    const load = hash => fixture(data,width,hash,0,design);
    const f = load('');
    const {$, buttons, key, select, pointer, flush, slider, location} = f;
    const tools = $('.tv-tools').children.filter(e => e.tag === 'button');
    const click = i => tools[i].fire('click');
    const current = () => buttons().filter(b => b.attributes['aria-current'] === 'true');
    const paths = () => $('.tv-routes').children;
    const connections = () => $('.tv-edges').children.filter(p => p.attributes.class.startsWith('tv-e '));
    if (design !== 'lanes') {
      const before = paths().map(path => path.attributes.stroke);
      f.window.flipTheme();
      assert.notDeepEqual(paths().map(path => path.attributes.stroke), before);
      f.window.flipTheme();
      assert.deepEqual(paths().map(path => path.attributes.stroke), before);
    }
    const pos = () => parseFloat(slider.style.left);
    const span = () => parseFloat(slider.style.width);
    function check() {
      boxes(f,width);
      const n = current()[0]?.dataset.id;
      const links = data.links.filter(l => l.f === n || l.t === n);
      assert.ok(current().length <= 1);
      const related = buttons().filter(b => b.classes.has('rel'));
      for (const b of related) assert.ok(links.some(l => [l.f,l.t].includes(b.dataset.id)));
      assert.equal(connections().length,related.length);
      for (const p of connections()) assert.ok(links.some(l => p.attributes.class.includes('tv-e-'+l.k)));
      for (const p of [...paths(), ...connections()]) assert.doesNotMatch(p.attributes.d,/NaN|undefined|Infinity/);
    }
    check();
    assert.equal(buttons().length,6);
    assert.equal(connections().length,1);
    assert.equal(buttons()[0].dataset.id,data.nodes[0].id);
    assert.equal(buttons().at(-1).dataset.id,data.nodes.at(-1).id);
    if (design !== 'lanes') {
      assert.equal(new Set(paths().map(p => p.attributes.stroke)).size,data.lanes.length);
      for (const p of paths()) assert.match(p.attributes.d,design === 'tree' ? /C/ : /H.*l/);
    }
    const control = load('');
    control.key('+');
    const startValue = Number(control.slider.attributes['aria-valuenow']);
    control.key('ArrowUp',control.slider);
    assert.ok(Number(control.slider.attributes['aria-valuenow']) > startValue);
    control.key('ArrowDown',control.slider);
    assert.equal(Number(control.slider.attributes['aria-valuenow']),startValue);
    assert.equal(control.slider.attributes['aria-valuetext'],control.$('.tv-range').textContent);
    for (const b of buttons()) {
      const n = byId.get(b.dataset.id);
      assert.ok(b.attributes['aria-label'].includes(n.n) && b.attributes['aria-label'].includes(n.w));
    }
    key('Enter');
    assert.equal(f.document.activeElement,$('#tv-selected'));
    assert.equal(span(),100,'same date in two subjects should stay in context');
    assert.equal(buttons().length,2);
    assert.ok(!$('.tv-card').hidden);
    key('Escape');
    assert.ok(buttons().includes(f.document.activeElement));
    pointer('down',160); pointer('move',130); pointer('up',130); flush();
    assert.ok(pos()>0 && span()<100, 'drag from the overview');
    click(4);
    // Both directions work immediately, before the reader has zoomed.
    click(0); assert.equal(pos(),0); assert.equal(span(),50);
    click(4); key('ArrowRight'); assert.equal(pos(),50); assert.equal(span(),50);
    click(4); click(3); assert.equal(span(),50);
    const before = pos();
    key('ArrowRight'); assert.ok(pos()>before);
    key('ArrowLeft'); assert.equal(pos(),before);
    key('+'); assert.equal(span(),25);
    click(2); assert.equal(span(),50);
    key('-'); assert.equal(span(),100);
    pointer('down',100); pointer('down',200,2); pointer('move',270,2);
    pointer('up',270,2); pointer('up',100); flush();
    assert.ok(span()<60);
    const start = pos();
    pointer('down',160); pointer('move',130); pointer('up',130); flush();
    assert.ok(pos()>start);
    check();
    click(4);
    pointer('down',width*.75,3,$('.tv-scrub')); pointer('up',width*.75,3,$('.tv-scrub')); flush();
    assert.equal(span(),50);
    assert.equal(pos(),50);
    click(4);
    for (const lane of data.lanes) {
      select(lane.id);
      const line = data.nodes.filter(n => n.lane === lane.id);
      assert.ok(buttons().length && buttons().every(b => byId.get(b.dataset.id).lane === lane.id));
      assert.equal(paths().length,design === 'lanes' ? 0 : 1);
      check();
      $('.tv-last').fire('click');
      assert.equal(current()[0].dataset.id,line.at(-1).id);
      check();
      key('Home');
      assert.equal(current()[0].dataset.id,line[0].id);
      key('End');
      assert.equal(current()[0].dataset.id,line.at(-1).id);
      $('.tv-place').fire('click');
      assert.equal($('#tv-selected').textContent,line.at(-1).n);
      key('Escape');
      assert.equal($('.tv-card').hidden,true);
      $('.tv-first').fire('click');
      assert.equal(current()[0].dataset.id,line[0].id);
      click(3);
      assert.equal(current()[0].dataset.id,line[0].id,'zoom retains the earliest record');
      click(4);
    }
    select('');
    for (const n of data.nodes) {
      location.hash = '#at='+n.id;
      f.window.fire('hashchange');
      check();
      assert.equal(current()[0]?.dataset.id,n.id,design+' '+width+' '+n.id);
      assert.ok(!$('.tv-card').hidden && $('.tv-place').textContent.includes(n.w));
      const sweep = design === 'tree' && [375,1366].includes(width);
      for (let i=0; sweep ? !tools[3].disabled : i<4; i++) {
        assert.ok(i < 32, 'zoom limit unreachable');
        key('+');
        check();
        assert.equal(current()[0]?.dataset.id,n.id,design+' '+width+' zoom '+n.id);
      }
    }
    location.hash = '#subject=earth&at=wegener';
    f.window.fire('hashchange');
    check();
    assert.equal(connections().length,1);
    const restored = load(location.hash);
    assert.equal(restored.$('.tv-subject').value,'earth');
    assert.ok(Math.abs(parseFloat(restored.slider.style.width) - span()) < .0001);
  }
}
