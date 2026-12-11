import { useEffect, useState } from "preact/hooks";
import type { ComponentChildren } from "preact";
import { go, href } from "./router";
import type { Route } from "./router";
import { OpenRow } from "./OpenRow";
import { StoryLines, Strip, useTalk } from "./Discussion";
import type { Around } from "./Discussion";

// One graph of typed records, seen through views (docs/PLAN-2026-12-11-PROFILES-IDEAS.md section 8). Reads /api/graph-views.json (tools/ideas.py).
// Every screen is the same picture: one thing in the middle, at most nine things around it, tap to move on. Nothing here names a record, a kind,
// a view or a person: kinds, link words, stages, views and filters all come from the file.
export interface N {
  id: string; kind: string; title: string; sentence: string; stage?: string; area?: string; by?: string; why?: string[];
  history?: { date: string; text: string }[]; url?: string; try_url?: string; file?: string; repo?: string; lead?: string[]; author?: boolean; vision?: string; state?: string;
  claims?: { text: string; limits?: string; sources: { ref: string; verdict: string }[] }[]; layman?: string[]; expert?: string[]; limits?: string[];
  moments?: { text: string; status: string; how: string }[]; content?: string; planned?: boolean; group?: string; accept?: string; made_from?: string[];
  steps?: { does?: string; sees?: string; works?: string; breaks?: string }[]; comments?: { by: string; date: string; text: string }[]; note?: string; review?: string; guest?: boolean;
}
interface Kind { id: string; label: string; plural: string; hue: number; mark: string }
interface Rel { type: string; out: string; in: string; tone: string }
interface ViewDef { id: string; title: string; sentence: string; kinds?: string[]; area?: string; group_by?: string; visual?: string; root?: string }
interface GV {
  kinds: Kind[]; relations: Rel[]; any_link: { out: string; in: string; tone: string }; stages: { id: string; label: string }[]; track: string[];
  views: ViewDef[]; home: string; filters: { kind: string; label: string; depth: number }[]; open_writing: boolean; git: { base: string; repo: string } | null; nodes: N[]; edges: [string, string, string][];
}
interface Nb { id: string; type: string; out: boolean }
interface G extends GV { by: Map<string, N>; adj: Map<string, Nb[]>; kind: Map<string, Kind>; rel: Map<string, Rel>; relOrder: Map<string, number>; stage: Map<string, string> }
interface Invite { pseudonym: string; question?: { text?: string } }
interface Item { key: string; to: string; title: string; kind?: string; rel?: string; tone?: string; chip?: string; dashed?: boolean; sub?: string }      // no counts on a card: a card says what a thing is, not how many

const RING = 8;               // things around the centre; a ninth place is "More"
const QUIET = new Set(["in-area", "about", "by"]);
const HUBBED = new Set(["in-area", "by"]);       // said in the centre card, so not drawn again around it   // links that are said in the centre or last, never first
const KEY = "osos.chipin";

let cache: Promise<G | null> | null = null;
export function loadViews(): Promise<G | null> {
  return cache ?? (cache = fetch("/api/graph-views.json", { cache: "no-cache" }).then((r) => (r.ok ? r.json() : null)).then((d: GV | null) => {
    if (!d) return null;
    const by = new Map(d.nodes.map((n) => [n.id, n] as [string, N])), adj = new Map<string, Nb[]>();
    for (const [a, t, b] of d.edges) {
      if (!by.has(a) || !by.has(b)) continue;
      (adj.get(a) ?? adj.set(a, []).get(a)!).push({ id: b, type: t, out: true });
      (adj.get(b) ?? adj.set(b, []).get(b)!).push({ id: a, type: t, out: false });
    }
    return { ...d, by, adj, kind: new Map(d.kinds.map((k) => [k.id, k] as [string, Kind])), rel: new Map(d.relations.map((r) => [r.type, r] as [string, Rel])),
      relOrder: new Map(d.relations.map((r, i) => [r.type, i] as [string, number])), stage: new Map(d.stages.map((s) => [s.id, s.label] as [string, string])) };
  }).catch(() => null));
}

function useInvite(): Invite | null {
  const [inv, setInv] = useState<Invite | null>(null);
  useEffect(() => {
    let tok = "";
    try {
      const m = /[?&]i=([A-Za-z0-9_-]{16,80})/.exec(location.search);
      if (m) { tok = m[1]; sessionStorage.setItem(KEY, tok); history.replaceState(null, "", location.pathname + location.hash); }
      else tok = sessionStorage.getItem(KEY) || "";
    } catch { /* no storage: read without the greeting */ }
    if (!tok) return;
    fetch("/say?invite=" + encodeURIComponent(tok), { cache: "no-store" }).then((r) => (r.ok ? r.json() : null)).then((j) => { if (j && j.invite) setInv(j.invite); }).catch(() => {});
  }, []);
  return inv;
}

