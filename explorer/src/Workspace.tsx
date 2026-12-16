import { useEffect, useMemo, useRef, useState } from "preact/hooks";
import type { ComponentChildren } from "preact";
import { go, href } from "./router";
import { Mark, inLens, isHub, isWritten, lensOf, slugOf, toRec } from "./common";
import type { G, N } from "./common";
import { ForceGraph } from "./ForceGraph";
import type { FLink, FNode, FSettings } from "./ForceGraph";
import { useDark } from "./theme";
import { textMatch } from "./Rich";

// The workspace (docs/DESIGN-2026-12-12-WORKSPACE.md, D-041): a record is a note between a navigator and its local graph with its links, the
// way Obsidian shows a note. Wide screens show three panes; a phone shows one at a time, the note first. The graph view is the whole graph with
// filters. Nothing here names a record, a kind, an area or a project: the trees, the first filter and the Farsi words come from
// `workspace:` in site/map/views.yml; kinds, link words and colours of kinds come from the graph file.
export interface WsCfg {
  navigator?: { id: string; title: string; title_fa?: string; type: "groups" | "linked" | "tree"; parents?: string; field?: string; where?: string; kinds?: string[]; link?: string; lens?: string }[];
  graph?: { kinds?: string[]; color?: string; hidden_links?: string[]; local_limit?: number; category_colors?: Record<string, { light: string; dark: string }> };
  words_fa?: Record<string, string>;
}
const cfgOf = (g: G): WsCfg => (g as unknown as { workspace?: WsCfg }).workspace ?? {};
export const isFa = () => new URLSearchParams(location.search).get("lang") === "fa";
export const useW = (g: G) => { const fa = isFa(), w = cfgOf(g).words_fa ?? {}; return (k: string, d: string) => (fa ? w[k] ?? d : d); };
const to = (n: N) => toRec(n, [], "");
const openRec = (g: G) => (id: string, tab: boolean) => { const n = g.by.get(id); if (!n) return; const h = to(n); if (tab) window.open(location.pathname + location.search + h, "_blank", "noopener"); else location.hash = h.slice(1); };

function useMedia(q: string): boolean {
  const [w, setW] = useState(() => window.matchMedia(q).matches);
  useEffect(() => { const m = window.matchMedia(q), f = () => setW(m.matches); m.addEventListener("change", f); return () => m.removeEventListener("change", f); }, [q]);
  return w;
}
function useStored(key: string, d: string): [string, (v: string) => void] {
  const [v, setV] = useState(() => { try { return sessionStorage.getItem(key) ?? d; } catch { return d; } });
  return [v, (x) => { setV(x); try { sessionStorage.setItem(key, x); } catch { /* no storage */ } }];
}

// ---- links of a record, read from both ends. A topic and its written text are one note, so their links are one list. ----
export interface Lk { n: N; type: string; out: boolean; label: string; tone: string }
const selfIds = (n: N) => [n.id, ...(n.content ? [n.content] : [])];
export function linksOf(g: G, n: N): Lk[] {
  const hidden = new Set(cfgOf(g).graph?.hidden_links ?? []), me = selfIds(n), seen = new Set<string>(), out: Lk[] = [];
  for (const id of me) for (const x of g.adj.get(id) ?? []) {
    const m = g.by.get(x.id), k = x.id + "|" + x.type + "|" + x.out;
    if (!m || hidden.has(x.type) || me.includes(x.id) || seen.has(k)) continue;
    seen.add(k);
    const r = g.rel.get(x.type) ?? { ...g.any_link, type: x.type };
    out.push({ n: m, type: x.type, out: x.out, label: x.out ? r.out : r.in, tone: r.tone });
  }
  return out.sort((a, b) => (g.relOrder.get(a.type) ?? 99) - (g.relOrder.get(b.type) ?? 99) || a.n.title.localeCompare(b.n.title));
}

// ---- colours. A kind has its own hue in the data. A category (an area of site/map/areas.yml) has its colour in `workspace.graph.category_colors`, chosen and checked for
// colour-blind readers; it keeps its colour under every filter. Colour is never alone: the legend, the filter, the card and the lists all carry the category's name. ----
const NONE_LIGHT = "#8a93a3", NONE_DARK = "#737c8c";
const kindColor = (g: G, kind: string, dark: boolean) => "hsl(" + (g.kind.get(kind)?.hue ?? 210) + " " + (dark ? "45% 58%" : "48% 40%") + ")";
export function useColors(g: G) {
  const dark = useDark();
  return useMemo(() => {
    const areas = g.nodes.filter((n) => n.kind === "area").map((n) => slugOf(n.id));          // "area" is the field every record carries, not a record's name
    const pal = cfgOf(g).graph?.category_colors ?? {};     // one colour per category, from site/map/views.yml (validated there)
    const area = (a?: string) => { const c = a ? pal[a] : undefined; return c ? (dark ? c.dark : c.light) : dark ? NONE_DARK : NONE_LIGHT; };
    return { areas, area, kind: (k: string) => kindColor(g, k, dark) };
  }, [g, dark]);
}
// the category of a record: its area, or itself when it is the area
const catOf = (n: N): string | undefined => (n.kind === "area" ? slugOf(n.id) : n.area);
const useDegree = (g: G) => useMemo(() => { const d = new Map<string, number>(); for (const [a, , b] of g.edges) { d.set(a, (d.get(a) ?? 0) + 1); d.set(b, (d.get(b) ?? 0) + 1); } return d; }, [g]);
const fnode = (g: G, n: N, color: string, deg: number, centre = false): FNode =>
  ({ id: n.id, label: n.title, color, mark: g.kind.get(n.kind)?.mark, deg, centre, sub: (g.kind.get(n.kind)?.label ?? n.kind) + (n.stage ? " · " + (g.stage.get(n.stage) ?? n.stage) : "") + (catOf(n) && g.by.get("area/" + catOf(n)) ? " · " + g.by.get("area/" + catOf(n))!.title : ""), text: n.sentence });
