import Graph from "graphology";
import forceAtlas2 from "graphology-layout-forceatlas2";

// Hub layout: every project is a large hub; its records sit around it (ForceAtlas2 with the hub pinned, linLog mode, then
// overlap removal). Hubs are placed apart (largest in the middle, the rest on a ring ordered by how they relate), and
// typed record-record links are drawn on top by the canvas. Units are graph units; sigma fits the camera to them.
export interface LNode { id: string; scope: string; project: boolean }
// pixel size of each hub's label box and the guessed pixels-per-unit of the final camera; together they say how much
// room the label needs under the hub in graph units
export interface LabelBox { w: number; h: number }
type XY = { x: number; y: number };


let REC_R = 13, HUB_R = 28, GAP = 36; // pixel-like units: the layout is built at screen size, the camera then fits it

function hash(s: string) {
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); }
  return (h >>> 0) / 4294967296;
}

// push overlapping circles apart (pinned ones never move); a small, dependency-free stand-in for noverlap
export function separate(pos: Map<string, XY>, radius: (id: string) => number, pinned: (id: string) => boolean, rounds = 120) {
  const ids = [...pos.keys()];
  for (let it = 0; it < rounds; it++) {
    let moved = false;
    for (let i = 0; i < ids.length; i++) for (let j = i + 1; j < ids.length; j++) {
      const a = pos.get(ids[i])!, b = pos.get(ids[j])!;
      let dx = b.x - a.x, dy = b.y - a.y, d = Math.hypot(dx, dy);
      const need = radius(ids[i]) + radius(ids[j]);
      if (d >= need) continue;
      if (d < 1e-6) { dx = hash(ids[i]) - 0.5; dy = hash(ids[j]) - 0.5; d = Math.hypot(dx, dy) || 1; }
      const pa = pinned(ids[i]), pb = pinned(ids[j]);
      if (pa && pb) continue;
      const push = (need - d) / d, wa = pa ? 0 : pb ? 1 : 0.5, wb = pb ? 0 : pa ? 1 : 0.5;
      a.x -= dx * push * wa; a.y -= dy * push * wa; b.x += dx * push * wb; b.y += dy * push * wb;
      moved = true;
    }
    if (!moved) break;
  }
}

interface Group { scope: string; hub: string | null; members: string[]; pos: Map<string, XY>; R: number }

function localLayout(gr: Group, edges: [string, string][], lab: LabelBox | undefined, s: number) {
  const HUB = "\u0000hub";
  const g = new Graph({ type: "undirected", multi: false });
  g.addNode(HUB, { x: 0, y: 0, fixed: true, size: 10 });
  const ms = [...gr.members].sort();
  ms.forEach((id, i) => {
    const a = i * 2.39996 + hash(id) * 0.4, r = HUB_R * 2.5 + REC_R * 2 * Math.sqrt(i);
    g.addNode(id, { x: Math.cos(a) * r, y: Math.sin(a) * r, size: 5 });
    g.addEdge(HUB, id);
  });
  const set = new Set(ms);
  for (const [a, b] of edges) if (set.has(a) && set.has(b) && !g.hasEdge(a, b)) g.addEdge(a, b);
  if (ms.length > 1) forceAtlas2.assign(g, { iterations: 400, settings: { linLogMode: true, gravity: 0.6, scalingRatio: 14, slowDown: 2, strongGravityMode: false, barnesHutOptimize: ms.length > 300 } });
  // rescale so the closest pair of records is at least 2*REC_R apart and nothing touches the hub
  const P = ms.map((id) => ({ id, x: g.getNodeAttribute(id, "x") as number, y: g.getNodeAttribute(id, "y") as number }));
  let md = Infinity;
  for (let i = 0; i < P.length; i++) {
    md = Math.min(md, Math.hypot(P[i].x, P[i].y) / ((HUB_R + REC_R + 26) / (2 * REC_R)));
    for (let j = i + 1; j < P.length; j++) md = Math.min(md, Math.hypot(P[i].x - P[j].x, P[i].y - P[j].y));
  }
  const k = P.length ? Math.min(20, Math.max(0.2, (2 * REC_R + 3) / Math.max(md, 1e-6))) : 1;
  gr.pos = new Map();
  if (gr.hub) gr.pos.set(gr.hub, { x: 0, y: 0 });
  for (const q of P) gr.pos.set(q.id, { x: q.x * k, y: q.y * k });
  const all = new Map(gr.pos);
  if (!gr.hub) all.set(HUB, { x: 0, y: 0 });
  // keep the area under the hub free: the hub's (wrapped) label is drawn there
  const zone: string[] = [];
  if (lab) {
    const half = lab.w / 2 / s, top = HUB_R * 0.6 / s, bot = (HUB_R * 0.6 + lab.h) / s, step = REC_R * 0.9 / s;
    for (let x = -half; x <= half + 1; x += step) for (let y = top; y <= bot + 1; y += step) {
      const id = "\u0000z" + zone.length; zone.push(id); all.set(id, { x, y: -y });
    }
  }
  const zr = REC_R * 0.6 / s, fixed = (id: string) => id === HUB || id === gr.hub || id.startsWith("\u0000z");
  separate(all, (id) => (id === HUB || id === gr.hub ? HUB_R + 8 : id.startsWith("\u0000z") ? zr : REC_R), fixed);
  zone.forEach((z) => all.delete(z));
  if (!gr.hub) all.delete(HUB);
  gr.pos = all;
  let R = HUB_R + 30;
  for (const p of all.values()) R = Math.max(R, Math.hypot(p.x, p.y) + REC_R + 8);
  if (lab) R = Math.max(R, Math.hypot(lab.w / 2 / s, (HUB_R * 0.6 + lab.h) / s) + 10);
  gr.R = R;
}