function useWide(): boolean {
  const q = "(min-width: 900px)";
  const [w, setW] = useState(() => window.matchMedia(q).matches);
  useEffect(() => { const m = window.matchMedia(q), f = () => setW(m.matches); m.addEventListener("change", f); return () => m.removeEventListener("change", f); }, []);
  return w;
}

// ---- the trail: where you came from, kept in the address ----
const stopsOf = (r: Route) => (r.params.get("via") || "").split(",").filter(Boolean);
const routeOf = (stop: string) => (stop.startsWith("v:") ? (stop === "v:" ? "/views" : "/v/" + stop.slice(2)) : stop.startsWith("person/") ? "/people/" + stop.slice(7) : "/r/" + stop);
function stopName(g: G, stop: string): string {
  if (stop === "v:") return "All views";
  if (stop.startsWith("v:")) { const [v, grp] = stop.slice(2).split("/"); const vd = g.views.find((x) => x.id === v); return grp ? groupTitle(g, vd?.group_by, decodeURIComponent(grp)) : vd?.title ?? v; }
  return g.by.get(stop)?.title ?? stop;
}

function Trail({ g, via, here }: { g: G; via: string[]; here: string }) {
  const stops = via.filter((s) => s !== here);
  if (!stops.length && here === "v:") return null;
  const shown = stops.slice(-3);
  const off = stops.length - shown.length;
  return (
    <nav class="trail" aria-label="Where you came from">
      {stops[0] !== "v:" && here !== "v:" && <><a href={href("/views")}>All views</a><i>›</i></>}
      {off > 0 && <><span class="muted">…</span><i>›</i></>}
      {shown.map((s, i) => <><a href={href(routeOf(s), { via: stops.slice(0, off + i).join(",") || null })}>{stopName(g, s)}</a><i>›</i></>)}
    </nav>
  );
}

// ---- marks and chips ----
function Mark({ g, kind, dashed, big }: { g: G; kind?: string; dashed?: boolean; big?: boolean }) {
  const k = kind ? g.kind.get(kind) : undefined;
  return <span class={"mark" + (dashed ? " dashed" : "") + (big ? " big" : "")} style={{ "--h": String(k?.hue ?? 210) }} aria-hidden="true">{k?.mark ?? "·"}</span>;
}

function Track({ g, n }: { g: G; n: N }) {
  if (!n.stage) return null;
  const i = g.track.indexOf(n.stage), label = g.stage.get(n.stage) ?? n.stage;
  if (i < 0) return <p class="stnow"><span class={"pill st-" + n.stage}>{label}</span></p>;
  return (
    <ol class="track" aria-label={"Where it stands: " + label}>
      {g.track.map((s, j) => <li class={j < i ? "done" : j === i ? "now" : ""} aria-current={j === i ? "step" : undefined}><span>{g.stage.get(s) ?? s}</span></li>)}
    </ol>
  );
}

// ---- the picture: a centre and what is around it ----
function Picture({ g, hub, items, wide, tall }: { g: G; hub: ComponentChildren; items: Item[]; wide: boolean; tall?: boolean }) {
  const node = (it: Item, style?: Record<string, string>) => (
    <a class={"nd tone-" + (it.tone ?? "related") + (it.dashed ? " dashed" : "")} href={it.to} style={style}>
      {it.rel && <span class="rel">{it.rel}</span>}
      <span class="ndt"><Mark g={g} kind={it.kind} dashed={it.dashed} />{it.title}</span>
      {it.sub && <span class="sub">{it.sub}</span>}
      {it.chip && <span class="ndm"><span class="chipw">{it.chip}</span></span>}
    </a>
  );
  if (!wide || items.length < 2) {
    return (
      <div class="pic">
        <div class="hub">{hub}</div>
        {items.length > 0 && <div class={"spine" + (items.length < 2 ? " one" : "")}>{items.map((it) => node(it))}</div>}
      </div>
    );
  }
  const n = items.length, pos = items.map((_, i) => { const a = -Math.PI / 2 + ((i + 0.5) / n) * 2 * Math.PI; return [50 + 39 * Math.cos(a), 50 + 40 * Math.sin(a)]; });
  return (
    <div class="pic ring" style={{ height: (n > 6 ? 640 : 560) + (tall ? 90 : 0) + "px" }}>
      <svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
        {items.map((it, i) => <line class={"tone-" + (it.tone ?? "related")} x1="50" y1="50" x2={pos[i][0]} y2={pos[i][1]} vector-effect="non-scaling-stroke" />)}
      </svg>
      <div class="hub">{hub}</div>
      {items.map((it, i) => node(it, { left: pos[i][0] + "%", top: pos[i][1] + "%" }))}
    </div>
  );
}