function edgesAmong(g: G, ids: Set<string>, alias: Map<string, string> = new Map()): FLink[] {
  const hidden = new Set(cfgOf(g).graph?.hidden_links ?? []), seen = new Set<string>(), out: FLink[] = [];
  for (const [a0, t, b0] of g.edges) {
    const a = alias.get(a0) ?? a0, b = alias.get(b0) ?? b0;
    if (hidden.has(t) || a === b || !ids.has(a) || !ids.has(b)) continue;
    const k = a < b ? a + "|" + b : b + "|" + a;
    if (seen.has(k)) continue;
    seen.add(k); out.push({ s: a, t: b, label: g.rel.get(t)?.out ?? g.any_link.out });
  }
  return out;
}
const gwords = (W: (k: string, d: string) => string) => ({ open: W("open", "Open"), close: W("close", "Close"), zoomIn: "Zoom in", zoomOut: "Zoom out", fit: "Fit to the frame", hint: W("none", "Nothing is linked to this yet.") });

// ---- the local graph: the open note, what it is linked to, and (at two steps) what those are linked to. Places (areas, kinds of user) are drawn but not walked through. ----
function LocalGraph({ g, n, depth, setDepth }: { g: G; n: N; depth: number; setDepth: (d: number) => void }) {
  const W = useW(g), col = useColors(g), deg = useDegree(g), limit = cfgOf(g).graph?.local_limit ?? 60;
  const { nodes, links, left } = useMemo(() => {
    const ids = new Set<string>([n.id]), alias = new Map<string, string>(n.content ? [[n.content, n.id]] : []);
    const first = linksOf(g, n).map((x) => x.n);
    first.forEach((m) => ids.add(m.id));
    let left = 0;
    if (depth > 1) for (const m of first) {
      if (isHub(g, m.kind)) continue;
      for (const x of linksOf(g, m)) { if (ids.has(x.n.id) || alias.has(x.n.id)) continue; if (ids.size >= limit) { left++; continue; } ids.add(x.n.id); }
    }
    const paint = (m: N) => (cfgOf(g).graph?.color === "kind" ? col.kind(m.kind) : col.area(catOf(m)));
    return { nodes: [...ids].map((id) => fnode(g, g.by.get(id)!, paint(g.by.get(id)!), deg.get(id) ?? 0, id === n.id)), links: edgesAmong(g, ids, alias), left };
  }, [g, n, depth, col]);
  const settings = useMemo<FSettings>(() => ({ repel: nodes.length > 30 ? 380 : 520, dist: nodes.length > 30 ? 80 : 95, fade: 0 }), [nodes.length > 30]);
  const kinds = [...new Set(nodes.map((x) => g.by.get(x.id)!.kind))];
  const cats = cfgOf(g).graph?.color === "kind" ? [] : [...new Set(nodes.map((x) => catOf(g.by.get(x.id)!) ?? ""))].sort((a, b) => (col.areas.indexOf(a) + 99) % 99 - (col.areas.indexOf(b) + 99) % 99);
  return (
    <section class="ws-sec lg" aria-labelledby="ws-lg">
      <div class="ws-h">
        <h2 id="ws-lg">{W("local_graph", "Local graph")}</h2>
        <span class="sg" role="group" aria-label={W("depth", "Depth")}><span class="sgl">{W("depth", "Depth")}</span>
          {[1, 2].map((d) => <button type="button" aria-pressed={depth === d} onClick={() => setDepth(d)}>{d}</button>)}</span>
      </div>
      <ForceGraph key={n.id} nodes={nodes} links={links} settings={settings} big onOpen={openRec(g)} words={gwords(W)}
        label={"A picture of " + n.title + " and the records linked to it. The same links are listed under Linked here and Outgoing links."} />
      {cats.length > 0 && <p class="legend small" aria-label={W("categories", "Categories")}>{cats.map((a) => <span><i class="dot" style={{ background: col.area(a || undefined) }} />{a ? g.by.get("area/" + a)?.title ?? a : W("no_category", "No category")}</span>)}</p>}
      <p class="legend small" aria-hidden="true">{kinds.map((k) => <span><Mark g={g} kind={k} />{g.kind.get(k)?.label ?? k}</span>)}</p>
      {left > 0 && <p class="muted small">Two steps reach further than this picture shows.</p>}
      <p class="small"><a href={href("/graph", { focus: n.id, depth: String(depth) })}>{W("open_graph", "Open in graph view")}</a></p>
    </section>
  );
}

// ---- Linked here and Outgoing links: the words of each link type as headings ----
function LinkGroup({ g, title, rows }: { g: G; title: string; rows: Lk[] }) {
  const [all, setAll] = useState(false);
  return (
    <div class={"lgrp tone-" + (rows[0]?.tone ?? "related")}>
      <h3>{title}</h3>
      <ul>{(all ? rows : rows.slice(0, 8)).map((x) => <li><a href={to(x.n)}><Mark g={g} kind={x.n.kind} /><span>{x.n.title}</span></a></li>)}</ul>
      {rows.length > 8 && !all && <button type="button" class="linkb" onClick={() => setAll(true)}>Show all</button>}
    </div>
  );
}
function LinkList({ g, id, title, rows, none }: { g: G; id: string; title: string; rows: Lk[]; none: string }) {
  const by = new Map<string, Lk[]>();
  for (const x of rows) (by.get(x.label) ?? by.set(x.label, []).get(x.label)!).push(x);
  return (
    <section class="ws-sec" aria-labelledby={id}>
      <div class="ws-h"><h2 id={id}>{title}</h2></div>
      {!rows.length && <p class="muted small">{none}</p>}
      {[...by].map(([label, rs]) => <LinkGroup key={label} g={g} title={label} rows={rs} />)}
    </section>
  );
}
function LinksPane({ g, n }: { g: G; n: N }) {
  const W = useW(g), all = useMemo(() => linksOf(g, n), [g, n]);
  return (
    <>
      <LinkList key={n.id + "in"} g={g} id="ws-in" title={W("linked_here", "Linked here")} rows={all.filter((x) => !x.out)} none={W("none", "Nothing links here yet.")} />
      <LinkList key={n.id + "out"} g={g} id="ws-out" title={W("outgoing", "Outgoing links")} rows={all.filter((x) => x.out)} none={W("none", "This links to nothing yet.")} />
    </>
  );
}

