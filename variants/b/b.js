/* Variant B: the map of what is here. Plain JS. State in the address: #/<id>[/read][/focus] */
(function () {
  'use strict';
  var SITE = 'https://ososcience.duckdns.org', GIT = SITE + '/git/osos/osos';
  var NS = 'http://www.w3.org/2000/svg';
  var pending = false, data, items = {}, byGraph = {}, sel = 'osos', mode = { read: false, focus: false };
  var $ = function (id) { return document.getElementById(id); };
  function el(tag, attrs, kids) {
    var e = document.createElement(tag);
    for (var k in (attrs || {})) { if (k === 'text') e.textContent = attrs[k]; else if (k === 'class') e.className = attrs[k]; else e.setAttribute(k, attrs[k]); }
    (kids || []).forEach(function (c) { e.appendChild(typeof c === 'string' ? document.createTextNode(c) : c); });
    return e;
  }
  function sv(tag, attrs) { var e = document.createElementNS(NS, tag); for (var k in attrs) e.setAttribute(k, attrs[k]); return e; }

  /* theme */
  var themeBtn = $('theme');
  function setTheme(t) { document.documentElement.setAttribute('data-theme', t); themeBtn.textContent = t === 'dark' ? 'Light' : 'Dark'; try { localStorage.setItem('osos-variant-theme', t); } catch (e) {} }
  var saved = null; try { saved = localStorage.getItem('osos-variant-theme'); } catch (e) {}
  setTheme(saved || (matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'));
  themeBtn.onclick = function () { setTheme(document.documentElement.getAttribute('data-theme') === 'dark' ? 'light' : 'dark'); };

  /* routing */
  function readHash() {
    var p = location.hash.replace(/^#\/?/, '').split('/').filter(Boolean);
    sel = items[p[0]] ? p[0] : 'osos';
    mode = { read: p.indexOf('read') > 0, focus: p.indexOf('focus') > 0 };
  }
  function go(id, m) {
    m = m || {}; pending = true;
    var h = '#/' + id + (m.read ? '/read' : '') + (m.focus ? '/focus' : '');
    if (id === 'osos' && !m.read && !m.focus) h = '#/';
    if (location.hash === h || (h === '#/' && !location.hash)) { readHash(); render(); return; }
    location.hash = h;
  }
  window.addEventListener('hashchange', function () { readHash(); render(); });
  $('brand').addEventListener('click', function (e) { e.preventDefault(); go('osos'); });
  $('thread-hero').onclick = function () { go(data.thread[0].item); };

  function short(o) { return { 'wlf-propaganda': 'WLF paper', 'wlf-explainer': 'WLF explainer', 'manipulation': 'The problem', 'wlf-research-methodology': 'Methodology proposal', 'wlf-labelling': 'Labelling proposal', 'digital-democracy-iran': 'Iran proposal', 'computational-propaganda': 'Computational propaganda', 'explaining-propaganda': 'Explaining propaganda', 'video-explanations': 'Video explanations', 'digital-democracy': 'Digital democracy' }[o.id] || o.title.replace(/, the platform$/, ''); }
  function kindName(k) { return { finances: 'Costs', project: 'Project', idea: 'Idea', problem: 'Problem', proposal: 'Proposal', explainer: 'Explainer', case: 'Case' }[k] || k; }
  function shape(kind, x, y, r) {
    var s;
    if (kind === 'project') s = sv('rect', { x: x - r, y: y - r, width: 2 * r, height: 2 * r, rx: 3 });
    else if (kind === 'problem') s = sv('polygon', { points: x + ',' + (y - r - 3) + ' ' + (x + r + 3) + ',' + (y + r) + ' ' + (x - r - 3) + ',' + (y + r) });
    else if (kind === 'proposal') s = sv('polygon', { points: (x) + ',' + (y - r - 2) + ' ' + (x + r + 2) + ',' + y + ' ' + x + ',' + (y + r + 2) + ' ' + (x - r - 2) + ',' + y });
    else s = sv('circle', { cx: x, cy: y, r: r });
    s.setAttribute('class', 'shape'); return s;
  }
  function weight(o) { var n = o.paragraph.split(/\s+/).length; o.sections.forEach(function (s) { n += s.text.split(/\s+/).length; }); return n; }
  function nextStep(id) {
    var t = data.thread, k = -1;
    t.forEach(function (s, n) { if (k < 0 && s.item === id) k = n; });
    if (k < 0) return null;
    for (var n = k + 1; n < t.length; n++) if (!t[n].side) return t[n];
    return null;
  }

  /* text */
  function renderText(text) {
    var f = document.createDocumentFragment(), lines = text.split('\n'), para = [], list = null, quote = [];
    function flush() {
      if (para.length) { f.appendChild(el('p', { text: para.join(' ') })); para = []; }
      if (list) { f.appendChild(list); list = null; }
      if (quote.length) { f.appendChild(el('blockquote', { text: quote.join(' ') })); quote = []; }
    }
    lines.forEach(function (l) {
      var h = /^(#{1,6})\s+(.*)$/.exec(l);
      if (h) { flush(); f.appendChild(el(h[1].length <= 2 ? 'h3' : 'h4', { 'class': 'sub', text: h[2] })); }
      else if (/^- /.test(l)) { if (para.length || quote.length) flush(); if (!list) list = el('ul', { 'class': 'txt' }); list.appendChild(el('li', { text: l.slice(2) })); }
      else if (/^> ?/.test(l)) { if (para.length || list) flush(); quote.push(l.replace(/^> ?/, '')); }
      else if (!l.trim()) flush();
      else { if (list || quote.length) flush(); para.push(l.trim()); }
    });
    flush();
    return f;
  }
  function videoBox(v) {
    var vid = el('video', { controls: 'controls', preload: 'metadata', playsinline: 'playsinline', poster: v.poster, 'aria-label': v.title });
    vid.appendChild(el('source', { src: v.src, type: 'video/mp4' }));
    vid.appendChild(el('track', { kind: 'captions', src: v.vtt, srclang: 'en', label: 'English', 'default': 'default' }));
    return el('div', { 'class': 'video' }, [vid, el('p', { 'class': 'vcap', text: v.title }),
      el('details', {}, [el('summary', { text: 'Read the transcript' }), renderText(v.transcript)])]);
  }
  function finBox(f) {
    var rows = [['So far', f.total_amount.toFixed(2) + ' ' + f.currency + ' (' + f.total_hours.toFixed(1) + ' hours)'],
      ['This month (' + f.month + ')', f.month_amount.toFixed(2) + ' ' + f.currency], ['Paid by', f.payers.join('; ')],
      ['Not given yet', f.unknown + ' cost' + (f.unknown === 1 ? '' : 's') + ', never guessed']];
    var dl = el('dl', { 'class': 'fin' });
    rows.forEach(function (r) { dl.appendChild(el('dt', { text: r[0] })); dl.appendChild(el('dd', { text: r[1] })); });
    return el('div', { 'class': 'finbox' }, [dl, el('p', { 'class': 'ainote', text: f.estimate_note + ' Data of ' + f.generated_at.slice(0, 10) + '.' }),
      el('div', { 'class': 'btns' }, [el('a', { href: f.ledger_url, target: '_blank', rel: 'noopener', text: 'The full ledger of this project ↗' }),
        el('a', { href: f.per_task_url, target: '_blank', rel: 'noopener', text: 'Cost per task ↗' })])]);
  }

  /* the card */
  function card() {
    var it = items[sel], c = $('card'); c.textContent = '';
    c.appendChild(el('span', { 'class': 'k', text: kindName(it.kind) }));
    c.appendChild(el('h2', { text: it.title }));
    c.appendChild(el('p', { 'class': 's', text: it.sentence }));
    c.appendChild(el('details', { 'class': 'chip' }, [el('summary', { text: 'AI draft', title: it.ai_note }), el('span', { text: it.ai_note })]));
    c.appendChild(el('div', { text: '' }));
    c.appendChild(renderText(it.paragraph));
    if (it.finance) c.appendChild(finBox(it.finance));
    if (it.video) c.appendChild(videoBox(it.video));
    var a = el('div', { 'class': 'actions' });
    var nx = nextStep(it.id);
    if (nx) {
      var nb = nx.item ? el('button', { type: 'button', 'class': 'btn next' }) : el('a', { href: nx.url, 'class': 'btn next' });
      nb.appendChild(el('small', { text: 'Next step in the first case' })); nb.appendChild(el('strong', { text: nx.step + ' ›' }));
      if (nx.item) nb.onclick = function () { go(nx.item); };
      a.appendChild(nb);
    }
    var rb = el('button', { type: 'button', 'class': 'btn primary', text: mode.read ? 'Fold the article' : (it.kind === 'project' ? 'Open project' : 'Read more') });
    rb.onclick = function () { go(sel, { read: !mode.read, focus: mode.focus }); };
    var fb = el('button', { type: 'button', 'class': 'btn', 'aria-pressed': mode.focus ? 'true' : 'false', text: mode.focus ? 'Show everything' : 'Show what connects' });
    fb.onclick = function () { go(sel, { read: mode.read, focus: !mode.focus }); };
    a.appendChild(rb); a.appendChild(fb);
    c.appendChild(a);
    if (mode.read) {
      it.sections.forEach(function (s, k) {
        var d = el('details'); if (k === 0) d.open = true;
        d.appendChild(el('summary', { text: s.heading })); d.appendChild(renderText(s.text));
        c.appendChild(d);
      });
      if (it.depth) {
        c.appendChild(el('h3', { text: 'Choose your depth' }));
        var dl = el('ul', { 'class': 'nl' });
        it.depth.forEach(function (d) {
          var b = d.item ? el('button', { type: 'button', text: d.label }) : el('a', { href: d.url, target: '_blank', rel: 'noopener', text: d.label + ' ↗' });
          if (d.item) b.onclick = function () { go(d.item, { read: d.item !== it.id }); };
          dl.appendChild(el('li', {}, [b]));
        });
        c.appendChild(dl);
      }
      c.appendChild(el('h3', { text: 'Connected' }));
      var nl = el('ul', { 'class': 'nl' });
      it.neighbours.forEach(function (n) {
        var b = n.item !== '-' ? el('button', { type: 'button' }) : el('a', { href: n.url, target: '_blank', rel: 'noopener' });
        b.appendChild(document.createTextNode(n.title)); b.appendChild(el('small', { text: n.type + (n.item === '-' ? ' · current site' : '') }));
        if (n.item !== '-') b.onclick = function () { go(n.item); };
        nl.appendChild(el('li', {}, [b]));
      });
      c.appendChild(nl);
      c.appendChild(el('h3', { text: 'Sources' }));
      var sl = el('ul', { 'class': 'nl' });
      it.sources.forEach(function (s) { sl.appendChild(el('li', {}, [el('a', { href: s.url, target: '_blank', rel: 'noopener', text: s.title })])); });
      c.appendChild(sl);
      c.appendChild(el('h3', { text: 'File in Git' }));
      c.appendChild(el('p', {}, [el('span', { 'class': 'mono', text: it.file }), ' · changed ' + it.changed + ' · ',
        el('a', { href: GIT + '/src/branch/main/' + it.file, target: '_blank', rel: 'noopener', text: 'open' }), ' · ',
        el('a', { href: GIT + '/commits/branch/main/' + it.file, target: '_blank', rel: 'noopener', text: 'history' })]));
    }
  }

  /* the list (same items as the map) */
  function listUi() {
    var ul = $('list'); ul.textContent = '';
    data.items.forEach(function (o) {
      var ic = sv('svg', { viewBox: '0 0 20 20' }); ic.appendChild(shape(o.kind, 10, 10, 6));
      var b = el('button', { type: 'button' }, [ic, el('span', {}, [short(o)])]);
      if (o.id === sel) b.setAttribute('aria-current', 'true');
      b.onclick = function () { go(o.id); if (window.innerWidth <= 900) window.scrollTo(0, 0); };
      ul.appendChild(el('li', {}, [b]));
    });
  }

  /* the map: small force layout, deterministic, sized to its box */
  var layoutCache = {};
  function layout(W, H) {
    var key = W + 'x' + H; if (layoutCache[key]) return layoutCache[key];
    var N = data.items, idx = {}; N.forEach(function (o, i) { idx[o.id] = i; });
    var E = [], seen = {};
    N.forEach(function (o) { o.neighbours.forEach(function (n) { if (n.item !== '-' && idx[n.item] !== undefined && n.item !== o.id) { var k = [o.id, n.item].sort().join('|'); if (!seen[k]) { seen[k] = 1; E.push([idx[o.id], idx[n.item]]); } } }); });
    var P = N.map(function (o, i) { var a = 2 * Math.PI * i / N.length; return { x: W / 2 + W * .3 * Math.cos(a), y: H / 2 + H * .3 * Math.sin(a), vx: 0, vy: 0 }; });
    var L = Math.min(W, H) / 3.1, padx = Math.min(90, W * .27), pady = 34;
    for (var it = 0; it < 500; it++) {
      for (var i = 0; i < P.length; i++) for (var j = i + 1; j < P.length; j++) {
        var dx = P[i].x - P[j].x, dy = P[i].y - P[j].y, d2 = dx * dx + dy * dy + 1, d = Math.sqrt(d2), f = 5200 / d2;
        P[i].vx += f * dx / d; P[i].vy += f * dy / d; P[j].vx -= f * dx / d; P[j].vy -= f * dy / d;
      }
      E.forEach(function (e) { var a = P[e[0]], b = P[e[1]], dx = b.x - a.x, dy = b.y - a.y, d = Math.sqrt(dx * dx + dy * dy) + .01, f = (d - L) * .02; a.vx += f * dx / d; a.vy += f * dy / d; b.vx -= f * dx / d; b.vy -= f * dy / d; });
      P.forEach(function (p) { p.vx += (W / 2 - p.x) * .004; p.vy += (H / 2 - p.y) * .004; p.x += p.vx * .5; p.y += p.vy * .5; p.vx *= .6; p.vy *= .6;
        p.x = Math.max(padx, Math.min(W - padx, p.x)); p.y = Math.max(pady, Math.min(H - pady - 18, p.y)); });
    }
    return (layoutCache[key] = { P: P, E: E });
  }

  function mapUi() {
    var box = $('map'); box.textContent = '';
    var W = box.clientWidth || 700, H = box.clientHeight || 500;
    if (!W || !H) return;
    var L = layout(W, H), N = data.items;
    var svg = sv('svg', { viewBox: '0 0 ' + W + ' ' + H, role: 'group', 'aria-label': 'Map of the projects and ideas on OSOS' });
    var cur = items[sel], near = {}; near[sel] = 1; cur.neighbours.forEach(function (n) { near[n.item] = 1; });
    var idx = {}; N.forEach(function (o, i) { idx[o.id] = i; });
    L.E.forEach(function (e) {
      var a = N[e[0]].id, b = N[e[1]].id, on = mode.focus && (a === sel || b === sel);
      svg.appendChild(sv('line', { x1: L.P[e[0]].x, y1: L.P[e[0]].y, x2: L.P[e[1]].x, y2: L.P[e[1]].y, 'class': 'edge' + (on ? ' on' : '') }));
    });
    var pts = []; data.thread.forEach(function (s) { if (s.item && !s.side && idx[s.item] !== undefined) pts.push(L.P[idx[s.item]].x + ',' + L.P[idx[s.item]].y); });
    svg.appendChild(sv('polyline', { points: pts.join(' '), 'class': 'thr' }));
    N.forEach(function (o, i) {
      var p = L.P[i], r = 9 + Math.sqrt(weight(o)) / 4.5;
      var g = sv('g', { 'class': 'node' + (o.id === sel ? ' sel' : '') + (mode.focus && !near[o.id] ? ' dim' : ''), tabindex: '0', role: 'button', 'aria-label': short(o) + ', ' + kindName(o.kind) });
      g.appendChild(shape(o.kind, p.x, p.y, r));
      var t = sv('text', { x: p.x, y: p.y + r + 15, 'text-anchor': 'middle' }); t.textContent = short(o); g.appendChild(t);
      g.addEventListener('click', function () { go(o.id); });
      g.addEventListener('keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); go(o.id); } });
      svg.appendChild(g);
    });
    box.appendChild(svg);
  }

  function tabs() {
    if ($('tabs')) return;
    var t = el('div', { 'class': 'tabs', id: 'tabs' });
    var bl = el('button', { type: 'button', text: 'List', 'aria-pressed': 'true' }), bm = el('button', { type: 'button', text: 'Map', 'aria-pressed': 'false' });
    function set(m) { document.body.classList.toggle('showmap', m); bl.setAttribute('aria-pressed', !m); bm.setAttribute('aria-pressed', m); if (m) setTimeout(mapUi, 0); }
    bl.onclick = function () { set(false); }; bm.onclick = function () { set(true); };
    t.appendChild(bl); t.appendChild(bm);
    $('stage').insertBefore(t, $('stage').firstChild);
  }

  function render() {
    if (!data) return;
    tabs(); card(); listUi(); mapUi();
    if (pending) {
      pending = false;
      var cd = $('card'), rt = cd.getBoundingClientRect();
      if (rt.top < 70 || rt.top > innerHeight - 120) cd.scrollIntoView({ block: 'start' });
      var h2 = cd.querySelector('h2'); if (h2) { h2.setAttribute('tabindex', '-1'); h2.focus({ preventScroll: true }); }
    }
    document.title = (sel === 'osos' ? '' : short(items[sel]) + ' · ') + 'OSOS (variant B)';
  }
  window.addEventListener('resize', (function (t) { return function () { clearTimeout(t); t = setTimeout(mapUi, 150); }; })());

  /* search */
  var q = $('q'), res = $('results');
  q.addEventListener('input', function () {
    var s = q.value.trim().toLowerCase(); res.textContent = '';
    if (!s || !data) { res.hidden = true; return; }
    data.items.filter(function (o) { return (o.title + ' ' + o.sentence + ' ' + o.paragraph).toLowerCase().indexOf(s) >= 0; }).slice(0, 6).forEach(function (o) {
      var b = el('button', { type: 'button' }, [el('span', { text: short(o) }), el('small', { text: o.sentence.slice(0, 90) })]);
      b.onclick = function () { res.hidden = true; q.value = ''; go(o.id); };
      res.appendChild(el('li', {}, [b]));
    });
    res.appendChild(el('li', {}, [el('a', { href: SITE + '/en/', style: 'display:block;padding:8px 10px', text: 'Search all of the current site' })]));
    res.hidden = false;
  });
  document.addEventListener('click', function (e) { if (!e.target.closest('.search')) res.hidden = true; });

  fetch('../content.json').then(function (r) { return r.json(); }).then(function (d) {
    data = d; (d.extras || []).forEach(function (o) { items[o.id] = o; }); d.items.forEach(function (o) { items[o.id] = o; });
    $('lead').textContent = items.osos.sentence;
    readHash(); render();
  }).catch(function () { $('card').textContent = 'The content file could not be loaded. Try ' + SITE + '/en/'; });
})();