// ---- what is around a record, in the order of a trail ----
function neighbours(g: G, id: string): (Nb & { n: N; label: string; tone: string })[] {
  const seen = new Set<string>(), out: (Nb & { n: N; label: string; tone: string })[] = [];
  const rows = (g.adj.get(id) ?? []).slice().sort((a, b) => (g.relOrder.get(a.type) ?? 99) - (g.relOrder.get(b.type) ?? 99));
  for (const nb of rows) {
    const n = g.by.get(nb.id);
    if (!n || seen.has(nb.id) || nb.type === "by") continue;
    seen.add(nb.id);
    const r = g.rel.get(nb.type) ?? { ...g.any_link, type: nb.type };
    out.push({ ...nb, n, label: nb.out ? r.out : r.in, tone: r.tone });
  }
  return out;
}
const rest = (total: number, pg: number) => { const r = total - (pg + 1) * RING; return r > 1 ? r : 0; };   // a "More" place is never spent on one last thing

function reach(g: G, from: string, depth: number): Set<string> {
  const seen = new Set([from]); let edge = [from];
  for (let d = 0; d < depth; d++) {
    const next: string[] = [];
    for (const id of edge) for (const nb of g.adj.get(id) ?? []) {
      if (seen.has(nb.id) || (nb.type !== "by" && QUIET.has(nb.type))) continue;
      seen.add(nb.id); next.push(nb.id);
    }
    edge = next;
  }
  return seen;
}

function groupTitle(g: G, by: string | undefined, key: string): string {
  if (by === "area") return g.by.get("area/" + key)?.title ?? "No area yet";
  if (by === "stage") return g.stage.get(key) ?? "Not said";
  if (by === "kind") return g.kind.get(key)?.plural ?? key;
  return g.by.get(key)?.title ?? (key === "-" ? "Others" : key);
}

function viewRecords(g: G, v: ViewDef, only: Set<string> | null): N[] {
  const kinds = new Set(v.kinds ?? []);
  return g.nodes.filter((n) => kinds.has(n.kind) && (!v.area || n.area === v.area) && (!only || only.has(n.id)));
}
function groupsOf(g: G, v: ViewDef, recs: N[]): [string, N[]][] {
  const m = new Map<string, N[]>(), put = (k: string, n: N) => { (m.get(k) ?? m.set(k, []).get(k)!).push(n); };
  for (const n of recs) {
    if (v.group_by === "area") put(n.area ?? "-", n);
    else if (v.group_by === "stage") put(n.stage ?? "-", n);
    else if (v.group_by === "kind") put(n.kind, n);
    else if (v.group_by === "persona" || v.group_by === "project") {
      const hit = [...reach(g, n.id, 1)].filter((x) => g.by.get(x)?.kind === v.group_by);
      if (hit.length) hit.forEach((h) => put(h, n)); else put("-", n);
    } else put("-", n);
  }
  const order = v.group_by === "stage" ? g.stages.map((s) => s.id) : v.group_by === "area" ? g.nodes.filter((n) => n.kind === "area").map((n) => n.id.slice(5)) : [];
  return [...m.entries()].sort((a, b) => (order.length ? (order.indexOf(a[0]) + 99) % 99 - (order.indexOf(b[0]) + 99) % 99 : b[1].length - a[1].length));
}

