// Run on a newly opened trial. All selectors and checks use rendered DOM.
function checkTimeTrial() {
  const $ = sel => document.querySelector(sel);
  const all = sel => Array.from(document.querySelectorAll(sel));
  const assert = (ok, name) => { if (!ok) throw Error(name); };
  const rect = el => el.getBoundingClientRect();
  const plot = $('.tx-plot') || $('.tv-stage');
  const lanes = !!$('.tv-stage');
  function boxes() {
    const labels = all('.tv-n, .tv-lname, .tv-year, .tx-stops button, .tx-year');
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
  const pos = () => lanes ? parseFloat($('.tv-win').style.left) : +$('.tx-base input').value;
  const scale = () => lanes ? 100 / parseFloat($('.tv-win').style.width) : +plot.dataset.zoom;
  const button = (n,act) => lanes ? all('.tv-tools button')[n] : $('[data-act="'+act+'"]');
  boxes();
  button(3,'in').click();
  assert(scale() > 1, 'zoom button');
  boxes();
  const before = pos();
  key('ArrowRight');
  assert(pos() > before, 'later key');
  key('ArrowLeft');
  assert(Math.abs(pos() - before) < .001, 'earlier key');
  button(1,'next').click();
  assert(pos() > before, 'later button');
  button(0,'prev').click();
  assert(pos() < before + .001, 'earlier button');
  boxes();
  const zoom = scale();
  key('+');
  assert(scale() > zoom, 'zoom key');
  boxes();
  key('-');
  assert(Math.abs(scale()-zoom) < .001, 'zoom out');
  if (!lanes) {
    assert($('.tx-read .tv-src a'), 'missing source');
    const start = pos();
    for (let i=0;i<6;i++) { key('ArrowRight'); boxes(); }
    assert(pos() === start + 6, 'consecutive keys');
  }
  $('#ob-vers').click();
  const options = all('#ob-versheet a[data-design]');
  assert(options.length === 3 && $('#ob-versheet [aria-current]'), 'Versions switcher');
  assert(options.every(a => a.querySelector('span').textContent), 'descriptions');
  return 'ok';
}
