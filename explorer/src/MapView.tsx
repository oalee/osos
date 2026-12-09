import { useEffect, useMemo, useRef, useState } from "preact/hooks";
import { Data, KG, KIND_HINT, KIND_ORDER, KIND_PLURAL, VersionEntry, cap, descendants, kindColor, kindLabel, kindRank, loadVersionGraph, resolveId } from "./data";
import { go, href } from "./router";
import { GraphCanvas, Pivot } from "./GraphCanvas";
import { Dot, Panel } from "./Panel";
import { Timeline } from "./Timeline";
import { Filters, computeView, passes, revealPath } from "./view";

type P = Record<string, string | null | undefined>;
const STORE = "osos.explorer.map";

function useDark() {
  const q = window.matchMedia("(prefers-color-scheme: dark)");
  const [d, setD] = useState(q.matches);
  useEffect(() => { const f = () => setD(q.matches); q.addEventListener("change", f); return () => q.removeEventListener("change", f); }, []);
  return d;
}
const csv = (s: string | null) => (s ?? "").split(",").filter(Boolean);

export function MapView({ data, params }: { data: Data; params: URLSearchParams }) {
  const dark = useDark();
  const [webgl, setWebgl] = useState(true);
  const [verG, setVerG] = useState<{ sha: string; g: KG } | null>(null);
  const [entries, setEntries] = useState<VersionEntry[]>([]);
  const [loading, setLoading] = useState(false);
  const [stats, setStats] = useState<Record<string, unknown>>({});
  const [diff, setDiff] = useState<{ added: string[]; removed: string[]; key: number }>({ added: [], removed: [], key: 0 });
  const pivot = useRef<Pivot | null>(null);
  const prevG = useRef<KG>(data.g);

  const sha = params.get("v") ?? "";
  const tech = params.get("tech") === "1", works = params.get("works") !== "0";
  const open = useMemo(() => new Set(csv(params.get("open"))), [params.get("open")]);
  const g = sha && verG && verG.sha === sha ? verG.g : data.g;
  const f: Filters = { tech, works, all: !!sha };
  const sel = resolveId(g, params.get("sel"));
  const cur: P = { open: [...open].join(","), sel, tech: tech ? "1" : "", works: works ? "" : "0", v: sha };
  const set = (patch: P, replace = true) => go("/map", { ...cur, ...patch }, replace);
  const link = (id: string) => href("/map", { ...cur, focus: id, sel: null });

  // remember the user's settings (and restore them when the page is opened without any)
  useEffect(() => {
    if (!["open", "tech", "works", "v", "sel", "focus"].some((k) => params.has(k))) {
      try {
        const s = JSON.parse(localStorage.getItem(STORE) || "{}");
        if (s.open || s.tech || s.works) go("/map", { open: s.open, tech: s.tech, works: s.works }, true);
      } catch { /* ignore */ }
    }
  }, []);
  useEffect(() => { try { localStorage.setItem(STORE, JSON.stringify({ open: cur.open, tech: cur.tech, works: cur.works })); } catch { /* ignore */ } }, [cur.open, cur.tech, cur.works]);

  // load a version's graph
  useEffect(() => {
    if (!sha) { setLoading(false); return; }
    if (verG?.sha === sha) return;
    const e = entries.find((x) => x.sha === sha);
    if (!e) return;
    setLoading(true);
    loadVersionGraph(e).then((vg) => { setVerG({ sha, g: vg }); setLoading(false); }, () => setLoading(false));
  }, [sha, entries.length]);
  // highlight what changed between the graph shown before and now
  useEffect(() => {
    const was = prevG.current;
    if (was === g) return;
    const added = [...g.nodes.keys()].filter((i) => !was.nodes.has(i));
    const removed = [...was.nodes.keys()].filter((i) => !g.nodes.has(i));
    prevG.current = g;
    setDiff((d) => ({ added: sha || was !== data.g ? added : [], removed: sha || was !== data.g ? removed : [], key: d.key + 1 }));
  }, [g]);

  // "focus" = open the way to a node, select it and open it
  const focusId = resolveId(g, params.get("focus"));
  useEffect(() => {
    if (!params.has("focus")) return;
    if (!focusId) { set({ focus: null }); return; }
    const n = g.nodes.get(focusId)!;
    const path = revealPath(g, focusId, { ...f, tech: true });
    const o = new Set(open); path.forEach((x) => o.add(x));
    if ((g.children.get(focusId) ?? []).length) o.add(focusId);
    pivot.current = { id: focusId, n: (pivot.current?.n ?? 0) + 1 };
    go("/map", { ...cur, open: [...o].join(","), sel: focusId, tech: tech || n.audience === "technical" ? "1" : "", focus: null }, true);
  }, [params.get("focus"), g]);

  const view = useMemo(() => computeView(g, open, f), [g, open, tech, works, !!sha]);
  const vset = useMemo(() => new Set(view.ids), [view]);
  const hasKids = (id: string) => (g.children.get(id) ?? []).some((c) => passes(g.nodes.get(c)!, f));
  const toggle = (id: string) => {
    const o = new Set(open);
    if (o.has(id)) { o.delete(id); descendants(g, id).forEach((d) => o.delete(d)); } else o.add(id);
    pivot.current = { id, n: (pivot.current?.n ?? 0) + 1 };
    set({ open: [...o].join(","), sel: id }, true);
  };
  const click = (id: string | null) => {
    if (!id) return set({ sel: null });
    if (sel === id && !hasKids(id)) return set({ sel: null });
    if (hasKids(id)) toggle(id); else { pivot.current = { id, n: (pivot.current?.n ?? 0) + 1 }; set({ sel: id }); }
  };
  const collapseAll = () => { pivot.current = null; set({ open: "", sel: null }); };

  useEffect(() => {
    const k = (e: KeyboardEvent) => {
      const t = e.target as HTMLElement, typing = t && ["INPUT", "TEXTAREA", "SELECT"].includes(t.tagName);
      if (e.key === "Escape" && !typing && sel) set({ sel: null });
    };
    window.addEventListener("keydown", k); return () => window.removeEventListener("keydown", k);
  });

  // diagnostics for automated checks
  useEffect(() => {
    (window as unknown as { __osos: () => unknown }).__osos = () => ({
      ...stats, total: g.nodes.size, available: [...g.nodes.values()].filter((n) => passes(n, f)).length, links: g.links.length, version: sha || "current", shown: view.ids.length, open: [...open], selected: sel,
      ids: view.ids, tech, works, loading,
    });
  });

  const available = [...g.nodes.values()].filter((n) => passes(n, f)).length;
  const node = sel ? g.nodes.get(sel) ?? null : null;
  const crumbs = useMemo(() => {
    if (!sel) return [];
    const path: string[] = [sel]; let c: string | null = sel;
    for (let i = 0; i < 12 && c; i++) {
      const p: string | undefined = (g.parents.get(c) ?? []).find((x) => vset.has(x) && x !== c && !path.includes(x));
      if (!p) break; path.unshift(p); c = p;
    }
    return path;
  }, [sel, g, vset]);
  const crumb = (id: string) => {
    const o = new Set(open); descendants(g, id).forEach((d) => o.delete(d)); o.add(id);
    pivot.current = { id, n: (pivot.current?.n ?? 0) + 1 };
    set({ open: [...o].join(","), sel: id });
  };
  const grouped = KIND_ORDER.map((k) => [k, view.ids.map((i) => g.nodes.get(i)!).filter((n) => n.kind === k)] as const).filter(([, l]) => l.length);
  const kindsPresent = [...new Set([...g.nodes.values()].map((n) => n.kind))].sort((a, b) => kindRank(a) - kindRank(b));

  return (
    <div class="map-page">
      <div class="map-bar">
        <label class="check"><input type="checkbox" checked={tech} onChange={(e) => set({ tech: (e.target as HTMLInputElement).checked ? "1" : "" })} />Show technical</label>
        <label class="check"><input type="checkbox" checked={works} onChange={(e) => set({ works: (e.target as HTMLInputElement).checked ? "" : "0" })} />Show works</label>
        <button class="ghost" onClick={collapseAll} disabled={!open.size}>Collapse all</button>
        <span class="count" role="status" aria-live="polite">{view.ids.length} shown of {available} available{sha ? "" : ". Click a node to open what is inside."}</span>
      </div>
      <Timeline version={sha} busy={loading} onEntries={setEntries} onPick={(s) => set({ v: s || null, sel: null })} />
      {crumbs.length > 0 && (
        <nav class="crumbs" aria-label="Where you are">
          {crumbs.map((id, i) => <>{i > 0 && <span aria-hidden="true">›</span>}
            <button class="crumb" onClick={() => crumb(id)} aria-current={id === sel ? "true" : undefined}>{g.nodes.get(id)!.title}</button></>)}
        </nav>
      )}
      <div class="map-main">
        <div class="map-col">
          {webgl ? (
            <GraphCanvas g={g} view={view} dark={dark} selected={sel && vset.has(sel) ? sel : null} pivot={pivot.current} added={diff.added} removed={diff.removed}
              pulseKey={diff.key} resetKey={(sha ? "v" : "c") + tech + works + (sha || "")} onClick={click} onFail={() => setWebgl(false)} onStats={(s) => setStats(s as Record<string, unknown>)} />
          ) : <p class="notice">The map needs WebGL, which this browser does not offer. The list of items below works the same way.</p>}
          <ul class="legend" aria-label="Legend: colour shows the kind of item">
            {kindsPresent.map((k) => <li title={KIND_HINT[k]}><Dot kind={k} />{kindLabel(k)}</li>)}
            <li class="muted">Big = broad, small = detail. Grey lines: inside. Coloured arrows: addresses (green), supports (blue), contradicts (red). Hover a line for its type. Zoom in for more labels.</li>
          </ul>
        </div>
        <aside class="side" aria-label="Details and list">
          {node && <Panel data={data} g={g} node={node} link={link} isOpen={open.has(node.id)} canOpen={hasKids(node.id)} onToggle={() => toggle(node.id)} onClose={() => set({ sel: null })} />}
          <details class="list"><summary><h2>All {view.ids.length} shown items as text</h2></summary>
            {grouped.map(([k, items]) => (
              <>
                <h3>{KIND_PLURAL[k] ?? cap(k)}</h3>
                <ul class="items">{items.map((n) => (
                  <li><a href={link(n.id)} aria-current={n.id === sel ? "true" : undefined}><Dot kind={n.kind} />{n.title}<span class="st">{n.status ? cap(n.status) : ""}</span></a></li>
                ))}</ul>
              </>
            ))}
          </details>
        </aside>
      </div>
    </div>
  );
}
export { kindColor };