// ---- screens ----
export function Views({ route }: { route: Route }) {
  const [g, setG] = useState<G | null | undefined>(undefined);
  const inv = useInvite(), wide = useWide();
  useEffect(() => { loadViews().then(setG); }, []);
  useEffect(() => { window.scrollTo(0, 0); }, [route.path, route.params.get("pg")]);
  // old addresses: an area of the ideas view is now the author's profile (the group screen comes with the profile rebuild)
  useEffect(() => {
    if (!g || !(route.path.startsWith("/v/ideas") || route.path.startsWith("/ideas/"))) return;
    const who = g.nodes.find((n) => n.kind === "person" && n.author) ?? g.nodes.find((n) => n.kind === "person");
    if (who) go("/people/" + who.id.slice(7), {}, true);
  }, [g, route.path]);
  if (g === undefined) return <p class="muted pad" role="status">Loading…</p>;
  if (g === null) return <div class="page ideas"><h1>Ideas</h1><p class="lead">The ideas are not published yet.</p></div>;
  const p = route.path, via = stopsOf(route), flt = route.params.get("for"), pg = Math.max(0, +(route.params.get("pg") ?? 0) || 0);
  const ff = flt ? g.filters.find((x) => x.kind === g.by.get(flt)?.kind) : null;
  const only = flt && ff ? reach(g, flt, ff.depth) : null;
  const ctx = { g, via, wide, flt, only, pg, inv };
  const rec = (id: string) => (g.by.has(id) ? <Record {...ctx} n={g.by.get(id)!} /> : <Missing />);
  let body;
  if (p.startsWith("/r/")) body = rec(decodeURIComponent(p.slice(3)));
  else if (p.startsWith("/idea/")) body = rec(decodeURIComponent(p.slice(6)));
  else if (p.startsWith("/people/")) body = rec("person/" + decodeURIComponent(p.slice(8).split("/")[0]));
  else if (p === "/views") body = <Hub {...ctx} />;
  else {
    const parts = p.startsWith("/v/") ? p.slice(3).split("/") : p.startsWith("/ideas/") ? ["ideas", p.slice(7)] : [g.home];
    const v = g.views.find((x) => x.id === parts[0]);
    if (!v) body = <Missing />;
    else if (v.visual === "tree") body = <Tree {...ctx} v={v} at={parts[1] ? decodeURIComponent(parts.slice(1).join("/")) : null} learn={route.params.get("learn")} />;
    else if (v.visual === "seats") { const who = g.nodes.find((n) => n.kind === "person" && n.author) ?? g.nodes.find((n) => n.kind === "person"); body = who ? <Record {...ctx} n={who} /> : <Missing />; }
    else body = <ViewScreen {...ctx} v={v} group={parts[1] ? decodeURIComponent(parts.slice(1).join("/")) : null} />;
  }
  return <div class={"page ideas" + (wide ? " wide" : "")}>{body}</div>;
}

interface Ctx { g: G; via: string[]; wide: boolean; flt: string | null; only: Set<string> | null; pg: number; inv: Invite | null }

function Missing() {
  return <><h1>Not found</h1><p class="lead">There is no such page here.</p><a class="btn" href={href("/people")}>Back to the people</a></>;
}

const step = (via: string[], here: string) => [...via.filter((s) => s !== here), here].slice(-6).join(",");
const toRec = (n: N, via: string[], here: string) => href(n.kind === "person" ? "/people/" + n.id.slice(7) : "/r/" + n.id, { via: step(via, here) });

function Next({ to, title }: { to?: string; title?: string }) {
  return to && title ? <p class="next"><a class="btn" href={to}>Next: {title}</a></p> : null;
}

function Filter({ g, flt, path }: { g: G; flt: string | null; path: string }) {
  const groups = g.filters.map((f) => ({ f, rows: g.nodes.filter((n) => n.kind === f.kind && !n.guest) })).filter((x) => x.rows.length);
  if (!groups.length) return null;
  return (
    <label class="flt"><span>Show what is connected to</span>
      <select value={flt ?? ""} onChange={(e) => { location.hash = href(path, { for: (e.target as HTMLSelectElement).value || null }); }}>
        <option value="">everything</option>
        {groups.map((x) => <optgroup label={x.f.label}>{x.rows.slice(0, 10).map((n) => <option value={n.id}>{n.title}</option>)}</optgroup>)}
      </select>
    </label>
  );
}

function Hub({ g, via, wide, flt, only }: Ctx) {
  const rows = g.views.map((v) => ({ v, n: v.visual === "seats" ? g.nodes.filter((x) => x.kind === "person").length : viewRecords(g, v, only).length })).filter((x) => x.n > 0);     // a view with nothing in it is not offered
  const who = flt ? g.by.get(flt) : null;
  const items: Item[] = rows.slice(0, RING + 2).map(({ v }) => ({ key: v.id, to: href(v.visual === "seats" ? "/people" : "/v/" + v.id, { for: v.visual === "seats" ? null : flt, via: "v:" }), title: v.title, kind: v.visual === "seats" ? "person" : v.kinds?.[0], tone: "needs" }));
  return (
    <>
      <Trail g={g} via={via} here="v:" />
      <Picture g={g} wide={wide} items={items} hub={<>
        <h1>{who ? who.title + ": everything connected" : "Everything, seen in different ways"}</h1>
        <p class="lead">One set of connected records. Each view shows the same records from another side.</p>
        <Filter g={g} flt={flt} path="/views" />
      </>} />
      <Next to={items[0]?.to} title={items[0]?.title} />
    </>
  );
}

function StageBar({ g, groups }: { g: G; groups: [string, N[]][] }) {
  return <div class="sbar" aria-hidden="true">{groups.map(([k, rows]) => <span class={"st-" + k} style={{ flexGrow: String(rows.length) }} title={g.stage.get(k) ?? k} />)}</div>;
}

