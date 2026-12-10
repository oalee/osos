import { useEffect, useMemo, useRef, useState } from "preact/hooks";
import { Data, GNode, KIND_PLURAL, cap, kindLabel, kindRank, shortId } from "./data";
import { go } from "./router";
import { Dot } from "./Panel";

// ranked search over titles, summaries, definitions, ids; "text" is built once
export function searchNodes(nodes: GNode[], q: string, limit = 60): GNode[] {
  const t = q.trim().toLowerCase();
  if (!t) return [];
  const words = t.split(/\s+/);
  const out: [number, GNode][] = [];
  for (const n of nodes) {
    const title = n.title.toLowerCase(), id = n.id.toLowerCase(), disp = (n.display_id ?? "").toLowerCase();
    const body = ((n.summary ?? "") + " " + (n.definition ?? "") + " " + (n.authors ?? "")).toLowerCase();
    let s = 99;
    if (id === t || disp === t || title === t) s = 0;
    else if (title.startsWith(t)) s = 1;
    else if (id.includes(t) || disp === t) s = 2;
    else if (title.includes(t)) s = 3;
    else if (words.every((w) => title.includes(w) || id.includes(w))) s = 4;
    else if (words.every((w) => title.includes(w) || id.includes(w) || body.includes(w))) s = 6;
    if (s < 99) out.push([s * 10 + Math.min(n.level, 4), n]);
  }
  return out.sort((a, b) => a[0] - b[0] || a[1].title.localeCompare(b[1].title)).slice(0, limit).map((x) => x[1]);
}

export function GlobalSearch({ data }: { data: Data }) {
  const [q, setQ] = useState("");
  const [open, setOpen] = useState(false);
  const [act, setAct] = useState(0);
  const ref = useRef<HTMLInputElement>(null);
  const all = useMemo(() => [...data.g.nodes.values()].filter((n) => n.kind !== "area"), [data]);
  const res = useMemo(() => {
    const r = searchNodes(all, q, 40), by = new Map<string, GNode[]>();
    for (const n of r) by.set(n.kind, [...(by.get(n.kind) ?? []), n]);
    const groups = [...by].sort((a, b) => kindRank(a[0]) - kindRank(b[0])).map(([k, l]) => [k, l.slice(0, 6)] as const);
    return { groups, flat: groups.flatMap(([, l]) => l) };
  }, [q, all]);
  useEffect(() => {
    const f = (e: KeyboardEvent) => {
      const t = e.target as HTMLElement;
      if (e.key === "/" && !(t && ["INPUT", "TEXTAREA", "SELECT"].includes(t.tagName))) { e.preventDefault(); ref.current?.focus(); ref.current?.select(); }
    };
    window.addEventListener("keydown", f); return () => window.removeEventListener("keydown", f);
  }, []);
  const choose = (n: GNode) => {
    const h = location.hash.split("?")[1] ?? "", p = new URLSearchParams(location.hash.startsWith("#/map") ? h : "");
    go("/map", { tech: p.get("tech"), works: p.get("works"), focus: n.id });
    setQ(""); setOpen(false); ref.current?.blur();
  };
  let idx = -1;
  return (
    <div class="search gsearch">
      <label class="lab" for="gsearch">Search everything</label>
      <input id="gsearch" ref={ref} type="search" role="combobox" autocomplete="off" placeholder='Search everything ("/")' value={q}
        aria-expanded={open && res.flat.length > 0} aria-controls="gsearch-list" aria-autocomplete="list"
        aria-activedescendant={open && res.flat.length ? "gs-" + act : undefined}
        onInput={(e) => { setQ((e.target as HTMLInputElement).value); setOpen(true); setAct(0); }}
        onFocus={() => setOpen(true)} onBlur={() => setTimeout(() => setOpen(false), 150)}
        onKeyDown={(e) => {
          const n = res.flat.length;
          if (e.key === "ArrowDown") { e.preventDefault(); setAct((act + 1) % Math.max(n, 1)); }
          else if (e.key === "ArrowUp") { e.preventDefault(); setAct((act - 1 + n) % Math.max(n, 1)); }
          else if (e.key === "Enter" && res.flat[act]) { e.preventDefault(); choose(res.flat[act]); }
          else if (e.key === "Escape") { setOpen(false); setQ(""); }
        }} />
      {open && res.flat.length > 0 && (
        <div class="suggest" id="gsearch-list" role="listbox">
          {res.groups.map(([k, l]) => (
            <>
              <div class="grp" role="presentation">{KIND_PLURAL[k] ?? cap(k)}</div>
              {l.map((n) => { idx++; const i = idx; return (
                <div id={"gs-" + i} role="option" aria-selected={i === act} class={"opt " + (i === act ? "on" : "")} onMouseDown={(e) => { e.preventDefault(); choose(n); }}>
                  <Dot kind={n.kind} />{n.type === "record" && <span class="id">{shortId(n)}</span>}<span class="t">{n.title}</span><span class="st">{kindLabel(n.kind)}</span>
                </div>
              ); })}
            </>
          ))}
        </div>
      )}
    </div>
  );
}