export function layoutMap(nodes: LNode[], edges: [string, string][], aspect: number, labels: Map<string, LabelBox>, narrow: boolean, viewW: number, viewH: number): Map<string, XY> {
  REC_R = narrow ? 9 : 13; HUB_R = narrow ? 20 : 28; GAP = narrow ? 26 : 36;
  let s = 1, out = new Map<string, XY>();
  for (let it = 0; it < 4; it++) {
    out = layoutOnce(nodes, edges, aspect, labels, s);
    const xs = [...out.values()].map((p) => p.x), ys = [...out.values()].map((p) => p.y);
    // the camera shrinks the layout to fit; labels do not shrink, so the room they need grows by 1/s
    const ns = Math.max(0.45, Math.min(1, (viewW - 130) / Math.max(Math.max(...xs) - Math.min(...xs), 1), (viewH - 110) / Math.max(Math.max(...ys) - Math.min(...ys), 1)));
    if (Math.abs(ns - s) < 0.04) break;
    s = ns;
  }
  return out;
}

function layoutOnce(nodes: LNode[], edges: [string, string][], aspect: number, labels: Map<string, LabelBox>, s: number): Map<string, XY> {
  const groups = new Map<string, Group>();
  for (const n of nodes) {
    const key = n.scope || "";
    const gr: Group = groups.get(key) ?? { scope: key, hub: null, members: [], pos: new Map(), R: 0 };
    if (n.project) gr.hub = n.id; else gr.members.push(n.id);
    groups.set(key, gr);
  }
  // a project node's own scope is its slug; records of projects whose hub is hidden still group by scope
  const list = [...groups.values()];
  list.forEach((gr) => localLayout(gr, edges, gr.hub ? labels.get(gr.hub) : undefined, s));
  list.sort((a, b) => b.R - a.R || a.scope.localeCompare(b.scope));
  const scopeOf = new Map(nodes.map((n) => [n.id, n.scope || ""]));
  const cross = new Map<string, number>();
  for (const [a, b] of edges) {
    const sa = scopeOf.get(a)!, sb = scopeOf.get(b)!;
    if (sa === sb) continue;
    cross.set(sa + "|" + sb, (cross.get(sa + "|" + sb) ?? 0) + 1); cross.set(sb + "|" + sa, (cross.get(sb + "|" + sa) ?? 0) + 1);
  }
  const centre = list.length > 1 && list[0].R >= 1.25 * list[1].R ? list[0] : null;
  const rest = list.filter((g) => g !== centre);
  // ring order: greedily keep groups that relate to each other next to each other
  const ring: Group[] = [];
  const left = [...rest];
  while (left.length) {
    const last = ring[ring.length - 1];
    let best = 0, score = -1;
    left.forEach((g, i) => { const s = last ? (cross.get(last.scope + "|" + g.scope) ?? 0) : 0; if (s > score) { score = s; best = i; } });
    ring.push(left.splice(best, 1)[0]);
  }
  const out = new Map<string, XY>();
  const put = (gr: Group, cx: number, cy: number) => { for (const [id, p] of gr.pos) out.set(id, { x: cx + p.x, y: cy + p.y }); };
  if (centre) put(centre, 0, 0);
  if (ring.length === 1 && !centre) put(ring[0], 0, 0);
  else if (ring.length) {
    const asp = Math.min(Math.max(aspect, 0.6), 1.8), sx = Math.max(asp, 1), sy = Math.max(1 / asp, 1);
    const arc = ring.reduce((s, g) => s + 2 * g.R + GAP, 0);
    const minD = Math.max(arc / (2 * Math.PI), 0);
    let acc = 0;
    ring.forEach((g) => {
      const a = ((acc + g.R + GAP / 2) / arc) * Math.PI * 2 - Math.PI / 2;
      acc += 2 * g.R + GAP;
      const d = Math.max(centre ? centre.R + g.R + GAP * 0.6 : 0, minD, 2 * g.R);
      const dx = Math.cos(a) * sx, dy = Math.sin(a) * sy, t = d / Math.hypot(dx, dy);
      put(g, dx * t, dy * t);
    });
  }
  // keep hubs apart and clear of each other's records
  const isHub = new Set(nodes.filter((n) => n.project).map((n) => n.id));
  if (nodes.length <= 800) separate(out, (id) => (isHub.has(id) ? HUB_R + 8 : REC_R), (id) => isHub.has(id), 60);
  return out;
}