// ---- the category filter (R11): the five categories of site/map/areas.yml, each with its colour, its name and its count. One at a time; "All" clears it.
// The same control filters the navigator and the graph view; the name is always written, the colour is the second signal. ----
function CategoryFilter({ g, value, onChange, kinds, id, only }: { g: G; value: string; onChange: (v: string) => void; kinds?: string[]; id: string; only?: Set<string> }) {
  const W = useW(g), col = useColors(g), areas = g.nodes.filter((n) => n.kind === "area");
  const count = (a: string) => g.nodes.filter((n) => n.kind !== "area" && n.area === a && (!kinds || kinds.includes(n.kind)) && (!only || only.has(n.id))).length;
  return (
    <div class="catf" role="group" aria-labelledby={id}>
      <span id={id} class="catl">{W("categories", "Categories")}</span>
      <div class="catb">
        <button type="button" aria-pressed={!value} onClick={() => onChange("")}><span>{W("all_categories", "All categories")}</span></button>
        {areas.map((a) => { const k = slugOf(a.id); return <button type="button" aria-pressed={value === k} title={a.sentence} onClick={() => onChange(value === k ? "" : k)}><i class="dot" style={{ background: col.area(k) }} /><span>{a.title}</span><b>{count(k)}</b></button>; })}
      </div>
    </div>
  );
}

// ---- the navigator: trees read from the data, with a search over every title and tag ----
interface TNode { id: string; n?: N; label: string; muted?: boolean; kids?: () => TNode[] }
function useTrees(g: G): TNode[] {
  return useMemo(() => {
    const fa = isFa(), byTitle = (a: N, b: N) => a.title.localeCompare(b.title);
    const leaf = (n: N): TNode => ({ id: n.id, n, label: n.title });
    return (cfgOf(g).navigator ?? []).map((sec): TNode => {
      let kids: () => TNode[] = () => [];
      if (sec.type === "groups") {
        const ks = sec.kinds ?? [], field = sec.field ?? "";
        kids = () => g.nodes.filter((p) => p.kind === sec.parents).map((p) => {
          const inside = g.nodes.filter((x) => ks.includes(x.kind) && (x as unknown as Record<string, unknown>)[field] === slugOf(p.id)).sort((a, b) => ks.indexOf(a.kind) - ks.indexOf(b.kind) || byTitle(a, b));
          return { id: p.id, n: p, label: p.title, kids: inside.length ? () => inside.map(leaf) : undefined, muted: !inside.length };
        }).filter((t) => !t.muted);
      } else if (sec.type === "linked") {
        kids = () => g.nodes.filter((p) => p.kind === sec.parents && (p as unknown as Record<string, unknown>)[sec.where ?? ""]).map((p) => {
          const inside = linksOf(g, p).map((x) => x.n).filter((x, i, a) => !isHub(g, x.kind) && a.indexOf(x) === i);
          return { id: p.id, n: p, label: String((p as unknown as Record<string, unknown>)[sec.where!]) + ": " + p.title, kids: inside.length ? () => inside.map(leaf) : undefined };
        });
      } else {
        const ks = sec.kinds ?? [], kid = new Map<string, N[]>(), up = new Set<string>(), lens = sec.lens ? g.lenses?.find((l) => l.id === sec.lens) : undefined;
        const body = new Set(g.nodes.filter((x) => x.content).map((x) => x.content!));
        for (const [a, t, b] of g.edges) {
          const na = g.by.get(a), nb = g.by.get(b);
          if (t !== sec.link || !na || !nb || !ks.includes(na.kind) || !ks.includes(nb.kind) || body.has(a) || !inLens(lens, na) || !inLens(lens, nb)) continue;
          (kid.get(b) ?? kid.set(b, []).get(b)!).push(na); up.add(a);
        }
        const memo = new Map<string, boolean>();
        const has = (id: string, seen: Set<string>): boolean => {
          if (!lens) return true;
          if (memo.has(id)) return memo.get(id)!;
          if (seen.has(id)) return false;
          seen.add(id);
          const x = g.by.get(id), r = (!!x && isWritten(g, x)) || (kid.get(id) ?? []).some((k) => has(k.id, seen));
          memo.set(id, r); return r;
        };
        const order = (a: N, b: N) => Number(has(b.id, new Set())) - Number(has(a.id, new Set())) || byTitle(a, b);
        const node = (x: N, seen: Set<string>): TNode => {
          const ch = seen.has(x.id) ? [] : (kid.get(x.id) ?? []).filter((c, i, a) => a.indexOf(c) === i).sort(order), s2 = new Set(seen).add(x.id);
          return { id: x.id, n: x, label: x.title, muted: !has(x.id, new Set()), kids: ch.length ? () => ch.map((c) => node(c, s2)) : undefined };
        };
        kids = () => g.nodes.filter((x) => x.kind === ks[0] && inLens(lens, x) && !up.has(x.id)).sort(order).map((x) => node(x, new Set()));
      }
      return { id: "~" + sec.id, label: fa ? sec.title_fa ?? sec.title : sec.title, kids };
    });
  }, [g]);
}
// the first way down a tree to a record, as the keys of the rows to open
function pathTo(t: TNode, id: string, key: string, seen: Set<string>, depth = 0): string[] | null {
  const k = key + "/" + t.id;
  if (t.n?.id === id) return [];
  if (!t.kids || depth > 9 || seen.has(k)) return null;
  seen.add(k);
  for (const c of t.kids()) { const p = pathTo(c, id, k, seen, depth + 1); if (p) return [k, ...p]; }
  return null;
}

