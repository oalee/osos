/* Tree branches and Metro lines are subject guides. The shared timeline
   draws only the selected record's documented relationships on top.
   AI draft, not reviewed by a person. */
(() => {
  'use strict';
  const inks = ['#2475b5', '#8845a5', '#bf591c', '#008578', '#bc3853', '#65751f'];

  // Build each guide and its vertical coordinates together. A record's x
  // always comes from the same time scale as the ruler and the other fields.
  function route(design, lane, index, center, single, x) {
    const metro = design === 'metro';
    const ink = inks[index % inks.length];
    const y = lane.y;
    let path, at;
    if (metro) {
      const first = x(lane.nodes[0]?.f || 0);
      const turn = Math.max(first, x(.54 + index * .055));
      const step = 9;
      path = 'M' + first + ' ' + (y - step) + 'H' + turn + 'l9 ' + step + 'H' + x(1);
      at = f => y - step * Math.min(1, Math.max(0, (turn + step - x(f)) / step));
    } else {
      const start = single ? y + 14 : center;
      const span = single ? 1 : .36 + index * .018;
      // The control points are at thirds so x stays linear in the curve parameter.
      path = 'M' + x(0) + ' ' + start + 'C' + x(span / 3) + ' ' + start +
        ' ' + x(2 * span / 3) + ' ' + y + ' ' + x(span) + ' ' + y + 'H' + x(1);
      at = f => {
        const t = Math.min(1, f / span);
        return start + (y - start) * t * t * (3 - 2 * t);
      };
    }
    path += 'l-6 -5m6 5l-6 5';
    return {path, ink, at};
  }
  window.timeRoute = route;
})();
