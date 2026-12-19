/* Design trials over the timeline's dated records. AI draft, not reviewed by a person. */
(() => {
  'use strict';
  const clamp = (x, lo, hi) => Math.max(lo, Math.min(hi, x));
  const inks = ['#2475b5', '#8845a5', '#bf591c', '#008578', '#bc3853', '#65751f'];

  // Each year has one x, including simultaneous interchanges. Busy years
  // get space in proportion to the number of distinct dates, not their labels.
  function network({nodes, lanes, links, end}) {
    const dates = [...new Set(nodes.map(n => n.y).concat(end))];
    const byId = new Map(nodes.map(n => [n.id, n]));
    for (const [i, lane] of lanes.entries()) {
      lane.index = i;
      lane.ink = inks[i % inks.length];
      lane.nodes = nodes.filter(n => n.lane === lane.id);
      for (const [j, n] of lane.nodes.entries()) {
        n.field = lane;
        n.order = j;
        n.f = .85 * dates.indexOf(n.y) / (dates.length - 1) + .15 * (n.y - dates[0]) / (end - dates[0]);
        n.neighbors = [];
      }
    }
    const edges = [];
    for (const link of links) {
      const a = byId.get(link.f), b = byId.get(link.t);
      if (!a || !b) continue;
      a.neighbors.push(b);
      b.neighbors.push(a);
      const transfer = a.field !== b.field;
      if (transfer) a.transfer = b.transfer = true;
      edges.push({a, b, transfer, disputed: link.d, kind: link.k});
    }
    return {nodes, lanes, edges, byId};
  }

  function layout(graph, metro, current, field, zoom, width, measure) {
    const {nodes, lanes, edges} = graph;
    const compact = width < 600, row = compact ? 61 : 70;
    const height = row * lanes.length + 36;
    const center = 18 + height / 2;
    const left = clamp(current.f - .5 / zoom, 0, 1 - 1 / zoom);
    const x = f => 17 + (f - left) * zoom * (width - 42);
    const paths = [], points = [], labels = [];
    const move = n => 'M' + n.x + ' ' + n.cy;
    const bend = (p, q, rise = 0) => {
      const dx = (q.x - p.x) * .46;
      return 'C' + (p.x + dx) + ' ' + (p.cy + rise) + ' ' +
        (q.x - dx) + ' ' + (q.cy + rise) + ' ' + q.x + ' ' + q.cy;
    };
    function route(lane, path, cls) {
      paths.push({path, cls, ink: lane.ink, muted: field && field !== lane});
    }
    const related = n => current.neighbors.includes(n);
    const visible = n => metro || n === current || related(n) || n.transfer ||
      n.k <= 1 + Math.log2(zoom) || n.field === field;
    for (const lane of lanes) {
      const offset = (lane.index - (lanes.length - 1) / 2) * row;
      const stops = lane.nodes.filter(visible);
      for (const n of lane.nodes) {
        n.x = x(n.f);
        // The six field guides grow apart as time passes. Historical
        // connections use only the separately sourced edges below.
        const spread = .24 + .76 * Math.sin(Math.min(1, n.f * 1.17) * Math.PI / 2);
        const drift = Math.sin(n.order * 2.4 + lane.index) * (compact ? 8 : 13);
        const step = (Math.floor(n.f * 5 + lane.index / 3) % 2 ? 1 : -1) * 10;
        n.cy = center + (metro ? offset + step : n.f ? offset * spread + drift : 0);
        if (visible(n) && n.x >= 8 && n.x <= width - 8) points.push(n);
      }
      if (!stops.length) continue;
      let p = {x:x(0), cy:center};
      let path = metro ? move(stops[0]) : move(p);
      if (metro) p = stops[0];
      const tip = {x:x(1) + 10, cy:center + offset};
      for (const q of stops.concat(tip)) {
        if (metro) {
          const mid = (p.x + q.x) / 2;
          const radius = Math.min(Math.abs(q.cy - p.cy) / 2, (q.x - p.x) / 2);
          path += 'H' + (mid - radius) + 'L' + (mid + radius) + ' ' + q.cy + 'H' + q.x;
        } else path += bend(p, q);
        p = q;
      }
      route(lane, path, 'tx-route');
      if (tip.x <= width) {
        route(lane, move(tip) + 'l-6 -5m6 5l-6 5', 'tx-tip');
      }
    }
    for (const {a,b,transfer,disputed,kind} of edges) {
      if (!visible(a) || !visible(b)) continue;
      const highlighted = a === current || b === current;
      if (metro && transfer) {
        const path = move(a) + 'L' + b.x + ' ' + b.cy;
        paths.push({path,cls:'tx-transfer'}, {path,cls:'tx-inside'});
      } else if (!metro || highlighted) {
        const arch = transfer ? 0 : (a.order % 2 ? 1 : -1) * Math.min(52, 18 + (b.x - a.x) / 6);
        paths.push({path:move(a) + bend(a,b,arch), ink:a.field.ink,
          cls:'tx-branch tx-' + kind + (disputed ? ' tx-disputed' : '') + (highlighted ? ' tx-hot' : ''),
          muted: field && field !== a.field && field !== b.field});
      }
    }

    // Reserve complete 44px tap targets, using the loaded typeface. A
    // lower priority name can wait for zoom, selection or field focus.
    const rank = n => n === current ? -10 : (field && n.field !== field ? 10 : 0) +
      (related(n) ? -3 : n.transfer ? -2 : n.k) - n.neighbors.length / 20;
    const candidates = points.slice().sort((a,b) => rank(a) - rank(b));
    for (const n of candidates) {
      if (field && n.field !== field && !related(n)) continue;
      const w = Math.min(width - 8, Math.max(44, Math.ceil(measure(n.n)) + 16));
      const a = clamp(Math.round(n.x - w / 2), 4, width - w - 4);
      const side = n.cy < center ? -1 : 1;
      const choices = [side * 32, -side * 32, side * 48, -side * 48];
      // Avoid covering either end of a shared station, including on selection.
      const covers = dy => points.some(p => p !== n && p.x >= a - 4 && p.x <= a + w + 4 &&
        Math.abs(p.cy - n.cy - dy) < (p === current || p.transfer ? 25 : 16));
      choices.sort((a,b) => Number(covers(a)) - Number(covers(b)));
      for (const dy of choices) {
        const y = Math.round(n.cy + dy - 22);
        if (y < 26 || y + 44 > height) continue;
        if (labels.some(b => a < b.a + b.w + 4 && b.a < a + w + 4 && Math.abs(y - b.y) < 46)) continue;
        if (n !== current && covers(dy)) continue;
        labels.push({n, a, w, y});
        paths.push({path:move(n) + 'V' + (y + 22), cls:'tx-leader', ink:n.field.ink});
        break;
      }
    }
    labels.sort((a,b) => a.n.y - b.n.y);
    return {height, paths, points, labels, today:x(1) + 10};
  }

  function start() {
    const $ = sel => document.querySelector(sel);
    const root = $('#tx'), plot = $('.tx-plot'), stops = $('.tx-stops');
    const svg = $('.tx-plot svg'), read = $('.tx-read'), slider = $('.tx-base input');
    const data = JSON.parse($('#tv-data').textContent);
    const graph = network(data), {nodes, lanes, byId} = graph;
    const metro = root.classList.contains('tx-metro');
    const fa = data.lang === 'fa';
    const digits = s => String(s).replace(/[0-9]/g, c => fa ? '۰۱۲۳۴۵۶۷۸۹'[c] : c);
    const measure = document.createElement('canvas').getContext('2d');
    const action = name => root.querySelector('[data-act="' + name + '"]');
    const buttons = [];
    let field = null, zoom = 1, points = [];
    const params = new URLSearchParams(location.hash.slice(1));
    let current = byId.get(params.get('at')) || nodes.find(n => n.transfer) || nodes[0];
    const line = () => field ? field.nodes : nodes;
    function shape(tag, attrs, parent = svg) {
      const s = document.createElementNS('http://www.w3.org/2000/svg', tag);
      for (const k in attrs) if (attrs[k] != null) s.setAttribute(k, attrs[k]);
      parent.appendChild(s);
      return s;
    }
    function draw() {
      if (root.hidden) return;
      const width = plot.clientWidth;
      if (width < 60) return;
      const font = getComputedStyle(plot).fontFamily;
      measure.font = 'bold 14px ' + font;
      const view = layout(graph, metro, current, field, zoom, width, s => measure.measureText(s).width);
      points = view.points;
      plot.style.height = view.height + 'px';
      plot.dataset.zoom = String(zoom);
      svg.replaceChildren();
      for (const p of view.paths) {
        shape('path', {d:p.path, class:p.cls + (p.muted ? ' tx-muted' : ''), stroke:p.ink});
      }
      if (view.today <= width) shape('path', {d:'M' + view.today + ' 22V' + view.height, class:'tx-front'});
      const focus = stops.contains(document.activeElement);
      stops.replaceChildren();
      // Use isolated HTML text for mixed-direction dates, as in Lanes.
      function tick(text, x, width) {
        const el = document.createElement('bdi');
        el.className = 'tx-year';
        el.dir = fa ? 'rtl' : 'ltr';
        el.style.left = x + 'px';
        el.style.width = width + 'px';
        el.textContent = text;
        stops.appendChild(el);
      }
      const todayWidth = Math.ceil(measure.measureText(data.words.today).width) + 10;
      const limit = view.today <= width ? width - todayWidth - 10 : width;
      if (limit < width) tick(data.words.today, width - todayWidth, todayWidth);
      let end = 0;
      for (const n of nodes) {
        if (n.x < 0 || n.x > width) continue;
        const year = n.y < 0 ? data.words.bce.replace('{n}', digits(-n.y)) : digits(n.y);
        const w = Math.ceil(measure.measureText(year).width) + 10;
        const x = Math.round(clamp(n.x - w / 2, 0, width - w));
        if (x < end || x + w > limit) continue;
        tick(year, x, w);
        end = x + w + (width < 600 ? 26 : 64);
      }
      for (const n of points) {
        const cx = n.x, cy = n.cy;
        const g = shape('g', {class:field && field !== n.field && !current.neighbors.includes(n) ? 'tx-muted' : ''});
        if (n === current) shape('circle', {cx, cy, r:16, fill:n.field.ink, opacity:.22}, g);
        if (metro && n.transfer) shape('circle', {cx, cy, r:10, class:'tx-ring'}, g);
        const minor = n.k > 1 && zoom === 1 && !n.transfer;
        shape('circle', {cx, cy, r:n === current ? 7 : minor ? 2 : metro ? 5 : 4.5,
          stroke:n.field.ink, fill:n.field.ink, class:minor && n !== current ? 'tx-minor' :
            metro && n !== current ? 'tx-hollow' : 'tx-dot'}, g);
      }
      for (const b of view.labels) {
        const el = document.createElement('button');
        el.style.left = b.a + 'px';
        el.style.top = b.y + 'px';
        el.style.width = b.w + 'px';
        el.setAttribute('aria-pressed', String(current === b.n));
        el.setAttribute('aria-label', [b.n.n,b.n.w,b.n.field.name].join(', '));
        el.dir = fa ? 'rtl' : 'ltr';
        const tag = document.createElement('span');
        tag.textContent = b.n.n;
        el.appendChild(tag);
        el.onclick = () => select(b.n);
        stops.appendChild(el);
      }
      if (focus) (stops.querySelector('[aria-pressed="true"]') || plot).focus({preventScroll:true});
      const index = line().indexOf(current);
      slider.max = line().length - 1;
      slider.value = index;
      slider.setAttribute('aria-valuetext', current.w + ' · ' + current.n);
      action('prev').disabled = index === 0;
      action('next').disabled = index === line().length - 1;
      action('in').disabled = zoom === 16;
      action('out').disabled = zoom === 1;
      $('.tx-controls output').textContent = digits(zoom) + '×';
      for (const [button, lane] of buttons) button.setAttribute('aria-pressed', String(lane === field));
    }
    function select(n) {
      if (!n) return;
      if (field && n.field !== field) field = n.field;
      current = n;
      const item = document.getElementById('m-' + n.id);
      read.replaceChildren(...Array.from(item.children).map(c => c.cloneNode(true)));
      read.style.borderInlineStartColor = n.field.ink;
      draw();
    }
    function step(delta) {
      const choices = line();
      select(choices[clamp(choices.indexOf(current) + delta, 0, choices.length - 1)]);
    }
    function resize(factor) {
      zoom = clamp(zoom * factor, 1, 16);
      draw();
    }
    for (const lane of [null, ...lanes]) {
      const button = document.createElement('button');
      button.textContent = lane ? lane.short : data.words.all;
      if (lane) {
        const swatch = document.createElement('i');
        swatch.style.backgroundColor = lane.ink;
        button.prepend(swatch);
      }
      button.onclick = () => {
        field = lane;
        select(line().reduce((a,b) => Math.abs(a.f - current.f) <= Math.abs(b.f - current.f) ? a : b));
      };
      buttons.push([button, lane]);
      $('.tx-fields').appendChild(button);
    }
    const actions = {prev:() => step(-1), next:() => step(1), out:() => resize(.5),
                     in:() => resize(2), fit:() => resize(1 / zoom)};
    for (const k in actions) action(k).onclick = actions[k];
    slider.oninput = () => select(line()[+slider.value]);
    document.addEventListener('keydown', e => {
      if (e.defaultPrevented || e.ctrlKey || e.metaKey || e.altKey || root.hidden ||
          e.target.closest('input, textarea, select, [contenteditable], #osos-bar, dialog, details')) return;
      const key = {ArrowLeft:'prev', ArrowRight:'next', '+':'in', '=':'in', '-':'out', '−':'out'}[e.key];
      if (key) { e.preventDefault(); actions[key](); }
    });
    let down = null;
    plot.addEventListener('pointerdown', e => {
      if (e.button === 0) down = e.clientX;
    });
    plot.addEventListener('pointercancel', () => { down = null; });
    plot.addEventListener('pointerup', e => {
      if (down == null) return;
      const dx = down - e.clientX;
      down = null;
      if (Math.abs(dx) > 24) {
        step(Math.round(dx / 44));
      } else if (!e.target.closest('button')) {
        const rect = plot.getBoundingClientRect();
        const dist = n => Math.hypot(n.x - e.clientX + rect.left, n.cy - e.clientY + rect.top);
        const near = points.slice().sort((a,b) => dist(a) - dist(b))[0];
        if (near && dist(near) < 22) select(near);
      }
    });
    let last = 0;
    plot.addEventListener('wheel', e => {
      if (Math.abs(e.deltaX) <= Math.abs(e.deltaY)) return;
      e.preventDefault();
      if (Date.now() - last < 140) return;
      last = Date.now();
      step(Math.sign(e.deltaX));
    }, {passive:false});
    read.addEventListener('click', e => {
      const link = e.target.closest('a[data-go]');
      if (!link || !byId.has(link.dataset.go)) return;
      e.preventDefault();
      select(byId.get(link.dataset.go));
      plot.focus();
    });
    const tabs = $('.tv-tabs');
    function listMode(list) {
      root.hidden = list;
      for (const b of tabs.children) b.setAttribute('aria-pressed', String((b.dataset.view === 'list') === list));
      draw();
    }
    for (const tab of tabs.children) tab.onclick = () => listMode(tab.dataset.view === 'list');
    tabs.hidden = false;
    select(current);
    listMode(params.get('v') === 'list');
    window.addEventListener('resize', draw);
    if (document.fonts) document.fonts.ready.then(draw);
  }
  if (typeof document === 'undefined') module.exports = {network, layout};
  else start();
})();
