import { useEffect, useState } from "preact/hooks";
import { href } from "./router";

// What every screen of the Explorer shares: the record graph (api/graph-views.json), its types, and the small parts drawn the same way everywhere.
// One graph of typed records, seen through views (docs/PLAN-2026-12-11-PROFILES-IDEAS.md section 8). Reads /api/graph-views.json (tools/ideas.py).
// Every screen is the same picture: one thing in the middle, at most nine things around it, tap to move on. Nothing here names a record, a kind,
// a view or a person: kinds, link words, stages, views and filters all come from the file.
export interface N {
  id: string; kind: string; title: string; sentence: string; subject?: string; title_fa?: string; sentence_fa?: string; stage?: string; area?: string; by?: string; why?: string[];
  history?: { date: string; text: string }[]; url?: string; try_url?: string; file?: string; repo?: string; lead?: string[]; author?: boolean; vision?: string; state?: string;
  claims?: { text: string; limits?: string; sources: { ref: string; verdict: string }[] }[]; layman?: string[]; expert?: string[]; limits?: string[];
  proposed_needs?: string[]; moments?: { text: string; status: string; how: string }[]; content?: string; planned?: boolean; group?: string; accept?: string; made_from?: string[];
  by_how?: string; contested?: boolean; challenges?: { id?: string; by: string; date: string; text: string; source?: string; sub?: string; answer?: { state: string; by: string; date: string; reason: string } }[]; decider?: { role: string; line: string; rule?: string; link?: string; process?: string; date?: string }; idea_by?: string; drafted_by?: string; credit?: string[]; path?: { reached: string[]; at: string; words: Record<string, string>; drafts: string[] }; proposal?: unknown; cost?: string; made_by?: string; origin?: { date: string; where: string; link?: string; year?: string }[]; steps?: { does?: string; sees?: string; works?: string; breaks?: string }[]; comments?: { by: string; date: string; text: string; sub?: string }[]; note?: string; tags?: string[]; body?: string; review?: string; guest?: boolean; theme?: string; work?: { title: string; home?: string; costs?: string | null; commits?: number; hours?: number }[];
}
export interface Kind { id: string; label: string; plural: string; label_fa?: string; plural_fa?: string; hue: number; mark: string; hub?: boolean }
export interface Rel { type: string; out: string; in: string; tone: string }
export interface ViewDef { id: string; title: string; sentence: string; kinds?: string[]; area?: string; group_by?: string; visual?: string; root?: string }
export interface GV {
  kinds: Kind[]; relations: Rel[]; any_link: { out: string; in: string; tone: string }; stages: { id: string; label: string }[]; track: string[];
  views: ViewDef[]; home: string; profile: Profile; stage_parts: Part[]; group_rule: { limit: number; then: string[] }; threads: { depth: number; links: { type: string; label: string; parent: string }[] }; ladder: Rung[]; lenses: Lens[]; ladder_page: { title: string; sentence: string }; filters: { kind: string; label: string; depth: number }[]; open_writing: boolean; person_line?: PersonLine; waiting_links?: Record<string, { by: string; keeper: string; since?: string; state: string; reason?: string; date?: string; overdue?: boolean }>; wait_words?: Record<string, string>; challenge_words?: Record<string, string | Record<string, string>>; turn?: Turn; add_choices?: { question: string; items: { id: string; label: string; hint: string; to: string }[] }; decides?: { more: string; conflict: string }; proposal_words?: Record<string, string>; source_words?: Record<string, string>; source_words_fa?: Record<string, string>; propose_form?: ProposeForm; path?: PathCfg; git: { base: string; repo: string } | null; nodes: N[]; edges: [string, string, string][];
}
export interface PersonLine { kinds: string[]; kept_kinds: string[]; by: string; kept: string; first: string; again: string; none: string; where: Record<string, string>; ai: string }
export interface PathCfg { kinds: string[]; steps: { id: string; label: string; track: string }[]; words: Record<string, string | string[]> }
export interface ProposeForm { title: string; for: string; name_label: string; name_hint: string; intro: string; questions: { field: string; label: string; example: string }[]; deliverables: Record<string, string>; at_risk: string; fund: string; licence: string; save: string; step: string; next: string; back: string; send: string; sent: string }
export interface Turn { acts: Record<string, { label: string; hint?: string; to?: string; action?: string; ready?: boolean; kinds?: string[] }>; default: string; by_kind: Record<string, { bar: string[]; more: string[] }> }
export interface LensRow { id: string; title: string; at: "above" | "below"; links: { type: string; out: boolean }[]; written?: boolean; proposals?: boolean; note?: string }
export interface Lens { id: string; kinds: string[]; subject?: string; written_when: { kind: string; field: string; also?: string[] }; outline?: Record<string, string>; outline_fa?: Record<string, string>; words: Record<string, string>; rows: LensRow[] }
export interface Part { label: string; stages: string[] }
export interface Section { id: string; type: string; title: string; kinds?: string[]; group_by?: string; route?: string; compact?: boolean; others?: boolean; parts?: Part[] }
export interface Profile { sections: Section[] }
export interface Rung { id: string; rank: number; title: string; question: string; kinds: string[]; subject?: string; group_by?: string; only?: string; other?: string; bare?: { kind: string; text: string } }
export interface Nb { id: string; type: string; out: boolean }
export interface G extends GV { by: Map<string, N>; adj: Map<string, Nb[]>; kind: Map<string, Kind>; rel: Map<string, Rel>; relOrder: Map<string, number>; stage: Map<string, string> }
export interface Invite { pseudonym: string; question?: { text?: string } }
export interface Item { key: string; to: string; title: string; kind?: string; rel?: string; tone?: string; chip?: string; dashed?: boolean; sub?: string }      // no counts on a card: a card says what a thing is, not how many
export const RING = 8;               // things around the centre; a ninth place is "More"
export const QUIET = new Set(["in-area", "about", "by"]);
export const HUBBED = new Set(["in-area", "by"]);   // (kept for older callers; the record page now reads `hub: true` on a kind)
export const isHub = (g: G, kind: string) => !!g.kind.get(kind)?.hub;       // said in the centre card, so not drawn again around it   // links that are said in the centre or last, never first
export const KEY = "osos.chipin";

