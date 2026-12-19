// Run on a newly opened trial. All selectors and checks use rendered DOM.
function checkTimeTrial() {
  const $ = sel => document.querySelector(sel);
  const all = sel => Array.from(document.querySelectorAll(sel));
  const assert = (ok, name) => { if (!ok) throw Error(name); };
  const rect = el => el.getBoundingClientRect();
  const plot = $('.tv-stage');
  function boxes() {
    const labels = all('.tv-n, .tv-lname, .tv-year');
    assert(labels.length >= 2, 'empty view');
    labels.forEach((label,i) => {
      const r = rect(label);
      assert(r.left >= rect(plot).left - 1 && r.right <= rect(plot).right + 1, 'outside plot ' + label.textContent);
      assert(label.scrollWidth <= label.clientWidth + 1, 'clipped ' + label.textContent);
      for (const other of labels.slice(i+1)) {
        const s = rect(other);
        assert(r.right <= s.left + .1 || s.right <= r.left + .1 ||
          r.top >= s.bottom - .1 || r.bottom <= s.top + .1, label.textContent + ' overlaps ' + other.textContent);
      }
    });
  }
  function key(key) {
    const event = new Event('keydown', {bubbles:true,cancelable:true});
    Object.defineProperty(event,'key',{value:key});
    plot.dispatchEvent(event);
  }
  const pos = () => parseFloat($('.tv-win').style.left);
  const scale = () => 100 / parseFloat($('.tv-win').style.width);
  const tools = all('.tv-tools button');
  boxes();
  assert(all('.tv-n').length === 6 && all('.tv-n.current').length === 1, 'one focus');
  assert(all('.tv-n.rel').length === 1 && all('.tv-edges .tv-e').length === 1, 'one documented link');
  assert(tools.every(t => rect(t).width >= 44 && rect(t).left >= 0 && rect(t).right <= innerWidth), 'toolbar fits');
  tools[3].click();
  assert(scale() > 1, 'zoom button');
  boxes();
  const before = pos();
  key('ArrowRight');
  assert(pos() > before, 'later key');
  key('ArrowLeft');
  assert(Math.abs(pos() - before) < .001, 'earlier key');
  tools[1].click();
  assert(pos() > before, 'later button');
  tools[0].click();
  assert(pos() < before + .001, 'earlier button');
  boxes();
  const zoom = scale();
  key('+');
  assert(scale() > zoom, 'zoom key');
  boxes();
  key('-');
  assert(Math.abs(scale()-zoom) < .001, 'zoom out');
  tools[4].click();
  const data = JSON.parse($('#tv-data').textContent);
  const earth = data.nodes.filter(n => n.lane === 'earth');
  const picker = $('.tv-subject');
  picker.value = 'earth';
  picker.dispatchEvent(new Event('change'));
  boxes();
  assert(all('.tv-n').every(b => earth.some(n => n.id === b.dataset.id)), 'subject');
  $('.tv-last').click();
  assert($('.tv-n.current').dataset.id === earth[earth.length-1].id, 'latest');
  $('.tv-first').click();
  assert($('.tv-n.current').dataset.id === earth[0].id, 'earliest');
  $('.tv-place').click();
  assert($('.tv-card .tv-src a') && $('#tv-selected').textContent === earth[0].n, 'open source card');
  key('Escape');
  assert($('.tv-card').hidden && document.activeElement.matches('.tv-n'), 'return focus');
  picker.value = '';
  picker.dispatchEvent(new Event('change'));
  tools[4].click();
  $('#ob-vers').click();
  const options = all('#ob-versheet a[data-design]');
  assert(options.length === 3 && $('#ob-versheet [aria-current]'), 'Versions switcher');
  assert(options.every(a => a.querySelector('span').textContent), 'descriptions');
  return 'ok';
}
