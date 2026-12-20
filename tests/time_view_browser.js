// Run against a fresh, fully rendered page. No site or editor requests.
async function reviewTimeMap(stress = false) {
  const $ = s => document.querySelector(s);
  const all = s => Array.from(document.querySelectorAll(s));
  const assert = (ok, name) => { if (!ok) throw Error(name); };
  const rect = e => e.getBoundingClientRect();
  const wait = ms => new Promise(resolve => setTimeout(resolve, ms));
  const frame = () => new Promise(resolve => requestAnimationFrame(resolve));
  const stage = $('.tv-stage'), plot = $('.tv-plot'), slider = $('.tv-win');
  const data = JSON.parse($('#tv-data').textContent);
  const zoom = () => 100 / parseFloat(slider.style.width);
  const left = () => parseFloat(slider.style.left) / 100;
  const whole = () => $('.tv-tool.wide').click();
  const pick = id => {
    const field = $('.tv-subject');
    field.value = id;
    field.dispatchEvent(new Event('change'));
  };
  const wheel = (modifiers = {}) => stage.dispatchEvent(new WheelEvent('wheel', {
    cancelable:true, bubbles:true, clientX:rect(plot).left + plot.clientWidth / 2,
    deltaY:-120, ...modifiers
  }));
  function click(x,y) {
    const event = new MouseEvent('click', {bubbles:true, clientX:rect(plot).left + x,
      clientY:rect(plot).top + y, detail:1});
    stage.dispatchEvent(event);
  }
  const canvas = $('.tv-marks');
  const pixels = () => canvas.getContext('2d').getImageData(0,0,canvas.width,canvas.height).data;
  const alpha = (image,x,y) => image[(y*canvas.width+x)*4+3];
  if (stress) {
    const image = pixels();
    for (const line of all('.tv-guide')) {
      const row = parseInt(line.style.top);
      let band = 0;
      for (let x=0; x<canvas.width; x++) if (alpha(image,x,row-4) && alpha(image,x,row+3)) band++;
      assert(band > 12, 'T2 density band');
    }
    for (let i=0; i<14; i++) wheel({ctrlKey:true});
    await frame();
    assert(zoom() > 128 && $('.tv-n'), 'T4 dense dates support finer zoom');
    return;
  }

  assert($('.tv-hint').textContent === data.words.instruction, 'T1 whole-time lead');
  assert(wheel() && !$('.tv-wheel').hidden && zoom() === 1, 'T3 page scroll and hint');
  await wait(2100);
  assert($('.tv-wheel').hidden && wheel() && $('.tv-wheel').hidden, 'T3 hint expires once');
  for (const key of ['ctrlKey','metaKey']) {
    assert(!wheel({[key]:true}), 'T3 modified wheel');
    await frame();
    assert(zoom() > 1, 'T3 modified zoom');
    whole();
  }
  stage.focus();
  assert(!wheel(), 'T3 keyboard focus');
  await frame();
  stage.dispatchEvent(new Event('pointerleave'));
  assert(wheel(), 'T3 pointer left');
  whole();

  const x = 16 + (plot.clientWidth - 32) * .36;
  click(x,12);
  click(x,12);
  assert(Math.abs(zoom()-2)<.001 && Math.abs(left()-.18)*plot.clientWidth < 1, 'T1 double gesture anchor');
  assert($('.tv-hint').textContent === data.words.dragging, 'T1 zoomed lead');
  assert(!wheel(), 'T3 clicked map');
  await frame();
  whole();
  for (const y of [12, 46]) {
    const first = rect($('.tv-year'));
    const eraX = first.left - rect(plot).left + first.width / 2;
    click(y === 12 ? eraX : 20,y);
    await wait(360);
    assert(left() === 0 && zoom() > 2, 'T1 first era and empty lane');
    whole();
  }

  const image = pixels();
  const seen = new Set();
  let hit;
  for (let y=0; y<canvas.height; y++) {
    for (let x=0; x<canvas.width; x++) {
      if (!alpha(image,x,y)) continue;
      seen.add(y);
      if (!hit && alpha(image,x+2,y+2)) hit = [x+2,y+2];
    }
  }
  assert(seen.size >= 6*5 && hit && canvas.tabIndex < 0, 'T2 faint marks in all lanes');
  const old = all('.tv-n').map(b => b.dataset.id);
  click(...hit);
  await wait(360);
  assert(zoom() > 1 && document.activeElement.matches('.tv-n') &&
    !old.includes(document.activeElement.dataset.id), 'T2 tap reveals a name');
  whole();
  pick('math');
  assert(all('.tv-n').length > 0 && all('.tv-n').length <= 5, 'T2 one subject at overview scale');
  assert(all('.tv-n').every(e => data.nodes.find(n => n.id === e.dataset.id).lane === 'math'), 'T7 filter');
  pick('');
  assert($('.tv-subject').options.length === data.lanes.length+1 && rect($('.tv-subject')).height >= 44,
    'T7 all subjects in one picker');
  assert(rect($('.tv-tools')).right <= innerWidth && rect($('.tv-tools')).left >= 0, 'T7 controls fit');

  for (let i=0; i<14; i++) wheel({ctrlKey:true});
  await frame();
  const dates = data.nodes.map(n => n.y);
  const gaps = dates.slice(1).map((y,i) => y-dates[i]).filter(Boolean).sort((a,b) => a-b);
  const limit = gaps[Math.floor(gaps.length/2)];
  const numbers = $('.tv-range').textContent.replace(/[۰-۹]/g, c => '۰۱۲۳۴۵۶۷۸۹'.indexOf(c)).match(/\d+/g);
  assert($('.tv-n') && numbers.length === 2 && +numbers[1]-numbers[0] >= limit-1 &&
    $('.tv-tools button:nth-of-type(4)').disabled, 'T4 minimum span and visible record');
  whole();
  location.hash = 'scale=even&z=100&x=0.36';
  await wait(80);
  const jumps = all('.tv-jump');
  assert(jumps.length === 2 && all('.tv-guide').length === 6 &&
    jumps[0].textContent.includes('←') && jumps[1].textContent.includes('→'), 'T4 dated gap exits');
  const jump = jumps[0].textContent;
  jumps[0].click();
  assert($('.tv-empty').hidden && jump.includes(document.activeElement.querySelector('b').textContent), 'T4 jump destination');

  location.hash = 'subject=sharing';
  await wait(80);
  const journal = $('.tv-n[data-id="philtrans"]');
  const before = rect(plot), title = journal.querySelector('b').textContent;
  journal.click();
  assert(rect(plot).width === before.width && rect(plot).left === before.left, 'T5 stable plot width');
  if (innerWidth > 1000) assert(rect($('.tv-card')).top >= rect(plot).bottom, 'T5 card below map');
  const who = $('#m-philtrans h4').textContent;
  assert($('#tv-selected').textContent === title &&
    $('.tv-card .tv-where').textContent === who + ' · ' + data.nodes.find(n => n.id === 'philtrans').place,
    'T6 name and byline');

  location.hash = 'at=einstein';
  await wait(450);
  const count = data.links.filter(l => l.f === 'einstein' || l.t === 'einstein').length;
  assert(zoom()>1 && all('.tv-n.rel').length === count && all('.tv-edges .tv-e').length === count,
    'T8 frame Einstein and all connections');
  const dot = rect($('.tv-n[aria-pressed=true] .tv-dot'));
  assert(Math.abs(dot.top+dot.height/2 - rect(all('.tv-guide')[1]).top)<1.1, 'T8 dot on guide');
  const boxes = all('.tv-n').map(rect);
  for (const [i,a] of boxes.entries()) {
    assert(boxes.slice(i+1).every(b => a.right<=b.left || a.left>=b.right ||
      a.bottom<=b.top || a.top>=b.bottom), 'T8 label collision');
  }
  const svg = rect($('.tv-edges')), labels = all('.tv-lb').map(rect);
  for (const path of all('.tv-edges .tv-e')) {
    const length = path.getTotalLength();
    for (let d=0; d<length; d+=2) {
      const point = path.getPointAtLength(d);
      const x = svg.left + point.x, y = svg.top + point.y;
      assert(labels.every(b => x<=b.left || x>=b.right || y<=b.top || y>=b.bottom),
        'T8 connection crosses a name');
    }
  }
  const framed = zoom();
  $('.tv-tools button:nth-child(3)').click();
  await wait(300);
  assert(Math.abs(zoom()-framed/2)<.001, 'T8 manual zoom survives');
}
