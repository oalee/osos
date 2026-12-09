// Radial tree layout for the semantic-zoom map. Units are graph units (about screen pixels at the fitted camera).
// Subtrees get an angular wedge proportional to their leaf count; each depth gets a ring wide enough for its nodes;
// a small overlap-removal pass finishes the job. Deterministic: same input, same picture.
export type XY = { x: number; y: number };

export function layoutRadial(ids: string[], parent: Map<string, string | null>, spacing: number, ringGap: number): Map<string, XY> {
  const kids = new Map<string, string[]>(), roots: string[] = [];
  for (const id of ids) kids.set(id, []);
  for (const id of ids) { const p = parent.get(id); if (p && kids.has(p)) kids.get(p)!.push(id); else roots.push(id); }
  const w = new Map<string, number>();
  const weight = (id: string, depth: number): number => {
    if (depth > 60) return 1;
    const c = kids.get(id)!;
    const v = c.length ? c.reduce((s, k) => s + weight(k, depth + 1), 0) : 1;
    w.set(id, v); return v;
  };
  roots.forEach((r) => weight(r, 0));
  const ang = new Map<string, number>(), depth = new Map<string, number>();
  const place = (id: string, a0: number, a1: number, d: number) => {
    if (d > 60) return;
    ang.set(id, (a0 + a1) / 2); depth.set(id, d);
    const c = kids.get(id)!, tot = c.reduce((s, k) => s + w.get(k)!, 0);
    let a = a0;
    for (const k of c) { const span = ((a1 - a0) * w.get(k)!) / tot; place(k, a, a + span, d + 1); a += span; }
  };
  const totalW = roots.reduce((s, r) => s + w.get(r)!, 0) || 1;
  let a = -Math.PI / 2;
  for (const r of roots) { const span = (Math.PI * 2 * w.get(r)!) / totalW; place(r, a, a + span, 1); a += span; }
  const byDepth = new Map<number, string[]>();
  for (const [id, d] of depth) { if (!byDepth.has(d)) byDepth.set(d, []); byDepth.get(d)!.push(id); }
  const radius = new Map<number, number>();
  let prev = 0;
  [...byDepth.keys()].sort((x, y) => x - y).forEach((d) => {
    const n = byDepth.get(d)!.length;
    const r = Math.max(prev + ringGap, (n * spacing * 0.75) / (2 * Math.PI), d === 1 && roots.length === 1 ? 0 : 0);
    radius.set(d, r); prev = r;
  });
  const pos = new Map<string, XY>();
  for (const id of ids) {
    const d = depth.get(id) ?? 1, r = ids.length === 1 ? 0 : radius.get(d) ?? 0, t = ang.get(id) ?? 0;
    pos.set(id, { x: Math.cos(t) * r, y: Math.sin(t) * r });
  }
  // overlap removal
  const arr = [...pos.entries()];
  for (let it = 0; it < 60; it++) {
    let moved = false;
    for (let i = 0; i < arr.length; i++) for (let j = i + 1; j < arr.length; j++) {
      const A = arr[i][1], B = arr[j][1];
      let dx = B.x - A.x, dy = B.y - A.y, dd = Math.hypot(dx, dy);
      if (dd >= spacing * 0.8) continue;
      if (dd < 1e-6) { dx = 1; dy = 0; dd = 1; }
      const push = (spacing * 0.8 - dd) / dd / 2;
      A.x -= dx * push; A.y -= dy * push; B.x += dx * push; B.y += dy * push; moved = true;
    }
    if (!moved) break;
  }
  return pos;
}
