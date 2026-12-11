/* The projects finder: search and filters over api/projects-rows.json. The page is complete without this script
   (ten rows, parts folded); this adds the field, the ways in and "Ten more". State lives in the address (?q=&needs=&topic=&meets=). */
(function () {
  'use strict';
  var main = document.getElementById('main'); if (!main) return;
  var list = document.getElementById('pj-rows'), titleEl = document.getElementById('pj-title'), chip = document.getElementById('pj-chip');
  var empty = document.getElementById('pj-empty'), q = document.getElementById('pj-q'), moreP = document.querySelector('.pmore');
  var home = list.innerHTML, homeMore = moreP ? !moreP.hidden : false, data = null, shown = 0, current = [], KEYS = ['q', 'needs', 'topic', 'meets'];
  var NEEDS = {}; [].forEach.call(document.querySelectorAll('[data-needs]'), function (a) { NEEDS[a.getAttribute('data-needs')] = a.textContent; });
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function state() { var p = new URLSearchParams(location.search), o = {}; KEYS.forEach(function (k) { o[k] = p.get(k) || ''; }); return o; }
  function url(o) { var p = new URLSearchParams(); KEYS.forEach(function (k) { if (o[k]) p.set(k, o[k]); }); var s = p.toString(); return location.pathname + (s ? '?' + s : ''); }
  function load() { return data ? Promise.resolve(data) : fetch(main.getAttribute('data-rows')).then(function (r) { return r.json(); }).then(function (d) { data = d; return d; }); }
  function rowHtml(r, byslug, kids) {
    var bits = [r.a ? 'answers <a class="pa" href="?meets=' + esc(r.ar) + '" data-meets="' + esc(r.ar) + '">' + esc(r.a) + '</a>' : '<span class="pnone">problem not written yet</span>', '<span class="ps">' + esc(r.st) + '</span>'];
    if (r.n.length) { var seen = {}; bits.push('needs ' + r.n.filter(function (n) { return !seen[n.t] && (seen[n.t] = 1); }).map(function (n) { return esc(n.t); }).join(' and ')); }
    if (r.p && byslug[r.p]) bits.push('part of ' + esc(byslug[r.p].t));
    var parts = kids && kids[r.s] ? kids[r.s] : [], ph = '';
    if (parts.length) ph = '<details class="pparts"><summary>' + parts.length + (parts.length === 1 ? ' part' : ' parts') + ' \u203a</summary><ul class="pl">' + parts.slice(0, data.parts).map(function (x) { return '<li class="pr pp"><a class="pt" href="' + esc(x.u) + '">' + esc(x.t) + '</a><span class="pm"><span class="ps">' + esc(x.st) + '</span></span></li>'; }).join('') + (parts.length > data.parts ? '<li class="pall"><a href="' + esc(r.u) + '">All parts on the project\u2019s page \u203a</a></li>' : '') + '</ul></details>';
    return '<li class="pr"><a class="pt" href="' + esc(r.u) + '">' + esc(r.t) + '</a><span class="pm">' + bits.map(function (b) { return '<span>' + b + '</span>'; }).join('') + '</span>' + ph + '</li>';
  }
  function score(r, q) {   // every word must appear; a word in the title counts most, one at the start of the title more
    var s = 0, ws = q.toLowerCase().split(/\s+/).filter(Boolean);
    for (var i = 0; i < ws.length; i++) {
      var t = r.x.indexOf(ws[i]);
      if (t >= 0) s += t === 0 ? 6 : 4; else if (r.y.indexOf(ws[i]) >= 0) s += 1; else return 0;
    }
    return s;
  }
  function match(r, o) {
    if (o.needs === 'approved' ? !r.ok : (o.needs && !r.n.some(function (n) { return n.k === o.needs; }))) return false;
    if (o.topic && r.tp.indexOf(o.topic) < 0) return false;
    if (o.meets && r.m.indexOf(o.meets) < 0) return false;
    return !o.q || score(r, o.q) > 0;
  }
  function label(o, d) {
    var b = [];
    if (o.q) b.push('“' + o.q + '”');
    if (o.needs) b.push(NEEDS[o.needs] || o.needs);
    if (o.topic) b.push(d.topics[o.topic] || o.topic);
    if (o.meets) b.push(d.problems[o.meets] || o.meets);
    return b.join(' · ');
  }
  function paint() {
    var n = Math.min(shown, current.length);
    var by = {}; data.rows.forEach(function (r) { by[r.s] = r; });
    list.innerHTML = current.slice(0, n).map(function (r) { return rowHtml(r, by); }).join('');
    empty.hidden = current.length > 0;
    if (moreP) moreP.hidden = n >= current.length;
  }
  function render() {
    var o = state(); if (q && document.activeElement !== q) q.value = o.q;
    var any = KEYS.some(function (k) { return o[k]; });
    main.classList.toggle('filtering', any);
    if (!any) {
      titleEl.textContent = 'All projects'; chip.hidden = true; empty.hidden = true;
      list.innerHTML = home; shown = 0; restoreMore(); return;
    }
    load().then(function (d) {
      current = d.rows.filter(function (r) { return match(r, o); });
      if (o.q) current.sort(function (a, b) { return score(b, o.q) - score(a, o.q) || (a.d < b.d ? 1 : -1); });
      shown = d.page; titleEl.textContent = current.length ? 'Projects found' : 'No projects found';
      chip.hidden = !(o.needs || o.topic || o.meets); chip.innerHTML = esc(label(o, d)) + ' <button type="button" id="pj-clear">Clear</button>';
      paint();
    });
  }
  function restoreMore() { if (moreP) moreP.hidden = !homeMore; }
  function go(o, replace) { history[replace ? 'replaceState' : 'pushState'](null, '', url(o)); render(); }
  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a[data-needs],a[data-topic],a[data-meets]');
    if (a && !e.metaKey && !e.ctrlKey && !e.shiftKey && e.button === 0) {
      e.preventDefault(); var o = { q: '', needs: '', topic: '', meets: '' };
      ['needs', 'topic', 'meets'].forEach(function (k) { if (a.hasAttribute('data-' + k)) o[k] = a.getAttribute('data-' + k); });
      go(o); window.scrollTo(0, document.getElementById('pj-title').getBoundingClientRect().top + window.pageYOffset - 70); return;
    }
    if (e.target.id === 'pj-clear') { go({ q: '', needs: '', topic: '', meets: '' }); return; }
    if (e.target.id === 'pj-more') {
      var o = state(), any = KEYS.some(function (k) { return o[k]; });
      load().then(function (d) { if (any) { shown += d.page; paint(); } else { shown = (shown || d.page) + d.page; paintHome(); } });
    }
  });
  function paintHome() {
    var by = {}, kids = {}; data.rows.forEach(function (r) { by[r.s] = r; if (r.p) (kids[r.p] = kids[r.p] || []).push(r); });
    var top = data.rows.filter(function (r) { return !r.p; }).sort(function (a, b) { return a.d < b.d ? 1 : a.d > b.d ? -1 : a.t < b.t ? -1 : 1; });
    list.innerHTML = top.slice(0, shown).map(function (r) { return rowHtml(r, by, kids); }).join('');
    if (moreP) moreP.hidden = shown >= top.length;
  }
  if (q) {
    var t; q.addEventListener('input', function () { clearTimeout(t); t = setTimeout(function () { var o = state(); o.q = q.value.trim(); go(o, true); }, 150); });
  }
  window.addEventListener('popstate', render);
  if (location.search) render();
})();
