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
  const tabs = $('.tv-tabs'), subjects = $('.tv-subjects');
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
    byId.get(l.f).links.push(l);
    byId.get(l.t).links.push(l);
  }

  // Keep the expensive ordering out of the gesture loop. At a tie, prefer
  // moments with documented links. Keep the first record at the left edge.
  const rank = n => n === nodes[0] ? 0 : n.k;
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

  const MAX = 128, PAD = 16, HEADER = 36;
  let subject, selected, focused, z, left, listMode, shown, width, drawFrame, saveTimer;
  const relationships = () => new Set(selected?.links.map(l => byId.get(l.f === selected.id ? l.t : l.f)));
  const right = () => left + 1 / z;
  const x = f => PAD + (f - left) * z * width;
  const visible = n => n && n.f >= left - 1e-8 && n.f <= right() + 1e-8;
  const measure = document.createElement('canvas').getContext('2d');
  const widths = new Map();
  function textWidth(text, font) {
    const key = font + text;
    if (!widths.has(key)) {
      measure.font = font;
      widths.set(key, Math.ceil(measure.measureText(text).width) + 6);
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
    const row = single ? 224 : phone ? 68 : 60;
    const names = $('.tv-lanes');
    names.replaceChildren();
    let top = HEADER;
    for (const l of shown) {
      l.expanded = !single && selected?.lane === l.id && selected.links.length > 0;
      const h = row + (l.expanded ? 50 : 0);
      l.y = top + (h + (phone && !single ? 18 : 0)) / 2;
      if (!single) {
        const name = element('span', 'tv-lname', l.short);
        name.dir = dir;
        name.style.top = (phone ? top : l.y - 10) + 'px';
        names.append(name);
      }
      const line = element('span', 'tv-guide');
      line.style.top = l.y + 'px';
      names.append(line);
      top += h;
    }
    stage.style.height = (top + 6) + 'px';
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
  // before skipping it. Only the focused lane needs a second track for links.
  function layout(lane, related) {
    const boxes = [];
    const pins = new Set([focused, selected, ...related]);
    const limit = Math.ceil((subject ? 2 : 1) * Math.max(1, width / 570) * z);
    for (const n of [...pins, ...lane.ranked]) {
      if (!visible(n) || n.lane !== lane.id) continue;
      if (pins.has(n)) {
        if (boxes.some(r => r.n === n)) continue;
      } else {
        if (boxes.length >= limit) break;
        if (rank(n) > 1 && z < (n.k === 2 ? 1.2 : 2.4) && boxes.length) break;
      }
      const cx = x(n.f);
      const nameWidth = Math.max(textWidth(n.n, fonts.name), subject ? 46 : 28);
      const full = Math.max(nameWidth, textWidth(n.w, fonts.date));
      function fit(a, b, y, side, date = true) {
        if (a < 0 || b > width + PAD * 2 || b - a < 44) return false;
        if (boxes.some(r => Math.abs(r.y - y) < 48 && a < r.b + 10 && b > r.a - 10)) return false;
        // Nearby linked dots on one subject can share an x coordinate. Set
        // their two targets on opposite sides of the same horizontal guide.
        const dotY = subject ? lane.y : y;
        const near = subject && boxes.find(r => Math.abs(r.cx - cx) < 44);
        if (near) {
          if (!pins.has(n) || near.y === y || near.dotY !== lane.y) return false;
          near.dotY = lane.y + Math.sign(near.y - lane.y) * 23;
        }
        boxes.push({n, cx, a, b, y, side, date, dotY: near ? lane.y + Math.sign(y - lane.y) * 23 : dotY});
        return true;
      }
      function place(w, date) {
        if (subject) {
          const a = clamp(cx - w / 2, 4, width + PAD * 2 - w - 4);
          const offset = boxes.length % 2 ? 61 : -61;
          return fit(a, a + w, lane.y + offset, 'stem', date) || fit(a, a + w, lane.y - offset, 'stem', date);
        }
        const offsets = lane.expanded ? [-25, 25] : [0];
        const put = (y, before) => before ? fit(cx - w - 20, cx + 12, y, 'before', date)
                                          : fit(cx - 12, cx + w + 20, y, 'after', date);
        return offsets.some(d => put(lane.y + d, cx > width * .75) || put(lane.y + d, cx <= width * .75));
      }
      // A long date qualification belongs intact on the card. Do not truncate
      // it to a precise-looking year or lose the keyboard destination.
      if (!place(full, true) && full > nameWidth && (pins.has(n) || !boxes.length)) place(nameWidth, false);
    }
    return boxes;
  }

  function moment({n, a, b, y, cx, side, date, dotY}, related) {
    const btn = element('button', 'tv-n ' + side);
    btn.type = 'button';
    btn.dataset.id = n.id;
    btn.setAttribute('aria-label', [n.n, n.w, fields.get(n.lane).name, n.st].filter(Boolean).join(', '));
    btn.setAttribute('aria-pressed', String(n === selected));
    btn.classList.toggle('rel', related.has(n));
    btn.style.left = a + 'px';
    btn.style.width = (b - a) + 'px';
    btn.style.top = (y - 22) + 'px';
    const dot = element('span', 'tv-dot');
    dot.style.left = (cx - a) + 'px';
    if (side === 'stem') dot.style.top = (22 + dotY - y) + 'px';
    const label = element('span', 'tv-lb');
    label.dir = dir;
    label.append(element('b', '', n.n));
    if (date) label.append(element('span', '', n.w));
    btn.append(dot, label);
    return btn;
  }
  function connections(boxes) {
    edges.replaceChildren();
    function path(d, cls) {
      const p = document.createElementNS('http://www.w3.org/2000/svg', 'path');
      p.setAttribute('d', d);
      p.setAttribute('class', cls);
      edges.append(p);
    }
    if (subject) {
      for (const b of boxes) path('M' + b.cx + ' ' + b.dotY + 'V' + b.y, 'tv-stem');
    }
    if (!selected) return;
    const positions = new Map(boxes.map(b => [b.n.id, b]));
    for (const l of selected.links) {
      const a = positions.get(l.f), b = positions.get(l.t);
      if (!a || !b) continue;
      const y1 = a.dotY, y2 = b.dotY;
      const mid = (a.cx + b.cx) / 2;
      const d = y1 === y2 ? 'Q' + mid + ' ' + (y1 - 42) :
                'C' + mid + ' ' + y1 + ' ' + mid + ' ' + y2;
      path('M' + a.cx + ' ' + y1 + d + ' ' + b.cx + ' ' + y2, 'tv-e tv-e-' + l.k + (l.d ? ' dis' : ''));
    }
  }

  function draw() {
    if (listMode) return;
    const active = document.activeElement;
    const keep = canvas.contains(active) ? active.dataset.id : null;
    const related = relationships();
    const boxes = shown.flatMap(l => layout(l, related)).sort((a,b) => a.cx - b.cx);
    ticks();
    connections(boxes);
    canvas.classList.toggle('has-sel', !!selected);
    canvas.replaceChildren(...boxes.map(b => moment(b, related)));
    $('.tv-empty').hidden = !!boxes.length;
    if (keep) focusNode(byId.get(keep));
    const range = W.scrub_text.replace('{a}', year(dateAt(left))).replace('{b}', right() >= .999999 ? W.today : year(dateAt(right())));
    $('.tv-range').textContent = range;
    slider.setAttribute('aria-valuetext', range);
    slider.setAttribute('aria-valuenow', String(Math.round(100 * left / (1 - 1 / z || 1))));
    slider.style.left = (100 * left) + '%';
    slider.style.width = (100 / z) + '%';
    out.disabled = z === 1;
    earlier.disabled = left <= 0;
    later.disabled = right() >= .999999;
    zoomIn.disabled = z === MAX;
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
    if (selected) {
      const marks = relationships();
      marks.add(selected);
      for (const n of marks) {
        ctx.fillRect(Math.round(n.f * (c.width - 6)), 0, 6, 6);
      }
    }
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
    const hash = params.size ? '#' + params : '';
    if (location.hash !== hash) {
      // A static file preview or a restricted iframe may deny history access.
      try { history.replaceState(null, '', location.pathname + location.search + hash); }
      catch (error) { if (error.name !== 'SecurityError') throw error; }
    }
    const language = $('#ob-lang');
    if (language) language.hash = hash;
  }
  function windowAt(start, zoom, continuous = false) {
    z = clamp(zoom, 1, MAX);
    left = clamp(start, 0, 1 - 1 / z);
    if (!visible(focused)) focused = null;
    if (continuous) {
      if (!drawFrame) drawFrame = requestAnimationFrame(() => { drawFrame = null; draw(); });
      clearTimeout(saveTimer);
      saveTimer = setTimeout(save, 120);
    } else {
      draw();
      save();
    }
  }
  function zoomBy(factor, anchor, continuous = false) {
    const next = clamp(z * factor, 1, MAX);
    if (anchor == null) {
      // Keep a selected moment in place. In sparse fields, avoid zooming
      // straight into an empty window when the user presses the + button.
      const center = left + .5 / z;
      anchor = visible(selected) ? (selected.f - left) * z : .5;
      if (anchor === .5 && factor > 1) {
        const nearest = [...canvas.children].map(b => byId.get(b.dataset.id)).reduce((a,b) =>
          !a || Math.abs(b.f - center) < Math.abs(a.f - center) ? b : a, null);
        if (nearest && Math.abs(nearest.f - center) > .5 / next) anchor = (nearest.f - left) * z;
      }
    }
    windowAt(left + anchor / z - anchor / next, next, continuous);
  }
  function pan(fraction) { windowAt(left + fraction / z, z); }
  const action = (label, text, click) => button($('.tv-tools'), 'tv-tool', label, text, click);
  const earlier = action(W.earlier_view, '←', () => pan(-.5));
  const later = action(W.later_view, '→', () => pan(.5));
  const out = action(W.zoom_out, '−', () => zoomBy(.5));
  const zoomIn = action(W.zoom_in, '+', () => zoomBy(2));
  action(W.fit, W.fit, () => {
    focused = selected = null;
    z = 1;
    left = 0;
    update();
  }).classList.add('wide');

  function focusNode(n) {
    const btn = Array.from(canvas.children).find(b => b.dataset.id === n?.id);
    (btn || stage).focus({preventScroll: true});
  }
  function reveal(n) {
    if (!visible(n)) left = clamp(n.f - .5 / z, 0, 1 - 1 / z);
  }
  function choose(n) {
    if (n && subject && n.lane !== subject) subject = n.lane;
    focused = n || selected;
    selected = n;
    if (focused) reveal(focused);
    update();
    if (n) $('#tv-selected').focus({preventScroll: true});
    else focusNode(focused);
    if (n) keepInSight();
  }
  function keepInSight() {
    if (getComputedStyle(card).position === 'fixed') {
      const btn = canvas.querySelector('[aria-pressed=true]');
      if (!btn) return;
      const rect = btn.getBoundingClientRect();
      const bottom = card.getBoundingClientRect().top - 12;
      if (rect.bottom > bottom || rect.top < 70) {
        window.scrollBy({top: rect.top - Math.max(70, (bottom + 26) / 2),
                         behavior: reduce.matches ? 'instant' : 'smooth'});
      }
    }
  }
  function fill() {
    card.hidden = !selected;
    card.replaceChildren();
    if (!selected) return;
    const seq = subject ? fields.get(subject).nodes : nodes;
    const index = seq.indexOf(selected);
    const bar = element('div', 'tv-cbar');
    bar.dir = 'ltr';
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
      const old = body.querySelector('h3');
      heading.textContent = old.textContent;
      old.replaceWith(heading);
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
    root.hidden = listMode;
    for (const t of tabs.children) t.setAttribute('aria-pressed', String((t.dataset.view === 'list') === listMode));
    for (const b of subjects.children) b.setAttribute('aria-pressed', String(subject === b.dataset.subject));
    fill();
    geometry();
    const chip = subjects.querySelector('[aria-pressed=true]');
    if (chip && !listMode) {
      const area = subjects.getBoundingClientRect(), box = chip.getBoundingClientRect();
      if (box.left < area.left || box.right > area.right) chip.scrollIntoView({block:'nearest', inline:'nearest'});
    }
    save();
  }
  for (const lane of [{id: '', name: W.all, short: W.all}, ...lanes]) {
    const b = button(subjects, 'tv-chip', lane.name, lane.short, () => {
      subject = lane.id;
      selected = focused = null;
      if (subject && !lane.nodes.some(visible)) { z = 1; left = 0; }
      update();
    });
    b.dataset.subject = lane.id;
  }
  linear.addEventListener('change', () => {
    const center = dateAt(left + .5 / z);
    scale();
    left = clamp(fraction(center) - .5 / z, 0, 1 - 1 / z);
    if (selected) reveal(selected);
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
    return {mid: (a.x + b.x) / 2, span: Math.hypot(a.x - b.x, a.y - b.y)};
  }
  function rebase() {
    const {mid, span} = sample();
    const origin = plot.getBoundingClientRect().left + PAD;
    start = {mid, span, origin, z, anchor: left + (mid - origin) / (width * z)};
  }
  stage.addEventListener('pointerdown', e => {
    if (e.button !== 0 || pointers.size >= 2) return;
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
    if (!dragged && Math.abs(mid - start.mid) < 4) return;
    if (!stage.hasPointerCapture(e.pointerId)) stage.setPointerCapture(e.pointerId);
    dragged = true;
    stage.classList.add('dragging');
    const next = clamp(start.span ? start.z * span / start.span : start.z, 1, MAX);
    windowAt(start.anchor - (mid - start.origin) / (width * next), next, true);
  });
  function release(e) {
    if (!pointers.delete(e.pointerId)) return;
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
  stage.addEventListener('wheel', e => {
    if (Math.abs(e.deltaX) > Math.abs(e.deltaY)) {
      if (z === 1) return;
      windowAt(left + e.deltaX / (width * z), z, true);
    } else {
      if (!e.deltaY || (!e.ctrlKey && (e.deltaY > 0 ? z === 1 : z === MAX))) return;
      const anchor = clamp((e.clientX - plot.getBoundingClientRect().left - PAD) / width, 0, 1);
      const delta = e.deltaY * (e.deltaMode ? 22 : 1);
      zoomBy(Math.exp(clamp(-delta * (e.ctrlKey ? .01 : .004), -.7, .7)), anchor, true);
    }
    e.preventDefault();
  }, {passive: false});

  let grab;
  const rulerX = e => (e.clientX - ruler.getBoundingClientRect().left) / ruler.clientWidth;
  ruler.addEventListener('pointerdown', e => {
    if (e.button !== 0) return;
    ruler.setPointerCapture(e.pointerId);
    const f = rulerX(e);
    grab = e.target === slider ? f - left : .5 / z;
    windowAt(f - grab, z, true);
  });
  ruler.addEventListener('pointermove', e => {
    if (ruler.hasPointerCapture(e.pointerId)) windowAt(rulerX(e) - grab, z, true);
  });
  ruler.addEventListener('pointerup', save);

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
  root.addEventListener('keydown', e => {
    if (e.ctrlKey || e.metaKey || e.altKey || listMode) return;
    const key = e.key;
    const n = byId.get(e.target.closest('.tv-n')?.dataset.id);
    if (key === 'Escape' && selected) choose(null);
    else if (['+', '=', '-', '−'].includes(key)) {
      if (n) focused = n;
      zoomBy(key === '+' || key === '=' ? 2 : .5, n ? (n.f - left) * z : undefined);
    } else if (key.startsWith('Arrow') && n) {
      const to = arrow(n, key);
      if (to) {
        focused = to;
        reveal(to);
        draw();
        save();
        focusNode(to);
      }
    } else if (key === 'ArrowRight' || key === 'ArrowLeft') pan(key === 'ArrowRight' ? .25 : -.25);
    else if (e.target === slider && (key === 'PageDown' || key === 'PageUp')) pan(key === 'PageDown' ? 1 : -1);
    else if (key === 'Home' || key === 'End') windowAt(key === 'End' ? 1 : 0, z);
    else return;
    e.preventDefault();
  });

  function restore() {
    const h = new URLSearchParams(location.hash.slice(1));
    subject = fields.has(h.get('subject')) ? h.get('subject') : '';
    selected = byId.get(h.get('at'));
    if (selected && subject && subject !== selected.lane) subject = selected.lane;
    focused = null;
    linear.checked = h.get('scale') === 'even';
    listMode = h.get('v') === 'list';
    scale();
    z = clamp(+h.get('z') || 1, 1, MAX);
    left = clamp(+h.get('x') || 0, 0, 1 - 1 / z);
    if (selected && !h.has('x')) reveal(selected);
    const anchor = /^#(m-[\w-]+|tv-today-h|list)$/.exec(location.hash);
    if (anchor) {
      root.hidden = false;
      geometry();
    } else {
      update();
      if (selected && !listMode) keepInSight();
    }
  }
  tabs.hidden = false;
  restore();
  window.addEventListener('hashchange', () => {
    if (!location.hash || location.hash.includes('=')) restore();
  });
  window.addEventListener('resize', geometry);
  document.fonts.ready.then(() => { widths.clear(); geometry(); });
})();
