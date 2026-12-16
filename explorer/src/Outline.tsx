import { useEffect, useMemo, useRef, useState } from "preact/hooks";
import { go, href } from "./router";
import { Mark, inLens, isWritten as writtenIn } from "./common";
import type { G, N } from "./common";

// K1: the knowledge as an outline you can see as a whole (docs/DESIGN-2026-12-12-CONNECTIONS.md section 5.2).
// Written topics first, as cards; then the hierarchy as a tree widget; branches with nothing written fold into one closed line per level.
// A subject with several parents appears under each of them. Nothing here names a topic, a kind or a project: the tree is the `branch` links of the graph,
// a topic is written when it carries `content` or is itself a piece of research.

const VIA = "t:";

interface Tree { kids: (id: string) => N[]; written: (id: string) => boolean; ups: (id: string) => string[] }
function useTree(g: G): Tree {
  const lens = g.lenses[0];
  const isWritten = (n: N) => writtenIn(g, n);
  return useMemo(() => {
    const kid = new Map<string, N[]>(), up = new Map<string, string[]>();
    for (const [a, t, b] of g.edges) {
      if (t !== "branch") continue;
      const na = g.by.get(a), nb = g.by.get(b);
      if (!na || !nb || !inLens(lens, na) || !inLens(lens, nb)) continue;
      (kid.get(b) ?? kid.set(b, []).get(b)!).push(na);
      (up.get(a) ?? up.set(a, []).get(a)!).push(b);
    }
    const memo = new Map<string, boolean>();
    const has = (id: string, seen: Set<string>): boolean => {
      if (memo.has(id)) return memo.get(id)!;
      if (seen.has(id)) return false;
      seen.add(id);
      const n = g.by.get(id);
      const r = (!!n && isWritten(n)) || (kid.get(id) ?? []).some((k) => has(k.id, seen));
      memo.set(id, r); return r;
    };
    const order = (a: N, b: N) => Number(has(b.id, new Set())) - Number(has(a.id, new Set())) || a.title.localeCompare(b.title);
    return { kids: (id) => (kid.get(id) ?? []).slice().sort(order), written: (id) => has(id, new Set()), ups: (id) => up.get(id) ?? [] };
  }, [g]);
}

const to = (n: N) => href("/r/" + n.id, { via: VIA });