function Navigator({ g, cur, only }: { g: G; cur?: N; only?: string }) {
  const W = useW(g), all = useTrees(g), trees = only ? all.filter((t) => t.id === only) : all;   // `only`: one tree (the Knowledge and Ideas screens show their own)
  const [open, setOpen] = useState<Set<string>>(() => new Set(trees.map((t) => "/" + t.id)));
  const [focus, setFocus] = useState(""), [q, setQ] = useState("");
  const [cat, setCat] = useStored("osos.ws.cat", "");
  const col = useColors(g);
  const box = useRef<HTMLUListElement>(null);
  // a row stays when it is in the category, or when something below it is
  const keep = (t: TNode, d = 0): boolean => !cat || (t.n ? catOf(t.n) === cat : false) || (d < 7 && !!t.kids && t.kids().some((c) => keep(c, d + 1)));
  const kidsOf = (t: TNode) => (t.kids ? t.kids().filter((c) => keep(c)) : []);
  useEffect(() => {                                   // show where the open note sits: open the rows above it
    if (!cur) return;
    const ids = selfIds(cur);
    for (const t of trees) for (const id of ids) {
      const p = pathTo(t, id, "", new Set());
      if (p) { setOpen((o) => new Set([...o, ...p])); setTimeout(() => { const el = box.current?.querySelector<HTMLElement>("[aria-current=page]"), sc = box.current?.closest(".ws-nav"); if (el && sc) { const r = el.getBoundingClientRect(), b = sc.getBoundingClientRect(); if (r.top < b.top + 40 || r.bottom > b.bottom - 10) sc.scrollTop += r.top - b.top - b.height / 3; } }, 30); return; }
    }
  }, [cur?.id, trees]);
  const flip = (key: string, on?: boolean) => setOpen((o) => { const s = new Set(o), v = on ?? !s.has(key); if (v) s.add(key); else s.delete(key); return s; });
  const onKey = (e: KeyboardEvent) => {
    const el = (e.target as HTMLElement).closest("[data-ft]") as HTMLElement | null;
    if (!el || !box.current) return;
    const li = el.closest("li[role=treeitem]") as HTMLElement, key = li.dataset.key!, rtl = getComputedStyle(li).direction === "rtl";
    const all = [...box.current.querySelectorAll<HTMLElement>("[data-ft]")], i = all.indexOf(el);
    const go_ = (x?: HTMLElement | null) => { if (x) { setFocus(x.dataset.ft!); x.focus(); e.preventDefault(); } };
    const can = li.getAttribute("aria-expanded") !== null, isOpen = li.getAttribute("aria-expanded") === "true";
    const fwd = rtl ? "ArrowLeft" : "ArrowRight", back = rtl ? "ArrowRight" : "ArrowLeft";
    if (e.key === "ArrowDown") go_(all[i + 1]); else if (e.key === "ArrowUp") go_(all[i - 1]);
    else if (e.key === "Home") go_(all[0]); else if (e.key === "End") go_(all[all.length - 1]);
    else if (e.key === fwd) { if (can && !isOpen) { flip(key, true); e.preventDefault(); } else if (isOpen) go_(li.querySelector<HTMLElement>("ul [data-ft]")); }
    else if (e.key === back) { if (isOpen) { flip(key, false); e.preventDefault(); } else go_(li.parentElement?.closest("li[role=treeitem]")?.querySelector<HTMLElement>("[data-ft]")); }
    else if ((e.key === " " || e.key === "Enter") && can && el.tagName !== "A") { flip(key); e.preventDefault(); }
  };
  const curIds = cur ? selfIds(cur) : [];
  const first = "/" + (trees[0]?.id ?? "");
  const item = (t: TNode, path: string, level: number): ComponentChildren => {
    const key = path + "/" + t.id, isOpen = open.has(key), tab = focus === key || (!focus && key === first) ? 0 : -1;
    const sub = cat && t.kids ? kidsOf(t) : null;
    const lens = t.n ? lensOf(g, t.n.kind) : undefined, written = !!t.n && !!lens && isWritten(g, t.n);
    return (
      <li role="treeitem" aria-level={level} aria-expanded={t.kids && (!sub || sub.length) ? isOpen : undefined} data-key={key} class={"titem" + (t.muted || (sub && !sub.length) ? " unw" : "") + (level === 1 ? " tsec" : "")}>
        <div class="trow">
          {t.kids && (!sub || sub.length) ? <button type="button" class="ttog" tabIndex={-1} aria-hidden="true" onClick={() => flip(key)}>{isOpen ? "▾" : "▸"}</button> : <span class="ttog" aria-hidden="true" />}
          {t.n ? <a href={to(t.n)} data-ft={key} tabIndex={tab} aria-current={curIds.includes(t.n.id) ? "page" : undefined} onFocus={() => setFocus(key)}>
              {t.n.kind === "area" ? <i class="dot" style={{ background: col.area(slugOf(t.n.id)) }} aria-hidden="true" /> : <Mark g={g} kind={written ? lens!.written_when.kind : t.n.kind} dashed={!!lens && t.muted} />}<span>{t.label}</span></a>
            : <button type="button" class="tsecb" data-ft={key} tabIndex={tab} onFocus={() => setFocus(key)} onClick={() => flip(key)}>{t.label}</button>}
        </div>
        {isOpen && t.kids && <ul role="group">{(sub ?? t.kids()).map((c) => item(c, key, level + 1))}</ul>}
      </li>
    );
  };
  const ql = q.trim().toLowerCase();
  const found = ql.length > 1 ? g.nodes.filter((x) => (!cat || catOf(x) === cat) && textMatch(x, ql)).sort((a, b) => Number(b.title.toLowerCase().startsWith(ql)) - Number(a.title.toLowerCase().startsWith(ql)) || a.title.localeCompare(b.title)).slice(0, 40) : null;
  return (
    <nav class="navg" aria-label={W("navigator", "Navigator")}>
      <label class="navq"><span class="vh">{W("search", "Search")}</span><input type="search" value={q} placeholder={W("search", "Search") + "…"} onInput={(e) => setQ((e.target as HTMLInputElement).value)} /></label>
      {only !== "knowledge" && <CategoryFilter g={g} value={cat} onChange={setCat} id="nav-cat" kinds={cfgOf(g).navigator?.find((x) => x.type === "groups")?.kinds} />}
      {found ? (
        <ul class="navfound">{found.map((x) => <li><a href={to(x)}><Mark g={g} kind={x.kind} /><span>{x.title}</span></a></li>)}{!found.length && <li class="muted small">Nothing with that name or tag.</li>}</ul>
      ) : (
        <ul role="tree" aria-label={W("navigator", "Navigator")} class="ntree" ref={box} onKeyDown={onKey as unknown as (e: Event) => void}>{trees.map((t) => item(t, "", 1))}</ul>
      )}
    </nav>
  );
}

