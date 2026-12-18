/* The project strip and trail (docs/CONNECTIONS.md section 4): one script for every page of a project.
   Reads /api/doors.json (page -> project, seven doors, grey doors with their reason), puts "‹ <Project> Case Read Write Problems
   Costs History Code" under the top bar and marks the door of the page; grey doors are not links. On a phone it is one button,
   "<Project> · <door> ▾", that opens the list as a sheet (never a sideways-scrolling row). The place (the page's heading) is
   printed under it. Pages of no project get the trail "OSOS › <Section>". The ledger and the Explorer map follow their address
   (#fin-<project>, focus=<project>). Plain JS. The home page of a project (body[data-osos-home]) has no strip. */
(function () {
  'use strict';
  if (document.getElementById('osos-strip') || document.body && document.body.hasAttribute('data-osos-home')) return;
  var DOORS = null;
  /* Farsi pages (/fa/..., H5): the same data under the /en/ addresses; links and labels follow the mirror. */
  var FA = /^\/fa\//.test(location.pathname), ROOT = FA ? '/fa' : '/en';
  /* AI draft: Farsi labels of the seven doors and of the sections, to be checked by a person. */
  var DOOR_FA = { case: 'پرونده', read: 'خواندن', write: 'نوشتن', problems: 'مسئله‌ها', costs: 'هزینه‌ها', history: 'تاریخچه', code: 'کد' };
  var SEC_FA = { 'Costs': 'هزینه‌ها', 'People': 'افراد', 'History of ideas': 'تاریخچه ایده‌ها', 'Print': 'چاپ', 'Map': 'نقشه',
    'Versions': 'نسخه‌ها', 'Projects': 'پروژه‌ها', 'Problems': 'مسئله‌ها' };
  function key(p) { return FA ? p.replace(/^\/fa\//, '/en/') : p; }   /* doors.json speaks /en/ */
  function fa(u) { return FA && u && !/^\/en\/(projects|problems)\//.test(u) ? u.replace(/^\/en\//, '/fa/') : u; }   /* project homes and problems exist only in English so far */
  function dl(d) { return FA && DOOR_FA[d.id] ? DOOR_FA[d.id] : d.label; }
  function tr(s) { return FA && SEC_FA[s] ? SEC_FA[s] : s; }
  function el(tag, attrs, kids) {
    var e = document.createElement(tag);
    for (var k in (attrs || {})) { if (k === 'text') e.textContent = attrs[k]; else if (k === 'class') e.className = attrs[k]; else e.setAttribute(k, attrs[k]); }
    (kids || []).forEach(function (c) { if (c) e.appendChild(typeof c === 'string' ? document.createTextNode(c) : c); });
    return e;
  }
  var SECTIONS = [[/^\/en\/finances\//, 'Costs'], [/^\/en\/people\//, 'People'], [/^\/en\/history\//, 'History of ideas'], [/^\/en\/print\//, 'Print'],
    [/^\/explore\//, 'Map'], [/^\/versions\//, 'Versions'], [/^\/en\/projects\/$/, 'Projects'], [/^\/en\/problems\//, 'Problems']];
  function norm(p) { p = p.replace(/index\.html$/, ''); return p.slice(-1) === '/' ? p : p + '/'; }
  function slugFrom(d) {
    var path = key(norm(location.pathname)), h = decodeURIComponent(location.hash || ''), m, s;
    if (d.index[path]) return d.index[path];
    if (/^\/en\/finances\//.test(path) && (m = h.match(/^#fin-(.+?)(-h|-sessions)?$/))) { if (d.projects[m[1]]) return m[1]; }
    if (/^\/en\/finances\//.test(path) && /^#[cs]-/.test(h)) {          /* a commit or a work session of the ledger: its list item is s-<project>-<date>-<n> */
      var t = document.getElementById(h.slice(1)), li = t && (t.closest ? t.closest('li[id^="s-"]') : null), sid = li ? li.id.slice(2) : h.slice(3);
      for (s in d.projects) if (sid.indexOf(s + '-') === 0) return s;
    }
    if (/^\/explore\//.test(path)) {
      var q = h.split('?')[1] || '', pr = new URLSearchParams(q), id = pr.get('sel') || pr.get('focus') || '';
      if (d.projects[id]) return id;
      if ((m = id.match(/^proposal\/(.+)$/)) && d.index['/en/' + m[1] + '/']) return d.index['/en/' + m[1] + '/'];
      if ((m = h.match(/^#\/(?:projects?)\/([^?/]+)/)) && d.projects[m[1]]) return m[1];
    }
    return null;
  }
  /* the Explorer has views (Ideas, Status, Map): the trail names the one on screen, read from the hash route */
  function exploreView() { var r = (location.hash || '').replace(/^#/, '').split('?')[0]; return /^\/(ideas|idea|people|views|v|r)(\/|$)/.test(r) ? 'Ideas' : /^\/status/.test(r) ? 'Status' : 'Map'; }
  function section() { var p = key(norm(location.pathname)); for (var i = 0; i < SECTIONS.length; i++) if (SECTIONS[i][0].test(p)) return SECTIONS[i][0].test('/explore/') ? exploreView() : SECTIONS[i][1]; return null; }
  function doorOf(d, slug) {
    var path = key(norm(location.pathname));
    if (d.door_of[path]) return d.door_of[path];
    if (/^\/en\/finances\//.test(path) || /^\/explore\//.test(path)) return /^\/en\/finances\//.test(path) ? 'costs' : null;
    if (path === '/en/projects/' + slug + '/') return null;
    return 'read';
  }
  function placeText(slug, door, title) {
    var h = document.querySelector('main h1, article h1, h1');
    var t = h && h.textContent.replace(/\s+/g, ' ').trim();
    if (!t || t === title || /^(Costs|Public finances)/i.test(t) && door === 'costs') return '';
    return t;
  }
  var strip = null;
  function mount() {
    if (strip) return;
    strip = el('nav', { id: 'osos-strip', 'aria-label': 'This project' });
    var bar = document.getElementById('osos-bar');
    if (bar) bar.parentNode.insertBefore(strip, bar.nextSibling);
    else document.body.insertBefore(strip, document.body.firstChild);
  }
  function render() {
    if (!DOORS) return;
    var slug = slugFrom(DOORS), sec = section();
    if (!slug && !sec) { if (strip) strip.textContent = ''; return; }
    mount(); strip.textContent = ''; strip.classList.remove('os-open');
    if (!slug) {
      document.body.classList.remove('os-has-strip');
      strip.appendChild(el('p', { 'class': 'os-trail' }, [el('a', { href: ROOT + '/', text: 'OSOS' }), ' › ' + tr(sec)]));
      return;
    }
    var p = DOORS.projects[slug], cur = doorOf(DOORS, slug), curDoor = null;
    document.body.classList.add('os-has-strip');
    var title = (FA && document.getElementById('paper-bar') && p.title_fa) || p.title;
    var row = el('div', { 'class': 'os-row' }, [el('a', { 'class': 'os-name', href: fa(p.home), text: title })]);
    var sheet = el('ul', { 'class': 'os-sheet', id: 'os-sheet' });
    sheet.appendChild(el('li', {}, [el('a', { href: fa(p.home), text: (FA ? 'صفحه پروژه: ' : 'Project home: ') + title })]));
    p.doors.forEach(function (d) {
      var on = d.state === 'ok';
      if (d.id === cur) curDoor = d;
      var a = on ? el('a', { href: fa(d.url), text: dl(d) }) : el('span', { 'class': 'os-off', title: d.reason, text: dl(d), 'aria-disabled': 'true' });
      if (on && d.id === cur) a.setAttribute('aria-current', 'page');
      row.appendChild(a);
      var b = on ? el('a', { href: fa(d.url) }, [dl(d)]) : el('span', { 'class': 'os-off', 'aria-disabled': 'true' }, [dl(d), el('span', { 'class': 'why', text: d.reason })]);
      if (on && d.id === cur) b.setAttribute('aria-current', 'page');
      sheet.appendChild(el('li', {}, [b]));
    });
    var label = el('button', { type: 'button', 'class': 'os-sheetbtn', 'aria-expanded': 'false', 'aria-controls': 'os-sheet' }, [el('span', {}, [el('b', { text: title }), ' · ' + (curDoor ? dl(curDoor) : (FA ? 'درها' : 'doors'))]), el('span', { 'aria-hidden': 'true', text: '▾' })]);
    label.onclick = function () { var o = strip.classList.toggle('os-open'); label.setAttribute('aria-expanded', o ? 'true' : 'false'); };
    strip.appendChild(row); strip.appendChild(label); strip.appendChild(sheet);
    var pl = document.querySelector('main .crumb') ? '' : placeText(slug, cur, title);   /* a page that prints its own trail shows no second one */
    if (pl) strip.appendChild(el('p', { 'class': 'os-place', text: '› ' + pl }));
  }
  function start() {
    fetch('/api/doors.json').then(function (r) { return r.json(); }).then(function (d) { DOORS = d; render(); })
      .catch(function () {});
    window.addEventListener('hashchange', render);
  }
  /* Deferred scripts run while interactive. Let the bar install shared doors.json fetching first. */
  if (document.readyState === 'loading' || (document.currentScript && document.currentScript.defer && document.readyState === 'interactive')) document.addEventListener('DOMContentLoaded', start); else start();
})();
