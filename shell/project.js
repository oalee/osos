/* Project home: opens the long goal sentence on tap, and puts the one Say box under the doors (target: this project, part "home").
   Without JavaScript the page is complete except the box. */
(function () {
  'use strict';
  var slug = document.body.getAttribute('data-osos-home');
  var g = document.querySelector('.ph .goal'), b = document.querySelector('.ph .goalmore');
  function toggle() { var o = g.classList.toggle('open'); g.setAttribute('aria-expanded', o ? 'true' : 'false'); if (b) { b.textContent = o ? 'Less' : 'More'; b.setAttribute('aria-expanded', o ? 'true' : 'false'); } }
  if (g) {
    if (g.scrollHeight <= g.clientHeight + 2) { if (b) b.hidden = true; }
    else { if (b) b.onclick = toggle; g.onclick = toggle; g.setAttribute('role', 'button'); g.setAttribute('tabindex', '0'); g.setAttribute('aria-expanded', 'false'); g.onkeydown = function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); toggle(); } }; }
  }
  var xp = document.getElementById('st-xp');   // the story's one switch (terms and sources): remembered on this device
  if (xp) {
    try { xp.checked = localStorage.getItem('osos.terms') === '1'; } catch (e) {}
    xp.onchange = function () { try { localStorage.setItem('osos.terms', xp.checked ? '1' : '0'); } catch (e) {} };
  }
  var host = document.getElementById('saybox');
  if (host && window.OSOSsay) { host.textContent = ''; host.appendChild(window.OSOSsay.form({ project: slug, part: 'home', nofocus: true })); }
})();

/* The study page (tools/study_html.py): Simple / More detail, the reader's stored setting shared with the story page and the Projects page
   (osos.explain: plain = Simple). Without this script every block shows. */
(function () {
  'use strict';
  var st = document.querySelector('.study'); if (!st) return;
  st.classList.add('js');
  var btn = document.getElementById('pj-detail');
  function set(on) { st.classList.toggle('more', on); if (btn) { btn.textContent = on ? btn.getAttribute('data-simple') : btn.getAttribute('data-more'); btn.setAttribute('aria-pressed', on ? 'true' : 'false'); } }
  var v = null; try { v = localStorage.getItem('osos.explain'); } catch (e) {}
  set(v === 'standard' || v === 'expert');
  if (btn) btn.addEventListener('click', function () { var on = !st.classList.contains('more'); set(on); try { localStorage.setItem('osos.explain', on ? 'standard' : 'plain'); } catch (e) {} });
})();

/* Help cards: "Tell the author" opens the one message box under the card, with the kind chosen and this project and the card as target.
   Without this script the button is a link to the message box at the foot of the page. */
(function () {
  'use strict';
  var slug = document.body.getAttribute('data-osos-home');
  document.addEventListener('click', function (e) {
    var b = e.target.closest && e.target.closest('a.hbtn'); if (!b || !window.OSOSsay) return;
    e.preventDefault();
    var card = b.closest('.hc'), old = card.querySelector('.sayform'); if (old) { old.remove(); return; }
    var f = window.OSOSsay.form({ project: slug, part: b.getAttribute('data-part'), kind: b.getAttribute('data-kind') });
    card.appendChild(f);
  });
})();
