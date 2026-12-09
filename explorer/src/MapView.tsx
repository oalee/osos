import { useEffect, useMemo, useRef, useState } from "preact/hooks";
import { Data, GNode, KINDS, KIND_COLOR, KIND_LABEL, KIND_PLURAL, cap, resolveId, shortId } from "./data";
import { go, href } from "./router";
import { GraphCanvas } from "./GraphCanvas";
import { Badge } from "./Projects";

type P = Record<string, string | null | undefined>;
const LINK_OUT: Record<string, string> = { "depends-on": "Depends on", supports: "Supports", "part-of": "Is part of", addresses: "Addresses", answers: "Answers", supersedes: "Supersedes", "relates-to": "Relates to" };
const LINK_IN: Record<string, string> = { "depends-on": "Needed by", supports: "Supported by", "part-of": "Contains", addresses: "Addressed by", answers: "Answered by", supersedes: "Superseded by", "relates-to": "Related to" };

function useDark() {
  const q = window.matchMedia("(prefers-color-scheme: dark)");
  const [d, setD] = useState(q.matches);
  useEffect(() => { const f = () => setD(q.matches); q.addEventListener("change", f); return () => q.removeEventListener("change", f); }, []);
  return d;
}

function Dot({ kind }: { kind: string }) {
  return <span class="dot" style={{ background: KIND_COLOR[kind][0] }} aria-hidden="true" />;
}

