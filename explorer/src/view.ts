import { AREAS, GNode, KG, areaId, areaOfKind, kindLabel, kindRank, KIND_PLURAL } from "./data";

export interface Filters { tech: boolean; works: boolean }
export interface VEdge { from: string; to: string; n: number; tip: string }
export interface VNode { id: string; title: string; kind: string; level: number; kids: number; area?: boolean; summary?: string; chip?: { kind: string; count: number } }
export interface View {
  at: string | null; nodes: VNode[]; ids: string[]; parent: Map<string, string | null>; crumbs: string[]; up: string | null;
  childCount: number; shown: number; grp: string; page: number; edges: VEdge[];
  rest: { kind: string; count: number }[];   // kinds left out of the named nodes of a project's centre (option B shows them as buttons)
}
export const LIMIT = 14, GROUP_LIMIT = 24;
// What a project's first view names: the goal, the projects, the cases, then proposals and questions. Bugs, decisions, topics, claims and
// works are only reached as groups ("+N more"), so the first screen says what the project is for, not what is broken.
export const CENTRE_KINDS = ["goal", "project", "case-study", "proposal", "question"];

// "issue" = a platform/implementation problem: it stays in the decisions log, never on the public map
export const passes = (n: GNode, f: Filters) => n.kind !== "issue" && (f.tech || n.audience !== "technical") && (f.works || n.kind !== "work");

// Top of the map: what the site has. The projects (each a hub) and the areas of content (topics, claims, questions, ...).
// Older versions of the graph have fewer kinds: areas with nothing inside are left out.
export function rootsOf(g: KG, f: Filters): string[] {
  const projects = [...g.nodes.values()].filter((n) => n.kind === "project" && passes(n, f)).sort((a, b) => a.title.localeCompare(b.title)).map((n) => n.id);
  const areas = AREAS.map((a) => areaId(a.key)).filter((id) => areaCount(g, id, f) > 0);
  return [...projects, ...areas];
}
// how many items an area gathers (all of its kinds, not only the ones shown at its first level)
export function areaCount(g: KG, id: string, f: Filters): number {
  const kinds = g.nodes.get(id)?.kinds ?? [];
  let n = 0; for (const x of g.nodes.values()) if (kinds.includes(x.kind) && passes(x, f)) n++;
  return n;
}
// where things connect at the top: links between projects and areas, counted. Membership (an item whose scope is a project)
// counts as a link too, so each project is tied to the kinds of content it holds.
function overviewEdges(g: KG, ids: string[]): VEdge[] {
  const shown = new Set(ids), m = new Map<string, { n: number; types: Map<string, number> }>();
  const home = (id: string) => { const n = g.nodes.get(id)!; return n.kind === "project" ? id : areaOfKind(n.kind); };
  const bump = (a: string | null, b: string | null, t: string) => {
    if (!a || !b || a === b || !shown.has(a) || !shown.has(b)) return;
    if ((g.nodes.get(a)!.kind === "area") === (g.nodes.get(b)!.kind === "area") && a.startsWith("area/")) return; // same column: would run behind the nodes
    const k = a < b ? a + "|" + b : b + "|" + a, e = m.get(k) ?? { n: 0, types: new Map() };
    e.n++; e.types.set(t, (e.types.get(t) ?? 0) + 1); m.set(k, e);
  };
  for (const l of g.links) if (l.type !== "broader") bump(home(l.from), home(l.to), l.type);
  for (const n of g.nodes.values()) if (n.scope && n.kind !== "project" && g.nodes.get(n.scope)?.kind === "project") bump(n.scope, home(n.id), "in project");
  return [...m].filter(([, e]) => e.n >= 2).sort((a, b) => b[1].n - a[1].n).slice(0, 18).map(([k, e]) => {
    const [from, to] = k.split("|");
    return { from, to, n: e.n, tip: e.n + " links: " + [...e.types].sort((a, b) => b[1] - a[1]).slice(0, 3).map(([t, c]) => c + " " + t).join(", ") };
  });
}
export const kidsOf = (g: KG, id: string, f: Filters) =>
  (g.children.get(id) ?? []).filter((c) => c !== id && passes(g.nodes.get(c)!, f));

// where `id` sits: path of ids from a top-level node down to id, following the first parent each time
export function pathTo(g: KG, id: string, f: Filters): string[] {
  const path = [id], seen = new Set([id]);
  let c = g.nodes.get(id);
  while (c && c.level > 1 && c.kind !== "project") {
    const p = (g.parents.get(c.id) ?? []).find((x) => !seen.has(x) && passes(g.nodes.get(x)!, { ...f, tech: true }));
    if (!p) break;
    path.unshift(p); seen.add(p); c = g.nodes.get(p);
  }
  // the area it belongs to comes first, so "Overview > Topics (wiki) > ..." works as a breadcrumb
  const top = g.nodes.get(path[0]), ar = top && top.kind !== "project" && top.kind !== "area" ? areaOfKind(top.kind) : null;
  if (ar && g.nodes.has(ar)) path.unshift(ar);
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
export function computeView(g: KG, at: string | null, f: Filters, grp: string, page: number, sel: string | null, centre: "a" | "b" = "a"): View {
  const parent = new Map<string, string | null>(), nodes: VNode[] = [];
  const add = (id: string, hub: string | null) => {
    const n = g.nodes.get(id)!;
    const area = n.kind === "area";
    nodes.push({ id, title: n.title, kind: area ? n.rep ?? "topic" : n.kind, level: n.level, kids: area ? areaCount(g, id, f) : kidsOf(g, id, f).length, area, summary: area ? n.summary : undefined });
    parent.set(id, hub);
  };
  let list: string[], crumbs: string[] = [], childCount = 0, edges: VEdge[] = [], rest: { kind: string; count: number }[] = [];
  if (!at || !g.nodes.has(at)) {
    list = rootsOf(g, f); childCount = list.length; at = null;
    list.forEach((id) => add(id, null));
    edges = overviewEdges(g, list);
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
    else if (g.nodes.get(at)!.kind === "project" && all.some((i) => CENTRE_KINDS.includes(g.nodes.get(i)!.kind))) {
      // the goal and the projects come first even when the graph does not hang them under this project
      const pinned = [...g.nodes.values()].filter((n) => (n.kind === "goal" || (n.kind === "project" && n.id !== at)) && passes(n, f))
        .sort((a, b) => kindRank(a.kind) - kindRank(b.kind) || a.title.localeCompare(b.title)).map((n) => n.id);
      pick.push(...pinned.slice(0, LIMIT - 4));
      for (const k of CENTRE_KINDS) for (const i of all.filter((x) => g.nodes.get(x)!.kind === k).slice(0, 4)) if (pick.length < LIMIT && !pick.includes(i)) pick.push(i);
      const left = new Map<string, number>();
      for (const i of all) if (!pick.includes(i)) { const k = g.nodes.get(i)!.kind; left.set(k, (left.get(k) ?? 0) + 1); }
      const kinds = [...left].sort((a, b) => kindRank(a[0]) - kindRank(b[0]));
      rest = kinds.map(([kind, count]) => ({ kind, count }));
      if (centre === "a") kinds.forEach(([k, n]) => chips.set(k, n));
    } else {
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
  return { at, nodes, ids: nodes.map((n) => n.id), parent, crumbs, up: crumbs.length > 1 ? crumbs[crumbs.length - 2] : null, childCount, shown: nodes.length, grp, page, edges, rest };
}