function ViewScreen({ g, via, wide, flt, only, pg, v, group }: Ctx & { v: ViewDef; group: string | null }) {
  const recs = viewRecords(g, v, only), groups = groupsOf(g, v, recs), flat = v.group_by === "none" || !v.group_by || groups.length === 1;
  const here = "v:" + v.id + (group ? "/" + encodeURIComponent(group) : ""), path = "/v/" + v.id + (group ? "/" + encodeURIComponent(group) : "");
  const who = flt ? g.by.get(flt) : null;
  let items: Item[], title = v.title, lead = v.sentence, more = 0;
  if (group || flat) {
    const rows = (group ? groups.find((x) => x[0] === group)?.[1] : recs) ?? [];
    if (group) { title = groupTitle(g, v.group_by, group); lead = (v.group_by === "area" ? g.by.get("area/" + group)?.sentence : "") || v.title; }
    more = rest(rows.length, pg);
    items = rows.slice(pg * RING, pg * RING + RING + (more ? 0 : 1)).map((n) => ({ key: n.id, to: toRec(n, via, here), title: n.title, kind: n.kind, chip: v.group_by === "stage" ? undefined : n.stage ? g.stage.get(n.stage) : undefined, tone: "related" }));
    if (more > 0) items.push({ key: "more", to: href(path, { for: flt, via: via.join(",") || null, pg: String(pg + 1) }), title: "More", tone: "needs", dashed: true });
  } else {
    items = groups.slice(0, RING + 1).map(([k]) => ({ key: k, to: href("/v/" + v.id + "/" + encodeURIComponent(k), { for: flt, via: step(via, here) }), title: groupTitle(g, v.group_by, k), kind: v.group_by === "area" ? "area" : v.group_by === "kind" ? k : v.kinds?.[0], tone: "needs" }));
  }
  return (
    <>
      <Trail g={g} via={via} here={here} />
      <Picture g={g} wide={wide} items={items} hub={<>
        <h1>{title}</h1>
        <p class="lead">{lead}{who ? " Only what is connected to " + who.title + "." : ""}</p>
        {!group && !flat && v.visual === "track" && <StageBar g={g} groups={groups} />}
        {!group && <Filter g={g} flt={flt} path={path} />}
        {recs.length === 0 && <p class="muted">Nothing here is connected to {who?.title ?? "that"}.</p>}
      </>} />
      {pg > 0 && <p><a href={href(path, { for: flt, via: via.join(",") || null, pg: pg > 1 ? String(pg - 1) : null })}>‹ Earlier ones</a></p>}
      <Next to={items[0]?.to} title={items[0]?.title} />
    </>
  );
}

function Seats({ g, via, here, inv }: { g: G; via: string[]; here: string; inv: Invite | null }) {
  const people = g.nodes.filter((n) => n.kind === "person" && !n.guest), seats = g.nodes.filter((n) => n.kind === "seat");
  const ini = (s: string) => s.split(" ").map((w) => w[0]).join("").slice(0, 2).toUpperCase();
  return (
    <nav class="seats" aria-label="People">
      {people.map((n) => <a href={href("/people/" + n.id.slice(7))} aria-current={n.id === here ? "page" : undefined}><span class="av">{ini(n.title)}</span><span class="sn">{n.title}</span></a>)}
      {inv && <span class="you"><span class="av">{ini(inv.pseudonym)}</span><span class="sn">You · {inv.pseudonym}</span></span>}
      {seats.map((n) => <a class="empty" href={href("/r/" + n.id, { via: step(via, here) })} aria-current={n.id === here ? "page" : undefined}><span class="av" /><span class="sn">{n.title}<small>{n.state}</small></span></a>)}
    </nav>
  );
}

