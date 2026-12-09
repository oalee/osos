import Graph from "graphology";
import forceAtlas2 from "graphology-layout-forceatlas2";

// Layout in pixel-like units: each connected group gets its own force-directed layout, scaled so that no two nodes are
// closer than MIN, then groups are packed in rows. Items with no visible link go in one tidy grid at the end.
const MIN = 60, GAP = 80;
type XY = { x: number; y: number };

function hash(s: string) {
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); }
  return (h >>> 0) / 4294967296;
}

export function layout(ids: string[], edges: [string, string][], aspect = 1.4): Map<string, XY> {
  const adj = new Map<string, string[]>(ids.map((i) => [i, []]));
  for (const [a, b] of edges) { adj.get(a)?.push(b); adj.get(b)?.push(a); }
  const seen = new Set<string>(), comps: string[][] = [], lone: string[] = [];
  for (const id of ids) {
    if (seen.has(id)) continue;
    const c = [id]; seen.add(id);
    for (let i = 0; i < c.length; i++) for (const o of adj.get(c[i])!) if (!seen.has(o)) { seen.add(o); c.push(o); }
    if (c.length === 1) lone.push(id); else comps.push(c);
  }
  const blocks: { pos: Map<string, XY>; w: number; h: number }[] = [];
  for (const c of comps) {
    const set = new Set(c), g = new Graph({ type: "undirected", multi: false });
    const r = Math.sqrt(c.length) * MIN * 0.6;
    c.forEach((id, i) => { const a = (i / c.length) * 6.2832 + hash(id); g.addNode(id, { x: Math.cos(a) * r * (0.5 + hash(id + "r")), y: Math.sin(a) * r * (0.5 + hash(id + "r")) }); });
    for (const [a, b] of edges) if (set.has(a) && set.has(b) && !g.hasEdge(a, b)) g.addEdge(a, b);
    forceAtlas2.assign(g, { iterations: c.length > 400 ? 150 : 500, settings: { gravity: 1, scalingRatio: 6, slowDown: 1.5, barnesHutOptimize: c.length > 300 } });
    const p = c.map((id) => ({ id, x: g.getNodeAttribute(id, "x") as number, y: g.getNodeAttribute(id, "y") as number }));
    let k = 3;
    if (c.length <= 500) {
      let md = Infinity;
      for (let i = 0; i < p.length; i++) for (let j = i + 1; j < p.length; j++) md = Math.min(md, Math.hypot(p[i].x - p[j].x, p[i].y - p[j].y));
      k = Math.min(3, MIN / Math.max(md, 1e-6));
    } else k = (MIN * Math.sqrt(c.length)) / 120;
    const xs = p.map((q) => q.x * k), ys = p.map((q) => q.y * k);
    const x0 = Math.min(...xs), y0 = Math.min(...ys);
    const pos = new Map<string, XY>(p.map((q, i) => [q.id, { x: xs[i] - x0, y: ys[i] - y0 }]));
    blocks.push({ pos, w: Math.max(...xs) - x0, h: Math.max(...ys) - y0 });
  }
  blocks.sort((a, b) => b.w * b.h - a.w * a.h);
  if (lone.length) {
    const cols = Math.max(1, Math.ceil(Math.sqrt(lone.length * 1.6)));
    lone.sort();
    const pos = new Map<string, XY>(lone.map((id, i) => [id, { x: (i % cols) * MIN, y: Math.floor(i / cols) * MIN }]));
    blocks.push({ pos, w: (Math.min(cols, lone.length) - 1) * MIN, h: (Math.ceil(lone.length / cols) - 1) * MIN });
  }
  const area = blocks.reduce((s, b) => s + (b.w + GAP) * (b.h + GAP), 0);
  const rowW = Math.max(Math.sqrt(area * aspect), ...blocks.map((b) => b.w + GAP));
  const out = new Map<string, XY>();
  let x = 0, y = 0, rowH = 0;
  for (const b of blocks) {
    if (x > 0 && x + b.w > rowW) { x = 0; y += rowH + GAP; rowH = 0; }
    for (const [id, q] of b.pos) out.set(id, { x: x + q.x, y: y + q.y });
    x += b.w + GAP; rowH = Math.max(rowH, b.h);
  }
  return out;
}
