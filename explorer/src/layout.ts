// Focus layout: the node you are in at the centre, what is inside it on a ring (or, at the top, the disciplines on a ring).
// Deterministic, so the same view always looks the same. Units are about screen pixels at the fitted camera.
export type XY = { x: number; y: number; side: 1 | -1 };

export function layoutFocus(ids: string[], hub: string | null, narrow: boolean): Map<string, XY> {
  const pos = new Map<string, XY>();
  const ring = ids.filter((i) => i !== hub), n = ring.length;
  if (hub) pos.set(hub, { x: 0, y: 0, side: 1 });
  if (hub && n > 8) { // many things inside: two columns, the node in the middle, labels outward; rows never touch
    const half = Math.ceil(n / 2), row = narrow ? 42 : 52, X = narrow ? 120 : 185;
    ring.forEach((id, i) => {
      const side = i < half ? 1 : -1, j = i < half ? i : i - half, cnt = i < half ? half : n - half;
      pos.set(id, { x: side * X, y: (j - (cnt - 1) / 2) * row, side });
    });
    return pos;
  }
  const R = Math.max(narrow ? 120 : 190, (n * (narrow ? 34 : 46)) / (2 * Math.PI));
  ring.forEach((id, i) => {
    const a = -Math.PI / 2 + (i / Math.max(n, 1)) * Math.PI * 2 + (hub ? 0 : Math.PI / Math.max(n, 1));
    const x = Math.cos(a) * R * (narrow ? 1 : 1.35), y = Math.sin(a) * R;
    pos.set(id, { x, y: -y, side: Math.cos(a) >= -0.01 ? 1 : -1 });
  });
  return pos;
}

// The top of the map: projects in a column on the left, the areas of content in a column on the right, links across the gap.
// Rows are 78 px apart (narrow screens use the list instead), so labels never meet.
export function layoutOverview(nodes: { id: string; area?: boolean }[], narrow: boolean): Map<string, XY> {
  const pos = new Map<string, XY>(), X = narrow ? 150 : 190, row = 80;
  for (const [list, side] of [[nodes.filter((n) => !n.area), -1], [nodes.filter((n) => n.area), 1]] as const) {
    list.forEach((n, i) => pos.set(n.id, { x: side * X, y: (i - (list.length - 1) / 2) * row, side }));
  }
  return pos;
}