function Record({ g, via, wide, pg, inv, n }: Ctx & { n: N }) {
  const person = n.kind === "person", seat = n.kind === "seat";
  const all = neighbours(g, n.id);
  const lead = (n.lead ?? []).map((id) => g.by.get(id)).filter(Boolean) as N[];
  const who = n.by ? g.by.get(n.by) : null;
  const vision = n.vision ? g.by.get(n.vision) : null;
  let items: Item[];
  if (person && lead.length) {
    items = lead.slice(0, RING).map((x) => ({ key: x.id, to: toRec(x, via, n.id), title: x.title, kind: x.kind, chip: x.stage ? g.stage.get(x.stage) : undefined, tone: "why" }));
    items.push({ key: "all", to: href("/views", { for: n.id, via: step(via, n.id) }), title: "Everything " + n.title + " raised", tone: "needs", dashed: true });
  } else {
    const flip = n.kind === "area" || person || seat;   // an area, a person or a seat is itself the centre of those links
    const loud = all.filter((x) => !QUIET.has(x.type)), quiet = all.filter((x) => QUIET.has(x.type) && (flip ? !(person && x.type === "by") : !HUBBED.has(x.type)));
    const rows = [...loud, ...quiet], more = rest(rows.length, pg);
    items = rows.slice(pg * RING, pg * RING + RING + (more ? 0 : 1)).map((x) => ({ key: x.id, to: toRec(x.n, via, n.id), title: x.n.title, kind: x.n.kind, rel: x.label, tone: x.tone, chip: x.n.stage ? g.stage.get(x.n.stage) : undefined, dashed: x.n.kind === "seat" }));
    if (more > 0) items.push({ key: "more", to: href(person ? "/people/" + n.id.slice(7) : "/r/" + n.id, { via: via.join(",") || null, pg: String(pg + 1) }), title: "More links", tone: "needs", dashed: true });
  }
  const seenBefore = new Set([...via, n.id]);
  const nx = items.find((it) => it.key !== "more" && it.key !== "all" && !seenBefore.has(it.key));
  const k = g.kind.get(n.kind);
  const q = person && n.author ? inv?.question?.text : undefined;
  const found = useTalk(n.id);           // the discussion behind this record, when the public record holds one
  const around: Around = { title: (id) => g.by.get(id)?.title, sentence: (id) => g.by.get(id)?.sentence, to: (id) => (g.by.has(id) ? toRec(g.by.get(id)!, via, n.id) : undefined), page: n.url, git: g.git?.base };
  const openRow = !person && !seat && n.kind !== "area" && <OpenRow n={n} kindLabel={(k?.label ?? "record").toLowerCase()} open={g.open_writing} mode={n.kind === "problem" || n.kind === "question" ? "asks" : "idea"} />;
  const came = found && <Strip talk={found.talk} talks={found.talks} around={around}>{openRow}</Strip>;      // the strip ends in the comment row
  const detail = (
    <div class="detail">
      {q && <section><h2>{n.title} asks you</h2><p>{q}</p></section>}
      {(n.why?.length ?? 0) > 0 && <section><h2>Why</h2>{n.why!.map((w) => <p class="quote">{w}</p>)}</section>}
      {(n.steps?.length ?? 0) > 0 && <section><h2>Step by step</h2><ol class="steps">{n.steps!.map((st) => <li class={"w-" + (st.works ?? "untested")}><b>{st.does}</b>{st.sees && <span>Sees: {st.sees}</span>}{st.breaks && <span class="brk">Stops here: {st.breaks}</span>}<em>{WORKS[st.works ?? ""] ?? st.works}</em></li>)}</ol></section>}
      {n.note && <section><h2>Where it stands today</h2><p>{n.note}</p></section>}
      {n.accept && <section><h2>Done when</h2><p>{n.accept}</p></section>}
      {(n.made_from?.length ?? 0) > 0 && <section><h2>Made from</h2><p>{n.made_from!.join(" · ")}</p></section>}
      <Knowledge g={g} n={n} via={via} />
      {!found && (n.history?.length ?? 0) > 0 && <section><h2>Its story so far</h2><ol class="hist">{n.history!.map((h) => <li><time>{h.date}</time><span>{h.text.charAt(0).toUpperCase() + h.text.slice(1)}</span></li>)}</ol></section>}
      {found ? !wide && came : openRow}
      <Links g={g} n={n} />
    </div>
  );
  return (
    <>
      <Trail g={g} via={via} here={n.id} />
      {(person || seat) && <Seats g={g} via={via} here={n.id} inv={inv} />}
      <div class={wide ? "cols" : ""}>
        <div>
          <Picture g={g} wide={wide} items={items} tall={!!found} hub={<>
            <p class="kind"><Mark g={g} kind={n.kind} dashed={seat} />{k?.label}{n.group ? " · " + n.group : ""}{n.area && g.by.get("area/" + n.area) ? <> · <a href={toRec(g.by.get("area/" + n.area)!, via, n.id)}>{g.by.get("area/" + n.area)!.title}</a></> : null}</p>
            <h1>{n.title}</h1>
            {person && <p class="muted small">The real name is not stored.</p>}
            {seat && <p class="lead">{n.state}. Their ideas will appear here when they join; nothing is shown for them until then.</p>}
            {n.sentence && <p class="lead">{n.sentence}</p>}
            {vision && <p class="vis"><b>{vision.title}.</b> {vision.sentence}</p>}
            {who && <p class="byl">By <a href={toRec(who, via, n.id)}>{who.title}</a></p>}
            <Track g={g} n={n} />
            {found && <StoryLines talk={found.talk} around={around} />}
          </>} />
          {pg > 0 && <p><a href={href(person ? "/people/" + n.id.slice(7) : "/r/" + n.id, { via: via.join(",") || null, pg: pg > 1 ? String(pg - 1) : null })}>‹ Earlier links</a></p>}
          <Next to={nx?.to} title={nx?.title} />
        </div>
        {detail}
      </div>
      {wide && came}
    </>
  );
}