export function MapView({ data, params }: { data: Data; params: URLSearchParams }) {
  const dark = useDark();
  const focus = resolveId(data, params.get("focus"));
  const depth = params.get("depth") === "2" ? 2 : 1;
  const sel = resolveId(data, params.get("sel"));
  const kinds = (params.get("kind") ?? "").split(",").filter(Boolean);
  const project = params.get("project") ?? "";
  const status = params.get("status") ?? "";
  const tech = params.get("tech") === "1";
  const membership = params.get("member") !== "0";
  const [webgl, setWebgl] = useState(true);
  const [filtersOpen, setFiltersOpen] = useState(false);

  const cur: P = { focus, depth: depth === 2 ? "2" : "", sel, kind: kinds.join(","), project, status, tech: tech ? "1" : "", member: membership ? "" : "0" };
  const link = (patch: P) => href("/map", { ...cur, ...patch });
  const set = (patch: P, replace = true) => go("/map", { ...cur, ...patch }, replace);

  const visible = useMemo(() => {
    const inProject = new Set<string>();
    if (project) for (const n of data.nodes.values()) if (n.scope === project) { inProject.add(n.id); data.adj.get(n.id)?.forEach((x) => inProject.add(x)); }
    const ok = (n: GNode) =>
      n.id === focus ||
      ((tech || n.audience !== "technical") && (!kinds.length || kinds.includes(n.kind)) && (!status || n.status === status) && (!project || inProject.has(n.id)));
    let ids: string[];
    if (focus) {
      const seen = new Map<string, number>([[focus, 0]]);
      let frontier = [focus];
      for (let d = 1; d <= depth; d++) {
        const next: string[] = [];
        for (const id of frontier) for (const o of data.adj.get(id) ?? []) {
          if (!seen.has(o) && ok(data.nodes.get(o)!)) { seen.set(o, d); next.push(o); }
        }
        frontier = next;
      }
      ids = [...seen.keys()];
    } else ids = [...data.nodes.values()].filter(ok).map((n) => n.id);
    return ids.sort();
  }, [data, focus, depth, kinds.join(","), project, status, tech]);
  const vset = useMemo(() => new Set(visible), [visible]);

  // choosing a node that the filters hide shows its neighbourhood instead of nothing
  const pick = (id: string) => (vset.has(id) ? { sel: id } : { sel: id, focus: id });
  const select = (id: string | null) => set(id ? pick(id) : { sel: null });

  // keyboard: "/" focuses search, Esc closes the panel
  const searchRef = useRef<HTMLInputElement>(null);
  useEffect(() => {
    const f = (e: KeyboardEvent) => {
      const t = e.target as HTMLElement;
      const typing = t && (t.tagName === "INPUT" || t.tagName === "TEXTAREA" || t.tagName === "SELECT");
      if (e.key === "/" && !typing) { e.preventDefault(); searchRef.current?.focus(); searchRef.current?.select(); }
      else if (e.key === "Escape" && !typing && sel) set({ sel: null });
    };
    window.addEventListener("keydown", f);
    return () => window.removeEventListener("keydown", f);
  });

  const nActive = kinds.length + (project ? 1 : 0) + (status ? 1 : 0) + (tech ? 1 : 0);
  const statuses = [...new Set([...data.nodes.values()].map((n) => n.status))].sort();
  const toggleKind = (k: string) => set({ kind: (kinds.includes(k) ? kinds.filter((x) => x !== k) : [...kinds, k]).join(",") });
  const node = sel ? data.nodes.get(sel)! : null;
  const grouped = KINDS.map((k) => [k, visible.map((i) => data.nodes.get(i)!).filter((n) => n.kind === k)] as const).filter(([, l]) => l.length);

  return (
    <div class="map-page">
      <div class="map-bar">
        <SearchBox data={data} inputRef={searchRef} onPick={(id) => set(pick(id), false)} />
        <button class="ghost" aria-expanded={filtersOpen} aria-controls="filters" onClick={() => setFiltersOpen(!filtersOpen)}>
          Filters{nActive ? " (" + nActive + ")" : ""}
        </button>
        <span class="count" role="status" aria-live="polite">{visible.length} of {data.nodes.size} items</span>
      </div>
      {filtersOpen && (
        <div class="filters" id="filters">
          <div class="chips" role="group" aria-label="Kind">
            {KINDS.map((k) => (
              <button class="chip" aria-pressed={kinds.includes(k)} onClick={() => toggleKind(k)}><Dot kind={k} />{KIND_PLURAL[k]}</button>
            ))}
          </div>
          <label><span class="lab">Project</span>
            <select value={project} onChange={(e) => set({ project: (e.target as HTMLSelectElement).value })}>
              <option value="">All projects</option>
              {data.projects.map((p) => <option value={p.slug}>{p.title}</option>)}
            </select></label>
          <label><span class="lab">Status</span>
            <select value={status} onChange={(e) => set({ status: (e.target as HTMLSelectElement).value })}>
              <option value="">All statuses</option>
              {statuses.map((s) => <option value={s}>{cap(s)}</option>)}
            </select></label>
          <label class="check"><input type="checkbox" checked={tech} onChange={(e) => set({ tech: (e.target as HTMLInputElement).checked ? "1" : "" })} />
            Include technical records</label>
          {nActive > 0 && <a class="small" href={link({ kind: "", project: "", status: "", tech: "" })}>Clear filters</a>}
        </div>
      )}
      {focus && (
        <div class="focusbar" role="status">
          <span>Showing what is linked to <strong>{data.nodes.get(focus)!.title}</strong>, up to</span>
          <span class="seg" role="group" aria-label="Distance">
            <a href={link({ depth: "" })} aria-current={depth === 1 ? "true" : undefined}>1 step</a>
            <a href={link({ depth: "2" })} aria-current={depth === 2 ? "true" : undefined}>2 steps</a>
          </span>
          <a href={link({ focus: "", depth: "", sel: sel })}>Show everything</a>
        </div>
      )}
      <div class="map-main">
        <div class="map-col">
          {webgl ? (
            <GraphCanvas data={data} ids={visible} selected={sel && vset.has(sel) ? sel : null} focus={focus} dark={dark} membership={membership}
              onSelect={select} onFail={() => setWebgl(false)} />
          ) : (
            <p class="notice">The graph needs WebGL, which this browser does not offer. The list of items works the same way.</p>
          )}
          <label class="check memb"><input type="checkbox" checked={membership} onChange={(e) => set({ member: (e.target as HTMLInputElement).checked ? "" : "0" })} />
            Show project membership</label>
          <ul class="legend" aria-label="Legend: colour shows the kind">
            {KINDS.map((k) => <li><Dot kind={k} />{KIND_LABEL[k]}</li>)}
            <li><span class="hubkey" aria-hidden="true" />Large dot = project; thin grey line = belongs to it</li>
            <li class="muted">Arrows point from the item that links to the one it links to. Scroll to zoom, drag to move.</li>
          </ul>
        </div>
        <aside class="side" aria-label="Details and list">
          {node && <Panel data={data} node={node} link={link} pick={pick} isFocus={focus === node.id} onClose={() => set({ sel: null })} />}
          <section class="list" aria-labelledby="list-h">
            <h2 id="list-h">All {visible.length} items as text</h2>
            {grouped.length === 0 && <p class="muted">Nothing matches these filters.</p>}
            {grouped.map(([k, items]) => (
              <>
                <h3>{KIND_PLURAL[k]}</h3>
                <ul class="items">
                  {items.map((n) => (
                    <li>
                      <a href={link({ sel: n.id })} aria-current={n.id === sel ? "true" : undefined}>
                        <Dot kind={n.kind} />{n.type === "record" && <span class="id">{shortId(n)}</span>}{n.title}
                        <span class="st">{cap(n.status)}</span>
                      </a>
                    </li>
                  ))}
                </ul>
              </>
            ))}
          </section>
        </aside>
      </div>
    </div>
  );
}

