/* The Projects page. The page is complete without this script (every switch and chip is a link to its own page). This adds:
   the search field (over api/projects-rows.json), the switch and chips swapped in place with the address kept as ?group=&needs=,
   and Simple / More detail (the reader's stored setting, osos.explain). */
(function () {
  'use strict';
  var live = document.getElementById('live-list');
  if (live && !live.hidden) return;
  var main = document.getElementById('main'); if (!main) return;
  var lang = main.getAttribute('data-lang') || 'en', base = '/' + lang + '/projects/';
  var q = document.getElementById('pj-q'), body = document.getElementById('pj-body'), found = document.getElementById('pj-found'), list = document.getElementById('pj-found-list'), empty = document.getElementById('pj-empty');
  var data = null;
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }

  /* Simple / More detail: the same stored value as the story page (plain = Simple) */
  function setMore(on) { var det = document.getElementById('pj-detail'); main.classList.toggle('more', on); if (det) { det.textContent = on ? det.getAttribute('data-simple') : det.getAttribute('data-more'); det.setAttribute('aria-pressed', on ? 'true' : 'false'); } }
  var stored = null; try { stored = localStorage.getItem('osos.explain'); } catch (e) {}
  setMore(stored === 'standard' || stored === 'expert');
  document.addEventListener('click', function (e) { if (!(e.target.closest && e.target.closest('#pj-detail'))) return; var on = !main.classList.contains('more'); setMore(on); try { localStorage.setItem('osos.explain', on ? 'standard' : 'plain'); } catch (e) {} });

  /* switch and chips: fetch the page of that combination, swap the body, keep the query in the address */
  function pageUrl(g, n) { return base + (g === 'kind' && !n ? '' : 'view/' + g + '-' + (n || 'all') + '/'); }
  // Keep the static links usable when scripts or the request fail.
  function controls() {
    body.querySelectorAll('a.pchip2[data-g]').forEach(function (a) {
      a.setAttribute('role', 'button');
      a.setAttribute('aria-pressed', String(a.hasAttribute('aria-current')));
      a.removeAttribute('aria-current');
      a.addEventListener('keydown', function (e) {
        if (e.key === ' ') { e.preventDefault(); a.click(); }
      });
    });
  }
  controls();
  var request = 0;
  function show(g, n, push) {
    var current = ++request;
    fetch(pageUrl(g, n)).then(function (r) { return r.text(); }).then(function (t) {
      if (current !== request) return;
      var d = new DOMParser().parseFromString(t, 'text/html'), nb = d.getElementById('pj-body'); if (!nb) throw Error('Missing projects');
      body.innerHTML = nb.innerHTML; controls(); main.setAttribute('data-group', g); main.setAttribute('data-needs', n); setMore(main.classList.contains('more'));
      var u = new URLSearchParams(); if (g !== 'kind') u.set('group', g); if (n) u.set('needs', n);
      var s = u.toString(); if (push) history.pushState({project:q.value}, '', base + (s ? '?' + s : ''));
      if (q && q.value) search();
      if (push) body.querySelector((push.closest('.pj-sw') ? '.pj-sw' : '.pj-chips') + ' [aria-pressed=true]').focus();
    }).catch(function () {
      if (current === request && push) location.assign(push.href);
    });
  }
  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a.pchip2[data-g]');
    if (a && !e.metaKey && !e.ctrlKey && !e.shiftKey && e.button === 0) { e.preventDefault(); show(a.getAttribute('data-g'), a.getAttribute('data-n') || '', a); }
  });
  function readView() {
    var p = new URLSearchParams(location.search);
    var route = /\/view\/(kind|problem)-(all|funding|check|view)\/?$/.exec(location.pathname);
    var group = p.get('group') || (route && route[1]);
    var need = p.get('needs') || (route && route[2]);
    var g = group === 'problem' ? 'problem' : 'kind';
    var n = ['funding', 'check', 'view'].indexOf(need) >= 0 ? need : '';
    if (g !== (main.getAttribute('data-group') || 'kind') || n !== (main.getAttribute('data-needs') || '')) show(g, n, false);
    else request++;
  }
  window.addEventListener('popstate', function () { readView(); restore(); });
  readView();

  /* search: every word must be in the title, the sentence or a topic; results replace the groups */
  function load() { return data ? Promise.resolve(data) : fetch(main.getAttribute('data-rows')).then(function (r) { return r.json(); }).then(function (d) { data = d; return d; }); }
  function card(r) {
    var line = lang === 'en' && r.q || r.g;
    var state = lang === 'en' && r.study_status || r.st;
    return '<li class="pcard"><h3 class="pc-t"><a href="' + esc(r.u) + '">' + esc(r.t) + '</a></h3>' + (line ? '<p class="pc-one">' + esc(line) + '</p>' : '') + '<p class="pc-meta">' + esc(state) + '</p></li>';
  }
  function search() {
    var v = q.value.trim().toLowerCase();
    if (lang === 'en') main.classList.toggle('pj-searching', !!v);
    if (!v) {
      found.hidden = true; body.hidden = false;
      var groups = document.getElementById('pj-groups');
      if (groups) groups.hidden = false;
      return;
    }
    load().then(function (d) {
      if (v !== q.value.trim().toLowerCase()) return;
      var need = lang === 'en' && main.getAttribute('data-needs');
      var ws = v.split(/\s+/), rows = d.rows.filter(function (r) {
        if (r.k !== 'project' || (need && !r.n.some(function (n) { return n.k === need; }))) return false;
        return ws.every(function (w) { return r.x.indexOf(w) >= 0 || r.y.indexOf(w) >= 0; });
      });
      list.innerHTML = rows.slice(0, 60).map(card).join(''); empty.hidden = rows.length > 0; found.hidden = false;
      var groups = document.getElementById('pj-groups');
      if (groups && lang === 'en') groups.hidden = true;
      else body.hidden = true;
    });
  }
  var timer;
  function restore() {
    clearTimeout(timer);
    q.value = (history.state || {}).project || '';
    search();
  }
  if (q) {
    q.addEventListener('input', function () {
      history.replaceState(Object.assign({}, history.state, {project:q.value}), '');
      clearTimeout(timer);
      timer = setTimeout(search, 150);
    });
    window.addEventListener('pageshow', restore);
  }
})();