export function Outline({ g }: { g: G }) {
  const lens = g.lenses[0];
  const t = useTree(g);
  const isWritten = (n: N) => writtenIn(g, n);
  const roots = useMemo(() => g.nodes.filter((n) => n.kind === lens.kinds[0] && inLens(lens, n) && !t.ups(n.id).length).sort((a, b) => Number(t.written(b.id)) - Number(t.written(a.id)) || a.title.localeCompare(b.title)), [g, t]);
  const writtenNodes = useMemo(() => {
    const content = new Set(g.nodes.filter((n) => n.content).map((n) => n.content!));
    return g.nodes.filter((n) => inLens(lens, n) && (!!n.content || (isWritten(n) && !content.has(n.id) && t.ups(n.id).length))).sort((a, b) => a.title.localeCompare(b.title));
  }, [g, t]);
  // open at the start: the first level only; the rest opens in place, and the cards above are the short way to what is written
  const start = useMemo(() => {
    const open = new Set<string>();
    const walk = (n: N, path: string, depth: number, seen: Set<string>) => {
      const key = path + "/" + n.id;
      if (seen.has(n.id)) return false;
      const s = new Set(seen); s.add(n.id);
      let any = false;
      for (const k of t.kids(n.id)) if (walk(k, key, depth + 1, s)) any = true;
      if (depth === 0 && t.kids(n.id).length) open.add(key);
      return isWritten(n) || any;
    };
    roots.forEach((r) => walk(r, "", 0, new Set()));
    return open;
  }, [roots, t]);
  const [open, setOpen] = useState<Set<string>>(start);
  const [cur, setCur] = useState<string>("");
  const [q, setQ] = useState("");
  const [allCards, setAllCards] = useState(false);
  const box = useRef<HTMLUListElement>(null);
  useEffect(() => setOpen(start), [start]);
  const flip = (key: string, on?: boolean) => setOpen((o) => { const s = new Set(o); const v = on ?? !s.has(key); if (v) s.add(key); else s.delete(key); return s; });

  const ql = q.trim().toLowerCase();
  const found = ql.length > 1 ? g.nodes.filter((x) => lens.kinds.includes(x.kind) && inLens(lens, x) && x.title.toLowerCase().includes(ql)).sort((a, b) => Number(t.written(b.id)) - Number(t.written(a.id)) || a.title.localeCompare(b.title)).slice(0, 8) : [];

  const onKey = (e: KeyboardEvent) => {
    const el = (e.target as HTMLElement).closest("[data-ft]") as HTMLElement | null;
    if (!el || !box.current) return;
    const li = el.closest("li[role=treeitem]") as HTMLElement, key = li.dataset.key!;
    const all = [...box.current.querySelectorAll<HTMLElement>("[data-ft]")];
    const i = all.indexOf(el), focus = (x?: HTMLElement) => { if (x) { setCur(x.dataset.ft!); x.focus(); e.preventDefault(); } };
    const expandable = li.getAttribute("aria-expanded") !== null, isOpen = li.getAttribute("aria-expanded") === "true";
    if (e.key === "ArrowDown") focus(all[i + 1]);
    else if (e.key === "ArrowUp") focus(all[i - 1]);
    else if (e.key === "Home") focus(all[0]);
    else if (e.key === "End") focus(all[all.length - 1]);
    else if (e.key === "ArrowRight") { if (expandable && !isOpen) { flip(key, true); e.preventDefault(); } else if (isOpen) focus(li.querySelector<HTMLElement>("ul [data-ft]") ?? undefined); }
    else if (e.key === "ArrowLeft") { if (isOpen) { flip(key, false); e.preventDefault(); } else focus(li.parentElement?.closest("li[role=treeitem]")?.querySelector<HTMLElement>("[data-ft]") ?? undefined); }
    else if (e.key === " " && expandable && el.tagName !== "A") { flip(key); e.preventDefault(); }
  };

  const item = ({ n, path, level, size, pos, seen }: { n: N; path: string; level: number; size: number; pos: number; seen: Set<string> }) => {
    const key = path + "/" + n.id, kids = seen.has(n.id) ? [] : t.kids(n.id), isOpen = open.has(key), w = t.written(n.id), own = isWritten(n);
    const s = new Set(seen); s.add(n.id);
    const live = kids.filter((k) => t.written(k.id)), empty = kids.filter((k) => !t.written(k.id));
    return (
      <li role="treeitem" aria-level={level} aria-setsize={size} aria-posinset={pos} aria-expanded={kids.length ? isOpen : undefined} data-key={key} class={"oitem" + (w ? "" : " empty")}>
        <div class="orow">
          {kids.length ? <button type="button" class="otog" tabIndex={-1} aria-hidden="true" onClick={() => flip(key)}><span aria-hidden="true">{isOpen ? "▾" : "▸"}</span></button> : <span class="otog" aria-hidden="true">·</span>}
          <a href={to(n)} data-ft={key} tabIndex={cur === key || (!cur && key === "/" + (roots[0]?.id ?? "")) ? 0 : -1} onFocus={() => setCur(key)}>
            <Mark g={g} kind={own ? lens.written_when.kind : n.kind} dashed={!w} />{n.title}</a>
          <span class="obadge">{own ? "written" : w ? "some written" : "not written yet"}</span>
        </div>
        {isOpen && kids.length > 0 && (
          <ul role="group">
            {live.map((k, i) => item({ n: k, path: key, level: level + 1, size: empty.length ? live.length + 1 : live.length, pos: i + 1, seen: s }))}
            {empty.length > 0 && fold({ items: empty, path: key, level: level + 1, pos: live.length + 1, size: live.length + 1, seen: s })}
          </ul>
        )}
      </li>
    );
  };
  // branches with nothing written, folded into one closed line
  const fold = ({ items, path, level, pos, size, seen }: { items: N[]; path: string; level: number; pos: number; size: number; seen: Set<string> }) => {
    const key = path + "/~";
    const isOpen = open.has(key), names = items.slice(0, 4).map((x) => x.title).join(", ") + (items.length > 4 ? ", …" : "");
    return (
      <li role="treeitem" aria-level={level} aria-setsize={size} aria-posinset={pos} aria-expanded={isOpen} data-key={key} class="oitem fold">
        <div class="orow">
          <button type="button" class="otog" tabIndex={-1} aria-hidden="true" onClick={() => flip(key)}><span aria-hidden="true">{isOpen ? "▾" : "▸"}</span></button>
          <button type="button" class="ofold" data-ft={key} tabIndex={cur === key ? 0 : -1} aria-label={"Not written yet: " + names} onFocus={() => setCur(key)} onClick={() => flip(key)}><span class="muted">Not written yet:</span> {names}</button>
        </div>
        {isOpen && <ul role="group">{items.map((k, i) => item({ n: k, path: key, level: level + 1, size: items.length, pos: i + 1, seen: seen }))}</ul>}
      </li>
    );
  };

  const liveRoots = roots.filter((r) => t.written(r.id)), emptyRoots = roots.filter((r) => !t.written(r.id));
  const view = g.views.find((v) => v.visual === "tree");
  return (
    <>
      <h1>{view?.title ?? "Knowledge"}</h1>
      {view?.sentence && <p class="lead">{view.sentence}</p>}
      <div class="flt" role="search">
        <p class="learnlink"><a href="/en/learn/">{document.documentElement.lang === "fa" ? "می‌خواهید گام‌به‌گام یاد بگیرید؟ به آموزش بروید" : "Want to learn a topic step by step? Go to Education"} →</a></p>
        <label><span>{document.documentElement.lang === "fa" ? "یافتن یک موضوع" : "Find a topic"}</span>
          <input type="search" value={q} placeholder="a topic, for example video" onInput={(e) => setQ((e.target as HTMLInputElement).value)}
            onKeyDown={(e) => { if (e.key === "Enter" && found[0]) go("/r/" + found[0].id, { via: VIA }); }} /></label>
        {found.length > 0 && <p class="found">{found.map((x) => <a href={to(x)}>{x.title}{t.written(x.id) ? "" : " (not written yet)"}</a>)}</p>}
        {ql.length > 1 && !found.length && <p class="muted small">No topic with that name yet.</p>}
      </div>
      {writtenNodes.length > 0 && (
        <section class="psec" aria-labelledby="k-written">
          <h2 id="k-written">Written so far</h2>
          <ul class="lead-row wrapped">{(allCards ? writtenNodes : writtenNodes.slice(0, 8)).map((n) => <li><a class="card" href={to(n)}><span class="ctt"><Mark g={g} kind={lens.written_when.kind} />{n.title}</span><span class="chipw">{n.sentence.length > 90 ? n.sentence.slice(0, 88).replace(/\s+\S*$/, "") + "…" : n.sentence}</span></a></li>)}</ul>
          {writtenNodes.length > 8 && !allCards && <p><button type="button" class="ghost" onClick={() => setAllCards(true)}>Show more written topics</button></p>}
        </section>
      )}
      <section class="psec" aria-labelledby="k-outline">
        <h2 id="k-outline">The whole outline</h2>
        <ul role="tree" aria-labelledby="k-outline" class="otree" ref={box} onKeyDown={onKey as unknown as (e: Event) => void}>
          {liveRoots.map((r, i) => item({ n: r, path: "", level: 1, size: liveRoots.length + (emptyRoots.length ? 1 : 0), pos: i + 1, seen: new Set() }))}
          {emptyRoots.length > 0 && fold({ items: emptyRoots, path: "", level: 1, pos: liveRoots.length + 1, size: liveRoots.length + 1, seen: new Set() })}
        </ul>
      </section>
    </>
  );
}
