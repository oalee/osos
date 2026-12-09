import { GNode, KG, kindRank } from "./data";

export interface Filters { tech: boolean; works: boolean; all: boolean }
export interface View { ids: string[]; parent: Map<string, string | null>; hidden: Map<string, number>; base: Set<string> }

export const passes = (n: GNode, f: Filters) => (f.tech || n.audience !== "technical") && (f.works || n.kind !== "work");

// What is on the map: level 1-2 nodes always (the high-level view); deeper nodes only while a parent is open.
// `all` (timeline mode) shows every node that passes the filters.
export function computeView(g: KG, open: Set<string>, f: Filters): View {
  const vis = new Set<string>(), base = new Set<string>();
  for (const n of g.nodes.values()) if (passes(n, f) && (f.all || n.level <= 2)) { vis.add(n.id); base.add(n.id); }
  if (!f.all) {
    const q = [...vis];
    while (q.length) {
      const id = q.pop()!;
      if (!open.has(id)) continue;
      for (const c of g.children.get(id) ?? []) {
        const cn = g.nodes.get(c)!;
        if (!vis.has(c) && passes(cn, f)) { vis.add(c); q.push(c); }
      }
    }
  }
  const parent = new Map<string, string | null>();
  for (const id of vis) {
    let p: string | null = null;
    for (const c of g.parents.get(id) ?? []) if (vis.has(c) && (f.all || base.has(id) || open.has(c))) { p = c; break; }
    parent.set(id, p);
  }
  // break any cycle
  for (const id of vis) {
    const seen = new Set<string>([id]); let c = parent.get(id);
    while (c) { if (seen.has(c)) { parent.set(id, null); break; } seen.add(c); c = parent.get(c) ?? null; }
  }
  const ids = [...vis].sort((a, b) => {
    const A = g.nodes.get(a)!, B = g.nodes.get(b)!;
    return A.level - B.level || kindRank(A.kind) - kindRank(B.kind) || A.title.localeCompare(B.title);
  });
  const hidden = new Map<string, number>();
  if (!f.all) for (const id of ids) {
    const k = (g.children.get(id) ?? []).filter((c) => !vis.has(c) && passes(g.nodes.get(c)!, f)).length;
    if (k) hidden.set(id, k);
  }
  return { ids, parent, hidden, base };
}

// ancestors to open so that `id` becomes visible
export function revealPath(g: KG, id: string, f: Filters): string[] {
  const n = g.nodes.get(id);
  if (!n || n.level <= 2) return [];
  // BFS up through parents until a level<=2 node
  const prev = new Map<string, string | null>([[id, null]]);
  const q = [id];
  let hit: string | null = null;
  while (q.length && !hit) {
    const c = q.shift()!;
    for (const p of g.parents.get(c) ?? []) {
      const pn = g.nodes.get(p)!;
      if (prev.has(p) || !passes(pn, { ...f, tech: true })) continue;
      prev.set(p, c);
      if (pn.level <= 2) { hit = p; break; }
      q.push(p);
    }
  }
  const path: string[] = [];
  let c: string | null = hit;
  while (c && c !== id) { path.push(c); c = prev.get(c) ?? null; }
  return path;
}
