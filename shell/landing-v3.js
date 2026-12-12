/* Landing V3 preview variants (tools/landing_v3.py, docs/DESIGN-2026-12-12-LANDING-V3.md).
   - the video: one play button, captions stay on, no autoplay
   - tab lists (the picture of variant A, the parts of variant C): WAI-ARIA tabs with automatic activation; arrow keys follow the
     reading direction; without this script every panel is shown
   - "Watch this part": the page's video jumps to that scene and plays
   - variant C: while the video plays, the part that is on screen is the chosen one
   The Closed / Open switch of variant B and "More detail" are CSS only (radio, checkbox). */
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
    if (video) video.addEventListener('error', function () { var b = video.closest('.v3-video'); if (b) b.hidden = true; all('.v3-watch,.v3-go').forEach(function (w) { w.hidden = true; }); }, true);

    all('[role=tablist]').forEach(function (list) {
      var tabs = all('[role=tab]', list);
      function select(tab, focus) {
        tabs.forEach(function (t) {
          var on = t === tab, p = document.getElementById(t.getAttribute('aria-controls'));
          t.setAttribute('aria-selected', on ? 'true' : 'false'); t.tabIndex = on ? 0 : -1; if (p) p.hidden = !on;
        });
        if (focus) tab.focus();
        if (list.scrollWidth > list.clientWidth && tab.scrollIntoView) tab.scrollIntoView({ block: 'nearest', inline: 'nearest' });
      }
      list._select = select;
      tabs.forEach(function (tab, i) {
        tab.addEventListener('click', function () {
          select(tab, false);
          // variant C: choosing a part moves the video to it (it plays only when it was already playing, or on "Watch this part")
          if (tab.hasAttribute('data-t') && video && (video.readyState >= 1)) video.currentTime = parseFloat(tab.getAttribute('data-t'));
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

    var parts = all('.cs-tab[data-t]');
    if (video && parts.length) {
      var list = parts[0].parentNode;
      video.addEventListener('timeupdate', function () {
        if (video.paused) return;
        var t = video.currentTime;
        for (var i = 0; i < parts.length; i++) {
          if (t >= parseFloat(parts[i].getAttribute('data-t')) && t < parseFloat(parts[i].getAttribute('data-end'))) {
            if (parts[i].getAttribute('aria-selected') !== 'true') list._select(parts[i], false);
            return;
          }
        }
      });
    }
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
