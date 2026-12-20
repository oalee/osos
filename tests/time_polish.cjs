// Run from test_time_variants.py with the English build and both real clients.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const {fixture, boxes} = require('./time_view.cjs');
const data = JSON.parse(fs.readFileSync(0, 'utf8'));
const newest = data.lanes.map(l => data.nodes.findLast(n => n.lane === l.id).id).sort();

function checkTrace(f, node) {
  const links = data.links.filter(l => l.f === node.id || l.t === node.id);
  if (!links.length) return;
  const path = f.$('.tv-edges').children;
  assert.equal(path.length, links.length, node.id);
  const related = links.map(l => l.f === node.id ? l.t : l.f).sort();
  assert.deepEqual(f.buttons().filter(b => b.classes.has('rel')).map(b => b.dataset.id).sort(), related);
  const names = f.buttons().map(b => {
    const x = parseFloat(b.style.left), y = parseFloat(b.style.top);
    return {left:x + (b.className.includes('after') ? 32 : 0),
      right:x + parseFloat(b.style.width) - (b.className.includes('before') ? 32 : 0),
      top:y, bottom:y+44, id:b.dataset.id};
  });
  // Every orthogonal segment must stay outside the entire nameplate,
  // including wrapped text, even when several dates share the same x.
  for (const p of path) {
    const [x,y,t,via,k,x2,y2] = p.attributes.d.match(/-?[.\d]+/g).map(Number);
    const points = [[x,y],[x,t],[via,t],[via,k],[x2,k],[x2,y2]];
    for (let i=1; i<points.length; i++) {
      const [a,b] = points[i-1], [c,d] = points[i];
      for (const r of names)
        assert.ok(Math.max(a,c)<=r.left || Math.min(a,c)>=r.right ||
          Math.max(b,d)<=r.top || Math.min(b,d)>=r.bottom, node.id+' crosses '+r.id);
    }
  }
}

function touches(f) {
  const {stage,slider,flush,$} = f;
  const ruler = $('.tv-scrub');
  const touch = (el, kind, x, y, id=1) => el.fire('pointer'+kind,
    {pointerType:'touch',pointerId:id,clientX:x,clientY:y});
  for (const el of [stage,ruler]) {
    touch(el,'down',155,30);
    touch(el,'move',165,65);
    touch(el,'move',195,70);
    touch(el,'cancel',195,70);
    flush();
    assert.equal(slider.style.width,'100%','scroll never moves the map');
  }
  touch(ruler,'down',120,12);
  touch(ruler,'up',120,12);
  assert.equal(slider.style.width,'50%','tap after cancellation');
  const before = slider.style.left;
  touch(stage,'down',120,60);
  touch(stage,'move',125,61);
  flush();
  assert.equal(slider.style.left,before,'tap tolerance');
  touch(stage,'down',205,60,2);
  touch(stage,'move',260,60,2);
  touch(stage,'up',260,60,2);
  flush();
  assert.ok(parseFloat(slider.style.width)<50);
  const rebased = slider.style.left;
  touch(stage,'move',125,61);
  flush();
  assert.ok(Math.abs(parseFloat(slider.style.left)-parseFloat(rebased))<.001,'pinch handoff');
  touch(stage,'move',90,61);
  touch(stage,'up',90,61);
  flush();
  assert.notEqual(slider.style.left,rebased);
  f.tap(f.buttons()[0]);
  assert.ok($('.tv-card').hidden,'no accidental selection after a drag');
}

for (const design of ['lanes','tree','metro']) {
  for (const width of [296,351,1034]) {
    const f = fixture(data,width,'',0,design);
    const {$,buttons,window,location} = f;
    const marks = $('.tv-marks').dots;
    // Metro paints the fill and outline at the same coordinate.
    const distinct = marks.filter(([x,y],i) => !i || marks[i-1][0]!==x || marks[i-1][1]!==y);
    assert.ok(distinct.length>=6 && distinct.length<data.nodes.length * .8);
    for (const [i,[x,y]] of distinct.entries()) {
      for (const [a,b] of distinct.slice(i+1)) assert.ok(Math.hypot(x-a,y-b)>=10);
      for (const button of buttons()) {
        const a = parseFloat(button.style.left), b = parseFloat(button.style.top);
        assert.ok(x<a || x>a+parseFloat(button.style.width) || y<b || y>b+44);
      }
    }
    const ids = () => buttons().map(b => b.dataset.id).sort();
    $('.tv-last').fire('click');
    assert.deepEqual(ids(),newest);
    assert.equal($('#tv-help').textContent,data.words.latest_help);
    boxes(f,width);
    $('.tv-tools').children.at(-1).fire('click');
    assert.equal(f.slider.style.width,'100%');
    if (width===351) touches(f);
    const open = id => {
      location.hash='#at='+id;
      window.fire('hashchange');
    };
    for (const n of data.nodes) {
      open(n.id);
      boxes(f,width);
      checkTrace(f,n);
      f.key('Escape');
      boxes(f,width);
      assert.equal(f.document.activeElement.dataset.id,n.id);
      if (n.id !== 'biruni') assert.ok(!$('.tv-edges').children.some(p => p.attributes.class.startsWith('tv-e ')));
    }
    open('copernicus');
    const steps = () => $('.tv-card').querySelector('.tv-cbody').querySelector('.tv-follow').children;
    assert.equal(steps()[0].children[0].textContent,data.words.forward);
    assert.ok(steps().at(-1).children.some(e => e.textContent.includes(data.words.disputed)));
    for (const name of ['Kepler','Newton','Einstein']) {
      const next = steps()[0].children.find(b => b.textContent.startsWith(name+' · '));
      next.fire('click');
      assert.equal($('#tv-selected').textContent,name);
      checkTrace(f, data.nodes.find(n => n.n===name));
    }
  }
}