// ---- the quick switcher: Ctrl or Cmd with K, type some letters of a title, Enter ----
const RECENT = "osos.ws.recent";
const recent = (): string[] => { try { return JSON.parse(sessionStorage.getItem(RECENT) || "[]"); } catch { return []; } };
export function remember(id: string) { try { sessionStorage.setItem(RECENT, JSON.stringify([id, ...recent().filter((x) => x !== id)].slice(0, 8))); } catch { /* no storage */ } }
function score(title: string, q: string): number {
  const t = title.toLowerCase(), at = t.indexOf(q);
  if (at >= 0) return 1000 - at - t.length / 100;
  let i = 0, gaps = 0, last = -1;
  for (let j = 0; j < t.length && i < q.length; j++) if (t[j] === q[i]) { if (last >= 0) gaps += j - last - 1; last = j; i++; }
  return i === q.length ? 500 - gaps - t.length / 100 : -1;
}
function Switcher({ g, close }: { g: G; close: () => void }) {
  const W = useW(g);
  const [q, setQ] = useState(""), [at, setAt] = useState(0);
  const input = useRef<HTMLInputElement>(null), was = useRef(document.activeElement as HTMLElement | null);
  useEffect(() => { input.current?.focus(); return () => was.current?.focus?.(); }, []);
  const ql = q.trim().toLowerCase();
  const rows = useMemo(() => (ql ? g.nodes.map((n) => ({ n, s: Math.max(score(n.title, ql.replace(/^#/, "")), textMatch(n, ql) ? 400 : -1) })).filter((x) => x.s > 0).sort((a, b) => b.s - a.s).slice(0, 12).map((x) => x.n)
    : recent().map((id) => g.by.get(id)).filter(Boolean) as N[]), [ql]);
  useEffect(() => setAt(0), [ql]);
  const pick = (n: N | undefined, tab: boolean) => { if (!n) return; if (tab) window.open(location.pathname + location.search + to(n), "_blank", "noopener"); else location.hash = to(n).slice(1); close(); };
  const key = (e: KeyboardEvent) => {
    if (e.key === "ArrowDown") { setAt((i) => Math.min(rows.length - 1, i + 1)); e.preventDefault(); }
    else if (e.key === "ArrowUp") { setAt((i) => Math.max(0, i - 1)); e.preventDefault(); }
    else if (e.key === "Enter") { pick(rows[at], e.ctrlKey || e.metaKey); e.preventDefault(); }
    else if (e.key === "Escape") { close(); e.preventDefault(); }
    else if (e.key === "Tab") e.preventDefault();          // the box is the only stop while it is open
  };
  return (
    <div class="sw-back" onClick={(e) => { if (e.target === e.currentTarget) close(); }}>
      <div class="sw" role="dialog" aria-modal="true" aria-label={W("find", "Find a note")}>
        <input ref={input} type="text" role="combobox" aria-expanded="true" aria-controls="sw-list" aria-activedescendant={rows[at] ? "sw-" + at : undefined} aria-label={W("find", "Find a note")}
          placeholder={W("find", "Find a note") + "…"} value={q} onInput={(e) => setQ((e.target as HTMLInputElement).value)} onKeyDown={key as unknown as (e: Event) => void} />
        <ul id="sw-list" role="listbox" aria-label={ql ? "Matches" : "Opened before"}>
          {rows.map((n, i) => <li id={"sw-" + i} role="option" aria-selected={i === at} onMouseEnter={() => setAt(i)} onClick={(e) => pick(n, e.ctrlKey || e.metaKey)}><Mark g={g} kind={n.kind} /><span class="swt">{n.title}</span><span class="swk">{g.kind.get(n.kind)?.label}</span></li>)}
          {!rows.length && <li class="muted small swn">{ql ? "Nothing with those letters." : "Type some letters of a title."}</li>}
        </ul>
        <p class="swh muted small"><kbd>↑</kbd><kbd>↓</kbd> choose · <kbd>Enter</kbd> open · <kbd>Ctrl</kbd>+<kbd>Enter</kbd> new tab · <kbd>Esc</kbd> close</p>
      </div>
    </div>
  );
}

// ---- the bar of the workspace: back and forward (the browser's own history), the quick switcher, the two views, the side panes ----
function Bar({ g, at, onFind, panes }: { g: G; at: "note" | "graph"; onFind: () => void; panes?: { left: boolean; right: boolean; setLeft: (b: boolean) => void; setRight: (b: boolean) => void } }) {
  const W = useW(g), fa = isFa(), mac = /Mac|iPhone|iPad/.test(navigator.platform);
  return (
    <div class="ws-bar" role="toolbar" aria-label="Workspace">
      <button type="button" class="ib" aria-label={W("back", "Back")} title={W("back", "Back")} onClick={() => history.back()}>{fa ? "→" : "←"}</button>
      <button type="button" class="ib" aria-label={W("forward", "Forward")} title={W("forward", "Forward")} onClick={() => history.forward()}>{fa ? "←" : "→"}</button>
      <button type="button" class="find" onClick={onFind}><span>{W("find", "Find a note")}</span><kbd>{mac ? "⌘K" : "Ctrl K"}</kbd></button>
      <span class="grow" />
      <a class={"vt" + (at === "note" ? " on" : "")} href={href("/knowledge")} aria-current={at === "note" ? "page" : undefined}>{W("note", "Notes")}</a>
      <a class={"vt" + (at === "graph" ? " on" : "")} href={href("/graph")} aria-current={at === "graph" ? "page" : undefined}>{W("graph_view", "Graph view")}</a>
      {panes && <>
        <button type="button" class="ib" aria-pressed={panes.left} aria-label={W("navigator", "Navigator")} title={W("navigator", "Navigator")} onClick={() => panes.setLeft(!panes.left)}>◧</button>
        <button type="button" class="ib" aria-pressed={panes.right} aria-label={W("links", "Links") + ", " + W("graph", "Graph")} title={W("links", "Links")} onClick={() => panes.setRight(!panes.right)}>◨</button>
      </>}
    </div>
  );
}
function useSwitcher(): [boolean, (b: boolean) => void] {
  const [on, setOn] = useState(false);
  useEffect(() => {
    const f = (e: KeyboardEvent) => { if ((e.ctrlKey || e.metaKey) && !e.altKey && e.key.toLowerCase() === "k") { e.preventDefault(); setOn(true); } };
    document.addEventListener("keydown", f); return () => document.removeEventListener("keydown", f);
  }, []);
  return [on, setOn];
}
// the height of the site's own bar, so the side panes can stay in view under it
function useTop(ref: { current: HTMLElement | null }) {
  useEffect(() => {
    const set = () => { const b = document.getElementById("osos-bar"); ref.current?.style.setProperty("--ws-top", (b && getComputedStyle(b).position === "sticky" ? b.offsetHeight : 0) + "px"); };
    set(); const t = setTimeout(set, 400); window.addEventListener("resize", set);
    return () => { clearTimeout(t); window.removeEventListener("resize", set); };
  }, []);
}

// a picture of one lens (the knowledge) for the pane beside the outline
function LensMap({ g, kinds }: { g: G; kinds: string[] }) {
  const W = useW(g), col = useColors(g), deg = useDegree(g), lens = lensOf(g, kinds[0]);
  const lw = (k: string) => (isFa() ? lens?.outline_fa?.[k] : undefined) ?? lens?.outline?.[k] ?? k;
  const { nodes, links } = useMemo(() => {
    const body = new Set(g.nodes.filter((x) => x.content).map((x) => x.content!)), alias = new Map(g.nodes.filter((x) => x.content).map((x) => [x.content!, x.id] as [string, string]));
    const ns = g.nodes.filter((x) => kinds.includes(x.kind) && inLens(lens, x) && !body.has(x.id)), ids = new Set(ns.map((x) => x.id));
    return { nodes: ns.map((x) => fnode(g, x, lens ? (isWritten(g, x) ? col.kind(lens.written_when.kind) : col.area(undefined)) : col.area(x.area), deg.get(x.id) ?? 0)), links: edgesAmong(g, ids, alias) };
  }, [g, col]);
  const settings = useMemo<FSettings>(() => ({ repel: 110, dist: 36, fade: 0.9 }), []);
  return (
    <section class="ws-sec lg tall" aria-labelledby="ws-lm">
      <div class="ws-h"><h2 id="ws-lm">{W("graph", "Graph")}</h2></div>
      <ForceGraph nodes={nodes} links={links} settings={settings} onOpen={openRec(g)} words={gwords(W)} label="A picture of the subjects and how they branch. The outline lists the same subjects." />
      {lens && <p class="legend small" aria-hidden="true"><span><i class="dot" style={{ background: col.kind(lens?.written_when.kind ?? kinds[0]) }} />{lw("written")}</span><span><i class="dot" style={{ background: col.area(undefined) }} />{lw("not_written")}</span></p>}
      {!lens && <p class="legend small" aria-hidden="true">{col.areas.map((a) => <span><i class="dot" style={{ background: col.area(a) }} />{g.by.get("area/" + a)?.title ?? a}</span>)}</p>}
      <p class="small"><a href={href("/graph", { kinds: kinds.join(","), color: "kind" })}>{W("open_graph", "Open in graph view")}</a></p>
    </section>
  );
}

// ---- the workspace around a note (a record) or around the outline ----
export function Workspace({ g, n, lensKinds, only, children }: { g: G; n?: N; lensKinds?: string[]; only?: string; children: ComponentChildren }) {
  const W = useW(g), wide = useMedia("(min-width: 1100px)"), fa = isFa();
  const [tab, setTab] = useState("note");
  const [left, setLeft] = useStored("osos.ws.left", "1"), [right, setRight] = useStored("osos.ws.right", "1"), [depth, setDepth] = useStored("osos.ws.depth", "1");
  const [find, setFind] = useSwitcher();
  const root = useRef<HTMLDivElement>(null);
  useTop(root);
  useEffect(() => { setTab("note"); if (n) remember(n.id); }, [n?.id]);
  const tabs = [["note", n ? W("note", "Note") : "Outline"], ["graph", W("graph", "Graph")], ...(n ? [["links", W("links", "Links")]] : []), ["nav", W("navigator", "Navigator")]];
  const graph = n ? <LocalGraph g={g} n={n} depth={Number(depth)} setDepth={(d) => setDepth(String(d))} /> : <LensMap g={g} kinds={lensKinds ?? []} />;
  return (
    <div class={"ws" + (wide ? " ws3" : " ws1")} dir={fa ? "rtl" : undefined} ref={root}>
      <Bar g={g} at="note" onFind={() => setFind(true)} panes={wide ? { left: left === "1", right: right === "1", setLeft: (b) => setLeft(b ? "1" : "0"), setRight: (b) => setRight(b ? "1" : "0") } : undefined} />
      {wide ? (
        <div class={"ws-grid" + (left === "1" ? "" : " noleft") + (right === "1" ? "" : " noright")}>
          {left === "1" && <aside class="ws-nav ws-side"><Navigator g={g} cur={n} only={only} /></aside>}
          <article class="ws-note">{children}</article>
          {right === "1" && <aside class="ws-right ws-side" aria-label={W("links", "Links")}>{graph}{n && <LinksPane g={g} n={n} />}</aside>}
        </div>
      ) : (
        <>
          <div class="ws-tabs" role="tablist" aria-label="Panes">
            {tabs.map(([id, label]) => <button type="button" role="tab" id={"wt-" + id} aria-selected={tab === id} aria-controls={"wp-" + id} onClick={() => setTab(id)}>{label}</button>)}
          </div>
          <article class="ws-note" id="wp-note" role="tabpanel" aria-labelledby="wt-note" hidden={tab !== "note"}>{children}</article>
          {tab === "graph" && <div class="ws-pane" id="wp-graph" role="tabpanel" aria-labelledby="wt-graph">{graph}</div>}
          {tab === "links" && n && <div class="ws-pane" id="wp-links" role="tabpanel" aria-labelledby="wt-links"><LinksPane g={g} n={n} /></div>}
          {tab === "nav" && <div class="ws-pane ws-nav" id="wp-nav" role="tabpanel" aria-labelledby="wt-nav"><Navigator g={g} cur={n} only={only} /></div>}
        </>
      )}
      {find && <Switcher g={g} close={() => setFind(false)} />}
    </div>
  );
}

// ---- the graph view: the whole graph, opened on a small part of it. Every setting is in the address, so a picture can be linked to and Back works. ----
export function GraphView({ g, params }: { g: G; params: URLSearchParams }) {
  const W = useW(g), fa = isFa(), col = useColors(g), deg = useDegree(g), cfg = cfgOf(g).graph ?? {};
  const wide = useMedia("(min-width: 900px)");
  const [find, setFind] = useSwitcher();
  const root = useRef<HTMLDivElement>(null);
  useTop(root);
  const [spot, setSpot] = useState<string | null>(null), [pin, setPin] = useState<string | null>(null);
  const present = useMemo(() => g.kinds.filter((k) => g.nodes.some((n) => n.kind === k.id)), [g]);
  const focus = params.get("focus") && g.by.has(params.get("focus")!) ? params.get("focus")! : "";
  const kindsP = params.get("kinds");
  const kinds = useMemo(() => new Set(kindsP !== null ? kindsP.split(",").filter(Boolean) : focus ? present.map((k) => k.id) : cfg.kinds ?? present.map((k) => k.id)), [kindsP, focus, present]);
  const area = params.get("area") ?? "", project = params.get("project") ?? "", q = params.get("q") ?? "", orph = params.get("orph") === "1";
  const color = params.get("color") ?? cfg.color ?? "kind", depth = Math.min(3, Math.max(1, Number(params.get("depth")) || 1));
  const num = (k: string, d: number) => { const v = Number(params.get(k)); return v > 0 ? v : d; };
  const repel = num("rep", 140), dist = num("dist", 50), fade = num("fade", 1.3);
  const set = (p: Record<string, string | null>) => go("/graph", { ...Object.fromEntries(params), ...p }, true);
  const projects = useMemo(() => g.nodes.filter((n) => n.kind === "project").sort((a, b) => a.title.localeCompare(b.title)), [g]);

  const { nodes, links, shown } = useMemo(() => {
    let ns = g.nodes.filter((n) => kinds.has(n.kind));
    if (area) ns = ns.filter((n) => n.area === area || (n.kind === "area" && slugOf(n.id) === area));
    if (project) { const near = new Set((g.adj.get(project) ?? []).map((x) => x.id)); ns = ns.filter((n) => n.id === project || n.id.startsWith(project + "/") || near.has(n.id)); }
    if (focus) {
      const hidden = new Set(cfg.hidden_links ?? []), reach = new Set([focus]); let edge = [focus];
      for (let d = 0; d < depth; d++) { const next: string[] = []; for (const id of edge) { if (d > 0 && isHub(g, g.by.get(id)!.kind)) continue; for (const x of g.adj.get(id) ?? []) if (!hidden.has(x.type) && !reach.has(x.id)) { reach.add(x.id); next.push(x.id); } } edge = next; }
      ns = ns.filter((n) => reach.has(n.id));
      if (!ns.some((n) => n.id === focus)) ns.push(g.by.get(focus)!);
    }
    let ids = new Set(ns.map((n) => n.id));
    let ls = edgesAmong(g, ids);
    if (!orph) { const linked = new Set(ls.flatMap((l) => [l.s, l.t])); ns = ns.filter((n) => linked.has(n.id) || n.id === focus); ids = new Set(ns.map((n) => n.id)); ls = ls.filter((l) => ids.has(l.s) && ids.has(l.t)); }
    const local = new Map<string, number>(); for (const l of ls) { local.set(l.s, (local.get(l.s) ?? 0) + 1); local.set(l.t, (local.get(l.t) ?? 0) + 1); }
    return { nodes: ns.map((n) => fnode(g, n, color === "area" ? col.area(n.kind === "area" ? slugOf(n.id) : n.area) : col.kind(n.kind), local.get(n.id) ?? 0, n.id === focus)), links: ls, shown: ns };
  }, [g, kinds, area, project, focus, depth, orph, color, col, deg]);

  // the count beside a category is what ticking it will draw: only the ticked kinds, and (when orphans are hidden) only records that have a link to another drawn record
  const counted = useMemo(() => {
    const ticked = g.nodes.filter((n) => kinds.has(n.kind)), ids = new Set(ticked.map((n) => n.id));
    if (orph) return ids;
    const linked = new Set(edgesAmong(g, ids).flatMap((l) => [l.s, l.t]));
    return new Set(ticked.filter((n) => linked.has(n.id)).map((n) => n.id));
  }, [g, kinds, orph]);
  const groupOf = (n: N) => (color === "area" ? (n.kind === "area" ? slugOf(n.id) : n.area ?? "") : n.kind);
  const legend = useMemo(() => {
    const keys = [...new Set(shown.map(groupOf))];
    return color === "area" ? [...col.areas.filter((a) => keys.includes(a)).map((a) => ({ key: a, label: g.by.get("area/" + a)?.title ?? a, c: col.area(a) })), ...(keys.includes("") || keys.some((k) => !col.areas.includes(k)) ? [{ key: "", label: W("no_category", "No category"), c: col.area(undefined) }] : [])]
      : present.filter((k) => keys.includes(k.id)).map((k) => ({ key: k.id, label: k.plural, c: col.kind(k.id) }));
  }, [shown, color, col]);
  const ql = q.trim().toLowerCase(), lite = pin ?? spot;
  const lit = useMemo(() => (ql.length > 1 ? new Set(shown.filter((n) => textMatch(n, ql)).map((n) => n.id)) : lite !== null ? new Set(shown.filter((n) => (groupOf(n) || "") === lite || (lite === "" && color === "area" && !col.areas.includes(groupOf(n)))).map((n) => n.id)) : null), [ql, lite, shown, color]);
  const settings = useMemo<FSettings>(() => ({ repel, dist, fade }), [repel, dist, fade]);
  const flipKind = (k: string) => { const s = new Set(kinds); if (s.has(k)) s.delete(k); else s.add(k); set({ kinds: present.map((x) => x.id).filter((x) => s.has(x)).join(",") }); };
  const groups = useMemo(() => { const m = new Map<string, N[]>(); for (const n of shown) (m.get(n.kind) ?? m.set(n.kind, []).get(n.kind)!).push(n); return present.filter((k) => m.has(k.id)).map((k) => ({ k, ns: m.get(k.id)!.sort((a, b) => a.title.localeCompare(b.title)) })); }, [shown]);

  const controls = (
    <form class="gctl" onSubmit={(e) => e.preventDefault()}>
      <label class="gf"><span>{W("search", "Search")}</span><input type="search" value={q} placeholder={W("tag_search", "Title or #tag")} onInput={(e) => set({ q: (e.target as HTMLInputElement).value || null })} /></label>
      <CategoryFilter g={g} value={area} onChange={(v) => set({ area: v || null })} id="g-cat" kinds={[...kinds]} only={counted} />
      {ql.length > 1 && <p class="small muted" role="status">{lit?.size ? "Matches are ringed and named." : "Nothing in this picture matches."}</p>}
      {focus && <p class="small gfocus"><b>Around:</b> {g.by.get(focus)!.title} <span class="sg" role="group" aria-label={W("depth", "Depth")}><span class="sgl">{W("depth", "Depth")}</span>{[1, 2, 3].map((d) => <button type="button" aria-pressed={depth === d} onClick={() => set({ depth: String(d) })}>{d}</button>)}</span> <button type="button" class="linkb" onClick={() => set({ focus: null, depth: null, kinds: null })}>Show the whole graph</button></p>}
      <fieldset><legend>{W("kinds", "Kinds")}</legend>
        <div class="gkinds">{present.map((k) => <label><input type="checkbox" checked={kinds.has(k.id)} onChange={() => flipKind(k.id)} /><Mark g={g} kind={k.id} />{k.plural}</label>)}</div>
        <p class="small"><button type="button" class="linkb" onClick={() => set({ kinds: present.map((k) => k.id).join(",") })}>{W("all", "All")}</button> · <button type="button" class="linkb" onClick={() => set({ kinds: null })}>{W("reset", "Reset")}</button></p>
      </fieldset>
      <label class="gf"><span>{W("project", "Project")}</span><select value={project} onChange={(e) => set({ project: (e.target as HTMLSelectElement).value || null })}><option value="">{W("all", "All")}</option>{projects.map((p) => <option value={p.id}>{p.title}</option>)}</select></label>
      <div class="gf"><span id="g-col">{W("color_by", "Colour by")}</span><span class="sg" role="group" aria-labelledby="g-col">
        <button type="button" aria-pressed={color === "area"} onClick={() => { setPin(null); set({ color: "area" }); }}>{W("category", "Category")}</button><button type="button" aria-pressed={color === "kind"} onClick={() => { setPin(null); set({ color: "kind" }); }}>{W("kind", "Kind")}</button></span></div>
      <label class="gchk"><input type="checkbox" checked={orph} onChange={() => set({ orph: orph ? null : "1" })} />{W("orphans", "Show orphans")}</label>
      <details class="gforces"><summary>{W("forces", "Display and forces")}</summary>
        <label class="gf"><span>{W("labels", "Show names")}</span><input type="range" min="0.3" max="3" step="0.1" dir="ltr" value={3.3 - fade} onInput={(e) => set({ fade: String(Math.round((3.3 - Number((e.target as HTMLInputElement).value)) * 10) / 10) })} /></label>
        <label class="gf"><span>{W("repel", "Repel force")}</span><input type="range" min="20" max="500" step="10" dir="ltr" value={repel} onChange={(e) => set({ rep: (e.target as HTMLInputElement).value })} /></label>
        <label class="gf"><span>{W("distance", "Link distance")}</span><input type="range" min="15" max="200" step="5" dir="ltr" value={dist} onChange={(e) => set({ dist: (e.target as HTMLInputElement).value })} /></label>
        <p class="small"><button type="button" class="linkb" onClick={() => set({ fade: null, rep: null, dist: null })}>{W("reset", "Reset")}</button></p>
      </details>
    </form>
  );
  return (
    <div class={"ws wsg" + (wide ? " wsg-wide" : "")} dir={fa ? "rtl" : undefined} ref={root}>
      <Bar g={g} at="graph" onFind={() => setFind(true)} />
      <h1 class="vh">{W("graph_view", "Graph view")}</h1>
      <div class="gv">
        {wide ? <aside class="gside" aria-label={W("filters", "Filters")}>{controls}</aside> : <details class="gfold"><summary>{W("filters", "Filters")}</summary>{controls}</details>}
        <div class="gmain">
          <ForceGraph nodes={nodes} links={links} lit={lit} settings={settings} onOpen={openRec(g)} words={{ ...gwords(W), hint: "Nothing passes these filters. Tick more kinds, or show orphans." }}
            label="A picture of the records that pass the filters and the links between them. The same records are listed below the picture." />
          <div class="glegend" role="group" aria-label={W("color_by", "Colour by") + " " + (color === "area" ? W("category", "Category") : W("kind", "Kind"))}>
            {legend.map((l) => <button type="button" aria-pressed={pin === l.key} onMouseEnter={() => setSpot(l.key)} onMouseLeave={() => setSpot(null)} onFocus={() => setSpot(l.key)} onBlur={() => setSpot(null)} onClick={() => setPin(pin === l.key ? null : l.key)}><i class="dot" style={{ background: l.c }} />{l.label}</button>)}
          </div>
        </div>
      </div>
      <details class="glist"><summary>{W("as_list", "The same as a list")}</summary>
        {groups.map(({ k, ns }) => <section><h2>{k.plural}</h2><ul>{ns.map((n) => <li><a href={to(n)}><Mark g={g} kind={n.kind} /><span>{n.title}</span></a></li>)}</ul></section>)}
        {!groups.length && <p class="muted small">Nothing passes these filters.</p>}
      </details>
      {find && <Switcher g={g} close={() => setFind(false)} />}
    </div>
  );
}
