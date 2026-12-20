/* Tree branches and Metro lines are subject guides. The shared timeline
   draws only the selected record's documented relationships on top.
   AI draft, not reviewed by a person. */
(() => {
  'use strict';

  // Build each guide and its vertical coordinates together. A record's x
  // always comes from the same time scale as the ruler and the other fields.
  function route(design, lane, index, center, single, x, palette) {
    const metro = design === 'metro';
    const ink = palette.getPropertyValue('--route-' + index % 6).trim();
    const y = lane.y, end = lane.nodes.at(-1)?.f ?? 1;
    let path, at;
    if (metro) {
      const first = x(lane.nodes[0]?.f || 0);
      const step = Math.min(9, (x(end) - first) / 2);
      const turn = Math.max(first, Math.min(x(end) - step, x(.54 + index * .055)));
      path = 'M' + first + ' ' + (y - step) + 'H' + turn + 'l' + step + ' ' + step + 'H' + x(end);
      at = f => y - Math.min(step, Math.max(0, turn + step - x(f)));
    } else {
      const start = single ? y + 14 : center;
      const span = Math.min(end, single ? 1 : .36 + index * .018) || 1;
      // The control points are at thirds so x stays linear in the curve parameter.
      path = 'M' + x(0) + ' ' + start + 'C' + x(span / 3) + ' ' + start +
        ' ' + x(2 * span / 3) + ' ' + y + ' ' + x(span) + ' ' + y + 'H' + x(end);
      at = f => {
        const t = Math.min(1, f / span);
        return start + (y - start) * t * t * (3 - 2 * t);
      };
    }
    return {path, ink, at};
  }

  // Keep the representative at an actual date. Walk backwards so a busy
  // cluster at the right edge never displaces the newest record.
  function background(marks, shown, boxes, visible, x, design, zoom, selected) {
    const ctx = marks.getContext('2d'), hits = [];
    const panel = getComputedStyle(marks).getPropertyValue('--panel');
    const gap = Math.max(10, Math.min(22, marks.width / 22)) / Math.min(2, zoom);
    for (const lane of shown) {
      const moments = lane.nodes.filter(visible);
      const y = n => lane.route ? lane.route.at(n.f) : lane.y;
      ctx.fillStyle = lane.route?.ink || getComputedStyle(marks).color;
      if (moments.length > 40) {
        const bins = new Map();
        for (const n of moments) {
          const bin = Math.floor(x(n.f) / 4);
          if (!bins.has(bin)) bins.set(bin, {n, count:0});
          bins.get(bin).count++;
        }
        const peak = Math.log1p(Math.max(...Array.from(bins.values(), b => b.count)));
        for (const [i, {n, count}] of bins) {
          const weight = Math.log1p(count) / peak, h = 3 + weight * 7;
          ctx.globalAlpha = .2 + weight * .36;
          ctx.fillRect(i * 4, y(n) - h, 4, h * 2);
        }
        continue;
      }
      for (const n of moments.reverse()) {
        const cx = x(n.f), cy = y(n), tip = n === lane.nodes.at(-1);
        if (boxes.some(b => b.n === n ||
          (Math.abs(cy - b.y) < 26 && cx > b.a - 6 && cx < b.b + 6) ||
          (Math.abs(cy - b.dotY) < 22 && Math.abs(cx - b.cx) < 22))) continue;
        if (hits.some(h => Math.abs(h.x - cx) < gap && Math.abs(h.y - cy) < gap)) continue;
        hits.push({n, x:cx, y:cy});
        const circle = r => {
          ctx.beginPath();
          ctx.arc(cx, cy, r, 0, Math.PI * 2);
          ctx.fill();
        };
        ctx.globalAlpha = selected ? .25 : tip ? 1 : lane.route ? .86 : .52;
        circle(tip ? 5 : lane.route ? 3.5 : 2.5);
        if (design === 'metro') {
          ctx.fillStyle = panel;
          circle(tip ? 2.5 : 2);
          ctx.fillStyle = lane.route.ink;
        }
      }
    }
    return hits;
  }

  // In a selected branch each name has its own row. Turn in the gap
  // between rows and use the nearest clear column past intervening names.
  function connection(a, b, boxes, width) {
    const sign = Math.sign(b.dotY - a.dotY);
    const start = 'M' + a.cx + ' ' + a.dotY;
    if (!sign) return start + 'v-26H' + b.cx + 'v26';
    const y1 = a.dotY + 28 * sign, y2 = b.dotY - 28 * sign;
    const between = boxes.filter(r => (r.y - y1) * sign > 0 && (y2 - r.y) * sign > 0);
    const columns = [a.cx, b.cx, 5, width - 5, ...between.flatMap(r => [r.a - 7, r.b + 7])];
    const clear = columns.filter(x => x >= 5 && x <= width - 5 &&
      between.every(r => x <= r.a - 5 || x >= r.b + 5));
    const via = clear.sort((x,y) => Math.abs(x - a.cx) - Math.abs(y - a.cx))[0] ?? 4;
    return start + 'V' + y1 + 'H' + via + 'V' + y2 + 'H' + b.cx + 'V' + (b.dotY - sign * 15);
  }

  window.timePlot = {route, background, connection};
})();
