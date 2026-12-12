/* The home page, Landing V3 (tools/landing_v3.py, docs/DESIGN-2026-12-12-LANDING-V3.md).
   - the video: one play button, captions stay on, no autoplay
   - the picture of open science: a tab list (WAI-ARIA tabs, automatic activation); arrow keys follow the reading direction;
     without this script every panel is shown
   - "Watch this part": the video jumps to that scene and plays
   "More detail" is CSS only (a checkbox). */
(function () {
  function all(s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); }
  function init() {
    var rtl = document.documentElement.dir === 'rtl';
    var video = document.querySelector('.v3-video video'), playBtn = document.querySelector('.v3-video .lad-play');
    function start() { if (!video) return; video.controls = true; if (playBtn) playBtn.hidden = true; var p = video.play(); if (p && p.catch) p.catch(function () {}); }
    function seek(t) {
      if (!video) return;
      if (video.readyState >= 1) video.currentTime = t;
      else video.addEventListener('loadedmetadata', function () { video.currentTime = t; }, { once: true });
    }
    if (playBtn) playBtn.onclick = start;
    if (video) video.addEventListener('error', function () { var b = video.closest('.v3-video'); if (b) b.hidden = true; all('.v3-watch').forEach(function (w) { w.hidden = true; }); }, true);

    all('[role=tablist]').forEach(function (list) {
      var tabs = all('[role=tab]', list);
      function select(tab, focus) {
        var shown = null;
        tabs.forEach(function (t) {
          var on = t === tab, p = document.getElementById(t.getAttribute('aria-controls'));
          t.setAttribute('aria-selected', on ? 'true' : 'false'); t.tabIndex = on ? 0 : -1; if (p) { p.hidden = !on; if (on) shown = p; }
        });
        if (focus) tab.focus();
        return shown;
      }
      tabs.forEach(function (tab, i) {
        tab.addEventListener('click', function () {
          var p = select(tab, false);
          // on a phone the answer is under the picture: bring its beginning into view, the picture stays above it
          if (p && p.getBoundingClientRect().top > window.innerHeight - 220) {
            var calm = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
            window.scrollBy({ top: p.getBoundingClientRect().top - (window.innerHeight - 360), behavior: calm ? 'auto' : 'smooth' });
          }
        });
        tab.addEventListener('keydown', function (e) {
          var k = e.key, n = null, fwd = rtl ? 'ArrowLeft' : 'ArrowRight', back = rtl ? 'ArrowRight' : 'ArrowLeft';
          if (k === fwd || k === 'ArrowDown') n = tabs[(i + 1) % tabs.length];
          else if (k === back || k === 'ArrowUp') n = tabs[(i - 1 + tabs.length) % tabs.length];
          else if (k === 'Home') n = tabs[0];
          else if (k === 'End') n = tabs[tabs.length - 1];
          if (n) { e.preventDefault(); select(n, true); }
        });
      });
      select(tabs.filter(function (t) { return t.getAttribute('aria-selected') === 'true'; })[0] || tabs[0], false);
    });

    all('.v3-watch').forEach(function (b) {
      b.addEventListener('click', function () {
        if (!video) return;
        seek(parseFloat(b.getAttribute('data-t'))); start();
        var r = video.getBoundingClientRect();
        if (r.top < 60 || r.bottom > window.innerHeight) video.scrollIntoView({ block: 'center' });
      });
    });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