let cache: Promise<G | null> | null = null;
let directory: Promise<G | null> | null = null;
export function loadViews(peopleOnly = false): Promise<G | null> {
  if (cache) return cache;
  if (peopleOnly) {
    return directory ??= readGraph("/api/graph-people.json").then(g => g ?? loadViews());
  }
  return cache = readGraph("/api/graph-views.json");
}

function readGraph(url: string): Promise<G | null> {
  return fetch(url, { cache: "no-cache" }).then((r) => (r.ok ? r.json() : null)).then((d: GV | null) => {
    if (!d) return null;
    if (new URLSearchParams(location.search).get("lang") === "fa") {     // the words views.yml and areas.yml have in Farsi replace the English ones; a record's own text stays as written
      for (const k of d.kinds) { if (k.label_fa) k.label = k.label_fa; if (k.plural_fa) k.plural = k.plural_fa; }
      for (const n of d.nodes) if (n.kind === "area") { if (n.title_fa) n.title = n.title_fa; if (n.sentence_fa) n.sentence = n.sentence_fa; }
    }
    const by = new Map(d.nodes.map((n) => [n.id, n] as [string, N])), adj = new Map<string, Nb[]>();
    for (const [a, t, b] of d.edges) {
      if (!by.has(a) || !by.has(b)) continue;
      (adj.get(a) ?? adj.set(a, []).get(a)!).push({ id: b, type: t, out: true });
      (adj.get(b) ?? adj.set(b, []).get(b)!).push({ id: a, type: t, out: false });
    }
    return { ...d, by, adj, kind: new Map(d.kinds.map((k) => [k.id, k] as [string, Kind])), rel: new Map(d.relations.map((r) => [r.type, r] as [string, Rel])),
      relOrder: new Map(d.relations.map((r, i) => [r.type, i] as [string, number])), stage: new Map(d.stages.map((s) => [s.id, s.label] as [string, string])) };
  }).catch(() => null);
}

