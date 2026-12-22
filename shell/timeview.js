/* Science through time. AI draft, not reviewed by a person.
   One left-to-right coordinate system, independent of the language of the text. */
(() => {
  'use strict';
  const $ = selector => document.querySelector(selector);
  const root = $('#tv');
  if (!root || !$('#tv-data')) return;
  const data = JSON.parse($('#tv-data').textContent);
  const {words: W, lanes} = data;
  const fa = data.lang === 'fa';
  const dir = fa ? 'rtl' : 'ltr';
  const digits = s => fa ? String(s).replace(/\d/g, c => '۰۱۲۳۴۵۶۷۸۹'[c]) : String(s);
  const year = y => y < 0 ? W.bce.replace('{n}', digits(-y)) : digits(y || 1);
  const clamp = (n, min, max) => Math.min(max, Math.max(min, n));
  const stage = $('.tv-stage'), plot = $('.tv-plot'), axis = $('.tv-axis');
  const canvas = $('.tv-canvas'), edges = $('.tv-edges'), card = $('.tv-card');
  const ruler = $('.tv-scrub'), slider = $('.tv-win'), linear = $('.tv-linear');
  const tabs = $('.tv-tabs'), picker = $('.tv-subject');
  const {route: guide, background, connection} = window.timePlot;
  const route = root.dataset.design !== 'lanes';
  const routes = $('.tv-routes'), place = $('.tv-place'), pin = $('.tv-pin');
  const reduce = matchMedia('(prefers-reduced-motion: reduce)');
  function element(tag, cls, text) {
    const e = document.createElement(tag);
    e.className = cls;
    if (text != null) e.textContent = text;
    return e;
  }
  function button(parent, cls, label, text, action) {
    const b = element('button', cls, text);
    b.type = 'button';
    b.title = label;
    b.setAttribute('aria-label', label);
    b.addEventListener('click', action);
    parent.append(b);
    return b;
  }

  // Keep the synthetic fixture separate from the dated list and from real links.
  const stress = clamp(Math.floor(+new URLSearchParams(location.search).get('stress')) || 0, 0, 20000);
  let {nodes, links} = data;
  if (stress) {
    let seed = 7;
    const random = () => (seed = seed * 16807 % 2147483647) / 2147483647;
    nodes = [];
    links = [];
    for (let i = 0; i < stress; i++) {
      const u = random(), y = Math.round(2027 - 3900 ** (u * u)), r = random();
      const lane = lanes[Math.floor(random() * lanes.length)].id;
      random(); // status sample in the original fixture
      nodes.push({id: 't' + i, lane, y, n: W.test + ' ' + digits(i + 1), w: year(y),
                  k: r < .03 ? 1 : r < .15 ? 2 : 3});
    }
    nodes.sort((a, b) => a.y - b.y);
    for (let i = 0; i < stress / 3 && stress > 40; i++) {
      const a = Math.floor(random() * (stress - 40)), b = a + 1 + Math.floor(random() * 39);
      if (nodes[a].y < nodes[b].y) links.push({f: nodes[a].id, t: nodes[b].id,
        k: ['built_on', 'built_on', 'challenged', 'accepted_later'][Math.floor(random() * 4)]});
    }
    root.prepend(element('p', 'tv-stress', W.stress.replace('{n}', digits(stress))));
  }
  if (!nodes.length) return;
  const byId = new Map(nodes.map(n => [n.id, n]));
  const fields = new Map(lanes.map(l => [l.id, l]));
  for (const l of lanes) l.nodes = [];
  for (const n of nodes) {
    fields.get(n.lane).nodes.push(n);
    n.links = [];
  }
  for (const l of links) {
    if (!byId.has(l.f) || !byId.has(l.t)) continue;
    const a = byId.get(l.f), b = byId.get(l.t);
    a.links.push(l);
    b.links.push(l);
    if (a.lane !== b.lane) a.transfer = b.transfer = true;
  }

  // Keep the expensive ordering out of the gesture loop. At a tie, prefer
  // moments with documented links. Keep the first record at the left edge.
  const rank = n => n === nodes[0] || n === nodes.at(-1) ? 0 : n.k;
  for (const lane of lanes) {
    lane.ranked = lane.nodes.slice().sort((a,b) => rank(a) - rank(b) || b.links.length - a.links.length);
  }

  // Give each labelled era some breathing room. Within it years are linear.
  // Subject changes never move the dates. The same transform drives the ruler.
  const years = [nodes[0].y, ...data.eras.filter(y => y > nodes[0].y), Math.max(data.end, nodes.at(-1).y, nodes[0].y + 1)];
  let stops;
  function project(v, from, to) {
    let i = 1;
    while (i < from.length - 1 && v > from[i]) i++;
    const t = (v - from[i - 1]) / (from[i] - from[i - 1]);
    return to[i - 1] + t * (to[i] - to[i - 1]);
  }
  const fraction = y => project(y, years, stops);
  const dateAt = f => Math.round(project(f, stops, years));
  function scale() {
    stops = years.map((y, i) => {
      const distance = (y - years[0]) / (years.at(-1) - years[0]);
      const density = nodes.filter(n => n.y < y).length / nodes.length;
      return linear.checked ? distance : .25 * distance + .25 * i / (years.length - 1) + .5 * density;
    });
    stops[stops.length - 1] = 1;
    for (const n of nodes) n.f = fraction(n.y);
  }

  // Half the distinct neighbouring dates are at least this far apart.
  // Compute in years so a dense era can zoom further than a sparse one.
  const gaps = nodes.slice(1).map((n, i) => n.y - nodes[i].y).filter(g => g > 0).sort((a,b) => a - b);
  const minYears = gaps[Math.floor(gaps.length / 2)] || 1;
  const PAD = 16, HEADER = 36;
  const marks = $('.tv-marks'), empty = $('.tv-empty');
  let hits = [], animation, singleTap, tracing;
  let subject, selected, focused, z, left, listMode, shown, width, drawFrame, saveTimer;
  const sequence = () => subject ? fields.get(subject).nodes : nodes;
  const current = () => selected || focused;
  const relationships = () => {
    const n = current();
    // Closing a branch restores the field guides. A single opening
    // example can still be read without opening the sheet.
    if (!selected && (z !== 1 || n !== opening())) return new Set();
    return new Set(n?.links.map(l => byId.get(l.f === n.id ? l.t : l.f)));
  };
  const right = () => left + 1 / z;
  const x = f => PAD + (f - left) * z * width;
  const visible = n => n && n.f >= left - 1e-8 && n.f <= right() + 1e-8;
  const latestSpan = () => Math.min(1, Math.max(.001,
    1 - fraction(years.at(-1) - minYears),
    1.15 * (1 - Math.min(...lanes.map(l => l.nodes.at(-1)?.f ?? 1)))));
  const latest = () => W.latest_help && !stress && !subject && !selected && z > 1 &&
    right() >= .999999 && Math.abs(1 / z - latestSpan()) < .000001;
  const measure = document.createElement('canvas').getContext('2d');
  // Older engines silently keep the previous canvas font on a variable
  // weight and can measure only part of a mixed-direction date.
  const probe = typeof CSS !== 'undefined' && !CSS.supports('font-weight', '650')
    ? element('span', 'tv-measure') : null;
  if (probe) root.append(probe);
  const widths = new Map();
  function textWidth(text, font) {
    const key = font + text;
    if (!widths.has(key)) {
      if (probe) {
        probe.style.font = font.replace(/^650 /, '700 ');
        probe.textContent = text;
        widths.set(key, Math.ceil(probe.getBoundingClientRect().width) + 6);
      } else {
        measure.font = font;
        widths.set(key, Math.ceil(measure.measureText(text).width) + 6);
      }
    }
    return widths.get(key);
  }
  let fonts;
  function geometry() {
    if (listMode) return;
    const phone = stage.clientWidth < 680;
    const single = !!subject;
    stage.classList.toggle('compact', phone);
    stage.classList.toggle('single', single);
    shown = single ? [fields.get(subject)] : lanes;
    width = Math.max(1, plot.clientWidth - 2 * PAD);
    const row = single ? 204 : route ? (phone ? 56 : 62) : (phone ? 60 : 56);
    const names = $('.tv-lanes');
    names.replaceChildren();
    // Separate the selected branch from the subject guides. Keep dates
    // fixed on x and give every connected name a row, even at the tree root.
    const related = relationships();
    tracing = !!selected && [...related].some(n => !single || subject === n.lane);
    stage.classList.toggle('tracing', tracing);
    const step = phone ? 56 : 64;
    let top = HEADER;
    for (const l of shown) {
      const peers = [...related].filter(n => n.lane === l.id).sort((a,b) => a.f - b.f);
      const group = peers.length + Number(current()?.lane === l.id);
      const h = tracing ? group * step : row;
      const middle = Math.floor(group / 2);
      if (tracing && selected.lane === l.id) peers.splice(middle, 0, selected);
      const rowY = i => top + (i + .5) * step;
      l.rows = new Map(peers.map((n,i) => [n, rowY(i)]));
      l.y = tracing ? rowY(middle) : top + (h + (phone && !single && !route ? 16 : 0)) / 2;
      if (h && !single && (!phone || (!route && !tracing))) {
        const name = element('span', 'tv-lname', l.short);
        name.dir = dir;
        name.style.top = (phone ? top : l.y - 10) + 'px';
        names.append(name);
      }
      if (!route) {
        const line = element('span', 'tv-guide');
        line.hidden = !h;
        line.style.top = l.y + 'px';
        names.append(line);
      }
      top += h;
    }
    stage.style.height = (top + (route && !tracing ? 20 : 6)) + 'px';
    const font = getComputedStyle(stage).fontFamily;
    fonts = {name: '650 ' + (single ? 17 : 14) + 'px ' + font, date: '400 13px ' + font,
             tick: '500 13px ' + font};
    overview();
    draw();
  }

  function ticks() {
    const end = width + PAD * 2;
    let last = 0;
    const frag = document.createDocumentFragment();
    function label(cx, text, lo, hi) {
      const w = textWidth(text, fonts.tick);
      if (w > hi - lo) return;
      const a = clamp(cx - w / 2, lo, hi - w);
      if (a < last) return;
      const tick = element('span', 'tv-year', text);
      tick.dir = dir;
      tick.style.left = a + 'px';
      tick.style.width = w + 'px';
      frag.append(tick);
      last = a + w + 10;
    }
    function rule(px) {
      const mark = element('span', 'tv-rule');
      mark.style.left = px + 'px';
      frag.append(mark);
    }
    const showEras = !linear.checked && z < 1.65 && width >= (fa ? 970 : 800);
    for (let i = 0; i < stops.length - 1; i++) {
      const a = x(stops[i]), b = x(stops[i + 1]);
      if (b < PAD || a > end - PAD) continue;
      if (showEras) {
        const lo = Math.max(4, a + 4), hi = Math.min(end - 4, b - 4);
        label((lo + hi) / 2, W.eras[i], lo, hi);
        if (a > PAD && a < end - PAD) rule(a);
      } else {
        const perYear = (b - a) / (years[i + 1] - years[i]);
        const step = [1,2,5,10,20,25,50,100,200,500,1000,2000].find(s => s * perYear >= 80) || 5000;
        const start = Math.ceil(Math.max(years[i], dateAt(left)) / step) * step;
        const dates = z < 1.65 ? [years[i]] : [];
        if (z >= 1.65) for (let y = start; y < years[i + 1]; y += step) dates.push(y);
        for (const y of dates) {
          const px = x(fraction(y));
          if (px < PAD || px > end - PAD || !y) continue;
          const previous = last;
          label(px, year(y), 4, end - 4);
          if (last !== previous) rule(px);
        }
      }
    }
    if (!last) label(end / 2, W.scrub_text.replace('{a}', year(dateAt(left))).replace('{b}', year(dateAt(right()))), 4, end - 4);
    axis.replaceChildren(frag);
  }

  // Place whole hit rectangles, not just text. Try the other side of a dot
  // before skipping it.
  function layout(lane, related, placed) {
    const boxes = [];
    const detail = Math.floor(Math.log2(z));
    const compact = width < 600;
    const pins = new Set([current(), ...related]);
    const budget = subject ? (compact ? 3 : 5) + detail * 2 : 1 + detail;
    const recent = latest();
    const limit = tracing ? 0 : recent ? 1 : budget;
    const showDate = !!subject || z >= 2;
    const ranked = recent ? [lane.nodes.at(-1), ...lane.ranked] : lane.ranked;
    for (const n of [...pins, ...ranked]) {
      if (!visible(n) || n.lane !== lane.id) continue;
      if (pins.has(n)) {
        if (boxes.some(r => r.n === n)) continue;
      } else {
        if (boxes.length >= limit) break;
        if (!subject && boxes.length && rank(n) > 1 + detail) break;
      }
      const cx = x(n.f);
      const padding = pins.has(n) ? 12 : route ? 6 : 0;
      const nameWidth = Math.max(textWidth(n.n, fonts.name) + padding, subject || route ? 46 : 28);
      const full = Math.max(nameWidth, textWidth(n.w, fonts.date) + padding);
      const cy = tracing ? lane.rows.get(n) : route ? lane.route.at(n.f) : lane.y;
      function fit(a, b, y, side, date = true) {
        if (a < 0 || b > width + PAD * 2 || b - a < 44) return false;
        if (y < HEADER + 18) return false;
        const overlaps = r => Math.abs(r.y - y) < 46 && a < r.b + 10 && b > r.a - 10;
        if (boxes.some(overlaps) || placed.some(overlaps)) return false;
        const stem = side === 'stem';
        if (stem && boxes.some(r => Math.abs(r.cx - cx) < 44)) return false;
        boxes.push({n, cx, a, b, y, side, date, dotY: stem ? cy : y});
        return true;
      }
      function place(w, date) {
        // Keep the first label above the trunk where the branches meet.
        if (!tracing && root.dataset.design === 'tree' && n === nodes[0] && !subject) {
          return fit(4, 4 + w, lane.y, 'stem', date);
        }
        if (!tracing && subject) {
          const a = clamp(cx - w / 2, 4, width + PAD * 2 - w - 4);
          const offset = boxes.length % 2 ? 61 : -61;
          return fit(a, a + w, cy + offset, 'stem', date) || fit(a, a + w, cy - offset, 'stem', date);
        }
        const put = before => before ? fit(cx - w - 20, cx + 12, cy, 'before', date)
                                     : fit(cx - 12, cx + w + 20, cy, 'after', date);
        return put(cx > width * .75) || put(cx <= width * .75);
      }
      // A long date qualification belongs intact on the card. Do not truncate
      // it to a precise-looking year or lose the keyboard destination.
      if (showDate ? place(full, true) : place(nameWidth, false)) continue;
      if (!(pins.has(n) || !boxes.length)) continue;
      if (full > nameWidth && place(nameWidth, false)) continue;
      // A centered dot on a phone can leave too little room on either
      // side even for the short name. Fit two intact lines in the target.
      const words = n.n.split(' ');
      if (words.length > 1) {
        const wrapped = Math.min(...words.slice(1).map((_,i) => Math.max(
          textWidth(words.slice(0, i+1).join(' '), fonts.name),
          textWidth(words.slice(i+1).join(' '), fonts.name))));
        if (place(Math.max(44, wrapped + padding), false)) boxes.at(-1).wrap = true;
      }
    }
    return boxes;
  }

  function moment({n, a, b, y, cx, side, date, dotY, wrap}, related) {
    const btn = element('button', 'tv-n ' + side);
    btn.type = 'button';
    btn.dataset.id = n.id;
    btn.setAttribute('aria-label', [n.n, n.w, fields.get(n.lane).name, n.st].filter(Boolean).join(', '));
    btn.setAttribute('aria-pressed', String(n === selected));
    btn.classList.toggle('rel', related.has(n));
    btn.classList.toggle('current', n === current());
    if (n === current()) btn.setAttribute('aria-current', 'true');
    btn.classList.toggle('transfer', !!n.transfer);
    if (route) btn.style.setProperty('--ink', fields.get(n.lane).route.ink);
    btn.style.left = a + 'px';
    btn.style.width = (b - a) + 'px';
    btn.style.top = (y - 22) + 'px';
    const dot = element('span', 'tv-dot');
    dot.style.left = (cx - a) + 'px';
    if (side === 'stem') dot.style.top = (22 + dotY - y) + 'px';
    const label = element('span', 'tv-lb');
    if (wrap) label.classList.add('wrapped');
    label.dir = dir;
    label.append(element('b', '', n.n));
    if (date) label.append(element('span', '', n.w));
    btn.append(dot, label);
    return btn;
  }
  function guides() {
    if (!route) return;
    routes.replaceChildren();
    const palette = getComputedStyle(root);
    const center = (shown[0].y + shown.at(-1).y) / 2;
    for (const lane of shown) {
      lane.route = guide(root.dataset.design, lane, lanes.indexOf(lane), center, !!subject, x, palette);
      if (tracing) continue;
      const line = document.createElementNS('http://www.w3.org/2000/svg', 'path');
      line.setAttribute('d', lane.route.path);
      line.setAttribute('stroke', lane.route.ink);
      routes.append(line);
    }
  }

  function connections(boxes, related) {
    edges.replaceChildren();
    function path(d, cls) {
      const p = document.createElementNS('http://www.w3.org/2000/svg', 'path');
      p.setAttribute('d', d);
      p.setAttribute('class', cls);
      edges.append(p);
    }
    for (const b of boxes) {
      if (b.side === 'stem') path('M' + b.cx + ' ' + b.dotY + 'V' + b.y, 'tv-stem');
    }
    if (!related.size) return;
    const positions = new Map(boxes.map(b => [b.n.id, b]));
    for (const l of current().links) {
      const a = positions.get(l.f), b = positions.get(l.t);
      if (!a || !b) continue;
      path(connection(a, b, boxes, marks.width), 'tv-e tv-e-' + l.k + (l.d ? ' dis' : ''));
    }
  }

  function jumps() {
    empty.hidden = shown.some(l => l.nodes.some(visible));
    if (empty.hidden) return;
    empty.replaceChildren();
    const seq = subject ? shown[0].nodes : nodes;
    for (const [n, earlier] of [[seq.findLast(n => n.f < left), true], [seq.find(n => n.f > right()), false]]) {
      if (!n) continue;
      const label = n.n + (fa ? '، ' : ', ') + n.w;
      const jump = button(empty, 'tv-jump', label, earlier ? '← ' + label : label + ' →', () => {
        preview(n, z);
      });
      jump.classList.toggle('later', !earlier);
    }
  }

  function draw() {
    if (listMode) return;
    const active = document.activeElement;
    const keep = canvas.contains(active) ? active.dataset.id : null;
    const related = relationships();
    guides();
    const boxes = [];
    // Reserve room for the active label before the other branches converge.
    const relatedLanes = new Set([...related].map(n => n.lane));
    const priority = l => l.id === current()?.lane ? 0 : relatedLanes.has(l.id) ? 1 : 2;
    for (const lane of shown.slice().sort((a,b) => priority(a) - priority(b))) {
      boxes.push(...layout(lane, related, boxes));
    }
    boxes.sort((a,b) => a.cx - b.cx);
    ticks();
    marks.width = width + PAD * 2;
    marks.height = parseFloat(stage.style.height);
    hits = tracing ? [] : background(marks, shown, boxes, visible, x, root.dataset.design, z, selected);
    connections(boxes, related);
    canvas.classList.toggle('has-sel', !!selected);
    canvas.replaceChildren(...boxes.map(b => moment(b, related)));
    jumps();
    stage.classList.toggle('whole', z === 1);
    const help = $('#tv-help'), instruction = z === 1 ? W.instruction :
      latest() ? W.latest_help : W.dragging;
    if (help.textContent !== instruction) help.textContent = instruction;
    if (keep) focusNode(byId.get(keep));
    const range = W.scrub_text.replace('{a}', year(dateAt(left))).replace('{b}', right() >= .999999 ? W.today : year(dateAt(right())));
    // Redrawing labels or moving focus needn't repeat the same live announcement.
    const readout = $('.tv-range');
    if (readout.textContent !== range) readout.textContent = range;
    slider.setAttribute('aria-valuetext', range);
    slider.setAttribute('aria-valuenow', String(Math.round(100 * left / (1 - 1 / z || 1))));
    slider.style.left = (100 * left) + '%';
    slider.style.width = (100 / z) + '%';
    out.disabled = z === 1;
    earlier.disabled = z > 1 && left <= 0;
    later.disabled = z > 1 && right() >= .999999;
    const n = current();
    const here = visible(n) ? n.f : left + .5 / z;
    pin.style.left = (100 * here) + '%';
    place.hidden = !n;
    if (n) {
      const edge = n.links[0];
      const example = !selected && related.size === 1 && W['verb_' + edge.k];
      place.textContent = example ? example.replace('{a}', byId.get(edge.f).n).replace('{b}', byId.get(edge.t).n)
                                  : n.w + ' · ' + n.n;
    }
    level.textContent = digits(+z.toFixed(z < 10 ? 1 : 0)) + '×';
    zoomIn.disabled = atLimit();
  }
  function overview() {
    const c = ruler.querySelector('canvas'), ctx = c.getContext('2d');
    c.width = ruler.clientWidth;
    c.height = 32;
    const bins = new Uint16Array(Math.ceil(c.width / 4));
    for (const lane of shown) {
      for (const n of lane.nodes) bins[Math.floor(n.f * (bins.length - 1))]++;
    }
    ctx.fillStyle = getComputedStyle(ruler).color;
    bins.forEach((v, i) => {
      if (v) ctx.fillRect(i * 4, 29, 2, -Math.min(26, 10 + 5 * Math.log2(v)));
    });
  }

  // Save the window in map coordinates, independent of screen or card width.
  function save() {
    clearTimeout(saveTimer);
    const params = new URLSearchParams();
    if (subject) params.set('subject', subject);
    if (z !== 1) {
      params.set('z', +z.toFixed(5));
      params.set('x', +left.toFixed(8));
    }
    if (selected) params.set('at', selected.id);
    if (linear.checked) params.set('scale', 'even');
    if (listMode) params.set('v', 'list');
    // Keep Story's plain anchor usable for scrolling, sharing and no-script readers.
    const hash = listMode && listAnchor() ? location.hash : params.size ? '#' + params : '';
    if (location.hash !== hash) {
      // A static file preview or a restricted iframe may deny history access.
      try { history.replaceState(null, '', location.pathname + location.search + hash); }
      catch (error) { if (error.name !== 'SecurityError') throw error; }
    }
    const language = $('#ob-lang');
    if (language) language.hash = hash;
    const story = $('.tv-story');
    if (story) story.hash = selected && !stress ? '#at=' + selected.id : '';
    for (const link of document.querySelectorAll('.ob-designs a[data-design]')) link.hash = hash;
  }
  const spanYears = (a, b) => project(b, stops, years) - project(a, stops, years);
  const atLimit = () => spanYears(left, right()) <= minYears + 1e-5;
  function setWindow(start, zoom) {
    z = Math.max(1, zoom);
    left = clamp(start, 0, 1 - 1 / z);
    if (spanYears(left, right()) < minYears) {
      const center = project(left + .5 / z, stops, years);
      const year = clamp(center - minYears / 2, years[0], years.at(-1) - minYears);
      left = fraction(year);
      z = 1 / (fraction(year + minYears) - left);
    }
  }
  function stopMotion() {
    clearTimeout(singleTap);
    singleTap = null;
    if (animation) cancelAnimationFrame(animation);
    animation = null;
  }
  function windowAt(start, zoom, continuous = false, zooming = false) {
    stopMotion();
    setWindow(start, zoom);
    // Keep an inward zoom on the data. A deliberate pan may still visit a gap.
    if (zooming && !shown.some(l => l.nodes.some(visible))) {
      const center = left + .5 / z;
      const seq = subject ? shown[0].nodes : nodes;
      const near = seq.reduce((a,b) => Math.abs(b.f - center) < Math.abs(a.f - center) ? b : a);
      setWindow(near.f - .5 / z, z);
    }
    const lost = current() && !visible(current());
    if (lost) {
      selected = focused = null;
      fill();
      geometry();
    }
    if (continuous) {
      if (!lost && !drawFrame) drawFrame = requestAnimationFrame(() => { drawFrame = null; draw(); });
      clearTimeout(saveTimer);
      saveTimer = setTimeout(save, 120);
    } else {
      if (!lost) draw();
      save();
    }
  }
  function zoomBy(factor, anchor, continuous = false) {
    if (factor > 1 && atLimit()) return;
    const next = Math.max(1, z * factor);
    if (anchor == null) {
      // Keep a selected moment in place. In sparse fields, avoid zooming
      // straight into an empty window when the user presses the + button.
      const center = left + .5 / z;
      const n = current();
      anchor = visible(n) ? (n.f - left) * z : .5;
      if (anchor === .5 && factor > 1) {
        const nearest = [...canvas.children].map(b => byId.get(b.dataset.id)).reduce((a,b) =>
          !a || Math.abs(b.f - center) < Math.abs(a.f - center) ? b : a, null);
        if (nearest && Math.abs(nearest.f - center) > .5 / next) anchor = (nearest.f - left) * z;
      }
    }
    windowAt(left + anchor / z - anchor / next, next, continuous, factor > 1);
  }
  function pan(fraction) {
    if (z === 1) windowAt(fraction < 0 ? 0 : .5, 2);
    else windowAt(left + fraction / z, z);
  }
  const action = (label, text, click) => button($('.tv-tools'), 'tv-tool', label, text, click);
  const earlier = action(W.earlier_view, '←', () => pan(-.5));
  const later = action(W.later_view, '→', () => pan(.5));
  if (W.earlier_btn) earlier.append(element('span', '', W.earlier_btn));
  if (W.later_btn) later.prepend(element('span', '', W.later_btn));
  const out = action(W.zoom_out, '−', () => zoomBy(.5));
  const level = element('span', 'tv-level');
  $('.tv-tools').append(level);
  const zoomIn = action(W.zoom_in, '+', () => zoomBy(2));
  action(W.fit, W.fit, () => {
    selected = null;
    focused = opening();
    z = 1;
    left = 0;
    update();
  }).classList.add('wide');

  function focusNode(n) {
    const btn = Array.from(canvas.children).find(b => b.dataset.id === n?.id);
    (btn || stage).focus({preventScroll: true});
  }
  function reveal(n) {
    if (!visible(n)) setWindow(n.f - .5 / z, z);
  }
  // Frame a crowded selection once. Saved windows and subsequent pans win.
  function frameSelection() {
    const group = [selected, ...relationships()].filter(n =>
      !subject || n.lane === subject).sort((a,b) => a.f - b.f);
    if (group.length < 2) return;
    const outside = group.some(n => !visible(n));
    if (!outside && !group.some((n,i) => group.slice(0,i).some(m => n.lane === m.lane &&
        x(n.f) - x(m.f) < Math.max(textWidth(n.n, fonts.name), textWidth(m.n, fonts.name)) + 32))) return;
    const a = group[0].f, b = group.at(-1).f;
    const span = Math.min(1, Math.max((b - a) * 1.24, .001));
    if (!outside && (span >= 1 / z || atLimit())) return;
    const target = clamp((a + b - span) / 2, 0, 1 - span);
    const from = left, size = 1 / z;
    let start;
    function frame(time) {
      start ??= time;
      const t = reduce.matches ? 1 : 1 - (1 - Math.min(1, (time - start) / 220)) ** 3;
      setWindow(from + (target - from) * t, 1 / (size + (span - size) * t));
      draw();
      if (t < 1) animation = requestAnimationFrame(frame);
      else { animation = null; save(); }
    }
    if (reduce.matches) frame(0);
    else animation = requestAnimationFrame(frame);
  }
  function choose(n) {
    if (n && subject && n.lane !== subject) subject = n.lane;
    focused = n || selected;
    selected = n;
    if (focused) reveal(focused);
    update();
    if (n) $('#tv-selected').focus({preventScroll: true});
    else focusNode(focused);
    if (n) { frameSelection(); keepInSight(); }
  }
  function keepInSight() {
    if (getComputedStyle(card).position !== 'fixed') {
      const bottom = $('#tv-selected').getBoundingClientRect().bottom + 44;
      if (bottom > window.innerHeight) window.scrollBy({top: bottom - window.innerHeight,
        behavior: reduce.matches ? 'instant' : 'smooth'});
    } else {
      const btn = canvas.querySelector('[aria-pressed=true]');
      if (!btn) return;
      const bottom = card.getBoundingClientRect().top - 12;
      const branch = stage.getBoundingClientRect();
      const fit = tracing && branch.height <= bottom - 70;
      const rect = fit ? branch : btn.getBoundingClientRect();
      if (rect.bottom > bottom || rect.top < 70) {
        window.scrollBy({top: rect.top - Math.max(70, (bottom + 70 - rect.height) / 2),
                         behavior: reduce.matches ? 'instant' : 'smooth'});
      }
    }
  }
  function fill() {
    card.style.translate = '';
    card.hidden = !selected;
    card.replaceChildren();
    if (!selected) return;
    const seq = sequence();
    const index = seq.indexOf(selected);
    const bar = element('div', 'tv-cbar');
    bar.dir = 'ltr';
    let drag;
    bar.addEventListener('pointerdown', e => {
      if (e.button || e.target.closest('button') || getComputedStyle(card).position !== 'fixed') return;
      bar.setPointerCapture(e.pointerId);
      drag = {id: e.pointerId, start: e.clientY};
    });
    bar.addEventListener('pointermove', e => {
      if (drag?.id !== e.pointerId) return;
      card.style.translate = '0 ' + Math.max(0, e.clientY - drag.start) + 'px';
    });
    function releaseSheet(e) {
      if (drag?.id !== e.pointerId) return;
      const close = e.type === 'pointerup' && e.clientY - drag.start >= 64;
      drag = null;
      card.style.translate = '';
      if (close) choose(null);
    }
    for (const event of ['pointerup', 'pointercancel', 'lostpointercapture']) {
      bar.addEventListener(event, releaseSheet);
    }
    button(bar, 'tv-tool', W.prev, '←', () => choose(seq[index - 1])).disabled = !index;
    button(bar, 'tv-tool', W.next, '→', () => choose(seq[index + 1])).disabled = index === seq.length - 1;
    button(bar, 'tv-tool x', W.close, '×', () => choose(null));
    const body = element('div', 'tv-cbody');
    const li = document.getElementById('m-' + selected.id);
    const heading = element('h2', '', selected.n);
    heading.id = 'tv-selected';
    heading.tabIndex = -1;
    if (li) {
      body.innerHTML = li.innerHTML;
      const old = body.querySelector('h4, h3');
      const place = body.querySelector('.tv-where span')?.textContent;
      const byline = element('p', 'tv-where', [old.textContent, place].filter(Boolean).join(' · '));
      body.querySelector('.tv-where')?.remove();
      old.replaceWith(heading, byline);
      // Offer the next steps before the full account. Keep the original
      // sentences with their qualifications in the reading below.
      if (W.forward && selected.links.length && !stress) {
        const links = element('div', 'tv-follow');
        const peers = [...relationships()].sort((a,b) => a.y - b.y);
        for (const [label, sign] of [[W.forward, 1], [W.same, 0], [W.back, -1]]) {
          const group = peers.filter(n => Math.sign(n.y - selected.y) === sign);
          if (!group.length) continue;
          const row = element('div', 'tv-steps');
          row.append(element('strong', '', label));
          for (const n of group) {
            const disputed = selected.links.some(l => l.d && (l.f === n.id || l.t === n.id));
            const name = n.n + ' · ' + n.w + (disputed ? ' · ' + W.disputed : '');
            button(row, 'tv-step', name, name, () => choose(n)).dir = 'auto';
          }
          links.append(row);
        }
        byline.after(links);
      } else {
        const related = body.querySelector('.tv-rel');
        if (related) byline.after(related);
      }
    } else {
      body.append(heading, element('p', '', selected.w));
    }
    card.append(bar, body);
    card.scrollTop = 0;
  }
  card.addEventListener('click', e => {
    const link = e.target.closest('a[data-go]');
    if (link && byId.has(link.dataset.go)) {
      e.preventDefault();
      choose(byId.get(link.dataset.go));
    }
  });
  function update() {
    stopMotion();
    root.hidden = listMode;
    $('#list').hidden = !listMode;
    for (const t of tabs.children) t.setAttribute('aria-pressed', String((t.dataset.view === 'list') === listMode));
    picker.value = subject;
    fill();
    geometry();
    save();
  }
  // Start with a documented cross-field example, leaving the full card closed.
  function opening() {
    if (stress || subject) return null;
    // Prefer a single, same-year connection clear of the tree's common origin.
    return nodes.find(n => n.transfer && n.links.length === 1 && n.links[0].f === n.id &&
      n.y === byId.get(n.links[0].t).y) || nodes.find(n => n.transfer);
  }
  picker.addEventListener('change', () => {
    subject = picker.value;
    selected = null;
    focused = null;
    if (subject && !sequence().some(visible)) setWindow(0, 1);
    if (z === 1) focused = opening();
    update();
  });
  function preview(n, zoom) {
    if (!n) return;
    selected = null;
    focused = n;
    if (zoom) setWindow(n.f - .5 / zoom, zoom);
    else reveal(n);
    update();
    focusNode(n);
  }
  function jumpTo(end) {
    if (end && !subject && !stress && W.latest_help) {
      setWindow(1, 1 / latestSpan());
    }
    preview(end ? sequence().at(-1) : sequence()[0]);
  }
  $('.tv-first').addEventListener('click', () => jumpTo(false));
  $('.tv-last').addEventListener('click', () => jumpTo(true));
  place.addEventListener('click', () => choose(current()));
  linear.addEventListener('change', () => {
    const center = dateAt(left + .5 / z);
    scale();
    setWindow(fraction(center) - .5 / z, z);
    if (current()) reveal(current());
    update();
  });
  tabs.addEventListener('click', e => {
    const b = e.target.closest('button');
    if (!b) return;
    listMode = b.dataset.view === 'list';
    update();
  });

  // One finger or mouse drags. A second pointer changes the anchor to
  // the midpoint. Rebase when a pointer leaves to avoid a pan jump.
  const pointers = new Map();
  let start, dragged = false;
  function sample() {
    const [a, b = a] = pointers.values();
    return {mid: (a.x + b.x) / 2, y: a.y, span: Math.hypot(a.x - b.x, a.y - b.y)};
  }
  function rebase() {
    const {mid, y, span} = sample();
    const origin = plot.getBoundingClientRect().left + PAD;
    start = {mid, y, span, origin, z, anchor: left + (mid - origin) / (width * z)};
  }
  stage.addEventListener('pointerdown', e => {
    if (e.button !== 0 || pointers.size >= 2 || e.target.closest('.tv-jump')) return;
    if (animation || pointers.size || e.target.closest('button')) stopMotion();
    pointers.set(e.pointerId, {x: e.clientX, y: e.clientY});
    dragged = pointers.size > 1;
    // Keep a stationary tap on the button. Transfer both captures to the
    // stable stage before a pinch redraw can replace the original buttons.
    if (dragged) {
      for (const id of pointers.keys()) stage.setPointerCapture(id);
    } else {
      (e.target.closest('button') || stage).setPointerCapture(e.pointerId);
    }
    rebase();
  });
  stage.addEventListener('pointermove', e => {
    if (!pointers.has(e.pointerId)) return;
    pointers.set(e.pointerId, {x: e.clientX, y: e.clientY});
    const {mid, span} = sample();
    if (!dragged) {
      const dx = Math.abs(mid - start.mid);
      if (e.pointerType === 'touch' && Math.abs(e.clientY - start.y) > Math.max(7, dx)) {
        start.vertical = true;
        stopMotion();
      }
      if (start.vertical || dx < (e.pointerType === 'touch' ? 8 : 4)) return;
    }
    if (!stage.hasPointerCapture(e.pointerId)) stage.setPointerCapture(e.pointerId);
    dragged = true;
    stage.classList.add('dragging');
    // At full extent there is no spare space to pan into. Pull one
    // boundary inward, up to half the range, then drag normally.
    if (!start.span && start.z === 1) {
      const shift = clamp((start.mid - mid) / width, -.5, .5);
      windowAt(Math.max(0, shift), 1 / (1 - Math.abs(shift)), true);
      return;
    }
    const next = start.span ? Math.max(1, start.z * span / start.span) : start.z;
    windowAt(start.anchor - (mid - start.origin) / (width * next), next, true, next > start.z);
  });
  function release(e) {
    if (!pointers.delete(e.pointerId)) return;
    if (start.vertical || e.type === 'pointercancel') dragged = true;
    if (pointers.size) rebase();
    else {
      stage.classList.remove('dragging');
      if (dragged) save();
    }
  }
  stage.addEventListener('pointerup', release);
  stage.addEventListener('pointercancel', release);
  canvas.addEventListener('click', e => {
    const b = e.target.closest('button');
    if (b && (!dragged || !e.detail)) choose(byId.get(b.dataset.id));
  });
  const anchorAt = e => clamp((e.clientX - plot.getBoundingClientRect().left - PAD) / width, 0, 1);
  let wheelReady = false, hintShown = false, lastTap;
  stage.addEventListener('focusin', () => { wheelReady = true; });
  stage.addEventListener('pointerleave', () => { wheelReady = false; });
  root.addEventListener('focusin', e => {
    if (!stage.contains(e.target) && !card.contains(e.target)) wheelReady = false;
  });
  stage.addEventListener('click', e => {
    wheelReady = true;
    if (dragged || e.target.closest('button')) return;
    const rect = plot.getBoundingClientRect();
    if (e.clientX < rect.left) return;
    const anchor = anchorAt(e), f = left + anchor / z;
    const px = e.clientX - rect.left, py = e.clientY - rect.top;
    if (singleTap && Math.hypot(lastTap.x - px, lastTap.y - py) < 28) {
      stopMotion();
      zoomBy(2, anchor);
      return;
    }
    stopMotion();
    lastTap = {x:px, y:py};
    singleTap = setTimeout(() => {
      singleTap = null;
      const distance = h => Math.hypot(h.x - px, h.y - py);
      const hit = hits.filter(h => distance(h) <= 12).sort((a,b) => distance(a) - distance(b))[0];
      if (hit) {
        preview(hit.n, z * 2);
      } else {
        const i = stops.findIndex((s,i) => i && s >= f - 1e-8);
        if (i > 0) windowAt(stops[i-1], 1 / (stops[i] - stops[i-1]));
      }
    }, 300);
  });
  stage.addEventListener('wheel', e => {
    const modified = e.ctrlKey || e.metaKey;
    if (!modified && Math.abs(e.deltaX) > Math.abs(e.deltaY)) {
      if (z === 1) return;
      windowAt(left + e.deltaX / (width * z), z, true);
    } else {
      if (!e.deltaY) return;
      if (!modified && !wheelReady) {
        if (!hintShown) {
          const hint = $('.tv-wheel');
          hintShown = true;
          hint.hidden = false;
          setTimeout(() => { hint.hidden = true; }, 2000);
        }
        return;
      }
      if (!modified && (e.deltaY > 0 ? z === 1 : atLimit())) return;
      const delta = e.deltaY * (e.deltaMode ? 22 : 1);
      zoomBy(Math.exp(clamp(-delta * (modified ? .01 : .004), -.7, .7)), anchorAt(e), true);
    }
    e.preventDefault();
  }, {passive: false});

  let grab;
  const rulerX = e => (e.clientX - ruler.getBoundingClientRect().left) / ruler.clientWidth;
  ruler.addEventListener('pointerdown', e => {
    if (e.button !== 0 || grab) return;
    ruler.setPointerCapture(e.pointerId);
    const f = rulerX(e);
    grab = {id:e.pointerId, x:e.clientX, y:e.clientY, zoom:z === 1 ? 2 : z,
      offset:z === 1 ? .25 : e.target === slider ? f - left : .5 / z};
  });
  function scrub(e, end) {
    if (grab?.id !== e.pointerId) return;
    const dx = Math.abs(e.clientX - grab.x);
    if (!grab.moved && Math.abs(e.clientY - grab.y) > Math.max(7, dx)) grab = null;
    if (!grab || (!end && !grab.moved && dx < 5)) return;
    grab.moved = true;
    windowAt(rulerX(e) - grab.offset, grab.zoom, !end);
    if (end) grab = null;
  }
  ruler.addEventListener('pointermove', e => scrub(e, false));
  ruler.addEventListener('pointerup', e => scrub(e, true));
  ruler.addEventListener('pointercancel', () => { grab = null; });

  function arrow(n, key) {
    const forward = key === 'ArrowRight' || key === 'ArrowDown';
    const delta = forward ? 1 : -1;
    const lane = fields.get(n.lane);
    if (key === 'ArrowRight' || key === 'ArrowLeft') {
      return lane.nodes[lane.nodes.indexOf(n) + delta];
    }
    const next = shown[shown.indexOf(lane) + delta];
    return next?.nodes.reduce((a,b) => !a || Math.abs(b.f - n.f) < Math.abs(a.f - n.f) ? b : a, null);
  }
  function navigate(e) {
    if (e.ctrlKey || e.metaKey || e.altKey || listMode || e.target.closest('select, input, summary')) return;
    const key = e.key;
    const n = byId.get(e.target.closest('.tv-n')?.dataset.id);
    if (key === 'Escape' && selected) choose(null);
    else if (key === 'Enter' && e.target === stage && current()) choose(current());
    else if (['+', '=', '-', '−'].includes(key)) {
      if (n) focused = n;
      zoomBy(key === '+' || key === '=' ? 2 : .5, n ? (n.f - left) * z : undefined);
    } else if (key.startsWith('Arrow') && n) {
      preview(arrow(n, key));
    } else if (e.target === slider && (key === 'ArrowUp' || key === 'ArrowDown')) {
      pan(key === 'ArrowUp' ? .25 : -.25);
    } else if (key === 'ArrowRight' || key === 'ArrowLeft') {
      const forward = key === 'ArrowRight';
      if (card.contains(e.target) && selected) {
        const seq = sequence();
        const to = seq[seq.indexOf(selected) + (forward ? 1 : -1)];
        if (to) choose(to);
      } else pan(forward ? .25 : -.25);
    } else if (e.target === slider && (key === 'PageDown' || key === 'PageUp')) pan(key === 'PageDown' ? 1 : -1);
    else if (key === 'Home' || key === 'End') {
      if (e.target === slider) windowAt(key === 'End' ? 1 : 0, z);
      else jumpTo(key === 'End');
    } else return;
    e.preventDefault();
  }
  root.addEventListener('keydown', navigate);
  document.addEventListener('keydown', e => {
    if (e.target === document.body && !e.defaultPrevented && window.scrollY < root.offsetTop + root.offsetHeight &&
        ['ArrowLeft', 'ArrowRight'].includes(e.key)) navigate(e);
  });

  function listAnchor() {
    return /^#(list|m-[\w-]+|tv-today-h|tv-era-\d+)$/.test(location.hash);
  }

  function restore() {
    const h = new URLSearchParams(location.hash.slice(1));
    subject = fields.has(h.get('subject')) ? h.get('subject') : '';
    selected = byId.get(h.get('at'));
    if (selected && subject && subject !== selected.lane) subject = selected.lane;
    focused = !selected && !h.has('z') ? opening() : null;
    linear.checked = h.get('scale') === 'even';
    listMode = listAnchor() || h.get('v') === 'list';
    scale();
    setWindow(+h.get('x') || 0, +h.get('z') || 1);
    if (selected && !h.has('x')) reveal(selected);
    update();
    if (listAnchor() && location.hash !== '#list') {
      document.getElementById(location.hash.slice(1))?.scrollIntoView();
    }
    if (selected && !listMode) {
      if (!h.has('x') && !h.has('z')) frameSelection();
      keepInSight();
    }
  }
  tabs.hidden = false;
  restore();
  window.addEventListener('hashchange', () => {
    if (!location.hash || listAnchor() || location.hash.includes('=')) restore();
  });
  window.addEventListener('resize', geometry);
  // Canvas pixels do not follow a CSS palette change on their own.
  if (window.MutationObserver) {
    new MutationObserver(() => {
      if (!listMode) { overview(); draw(); }
    }).observe(document.documentElement, {attributeFilter: ['data-theme']});
  }
  document.fonts.ready.then(() => { widths.clear(); geometry(); });
})();
