import { useEffect, useMemo, useRef, useState } from "preact/hooks";
import { Data, KG, KIND_HINT, KIND_PLURAL, VersionEntry, ancestors, cap, kindLabel, kindRank, loadVersionGraph, resolveId } from "./data";
import { go, href } from "./router";
import { GraphCanvas } from "./GraphCanvas";
import { Dot, Panel } from "./Panel";
import { Timeline } from "./Timeline";
import { useDark } from "./theme";
import { Filters, atFor, computeView, kidsOf, passes } from "./view";

const short = (t: string) => { const c = t.replace(/\s+/g, " ").trim(); if (c.length <= 110) return c; const i = c.lastIndexOf(" ", 107); return c.slice(0, i > 60 ? i : 107).replace(/[\s,;:(]+$/, "") + "…"; };
type P = Record<string, string | null | undefined>;
const STORE = "osos.explorer.map";

export function MapView({ data, params }: { data: Data; params: URLSearchParams }) {
  const dark = useDark();
  const [webgl, setWebgl] = useState(true);
  const [verG, setVerG] = useState<{ sha: string; g: KG } | null>(null);
  const [entries, setEntries] = useState<VersionEntry[]>([]);
  const [loading, setLoading] = useState(false);
  const [histOpen, setHistOpen] = useState(false);
  const [stats, setStats] = useState<Record<string, unknown>>({});
  const [diff, setDiff] = useState<{ added: string[]; key: number }>({ added: [], key: 0 });
  const prevG = useRef<KG>(data.g);

  const sha = params.get("v") ?? "";
  const tech = params.get("tech") === "1", works = params.get("works") !== "0";
  const g = sha && verG && verG.sha === sha ? verG.g : data.g;
  const f: Filters = { tech, works };
  // opens centred on OSOS; "Up" from there shows the hubs (the overview), kept in the address as hubs=1
  const hubs = params.get("hubs") === "1";
  const at = hubs ? null : resolveId(g, params.get("at")) ?? resolveId(g, "osos");
  const sel = resolveId(g, params.get("sel"));
  const grp = params.get("grp") ?? "", pg = +(params.get("pg") ?? 0) || 0;
  const centre = params.get("centre") === "b" ? "b" : "a";
  const cur: P = { centre: centre === "b" ? "b" : "", hubs: hubs ? "1" : "", at, sel, grp, pg: pg ? String(pg) : "", tech: tech ? "1" : "", works: works ? "" : "0", v: sha };
  const withHubs = (p: P): P => ("at" in p ? { ...p, hubs: p.at ? "" : "1" } : p);
  const set = (patch: P, replace = false) => go("/map", { ...cur, ...withHubs(patch) }, replace);
  const link = (id: string) => href("/map", { ...cur, focus: id, sel: null, grp: "", pg: "" });

  useEffect(() => {
    if (!["at", "tech", "works", "v", "sel", "focus"].some((k) => params.has(k))) {
      try {
        const s = JSON.parse(localStorage.getItem(STORE) || "{}");
        if (s.tech || s.works) go("/map", { tech: s.tech, works: s.works }, true);
      } catch { /* ignore */ }
    }
  }, []);
  useEffect(() => { try { localStorage.setItem(STORE, JSON.stringify({ at: cur.at, tech: cur.tech, works: cur.works })); } catch { /* ignore */ } }, [cur.at, cur.tech, cur.works]);

  useEffect(() => {
    if (!sha) { setLoading(false); return; }
    if (verG?.sha === sha) return;
    const e = entries.find((x) => x.sha === sha);
    if (!e) return;
    setLoading(true);
    loadVersionGraph(e).then((vg) => { setVerG({ sha, g: vg }); setLoading(false); }, () => setLoading(false));
  }, [sha, entries.length]);
  useEffect(() => {
    const was = prevG.current;
    if (was === g) return;
    const added = [...g.nodes.keys()].filter((i) => !was.nodes.has(i));
    prevG.current = g;
    const anc = new Set<string>(added); added.forEach((a) => ancestors(g, a).forEach((x) => anc.add(x)));
    setDiff((d) => ({ added: was === data.g && !sha ? [] : [...anc], key: d.key + 1 }));
  }, [g]);

  // "focus" = go to where a node lives, select it, and go inside it if it has things inside
  const focusId = resolveId(g, params.get("focus"));
  useEffect(() => {
    if (!params.has("focus")) return;
    if (!focusId) { set({ focus: null }, true); return; }
    const n = g.nodes.get(focusId)!;
    const t = tech || n.audience === "technical";
    const where = atFor(g, focusId, { ...f, tech: t });
    go("/map", { ...cur, at: where, hubs: where ? "" : "1", sel: focusId, grp: "", pg: "", tech: t ? "1" : "", focus: null }, true);
  }, [params.get("focus"), g]);

  const view = useMemo(() => computeView(g, at, f, grp, pg, sel, centre), [g, at, tech, works, grp, pg, sel, centre]);
  const hasKids = (id: string) => kidsOf(g, id, f).length > 0;
  const descend = (id: string) => set({ at: id, sel: id, grp: "", pg: "" });
  const ascend = () => set({ at: view.up, sel: view.at, grp: "", pg: "" });
  const click = (id: string) => {
    if (id.startsWith("more:")) {
      const k = id.slice(5);
      if (k === "*") return set({ grp: "", pg: "" });
      return grp === k ? set({ pg: String(pg + 1) }) : set({ grp: k, pg: "" });
    }
    if (id === view.at) return ascend();
    if (hasKids(id)) descend(id); else set({ sel: id });
  };
  const onZoom = (dir: "in" | "out", id: string | null) => {
    if (dir === "out") return view.at ? ascend() : undefined;
    if (id && !id.startsWith("more:") && id !== view.at) descend(id);
  };

  useEffect(() => {
    const k = (e: KeyboardEvent) => {
      const t = e.target as HTMLElement, typing = t && ["INPUT", "TEXTAREA", "SELECT"].includes(t.tagName);
      if (typing) return;
      if (e.key === "Escape" && sel) set({ sel: null });
      else if (e.key === "Backspace" && view.at) { e.preventDefault(); ascend(); }
    };
    window.addEventListener("keydown", k); return () => window.removeEventListener("keydown", k);
  });

  const available = [...g.nodes.values()].filter((n) => n.kind !== "area" && passes(n, f)).length;
  useEffect(() => {
    (window as unknown as { __osos: () => unknown }).__osos = () => ({
      ...stats, total: [...g.nodes.values()].filter((n) => n.kind !== "area").length, available, links: g.links.length, version: sha || "current", shown: view.ids.length, at: view.at, selected: sel,
      ids: view.ids, titles: view.nodes.map((n) => n.title), tech, works, loading, childCount: view.childCount,
    });
  });
  const node = sel ? g.nodes.get(sel) ?? null : null;
  const grouped = [...new Set(view.nodes.map((n) => n.kind))].sort((a, b) => kindRank(a) - kindRank(b))
    .map((k) => [k, view.nodes.filter((n) => n.kind === k && !n.chip)] as const).filter(([, l]) => l.length);
  const kindsPresent = [...new Set([...g.nodes.values()].filter((n) => n.kind !== "area").map((n) => n.kind))].sort((a, b) => kindRank(a) - kindRank(b));
  const crumbTo = (id: string | null) => set({ at: id, sel: id, grp: "", pg: "" });
  const atNode = view.at ? g.nodes.get(view.at) : null;

  return (
    <div class={"map-page" + (view.at ? "" : " overview")}>
      <div class="map-bar">
        <button class="btn ghost hist-btn" aria-expanded={histOpen || !!sha} aria-controls="history-box" onClick={() => setHistOpen(!histOpen)}>History{sha ? " (older version)" : ""}</button>
        <details class="filters"><summary>Filters{tech || !works ? " (on)" : ""}</summary>
          <div class="filters-pop">
            <label class="check"><input type="checkbox" checked={tech} onChange={(e) => set({ tech: (e.target as HTMLInputElement).checked ? "1" : "", grp: "", pg: "" }, true)} />Show technical</label>
            <label class="check"><input type="checkbox" checked={works} onChange={(e) => set({ works: (e.target as HTMLInputElement).checked ? "" : "0", grp: "", pg: "" }, true)} />Show works</label>
          </div>
        </details>
        <span class="count" role="status" aria-live="polite">
          {view.at ? <>{view.childCount} inside {atNode?.title}{grp ? ", showing " + (KIND_PLURAL[grp] ?? grp).toLowerCase() : ""}</> : <>{view.nodes.filter((n) => n.kind === "project" || n.area).length} places to start</>}
          {" · "}{available} items in all{sha ? " (this version)" : ""}
        </span>
      </div>
      <div id="history-box" hidden={!(histOpen || sha)}><Timeline version={sha} busy={loading} onEntries={setEntries} onPick={(s) => set({ v: s || null, sel: null, at: null, grp: "", pg: "" })} /></div>
      <nav class="crumbs" aria-label="Where you are">
        <button class="ghost up" onClick={ascend} disabled={!view.at} aria-label="Up one level">↑ Up</button>
        <button class="crumb" onClick={() => crumbTo(null)} aria-current={!view.at ? "true" : undefined}>Overview: what the site has</button>
        {view.crumbs.map((id) => <><span aria-hidden="true">›</span>
          <button class="crumb" onClick={() => crumbTo(id)} aria-current={id === view.at && !grp ? "true" : undefined}>{g.nodes.get(id)!.title}</button></>)}
        {grp && <><span aria-hidden="true">›</span><button class="crumb" onClick={() => set({ grp: "", pg: "" })} aria-current="true">{KIND_PLURAL[grp] ?? cap(grp)}</button></>}
        <span class="hint-zoom muted small">{view.at ? "Click a node, or zoom in on it, to go inside. Zoom out or press Up to go back." : "Click a project or a kind of content to open it. Lines show how they link."}</span>
      </nav>
      <div class="map-main">
        <div class="map-col">
          {webgl ? (
            <GraphCanvas g={g} view={view} dark={dark} selected={sel} pulse={diff.added} pulseKey={diff.key}
              resetKey={sha + ":" + (view.at ?? "") + ":" + grp + ":" + pg + tech + works} onClick={click} onBackground={() => set({ sel: null })}
              onZoom={onZoom} onFail={() => setWebgl(false)} onStats={(s) => setStats(s as Record<string, unknown>)} />
          ) : <p class="notice">The map needs WebGL, which this browser does not offer. The list of items works the same way.</p>}
          {centre === "b" && view.at && !grp && view.rest.length > 0 && (
            <nav class="rest-groups" aria-label={"More inside " + (atNode?.title ?? "")}>
              <span class="muted small">Also inside {atNode?.title}:</span>
              {view.rest.map((r) => <button class="btn ghost" onClick={() => set({ grp: r.kind, pg: "" })}>{r.count} {(KIND_PLURAL[r.kind] ?? r.kind).toLowerCase()}</button>)}
            </nav>
          )}
          {!view.at && <p class="ov-note muted small">Left: the projects. Right: the kinds of content. The number is how many items each holds; a line means they link (thicker is more links; hover for the types).</p>}
          <ul class="legend" aria-label="Legend: colour shows the kind of item">
            {kindsPresent.map((k) => <li title={KIND_HINT[k]}><Dot kind={k} />{kindLabel(k)}</li>)}
            <li class="muted">The number after a name is how many items are inside it. Grey lines: inside. Coloured arrows: addresses (green), supports (blue), contradicts (red); hover a line for its type.</li>
          </ul>
        </div>
        <aside class="side" aria-label="Details and list">
          {node && node.kind === "area" && <div class="panel area-note"><h2>{node.title}</h2><p>{node.summary}</p></div>}
          {node && node.kind !== "area" && <Panel data={data} g={g} node={node} link={link} isOpen={view.at === node.id} canOpen={hasKids(node.id) && view.at !== node.id} onToggle={() => descend(node.id)} onClose={() => set({ sel: null })} />}
          {!view.at && (
            <section class="ov-list" aria-label="What the site has">
              {[["Projects", view.nodes.filter((n) => !n.area)], ["Kinds of content", view.nodes.filter((n) => n.area)]].map(([h, l]) => (
                <>
                  <h2>{h as string}</h2>
                  <ul class="ov-cards">{(l as typeof view.nodes).map((n) => (
                    <li><a href={link(n.id)} aria-label={n.title + ", " + n.kids + " items"}>
                      <Dot kind={n.kind} /><span class="ov-t">{n.title}</span><span class="ov-n">{n.kids}</span>
                      <span class="ov-s">{n.summary ?? short(g.nodes.get(n.id)?.summary ?? "")}</span></a></li>
                  ))}</ul>
                </>
              ))}
            </section>
          )}
          {view.at && <details class="list" open={!node}><summary><h2>The {view.ids.length} items shown, as text</h2></summary>
            {grouped.map(([k, items]) => (
              <>
                <h3>{KIND_PLURAL[k] ?? cap(k)}</h3>
                <ul class="items">{items.map((n) => (
                  <li><a href={link(n.id)} aria-current={n.id === sel ? "true" : undefined}><Dot kind={n.kind} />{n.title}<span class="st">{n.kids ? n.kids + " inside" : ""}</span></a></li>
                ))}</ul>
              </>
            ))}
          </details>}
        </aside>
      </div>
    </div>
  );
}