export function useInvite(): Invite | null {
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

export function useWide(): boolean {
  const q = "(min-width: 900px)";
  const [w, setW] = useState(() => window.matchMedia(q).matches);
  useEffect(() => { const m = window.matchMedia(q), f = () => setW(m.matches); m.addEventListener("change", f); return () => m.removeEventListener("change", f); }, []);
  return w;
}

// ---- marks and chips ----
export function Mark({ g, kind, dashed, big }: { g: G; kind?: string; dashed?: boolean; big?: boolean }) {
  const k = kind ? g.kind.get(kind) : undefined;
  return <span class={"mark" + (dashed ? " dashed" : "") + (big ? " big" : "")} style={{ "--h": String(k?.hue ?? 210) }} aria-hidden="true">{k?.mark ?? "·"}</span>;
}

export function Track({ g, n }: { g: G; n: N }) {
  if (!n.stage) return null;
  const i = g.track.indexOf(n.stage), label = g.stage.get(n.stage) ?? n.stage;
  if (i < 0) return <p class="stnow"><span class={"pill st-" + n.stage}>{label}</span></p>;
  return (
    <ol class="track" aria-label={"Where it stands: " + label}>
      {g.track.map((s, j) => <li class={j < i ? "done" : j === i ? "now" : ""} aria-current={j === i ? "step" : undefined}><span>{g.stage.get(s) ?? s}</span></li>)}
    </ol>
  );
}

// the path of an idea, a solution or a proposal: six steps, each one entered by something that exists (views.yml `path:`); the words sit under the step it has reached
export function Path({ g, n }: { g: G; n: N }) {
  const p = n.path, cfg = g.path;
  if (!p || !cfg) return null;
  const at = cfg.steps.findIndex((s) => s.id === p.at);
  return (
    <div class="path">
      <ol class="track path-steps" aria-label={String(cfg.words.aria ?? "Path")}>
        {cfg.steps.map((s, j) => <li class={p.reached.includes(s.id) ? (j === at ? "now" : "done") : ""} aria-current={j === at ? "step" : undefined}><span>{s.label}{p.reached.includes(s.id) ? <i class="vh">, reached</i> : <i class="vh">, not yet</i>}</span></li>)}
      </ol>
      <p class="small pathw">{cfg.steps.filter((s) => p.words[s.id] && p.reached.includes(s.id)).map((s) => <span><b>{s.label}:</b> {p.words[s.id]}</span>)}</p>
    </div>
  );
}

// ---- what is around a record, in the order of a trail ----
export function neighbours(g: G, id: string): (Nb & { n: N; label: string; tone: string })[] {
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

// ---- one way to say where a thing is, and one way to group things (docs/UX-DESIGN.md sections 2 and 3) ----
export const step = (via: string[], here: string) => [...via.filter((s) => s !== here), here].slice(-6).join(",");
export const toRec = (n: N, via: string[], here: string) => href(n.kind === "person" ? "/people/" + n.id.slice(7) : "/r/" + n.id, { via: step(via, here) });
export const slugOf = (id: string) => id.slice(id.indexOf("/") + 1);
export const recDate = (n: N) => (n.history ?? []).reduce((a, h) => (h.date && (!a || h.date < a) ? h.date : a), "");

export interface Group { key: string; title: string; sentence: string; recs: N[] }
const FIXED = new Set(["area", "theme", "kind", "stage", "year"]);
// Records in groups. area, theme, kind, stage and year read a field; any other word is a kind of record, and a record goes into each group of that kind it is linked to.
export function groupRecords(g: G, by: string, recs: N[], kindOrder: string[] = [], other = "Others"): Group[] {
  const m = new Map<string, N[]>(), put = (k: string, n: N) => { (m.get(k) ?? m.set(k, []).get(k)!).push(n); };
  for (const n of recs) {
    if (by === "area") put(n.area ?? "-", n);
    else if (by === "theme") put(n.theme ?? "-", n);
    else if (by === "kind") put(n.kind, n);
    else if (by === "stage") put(n.stage ?? "-", n);
    else if (by === "year") put(recDate(n).slice(0, 4) || "-", n);
    else {
      const hit = (g.adj.get(n.id) ?? []).filter((x) => g.by.get(x.id)?.kind === by && x.type !== "by").map((x) => x.id);
      if (hit.length) new Set(hit).forEach((h) => put(h, n)); else put("-", n);
    }
  }
  const title = (k: string) => by === "area" ? g.by.get("area/" + k)?.title ?? "No area yet" : by === "stage" ? g.stage.get(k) ?? "Not said" : by === "kind" ? g.kind.get(k)?.plural ?? k
    : by === "year" ? (k === "-" ? "No date" : k) : by === "theme" ? (k === "-" ? other : k) : k === "-" ? other : g.by.get(k)?.title ?? other;
  const sentence = (k: string) => (by === "area" ? g.by.get("area/" + k)?.sentence : !FIXED.has(by) ? g.by.get(k)?.sentence : "") ?? "";
  const order = by === "stage" ? g.stages.map((s) => s.id) : by === "area" ? g.nodes.filter((n) => n.kind === "area").map((n) => n.id.slice(5)) : by === "kind" ? kindOrder
    : by === "year" ? [...m.keys()].sort() : !FIXED.has(by) ? g.nodes.filter((n) => n.kind === by).map((n) => n.id) : [];
  const rank = (k: string) => { const i = order.indexOf(k); return i < 0 ? 999 : i; };
  return [...m.entries()].sort((a, b) => (order.length ? rank(a[0]) - rank(b[0]) : b[1].length - a[1].length) || a[0].localeCompare(b[0])).map(([key, rs]) => ({ key, title: title(key), sentence: sentence(key), recs: rs }));
}

export const partOf = (parts: Part[], stage?: string) => parts.findIndex((p) => stage !== undefined && p.stages.includes(stage));
export function partCounts(parts: Part[], recs: N[]): number[] {
  const c = parts.map(() => 0);
  for (const n of recs) { const i = partOf(parts, n.stage); if (i >= 0) c[i]++; }
  return c;
}

// a group of the profile or the ladder from its address: the records, the title, the way back
export interface Where { owner?: string; key: string; title: string; sentence: string; recs: N[]; parts: Part[]; back: { label: string; to: string }[]; by: string; keyOf: Map<string, string>; titleOf: Map<string, string> }

export const personOf = (g: G, slug: string) => g.by.get("person/" + slug);
export const personRecs = (g: G, p: N, sec: Section) => g.nodes.filter((n) => (sec.kinds ?? []).includes(n.kind) && (n.by === p.id || !!n.credit?.includes(p.id) || (sec.others && n.by && n.by !== p.id && g.by.get(n.by)?.guest)));
export const sectionGroups = (g: G, p: N, sec: Section) => groupRecords(g, sec.group_by ?? "kind", personRecs(g, p, sec), sec.kinds);
export const partsOf = (g: G, sec?: { parts?: Part[] }) => sec?.parts ?? g.stage_parts;
export const groupTo = (base: string, route: string, key: string) => "/" + base + "/" + route + "/" + encodeURIComponent(key);

// the records of a rung of the platform ladder, and its groups
export const rungRecs = (g: G, r: Rung) => g.nodes.filter((n) => r.kinds.includes(n.kind) && (!r.subject || n.subject === r.subject) && (!r.only || (g.adj.get(n.id) ?? []).some((x) => g.by.get(x.id)?.kind === r.only)));
export const rungGroups = (g: G, r: Rung) => (r.group_by ? groupRecords(g, r.group_by, rungRecs(g, r), r.kinds, r.other) : []);
// where a kind of record sits on the ladder: the index of its rung, or -1 when it is not on it
export const rungIndex = (g: G, kind: string) => g.ladder.find((r) => r.kinds.includes(kind))?.rank ?? -1;

export function whereIs(g: G, path: string): Where | null {
  const [head, slug, route, ...k] = path.split("/");
  const key = decodeURIComponent(k.join("/"));
  if (head === "people") {
    const p = personOf(g, slug), sec = g.profile.sections.find((s) => s.type === "groups" && s.route === route);
    if (!p || !sec) return null;
    const groups = sectionGroups(g, p, sec), grp = groups.find((x) => x.key === key);
    if (!grp) return null;
    const keyOf = new Map<string, string>(), titleOf = new Map<string, string>();
    for (const x of groups) { titleOf.set(x.key, x.title); for (const r of x.recs) if (!keyOf.has(r.id)) keyOf.set(r.id, x.key); }
    return { owner: p.id, key: grp.key, title: grp.title, sentence: grp.sentence, recs: grp.recs, parts: partsOf(g, sec), back: [{ label: p.title, to: "/people/" + slug }], by: sec.group_by ?? "kind", keyOf, titleOf };
  }
  if (head === "osos") {
    const r = g.ladder.find((x) => x.id === slug);
    if (!r) return null;
    const groups = rungGroups(g, r), keyOf = new Map<string, string>(), titleOf = new Map<string, string>();
    for (const x of groups) { titleOf.set(x.key, x.title); for (const y of x.recs) if (!keyOf.has(y.id)) keyOf.set(y.id, x.key); }
    const back = [{ label: g.ladder_page.title, to: "/osos" }], by = r.group_by ?? "";
    if (!route) return { key: "", title: r.title, sentence: r.question, recs: rungRecs(g, r), parts: g.stage_parts, back, by, keyOf, titleOf };
    const grp = groups.find((x) => x.key === decodeURIComponent(route));
    if (!grp) return null;
    return { key: grp.key, title: grp.title, sentence: grp.sentence, recs: grp.recs, parts: g.stage_parts, back: [...back, { label: r.title, to: "/osos/" + r.id }], by, keyOf, titleOf };
  }
  return null;
}

// ---- lenses (site/map/views.yml `lenses:`): which rows a kind of record shows, and what "written" means for it ----
export const lensOf = (g: G, kind: string) => g.lenses?.find((l) => l.kinds.includes(kind));
// KI2: a lens (views.yml) may say `subject: world`; it then keeps only the records of that subject (what the records say, never an id)
export const inLens = (lens: Pick<Lens, "kinds" | "subject"> | undefined, n: N): boolean => !lens?.subject || !lens.kinds.includes(n.kind) || n.subject === lens.subject;
export const isWritten = (g: G, n: N): boolean => { const w = lensOf(g, n.kind)?.written_when; const r = n as unknown as Record<string, unknown>; return !!w && (n.kind === w.kind || !!r[w.field] || !!w.also?.some((f) => !!r[f])); };
// the state of a topic in three words (KI3): "with_sources" when its written version is a research note that has claims, "to_read" when it has a text (a note without claims or a page of ours), else "not_written"
export const stateOf = (g: G, n: N): "with_sources" | "to_read" | "not_written" => {
  if (!isWritten(g, n)) return "not_written";
  const w = lensOf(g, n.kind)?.written_when, body = n.kind === w?.kind ? n : n.content ? g.by.get(n.content) : undefined;
  return body?.claims?.length ? "with_sources" : "to_read";
};
