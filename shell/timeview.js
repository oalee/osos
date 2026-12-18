/* Science through time (tools/time_view.py, design docs/design/science-through-time.md): the moments of site/map/history.yml drawn
   left to right on a time axis, one lane per field, with the links between them. Time runs left to right in every language; only
   the text follows the language. Without this script the page is the dated list. No library. AI draft, not reviewed by a person. */
(function () {
  'use strict';
  var root = document.getElementById('tv'), src = document.getElementById('tv-data');
  if (!root || !src) return;
  var D = JSON.parse(src.textContent), W = D.words, fa = D.lang === 'fa';
  var NS = 'http://www.w3.org/2000/svg';
  var qs = new URLSearchParams(location.search), stress = Math.min(+qs.get('stress') || 0, 20000);
  var reduce = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  function dg(s) { s = String(s); return fa ? s.replace(/\d/g, function (c) { return '۰۱۲۳۴۵۶۷۸۹'[c]; }) : s; }
  function yr(y) { y = Math.round(y); return y < 0 ? W.bce.replace('{n}', dg(-y)) : dg(y); }
  function el(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  function sv(tag, at) { var e = document.createElementNS(NS, tag); for (var k in at) e.setAttribute(k, at[k]); return e; }
  function mark(s) { return '<svg class="tv-mark" viewBox="0 0 18 18" width="18" height="18" aria-hidden="true">' + D.marks[s] + '</svg>'; }

  var nodes = D.nodes, links = D.links, lanes = D.lanes, laneIx = {};
  lanes.forEach(function (l, i) { laneIx[l.id] = i; });
  if (stress) {   /* made-up dots, to see the picture when it is full: never real moments, and the picture says so */
    var seed = 7, rnd = function () { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
    nodes = []; links = [];
    for (var i = 0; i < stress; i++) {
      var u = rnd(), y = Math.round(2026 - Math.pow(3900, u * u) + 1), r = rnd();
      nodes.push({id: 't' + i, lane: lanes[Math.floor(rnd() * lanes.length)].id, y: y, n: 'Test ' + (i + 1), w: yr(y), s: ['accepted', 'accepted', 'accepted', 'doubted', 'overlooked', 'replaced'][Math.floor(rnd() * 6)], k: r < 0.03 ? 1 : r < 0.15 ? 2 : 3, st: ''});
    }
    nodes.sort(function (a, b) { return a.y - b.y; });
    for (i = 0; i < stress / 3; i++) { var a = Math.floor(rnd() * (stress - 40)), b = a + 1 + Math.floor(rnd() * 39); if (nodes[a].y < nodes[b].y) links.push({f: nodes[a].id, t: nodes[b].id, k: ['built_on', 'built_on', 'challenged', 'accepted_later'][Math.floor(rnd() * 4)]}); }
  }
  var byId = {}; nodes.forEach(function (n, i) { byId[n.id] = n; n.i = i; n.li = laneIx[n.lane]; });
  links = links.filter(function (l) { return byId[l.f] && byId[l.t]; });

  /* ---- the scale: even years inside a period; a period is drawn wider when more happened in it ---- */
  var B = D.scale, Y0 = B[0], Y1 = B[B.length - 1], even = false, F = [];
  function scale() {
    var n = B.length - 1, cnt = [], tot = 0, sh = [], i;
    for (i = 0; i < n; i++) cnt.push(0.6);
    nodes.forEach(function (m) { for (var j = 0; j < n; j++) if (m.y >= B[j] && (m.y < B[j + 1] || j === n - 1)) { cnt[j]++; break; } });
    cnt.forEach(function (c) { tot += c; });
    for (i = 0; i < n; i++) { var lin = (B[i + 1] - B[i]) / (Y1 - Y0); sh.push(even ? lin : 0.3 * lin + 0.7 * cnt[i] / tot); }
    F = [0]; for (i = 0; i < n; i++) F.push(F[i] + sh[i]);
  }
  function frac(y) { y = Math.max(Y0, Math.min(Y1, y)); for (var i = 0; i < B.length - 1; i++) if (y <= B[i + 1]) return F[i] + (F[i + 1] - F[i]) * (y - B[i]) / (B[i + 1] - B[i]); return 1; }
  function yearAt(f) { f = Math.max(0, Math.min(1, f)); for (var i = 0; i < F.length - 1; i++) if (f <= F[i + 1]) return B[i] + (B[i + 1] - B[i]) * (f - F[i]) / ((F[i + 1] - F[i]) || 1); return Y1; }

  /* ---- the parts of the view ---- */
  var scroller = root.querySelector('.tv-scroll'), canvas = root.querySelector('.tv-canvas'), laneBox = root.querySelector('.tv-lanes');
  var scrub = root.querySelector('.tv-scrub'), card = root.querySelector('.tv-card'), tools = document.querySelector('.tv-tools');
  var ZOOMS = [1, 1.6, 2.5, 4, 6, 9, 14, 22, 34, 52, 80], zi = 0, sel = null, items = [], pos = {}, geo = {}, drawn = null;
  function phone() { return window.innerWidth < 760; }

  function tool(label, text, fn) { var b = el('button', 'tv-tool', text); b.type = 'button'; b.setAttribute('aria-label', label); b.title = label; b.addEventListener('click', fn); tools.appendChild(b); return b; }
  var bOut = tool(W.zoom_out, '−', function () { zoom(zi - 1); }), bIn = tool(W.zoom_in, '+', function () { zoom(zi + 1); });
  var bFit = tool(W.fit, W.fit, function () { zoom(0); });
  var bScale = tool(W.scale_dense, W.scale_dense, function () { even = !even; bScale.textContent = even ? W.scale_even : W.scale_dense; bScale.setAttribute('aria-label', bScale.textContent); var c = centre(); layout(); recentre(c); });
  bFit.classList.add('wide'); bScale.classList.add('wide');
  if (stress) { var warn = el('p', 'tv-stress', W.stress.replace('{n}', dg(stress))); root.insertBefore(warn, root.firstChild); }

  /* ---- layout: where every dot, name and group sits at this zoom ---- */
  /* Measure the actual typefaces once per layout, including the smaller year.
     A canvas avoids adding thousands of measuring elements in the stress view. */
  var ctx = document.createElement('canvas').getContext('2d');
  function labelWidth(cls) {
    var probe = el(cls === 'tv-c' ? 'button' : 'span', cls);
    probe.innerHTML = '<b></b><i></i>';
    canvas.appendChild(probe);
    function font(e) {
      var style = getComputedStyle(e);
      return style.fontWeight + ' ' + style.fontSize + ' ' + style.fontFamily;
    }
    var nameFont = font(probe.firstChild), countFont = font(probe.lastChild);
    probe.remove();
    return function (name, count) {
      ctx.font = nameFont;
      var width = ctx.measureText(name).width;
      ctx.font = countFont;
      return Math.ceil(width + ctx.measureText(count).width) + (cls === 'tv-c' ? 28 : 10);
    };
  }
  function layout() {
    scale();
    var vw = scroller.clientWidth, ph = phone(), todayW = ph ? 196 : 250, padL = 14;
    var timeW = Math.max(vw - todayW - padL, 320) * ZOOMS[zi], head = ph ? 15 : 17, rowH = ph ? 33 : 37, chipH = ph ? 21 : 23, axisH = 30;
    var perLane = lanes.map(function (l) { return D.today.filter(function (t) { return t.lane === l.id; }); });
    var top = axisH, tops = [], hs = [];
    lanes.forEach(function (l, i) { var h = Math.max(head + 2 * rowH + 4, head + Math.max(1, perLane[i].length) * chipH + 8); tops.push(top); hs.push(h); top += h; });
    geo = {vw: vw, padL: padL, timeW: timeW, todayW: todayW, W: padL + timeW + todayW, H: top, tops: tops, hs: hs, head: head, rowH: rowH, chipH: chipH, axisH: axisH, perLane: perLane, ph: ph};
    var X = function (y) { return padL + frac(y) * timeW; };
    geo.X = X;
    var momentWidth = labelWidth('tv-lb'), clusterWidth = labelWidth('tv-c');
    var S = 19, BIN = 100, end = padL + timeW;
    items = []; pos = {};
    lanes.forEach(function (l, li) {
      var ns = nodes.filter(function (n) { return n.li === li; }).map(function (n) { return {n: n, x: X(n.y)}; }).sort(function (a, b) { return a.x - b.x || a.n.i - b.n.i; });
      var rows = [tops[li] + head + rowH - 12, tops[li] + head + rowH + 12], out = [], g = [];
      function group(m, cx) {
        var best = m.reduce(function (p, o) { return o.n.k < p.n.k ? o : p; }, m[0]);
        out.push({type: 'c', x: cx, members: m.map(function (o) { return o.n; }), best: best.n, y: tops[li] + head + rowH - 2, li: li});
      }
      function flush() {   /* a run of dots too close to tell apart: one or two stay dots; three or more become groups, one per 100px of the run */
        if (!g.length) return;
        if (g.length < 3) g.forEach(function (o) { out.push({type: 'n', n: o.n, x: o.x}); });
        else if (g[g.length - 1].x - g[0].x < BIN) group(g, Math.max(BIN / 2 - 6, (g[0].x + g[g.length - 1].x) / 2));
        else {
          var bins = {}, keys = [];
          g.forEach(function (o) { var k = Math.floor(o.x / BIN); if (!bins[k]) { bins[k] = []; keys.push(k); } bins[k].push(o); });
          keys.forEach(function (k) { group(bins[k], k * BIN + BIN / 2); });
        }
        g = [];
      }
      ns.forEach(function (o) { if (g.length && o.x - g[g.length - 1].x > S * 0.55) flush(); g.push(o); });
      flush();
      var boxes = [[], []];
      function free(r, a, b, me) { for (var q = 0; q < boxes[r].length; q++) { var bx = boxes[r][q]; if (bx[2] !== me && a < bx[1] && b > bx[0]) return false; } return true; }
      out.forEach(function (it, ix) {
        it.li = li; it.ord = ix;
        if (it.type !== 'c') return;
        it.count = '+' + dg(it.members.length - 1);
        it.w = clusterWidth(it.best.n, it.count);
        it.x = Math.max(it.w / 2 + 2, Math.min(it.x, end - it.w / 2 - 2));
        boxes[0].push([it.x - it.w / 2 - 4, it.x + it.w / 2 + 4, it]); boxes[1].push([it.x - it.w / 2 - 4, it.x + it.w / 2 + 4, it]);
        it.members.forEach(function (m) { pos[m.id] = it; });
      });
      /* the most important moments choose first: a row where the dot is free and the name fits; the others take what is left, without a name if need be */
      out.filter(function (it) { return it.type === 'n'; }).sort(function (a, b) { return a.n.k - b.n.k || a.x - b.x; }).forEach(function (it) {
        var w = momentWidth(it.n.n, yr(it.n.y)), tries = [it.x - w / 2, it.x - 9, it.x - w + 9], pref = it.ord % 2, got = null, dotRow = null;
        for (var rr = 0; rr < 2 && !got; rr++) {
          var r = rr ? 1 - pref : pref;
          if (!free(r, it.x - S / 2, it.x + S / 2, it)) continue;
          if (dotRow == null) dotRow = r;
          for (var t = 0; t < tries.length && !got; t++) { var a = Math.max(2, Math.min(tries[t], end - w - 2)), b = a + w; if (b <= end && free(r, a, b, it)) got = [r, a]; }
        }
        it.row = got ? got[0] : (dotRow == null ? pref : dotRow); it.y = rows[it.row]; it.lb = got ? got[1] : null; it.lw = w;
        boxes[it.row].push([it.x - S / 2, it.x + S / 2, it]); if (got) boxes[it.row].push([got[1] - 3, got[1] + w + 3, it]);
        pos[it.n.id] = it;
      });
      items = items.concat(out);
    });
    items.forEach(function (it, i) { it.ix = i; });
    canvas.style.width = geo.W + 'px'; canvas.style.height = geo.H + 'px';
    laneBox.innerHTML = '';
    lanes.forEach(function (l, i) { var s = el('span', 'tv-lname', l.name); s.style.top = (tops[i] + 1) + 'px'; s.dir = fa ? 'rtl' : 'ltr'; laneBox.appendChild(s); });
    drawn = null; render(); drawScrub();
    bOut.disabled = zi === 0; bIn.disabled = zi >= maxZoom();
  }
  function maxZoom() { return stress ? ZOOMS.length - 1 : 7; }

  /* ---- drawing. Up to 700 things everything is drawn once; above that only what is near the window (a full graph stays light) ---- */
  function render() {
    var cull = items.length > 700, sl = scroller.scrollLeft, a = cull ? sl - geo.vw : -1e9, b = cull ? sl + 2 * geo.vw : 1e9;
    if (drawn && (!cull || (sl - geo.vw * 0.5 >= drawn[0] && sl + geo.vw * 1.5 <= drawn[1]))) return;
    drawn = [a, b];
    var keep = document.activeElement && canvas.contains(document.activeElement) ? document.activeElement.getAttribute('data-key') : null;
    canvas.innerHTML = '';
    var g = sv('svg', {width: geo.W, height: geo.H, 'aria-hidden': 'true', class: 'tv-svg'});
    g.innerHTML = '<defs><marker id="tv-arr" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto"><path d="M1 1l6 3-6 3" class="tv-arrh"/></marker>' +
      '<marker id="tv-arrw" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto"><path d="M1 1l6 3-6 3" class="tv-arrh w"/></marker></defs>';
    var X = geo.X, i, endX = geo.padL + geo.timeW;
    lanes.forEach(function (l, li) {   /* the lanes: a band, a faint line through it, dotted into today */
      g.appendChild(sv('rect', {x: 0, y: geo.tops[li], width: geo.W, height: geo.hs[li], class: 'tv-band' + (li % 2 ? ' odd' : '')}));
      var my = geo.tops[li] + geo.head + geo.rowH;
      g.appendChild(sv('path', {d: 'M' + (endX - 30) + ' ' + my + 'H' + (endX + 6), class: 'tv-spine dot'}));
    });
    var lastLab = -1e9;
    for (i = 0; i < B.length; i++) {   /* the periods of the axis: a tick at every change of stretch, a year where there is room */
      var x = X(B[i]);
      if (x < a - 200 || x > b + 200) continue;
      g.appendChild(sv('path', {d: 'M' + x + ' ' + (geo.axisH - 6) + 'V' + geo.H, class: 'tv-tick'}));
      if (x - lastLab > (fa ? 96 : 62) && i < B.length - 1) { var t = sv('text', fa ? {x: x + 4, y: 19, class: 'tv-year', direction: 'rtl', 'text-anchor': 'end'} : {x: x + 4, y: 19, class: 'tv-year'}); t.textContent = yr(B[i]); g.appendChild(t); lastLab = x; }
    }
    var STEPS = [1, 2, 5, 10, 20, 25, 50, 100, 200, 250, 500], gapPx = fa ? 104 : 74;
    for (i = 0; i < B.length - 1; i++) {   /* zoomed in: years inside a period, at an even step */
      var xa = X(B[i]), xb = X(B[i + 1]), span = B[i + 1] - B[i], st = 0;
      if (xb < a || xa > b || xb - xa < 2 * gapPx) continue;
      for (var q = 0; q < STEPS.length && !st; q++) if (STEPS[q] < span && (xb - xa) * STEPS[q] / span >= gapPx) st = STEPS[q];
      if (!st) continue;
      for (var yy = Math.ceil((B[i] + 1) / st) * st; yy < B[i + 1]; yy += st) {
        var xm = X(yy); if (xm - xa < gapPx || xb - xm < gapPx * 0.8 || xm < a || xm > b) continue;
        g.appendChild(sv('path', {d: 'M' + xm + ' ' + (geo.axisH - 4) + 'v5', class: 'tv-tick minor'}));
        var tm = sv('text', fa ? {x: xm, y: 19, class: 'tv-year minor', direction: 'rtl', 'text-anchor': 'middle'} : {x: xm, y: 19, class: 'tv-year minor', 'text-anchor': 'middle'}); tm.textContent = yr(yy); g.appendChild(tm);
      }
    }
    g.appendChild(sv('rect', {x: endX, y: 0, width: geo.todayW, height: geo.H, class: 'tv-todaybg'}));
    var edges = sv('g', {class: 'tv-edges'}); g.appendChild(edges);
    items.forEach(function (it) {   /* spans of years and the dashed tails to a later acceptance */
      if (it.type !== 'n' || it.x < a - 400 || it.x > b) return;
      if (it.n.to != null) g.appendChild(sv('rect', {x: it.x, y: it.y - 4, width: Math.max(6, X(it.n.to) - it.x), height: 8, rx: 4, class: 'tv-span'}));
      if (it.n.lt) { var lx = X(it.n.lt); var p = sv('path', {d: 'M' + (it.x + 9) + ' ' + it.y + 'H' + (lx - 5), class: 'tv-tail', 'data-of': it.n.id}); g.appendChild(p); var c = sv('circle', {cx: lx, cy: it.y, r: 4, class: 'tv-tailend', 'data-of': it.n.id}); var ti = sv('title', {}); ti.textContent = it.n.ltt || ''; c.appendChild(ti); g.appendChild(c); }
    });
    links.forEach(function (l) {   /* the links: drawn only between two dots that are both shown as themselves */
      var p = pos[l.f], q = pos[l.t];
      if (!p || !q || p.type !== 'n' || q.type !== 'n' || q.x < a || p.x > b) return;
      var x1 = p.x + 8, x2 = q.x - 9, dx = Math.max(26, (x2 - x1) * 0.45), d;
      if (x2 - x1 < 24) d = 'M' + p.x + ' ' + (p.y + (q.y > p.y ? 8 : -8)) + 'L' + q.x + ' ' + (q.y + (q.y > p.y ? -9 : 9));
      else d = 'M' + x1 + ' ' + p.y + 'C' + (x1 + dx) + ' ' + p.y + ' ' + (x2 - dx) + ' ' + q.y + ' ' + x2 + ' ' + q.y;
      var e = sv('path', {d: d, class: 'tv-e tv-e-' + l.k + (l.d ? ' dis' : ''), 'data-f': l.f, 'data-t': l.t, 'marker-end': 'url(#tv-arr' + (l.k === 'challenged' ? 'w' : '') + ')'});
      edges.appendChild(e);
      if (l.k === 'challenged' && x2 - x1 >= 24) { var mx = (x1 + x2) / 2, my = (p.y + q.y) / 2; edges.appendChild(sv('path', {d: 'M' + (mx - 3.5) + ' ' + (my - 3.5) + 'l7 7M' + (mx + 3.5) + ' ' + (my - 3.5) + 'l-7 7', class: 'tv-ex', 'data-f': l.f, 'data-t': l.t})); }
    });
    canvas.appendChild(g);
    var e1 = el('span', 'tv-end tv-end-a', W.earlier); e1.style.left = (geo.padL + 2) + 'px'; canvas.appendChild(e1);
    var frag = document.createDocumentFragment();
    items.forEach(function (it) {
      if (it.x < a || it.x > b) return;
      var bt = el('button', it.type === 'n' ? 'tv-n tv-s-' + it.n.s : 'tv-c'); bt.type = 'button'; bt.tabIndex = -1;
      bt.style.left = it.x + 'px'; bt.style.top = it.y + 'px';
      if (it.type === 'n') {
        bt.setAttribute('data-id', it.n.id); bt.setAttribute('data-key', it.n.id);
        bt.setAttribute('aria-label', it.n.n + ', ' + it.n.w + ', ' + lanes[it.li].name + (it.n.st ? '. ' + it.n.st : ''));
        bt.setAttribute('aria-pressed', sel === it.n.id ? 'true' : 'false');
        bt.innerHTML = mark(it.n.s);
        var lb = el('span', 'tv-lb' + (it.lb == null ? ' hid' : '')); lb.dir = fa ? 'rtl' : 'ltr';
        lb.appendChild(el('b', null, it.n.n)); lb.appendChild(el('i', null, yr(it.n.y)));
        if (it.lb != null) {
          if (!it.row) lb.classList.add('above');
          lb.style.left = (it.lb - it.x + 14) + 'px';
          lb.style.width = it.lw + 'px';
        }
        bt.appendChild(lb);
      } else {
        var lo = it.members[0].y, hi = it.members[it.members.length - 1].y;
        bt.setAttribute('data-key', 'c' + it.ix); bt.dir = fa ? 'rtl' : 'ltr';
        bt.style.width = it.w + 'px';
        bt.setAttribute('aria-label', W.cluster.replace('{n}', dg(it.members.length)).replace('{a}', yr(lo)).replace('{b}', yr(hi)));
        bt.title = bt.getAttribute('aria-label');
        bt.appendChild(el('b', null, it.best.n)); bt.appendChild(el('i', null, it.count));
      }
      bt._it = it; frag.appendChild(bt);
    });
    canvas.appendChild(frag);
    /* today: where each lane meets the open problems, papers and questions of OSOS */
    var th = el('p', 'tv-todayh'); th.style.left = (endX + 10) + 'px'; th.style.width = (geo.todayW - 16) + 'px'; th.dir = fa ? 'rtl' : 'ltr';
    th.appendChild(el('b', null, W.today_h)); canvas.appendChild(th);
    lanes.forEach(function (l, li) {
      var ul = el('ul', 'tv-today'); ul.dir = fa ? 'rtl' : 'ltr'; ul.style.left = (endX + 10) + 'px'; ul.style.top = (geo.tops[li] + geo.head) + 'px'; ul.style.width = (geo.todayW - 18) + 'px';
      if (!geo.perLane[li].length) ul.appendChild(el('li', 'none', W.today_none));
      geo.perLane[li].forEach(function (t) { var li2 = el('li'), a2 = el('a', null, t.text); a2.href = t.href; a2.title = W['kind_' + t.kind] + ': ' + t.full; li2.style.height = geo.chipH + 'px'; li2.appendChild(a2); ul.appendChild(li2); });
      canvas.appendChild(ul);
    });
    paint();
    if (keep) { var k = canvas.querySelector('[data-key="' + keep + '"]'); if (k) k.focus({preventScroll: true}); }
    roving();
  }
  function roving() {
    var cur = canvas.querySelector('button[tabindex="0"]'); if (cur) return;
    var first = (sel && canvas.querySelector('.tv-n[data-id="' + sel + '"]')) || canvas.querySelector('.tv-n, .tv-c'); if (first) first.tabIndex = 0;
  }
  function paint() {   /* the chosen moment: its dot, its links and the dots they reach stand out, the rest steps back */
    var rel = {};
    links.forEach(function (l) { if (l.f === sel) rel[l.t] = 1; if (l.t === sel) rel[l.f] = 1; });
    canvas.classList.toggle('has-sel', !!sel);
    Array.prototype.forEach.call(canvas.querySelectorAll('.tv-n'), function (b) { var id = b.getAttribute('data-id'); b.setAttribute('aria-pressed', id === sel ? 'true' : 'false'); b.classList.toggle('rel', !!rel[id]); });
    Array.prototype.forEach.call(canvas.querySelectorAll('[data-f]'), function (p) { p.classList.toggle('on', p.getAttribute('data-f') === sel || p.getAttribute('data-t') === sel); });
    Array.prototype.forEach.call(canvas.querySelectorAll('[data-of]'), function (p) { p.classList.toggle('on', p.getAttribute('data-of') === sel); });
  }

  /* ---- the scrubber: the whole of time in one strip, with the window you are looking through ---- */
  var win, strip;
  function drawScrub() {
    scrub.innerHTML = '';
    strip = sv('svg', {viewBox: '0 0 1000 ' + (lanes.length * 6 + 16), preserveAspectRatio: 'none', class: 'tv-strip', 'aria-hidden': 'true'});
    var step = Math.max(1, Math.floor(nodes.length / 1500));
    nodes.forEach(function (n, i) { if (i % step) return; strip.appendChild(sv('rect', {x: geo.X(n.y) / geo.W * 1000 - 1.5, y: 4 + n.li * 6, width: 3, height: 4, class: 'tv-sd'})); });
    strip.appendChild(sv('rect', {x: (geo.padL + geo.timeW) / geo.W * 1000, y: 0, width: geo.todayW / geo.W * 1000, height: lanes.length * 6 + 16, class: 'tv-todaybg'}));
    scrub.appendChild(strip);
    var last = -1;
    [B[0], -500, 500, 1500, 1800, 1900].forEach(function (y) { var p = geo.X(y) / geo.W * 100; if (p - last < (geo.ph ? 17 : 8)) return; last = p; var s = el('span', 'tv-sy', yr(y)); s.dir = fa ? 'rtl' : 'ltr'; s.style.left = p + '%'; scrub.appendChild(s); });
    var t = el('span', 'tv-sy tv-syt', W.today); t.style.left = ((geo.padL + geo.timeW) / geo.W * 100) + '%'; scrub.appendChild(t);
    win = el('div', 'tv-win'); win.tabIndex = 0; win.setAttribute('role', 'slider'); win.setAttribute('aria-label', W.scrub); win.setAttribute('aria-valuemin', '0'); win.setAttribute('aria-valuemax', '100');
    scrub.appendChild(win); syncWin();
    win.addEventListener('keydown', function (e) {
      var st = geo.vw * 0.25, k = e.key;
      if (k === 'ArrowRight' || k === 'ArrowUp') scroller.scrollLeft += st; else if (k === 'ArrowLeft' || k === 'ArrowDown') scroller.scrollLeft -= st;
      else if (k === 'PageDown') scroller.scrollLeft += geo.vw; else if (k === 'PageUp') scroller.scrollLeft -= geo.vw;
      else if (k === 'Home') scroller.scrollLeft = 0; else if (k === 'End') scroller.scrollLeft = geo.W; else if (k === '+' || k === '=') zoom(zi + 1); else if (k === '-') zoom(zi - 1); else return;
      e.preventDefault();
    });
  }
  function syncWin() {
    if (!win) return;
    var sl = scroller.scrollLeft, max = Math.max(1, geo.W - geo.vw);
    win.style.left = (sl / geo.W * 100) + '%'; win.style.width = Math.min(100, geo.vw / geo.W * 100) + '%';
    var a = yearAt((sl - geo.padL) / geo.timeW), bx = (sl + geo.vw - geo.padL) / geo.timeW, b = bx >= 1 ? W.today : yr(yearAt(bx));
    win.setAttribute('aria-valuenow', String(Math.round(sl / max * 100)));
    win.setAttribute('aria-valuetext', W.scrub_text.replace('{a}', yr(a)).replace('{b}', b));
  }
  var drag = null;
  scrub.addEventListener('pointerdown', function (e) {
    var r = scrub.getBoundingClientRect(), f = (e.clientX - r.left) / r.width, wl = scroller.scrollLeft / geo.W, ww = geo.vw / geo.W;
    if (f < wl || f > wl + ww) { scroller.scrollLeft = f * geo.W - geo.vw / 2; wl = scroller.scrollLeft / geo.W; }
    drag = f - wl; scrub.setPointerCapture(e.pointerId); e.preventDefault();
  });
  scrub.addEventListener('pointermove', function (e) { if (drag == null) return; var r = scrub.getBoundingClientRect(); scroller.scrollLeft = ((e.clientX - r.left) / r.width - drag) * geo.W; });
  ['pointerup', 'pointercancel'].forEach(function (t) { scrub.addEventListener(t, function () { drag = null; }); });
  var tick = false;
  scroller.addEventListener('scroll', function () { if (tick) return; tick = true; requestAnimationFrame(function () { tick = false; syncWin(); render(); }); });
  scroller.addEventListener('wheel', function (e) { if (!e.ctrlKey) return; e.preventDefault(); zoom(zi + (e.deltaY < 0 ? 1 : -1)); }, {passive: false});

  function centre() { return (scroller.scrollLeft + geo.vw / 2 - geo.padL) / geo.timeW; }
  function recentre(c) { scroller.scrollLeft = geo.padL + c * geo.timeW - geo.vw / 2; syncWin(); render(); }
  function zoom(i, at) {
    i = Math.max(0, Math.min(maxZoom(), i)); if (i === zi && at == null) return;
    var c = at != null ? at : (sel && pos[sel] ? (pos[sel].x - geo.padL) / geo.timeW : centre());
    zi = i; layout(); recentre(c); state();
  }
  function show(it) { var m = 70; if (it.x < scroller.scrollLeft + m) scroller.scrollLeft = it.x - m; else if (it.x > scroller.scrollLeft + geo.vw - m) scroller.scrollLeft = it.x - geo.vw + m; render(); }
  function focusItem(it) {
    show(it); var b = canvas.querySelector('[data-key="' + (it.type === 'n' ? it.n.id : 'c' + it.ix) + '"]'); if (!b) return;
    Array.prototype.forEach.call(canvas.querySelectorAll('button[tabindex="0"]'), function (x) { x.tabIndex = -1; }); b.tabIndex = 0; b.focus({preventScroll: true});
  }

  /* ---- choosing a moment: its card is the same text as in the dated list ---- */
  function choose(id, focus) {
    if (!byId[id]) return;
    sel = id; var it = pos[id];
    if (it && it.type === 'c') { var z = zi; while (pos[id].type === 'c' && z < maxZoom()) { z++; zi = z; layout(); } it = pos[id]; recentre((it.x - geo.padL) / geo.timeW); }
    if (it) show(it);
    paint(); fill(); state();
    if (focus && it && it.type === 'n') focusItem(it);
  }
  function fill() {
    card.innerHTML = '';
    var li = document.getElementById('m-' + sel), n = byId[sel];
    if (!sel || !n) { card.appendChild(el('p', 'tv-pick', W.pick)); card.classList.remove('open'); return; }
    var bar = el('div', 'tv-cbar'), mk = function (txt, lab, fn, dis) { var b = el('button', 'tv-tool', txt); b.type = 'button'; b.setAttribute('aria-label', lab); b.title = lab; b.disabled = !!dis; b.addEventListener('click', fn); bar.appendChild(b); return b; };
    mk('←', W.prev, function () { choose(nodes[n.i - 1].id); }, n.i === 0);
    mk('→', W.next, function () { choose(nodes[n.i + 1].id); }, n.i === nodes.length - 1);
    mk('×', W.close, function () { sel = null; paint(); fill(); state(); }).classList.add('x');
    card.appendChild(bar);
    var body = el('div', 'tv-cbody');
    if (li) { body.innerHTML = li.innerHTML; var h = body.querySelector('h3'); if (h) { var h2 = el('h2'); h2.innerHTML = h.innerHTML; h.parentNode.replaceChild(h2, h); } }
    else { body.appendChild(el('h2', null, n.n)); body.appendChild(el('p', null, n.w)); }
    card.appendChild(body); card.classList.add('open');
  }
  function state() {
    var h = [];
    if (sel) h.push('at=' + sel); if (zi) h.push('z=' + zi); if (view === 'list') h.push('v=list');
    try { history.replaceState(null, '', location.pathname + location.search + (h.length ? '#' + h.join('&') : '')); } catch (e) {}
  }
  canvas.addEventListener('click', function (e) {
    var b = e.target.closest && e.target.closest('.tv-n, .tv-c'); if (!b) return;
    if (b._it.type === 'c') { zoom(zi + 1, (b._it.x - geo.padL) / geo.timeW); return; }
    choose(b.getAttribute('data-id')); b.tabIndex = 0;
    if (geo.ph && card.scrollIntoView) card.scrollIntoView({block: 'nearest', behavior: reduce ? 'auto' : 'smooth'});   /* on a phone the card sits under the picture: bring it into sight */
  });
  card.addEventListener('click', function (e) { var a = e.target.closest && e.target.closest('a[data-go]'); if (!a) return; e.preventDefault(); choose(a.getAttribute('data-go'), true); });
  canvas.addEventListener('keydown', function (e) {
    var b = e.target.closest && e.target.closest('.tv-n, .tv-c'); if (!b) return;
    var it = b._it, k = e.key, to = null, same;
    if (k === 'ArrowRight' || k === 'ArrowLeft') {   /* right is later, left is earlier, in every language: the keys follow the picture */
      same = items.filter(function (o) { return o.li === it.li; }); to = same[same.indexOf(it) + (k === 'ArrowRight' ? 1 : -1)];
    } else if (k === 'ArrowDown' || k === 'ArrowUp') {
      var li = it.li + (k === 'ArrowDown' ? 1 : -1);
      items.forEach(function (o) { if (o.li === li && (!to || Math.abs(o.x - it.x) < Math.abs(to.x - it.x))) to = o; });
    } else if (k === 'Home') to = items.reduce(function (p, o) { return o.x < p.x ? o : p; }, it);
    else if (k === 'End') to = items.reduce(function (p, o) { return o.x > p.x ? o : p; }, it);
    else if (k === '+' || k === '=') { zoom(zi + 1); e.preventDefault(); return; }
    else if (k === '-') { zoom(zi - 1); e.preventDefault(); return; }
    else if (k === 'Escape') { sel = null; paint(); fill(); state(); return; }
    else return;
    e.preventDefault(); if (to) focusItem(to);
  });

  /* ---- picture or dated list: two peers. The list is always on the page; the switch only hides the picture ---- */
  var view = 'time', tabs = document.querySelector('.tv-tabs'), list = document.getElementById('list');
  function setView(v) {
    view = v; root.hidden = v === 'list'; tools.hidden = v === 'list';
    Array.prototype.forEach.call(tabs.querySelectorAll('.tv-tab'), function (t) { t.setAttribute('aria-pressed', t.getAttribute('data-view') === v ? 'true' : 'false'); });
    if (v === 'time') layout();
    state();
  }
  tabs.hidden = false;
  tabs.addEventListener('click', function (e) { var t = e.target.closest('.tv-tab'); if (t) setView(t.getAttribute('data-view')); });

  function fromHash() {
    var h = {}; location.hash.replace(/^#/, '').split('&').forEach(function (p) { var kv = p.split('='); h[kv[0]] = kv[1]; });
    return h;
  }
  var h0 = fromHash();
  root.hidden = false; document.documentElement.classList.add('tv-js');
  zi = h0.z ? Math.max(0, Math.min(maxZoom(), +h0.z || 0)) : (phone() ? 3 : (stress ? 0 : 0));
  layout();
  if (h0.v === 'list') setView('list');
  if (h0.at && byId[h0.at]) choose(h0.at); else fill();
  window.addEventListener('hashchange', function () { var h = fromHash(); if (h.at && h.at !== sel) choose(h.at); });
  var rt = null, lastW = window.innerWidth;
  window.addEventListener('resize', function () { if (window.innerWidth === lastW) return; lastW = window.innerWidth; clearTimeout(rt); rt = setTimeout(function () { if (view !== 'time') return; var c = centre(); layout(); recentre(c); }, 120); });
  if (document.fonts) document.fonts.ready.then(function () { if (view === 'time') layout(); });
  void list;
})();