const WORKS: Record_<string> = { yes: "Works", part: "Works in part", no: "Does not work yet", untested: "Built, not tried by a person" };
type Record_<T> = { [k: string]: T };

// the same foot on every record: try it, the full page, and its source in the public Git record (made from the record's own file)
function Links({ g, n }: { g: G; n: N }) {
  const src = g.git && (n.repo ? g.git.base + "/" + n.repo : n.file ? g.git.base + "/" + g.git.repo + "/src/branch/main/" + n.file : null);
  if (!n.url && !n.try_url && !src) return null;
  return <p class="small links">{n.try_url && <a href={n.try_url}>Try it</a>}{n.url && <a href={n.url}>Open the full page</a>}{src && <a href={src}>Source in Git</a>}</p>;
}

// ---- the written knowledge of a topic: plain words first, then the claims with their sources ----
function Knowledge({ g, n, via }: { g: G; n: N; via: string[] }) {
  const [deep, setDeep] = useState(false);
  useEffect(() => setDeep(false), [n.id]);
  if (!n.layman?.length && !n.claims?.length) return null;
  const both = (n.layman?.length ?? 0) > 0 && (n.claims?.length ?? 0) > 0;
  const used = neighbours(g, n.id).filter((x) => x.type === "from-project" || x.type === "about");
  return (
    <>
      {both && (
        <p class="two" role="group" aria-label="Version">
          <button type="button" aria-pressed={!deep} onClick={() => setDeep(false)}>Plain</button>
          <button type="button" aria-pressed={deep} onClick={() => setDeep(true)}>Expert, with sources</button>
        </p>
      )}
      {(n.layman?.length ?? 0) > 0 && !(both && deep) && <section class={both ? "flat" : ""}><h2>In plain words</h2>{n.layman!.map((t) => (t.startsWith("- ") ? <ul class="claims">{t.split("\n").map((l) => <li>{l.replace(/^- /, "")}</li>)}</ul> : <p>{t}</p>))}</section>}
      {(n.claims?.length ?? 0) > 0 && (!both || deep) && (
        <section class={both ? "flat" : ""}>
          <div class="deep">
            <h2>What the sources say</h2>
            {n.expert?.map((t) => <p>{t}</p>)}
            <ol class="claims">{n.claims!.map((c) => (
              <li>{c.text}{c.limits && <span class="muted small"> Limits: {c.limits}</span>}
                <ul>{c.sources.map((x) => <li class="small">{x.ref}{x.verdict && <span class="muted"> · {x.verdict}</span>}</li>)}</ul></li>
            ))}</ol>
            {(n.limits?.length ?? 0) > 0 && <><h3>What the sources do not show</h3><ul class="claims">{n.limits!.map((t) => <li class="small">{t}</li>)}</ul></>}
          </div>
          {n.review && <p class="muted small">{n.review}.</p>}
        </section>
      )}
      {(n.moments?.length ?? 0) > 0 && <section><h2>Key moments</h2><ol class="hist">{n.moments!.map((h) => <li><time>{h.how}{h.status ? " · " + h.status : ""}</time><span>{h.text}</span></li>)}</ol></section>}
      {used.length > 0 && <section><h2>Used by</h2><p class="small links">{used.slice(0, 8).map((x) => <a href={toRec(x.n, via, n.id)}>{x.n.title}</a>)}</p></section>}
    </>
  );
}