function SearchBox({ data, inputRef, onPick }: { data: Data; inputRef: { current: HTMLInputElement | null }; onPick: (id: string) => void }) {
  const [q, setQ] = useState("");
  const [open, setOpen] = useState(false);
  const [act, setAct] = useState(0);
  const results = useMemo(() => {
    const t = q.trim().toLowerCase();
    if (!t) return [];
    const score = (n: GNode) => {
      const id = (n.display_id ?? n.id).toLowerCase(), full = n.id.toLowerCase(), title = n.title.toLowerCase();
      if (id === t || full === t) return 0;
      if (id.startsWith(t) || full.startsWith(t)) return 1;
      if (title.startsWith(t)) return 2;
      if (id.includes(t) || title.includes(t)) return 3;
      return t.split(/\s+/).every((w) => title.includes(w) || id.includes(w)) ? 4 : 9;
    };
    return [...data.nodes.values()].map((n) => [score(n), n] as const).filter(([s]) => s < 9)
      .sort((a, b) => a[0] - b[0] || a[1].title.localeCompare(b[1].title)).slice(0, 8).map(([, n]) => n);
  }, [q, data]);
  const choose = (n: GNode) => { onPick(n.id); setQ(""); setOpen(false); (document.activeElement as HTMLElement)?.blur(); };
  return (
    <div class="search">
      <label class="lab" for="map-search">Search the map</label>
      <input id="map-search" ref={inputRef} type="search" role="combobox" autocomplete="off" placeholder='Search items (press "/")'
        aria-expanded={open && results.length > 0} aria-controls="search-list" aria-autocomplete="list"
        aria-activedescendant={open && results.length ? "sr-" + act : undefined} value={q}
        onInput={(e) => { setQ((e.target as HTMLInputElement).value); setOpen(true); setAct(0); }}
        onFocus={() => setOpen(true)} onBlur={() => setTimeout(() => setOpen(false), 150)}
        onKeyDown={(e) => {
          if (e.key === "ArrowDown") { e.preventDefault(); setAct((act + 1) % Math.max(results.length, 1)); }
          else if (e.key === "ArrowUp") { e.preventDefault(); setAct((act - 1 + results.length) % Math.max(results.length, 1)); }
          else if (e.key === "Enter" && results[act]) { e.preventDefault(); choose(results[act]); }
          else if (e.key === "Escape") { setOpen(false); setQ(""); }
        }} />
      {open && results.length > 0 && (
        <ul class="suggest" id="search-list" role="listbox">
          {results.map((n, i) => (
            <li id={"sr-" + i} role="option" aria-selected={i === act} class={i === act ? "on" : ""}
              onMouseDown={(e) => { e.preventDefault(); choose(n); }}>
              <Dot kind={n.kind} /><span class="id">{n.type === "record" ? shortId(n) : KIND_LABEL.project}</span>{n.title}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

function Panel({ data, node, link, pick, isFocus, onClose }: {
  data: Data; node: GNode; link: (p: P) => string; pick: (id: string) => P; isFocus: boolean; onClose: () => void;
}) {
  const rec = data.records.get(node.id);
  const proj = data.projects.find((p) => p.slug === node.id);
  const groups = new Map<string, string[]>();
  for (const l of data.links) {
    const out = l.from === node.id, inn = l.to === node.id;
    if (!out && !inn) continue;
    const label = (out ? LINK_OUT : LINK_IN)[l.type];
    groups.set(label, [...(groups.get(label) ?? []), out ? l.to : l.from]);
  }
  const main = rec?.decision;
  const mainLabel = node.kind === "decision" ? "Decision" : node.kind === "question" ? "Current answer" : node.kind === "problem" ? "What happened" : "Summary";
  const ref = useRef<HTMLElement>(null);
  const drag = useRef<number | null>(null);
  useEffect(() => { const p = ref.current?.parentElement; if (p) p.scrollTop = 0; }, [node.id]);
  return (
    <section class="panel" ref={ref} aria-labelledby="panel-h">
      <button class="handle" aria-label="Close details" onClick={onClose}
        onPointerDown={(e) => { drag.current = e.clientY; }}
        onPointerUp={(e) => { if (drag.current !== null && e.clientY - drag.current > 40) onClose(); drag.current = null; }}><span /></button>
      <button class="close" onClick={onClose} aria-label="Close details (Esc)">×</button>
      <p class="kindline"><Dot kind={node.kind} /><strong>{KIND_LABEL[node.kind]}</strong>{node.type === "record" && <span> {node.display_id}</span>}<Badge status={node.status} />
        {node.audience === "technical" && <span class="tag">Technical</span>}</p>
      <h2 id="panel-h">{node.title}</h2>
      {node.summary && <p>{node.summary}</p>}
      {main && main !== node.summary && <><h3>{mainLabel}</h3><p>{main}</p></>}
      {rec && rec.claims.length > 0 && (
        <><h3>Claims</h3><ul class="claims">{rec.claims.map((c) => <li><strong>{c.id.split("/")[1]}</strong> {c.text}</li>)}</ul></>
      )}
      {proj && (
        <p class="muted small">{proj.repo_url ? <a href={proj.repo_url}>Git repository</a> : "Repository not created yet"}
          {" · "}<a href={href("/projects", { q: proj.title })}>Open in Projects</a></p>
      )}
      {groups.size > 0 ? [...groups].map(([label, ids]) => (
        <><h3>{label}</h3>
          <ul class="rel">{ids.map((id) => { const n = data.nodes.get(id)!; return (
            <li><a href={link({ ...pick(id) })}><Dot kind={n.kind} />{n.type === "record" && <span class="id">{shortId(n)}</span>}{n.title}<span class="st">{cap(n.status)}</span></a></li>
          ); })}</ul></>
      )) : <p class="muted">No links to other items yet.</p>}
      <p class="actions">
        <a class="btn" href={node.url}>{node.type === "record" ? "Open full record" : proj?.wiki_url ? "Open project page" : "Open the Projects page"}</a>
        {!isFocus && <a class="btn ghost" href={link({ focus: node.id, sel: node.id })}>Show only what is linked to it</a>}
      </p>
    </section>
  );
}
