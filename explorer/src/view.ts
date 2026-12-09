import { GNode, KG, kindLabel, kindRank, KIND_PLURAL } from "./data";

export interface Filters { tech: boolean; works: boolean }
export interface VNode { id: string; title: string; kind: string; level: number; kids: number; chip?: { kind: string; count: number } }
export interface View {
  at: string | null; nodes: VNode[]; ids: string[]; parent: Map<string, string | null>; crumbs: string[]; up: string | null;
  childCount: number; shown: number; grp: string; page: number;
}
export const LIMIT = 14, GROUP_LIMIT = 24;

export const passes = (n: GNode, f: Filters) => (f.tech || n.audience !== "technical") && (f.works || n.kind !== "work");

// Top of the map: the disciplines (level 1). Older versions have no topics: then the level-2 items without a parent.
export function rootsOf(g: KG, f: Filters): string[] {
  let r = [...g.nodes.values()].filter((n) => n.level === 1 && passes(n, f));
  if (!r.length) r = [...g.nodes.values()].filter((n) => n.level <= 2 && passes(n, f) && !(g.parents.get(n.id) ?? []).length);
  return r.sort((a, b) => a.title.localeCompare(b.title)).map((n) => n.id);
}
export const kidsOf = (g: KG, id: string, f: Filters) =>
  (g.children.get(id) ?? []).filter((c) => c !== id && passes(g.nodes.get(c)!, f));

// where `id` sits: path of ids from a top-level node down to id, following the first parent each time
export function pathTo(g: KG, id: string, f: Filters): string[] {
  const path = [id], seen = new Set([id]);
  let c = g.nodes.get(id);
  while (c && c.level > 1) {
    const p = (g.parents.get(c.id) ?? []).find((x) => !seen.has(x) && passes(g.nodes.get(x)!, { ...f, tech: true }));
    if (!p) break;
    path.unshift(p); seen.add(p); c = g.nodes.get(p);
  }
  return path;
}
// the level a node is reached from: itself if it has things inside, otherwise its parent
export function atFor(g: KG, id: string, f: Filters): string | null {
  if (kidsOf(g, id, f).length) return id;
  const p = pathTo(g, id, f);
  return p.length > 1 ? p[p.length - 2] : null;
}

// One level at a time, like a map: the node you are in, with what is directly inside it. At most ~14 labelled nodes;
// the rest are folded into "+N kind" chips that open that group.
export function computeView(g: KG, at: string | null, f: Filters, grp: string, page: number, sel: string | null): View {
  const parent = new Map<string, string | null>(), nodes: VNode[] = [];
  const add = (id: string, hub: string | null) => {
    const n = g.nodes.get(id)!;
    nodes.push({ id, title: n.title, kind: n.kind, level: n.level, kids: kidsOf(g, id, f).length });
    parent.set(id, hub);
  };
  let list: string[], crumbs: string[] = [], childCount = 0;
  if (!at || !g.nodes.has(at)) {
    list = rootsOf(g, f); childCount = list.length; at = null;
    list.forEach((id) => add(id, null));
  } else {
    crumbs = pathTo(g, at, f);
    add(at, null);
    const all = kidsOf(g, at, f).sort((a, b) => {
      const A = g.nodes.get(a)!, B = g.nodes.get(b)!;
      return kindRank(A.kind) - kindRank(B.kind) || kidsOf(g, b, f).length - kidsOf(g, a, f).length || A.title.localeCompare(B.title);
    });
    childCount = all.length;
    const chips = new Map<string, number>(), pick: string[] = [];
    if (grp) {
      const of = all.filter((i) => g.nodes.get(i)!.kind === grp);
      pick.push(...of.slice(page * GROUP_LIMIT, (page + 1) * GROUP_LIMIT));
      const rest = of.length - (page + 1) * GROUP_LIMIT;
      if (rest > 0) chips.set(grp, rest);
      const other = all.length - of.length;
      if (other > 0) chips.set("*", other);
    } else if (all.length <= LIMIT + 2) pick.push(...all);
    else {
      const by = new Map<string, string[]>();
      for (const i of all) { const k = g.nodes.get(i)!.kind; by.set(k, [...(by.get(k) ?? []), i]); }
      const q = [...by.values()].map((a) => [...a]);
      while (pick.length < LIMIT && q.some((a) => a.length)) for (const a of q) if (a.length && pick.length < LIMIT) pick.push(a.shift()!);
      q.forEach((a, i) => { if (a.length) chips.set([...by.keys()][i], a.length); });
    }
    if (sel && all.includes(sel) && !pick.includes(sel)) {
      pick.push(sel); const k = g.nodes.get(sel)!.kind; if (chips.has(k)) chips.set(k, chips.get(k)! - 1);
    }
    pick.forEach((id) => add(id, at));
    for (const [k, n] of chips) if (n > 0) {
      const id = "more:" + k;
      nodes.push({ id, title: k === "*" ? "Other items" : "+" + n + " more " + (KIND_PLURAL[k] ?? kindLabel(k)).toLowerCase(), kind: k === "*" ? "more" : k, level: 3, kids: 0, chip: { kind: k, count: n } });
      if (k === "*") nodes[nodes.length - 1].title = "+" + n + " other items";
      parent.set(id, at);
    }
  }
  const real = nodes.filter((n) => !n.chip).length;
  void real;
  return { at, nodes, ids: nodes.map((n) => n.id), parent, crumbs, up: crumbs.length > 1 ? crumbs[crumbs.length - 2] : null, childCount, shown: nodes.length, grp, page };
}