// ---- the knowledge tree: one branch at a time, the path from the trunk on top ----
function Tree({ g, wide, pg, v, at }: Ctx & { v: ViewDef; at: string | null; learn: string | null }) {
  const [q, setQ] = useState("");
  useEffect(() => setQ(""), [at]);
  const kids = (id: string) => (g.adj.get(id) ?? []).filter((x) => x.type === "branch" && !x.out).map((x) => g.by.get(x.id)!).filter(Boolean);
  const ups = (id: string) => (g.adj.get(id) ?? []).filter((x) => x.type === "branch" && x.out).map((x) => x.id);
  const memo = new Map<string, Set<string>>();
  const under = (id: string, seen: Set<string>): Set<string> => {          // the written topics on this branch, each counted once
    if (memo.has(id)) return memo.get(id)!;
    const out = new Set<string>();
    if (seen.has(id)) return out;
    seen.add(id);
    const n = g.by.get(id);
    if (n && (n.kind === "research" || n.content)) out.add(n.content ?? n.id);
    for (const k of kids(id)) under(k.id, seen).forEach((x) => out.add(x));
    memo.set(id, out); return out;
  };
  const written = (id: string) => under(id, new Set()).size;
  const root = g.by.get("topic/" + v.root) ?? g.nodes.find((n) => n.kind === "topic" && !ups(n.id).length);
  const n = (at && g.by.get(at)) || root;
  if (!n || !root) return <Missing />;
  const path: N[] = []; { let cur = n.id; const seen = new Set([cur]); while (cur !== root.id) { const u = ups(cur).sort((a, b) => written(b) - written(a))[0]; if (!u || seen.has(u)) break; seen.add(u); path.unshift(g.by.get(u)!); cur = u; } }
  const body = n.content ? g.by.get(n.content) ?? n : n;
  const to = (x: N) => href("/v/" + v.id + "/" + x.id);
  const rows = kids(n.id).sort((a, b) => written(b.id) - written(a.id) || a.title.localeCompare(b.title));
  const more = rest(rows.length, pg);
  const items: Item[] = rows.slice(pg * RING, pg * RING + RING + (more ? 0 : 1)).map((x) => {
    const w = written(x.id), sub = kids(x.id);
    return { key: x.id, to: to(x), title: x.title, kind: w ? (x.kind === "research" || x.content ? "research" : "topic") : undefined, dashed: !w, tone: w ? "made" : "needs",
      chip: w ? "written" : "not written yet", sub: wide && sub.length ? sub.slice(0, 3).map((k) => k.title).join(" · ") + (sub.length > 3 ? " …" : "") : undefined };
  });
  if (more > 0) items.push({ key: "more", to: href("/v/" + v.id + "/" + n.id, { pg: String(pg + 1) }), title: "More branches", tone: "needs", dashed: true });
  const first: N[] = []; { const seen = new Set<string>([body.id, n.id]); const walk = (id: string) => { for (const x of g.adj.get(id) ?? []) if (x.type === "prerequisite" && x.out && !seen.has(x.id)) { seen.add(x.id); const t = g.by.get(x.id)!; walk(t.content ?? t.id); walk(t.id); first.push(t); } }; walk(body.id); if (body.id !== n.id) walk(n.id); }
  const ql = q.trim().toLowerCase();
  const found = ql.length > 1 ? g.nodes.filter((x) => (x.kind === "topic" || x.kind === "research") && x.title.toLowerCase().includes(ql)).sort((a, b) => written(b.id) - written(a.id)).slice(0, 5) : [];
  const has = body.kind === "research";
  const w = written(n.id);
  return (
    <>
      <nav class="trail" aria-label="The path from the trunk">
        <a href={href("/views")}>All views</a><i>›</i>
        {path.length > 2 && <><span class="muted">…</span><i>›</i></>}
        {path.slice(-2).map((x) => <><a href={to(x)}>{x.title}</a><i>›</i></>)}
      </nav>
      <div class={wide && has ? "cols" : ""}>
        <div>
          <Picture g={g} wide={wide} items={items} hub={<>
            <p class="kind"><Mark g={g} kind={has ? "research" : "topic"} dashed={!w} />{n.id === root.id ? v.title + " · the trunk" : rows.length ? "A branch of " + (path[path.length - 1]?.title ?? root.title) : "A topic of " + (path[path.length - 1]?.title ?? root.title)}</p>
            <h1>{n.title}</h1>
            {(body.sentence || n.sentence) && <p class="lead">{body.sentence || n.sentence}</p>}
            {!w && <p class="muted">Not written yet. {n.note && n.note !== "Not written yet." ? n.note.replace("Not written yet. ", "") + " " : ""}You can propose it or offer to write it below.</p>}
            {w > 0 && !has && <p class="muted small">Faint branches are not written yet.</p>}
            {first.length > 0 && <div class="first"><b>First understand</b><ol>{first.map((x) => <li><a href={to(x)}>{x.title}</a>{written(x.id) ? "" : <span class="muted"> · not written yet</span>}</li>)}</ol></div>}
            {n.id === root.id && (
              <label class="flt"><span>I want to learn</span>
                <input type="search" value={q} placeholder="a topic, for example video" onInput={(e) => setQ((e.target as HTMLInputElement).value)} />
              </label>
            )}
            {found.length > 0 && <p class="found">{found.map((x) => <a href={to(x)}>{x.title}{written(x.id) ? "" : " (not written yet)"}</a>)}</p>}
            {ql.length > 1 && !found.length && <p class="muted small">No topic with that name yet. You can propose it below.</p>}
          </>} />
          {pg > 0 && <p><a href={href("/v/" + v.id + "/" + n.id, { pg: pg > 1 ? String(pg - 1) : null })}>‹ Earlier branches</a></p>}
          {!has && <Next to={items.find((i) => !i.dashed)?.to} title={items.find((i) => !i.dashed)?.title} />}
        </div>
        <div class="detail">
          <Knowledge g={g} n={body} via={[]} />
          <OpenRow n={body} kindLabel="topic" open={g.open_writing} mode={w ? "topic" : "unwritten"} />
          <Links g={g} n={body} />
        </div>
      </div>
    </>
  );
}
