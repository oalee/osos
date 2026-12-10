// Types and loading for the read-only JSON API (tools/api.py writes /api/*.json at every build).
// The knowledge graph (docs/DESIGN.md 5a) has 11 node kinds on four levels; every helper here tolerates unknown kinds,
// missing fields and the older graph shape of earlier versions, so a new kind can never crash the Explorer.
export interface GNode {
  id: string; type: string; kind: string; scope: string | null; audience: "general" | "feature" | "technical" | string;
  status: string | null; level: number; title: string; summary: string; url: string; display_id?: string; topics?: string[];
  definition?: string; source_url?: string | null; broader?: string[];
  key?: string; authors?: string; year?: number; doi?: string | null;
  cost?: string | null; part_of?: string | null; page_url?: string | null;
  note?: string | null; sources?: string[];
  kinds?: string[]; rep?: string; // area nodes (the top of the map): the kinds they gather, and the kind whose colour they use
}
export interface GLink { from: string; to: string; type: string }
export interface Rec {
  id: string; display_id: string; kind: string; status: string; scope: string; audience: string; title: string;
  summary: string; date: string | null; decision: string | null; fields: Record<string, string>;
  claims: { id: string; text: string }[]; url: string;
}
export interface Related { type: string; label: string; direction: "in" | "out"; project: string }
export interface Deliverable { title: string; status?: string; due?: string }
export interface Project {
  slug: string; title: string; status: string; goal: string; topics: string[]; repo: string | null;
  repo_url: string | null; wiki_url: string | null; related: Related[]; deliverables: Deliverable[];
  finance: unknown; records: number; updated: string | null; needs_help?: unknown; funding?: unknown;
}
export interface PlanItem { id: string; phase: string; step: string; status: string; note: string }

export interface KG {
  nodes: Map<string, GNode>; links: GLink[];
  out: Map<string, GLink[]>; inn: Map<string, GLink[]>;
  parents: Map<string, string[]>; children: Map<string, string[]>;
}
export interface Data {
  g: KG; records: Map<string, Rec>; projects: Project[]; plan: PlanItem[]; generatedAt: string; commit: string | null;
}
export interface VersionEntry {
  sha: string; date: string; subject: string; nodes: number; links: number; graph: string; compared_with?: string | null;
  added: string[]; removed: string[]; links_added?: number; links_removed?: number;
}

async function get<T>(path: string): Promise<T> {
  const r = await fetch("/api/" + path, { cache: "no-cache" });
  if (!r.ok) throw new Error("/api/" + path + ": HTTP " + r.status);
  return r.json();
}

// Hierarchy for the semantic-zoom map: a node's parents are the nodes it hangs under. Opening a node shows its children.
// topic -> broader topics; anything -> topic it is about; bug -> what it affects; case study -> its topic; claim -> what it
// supports; work -> topics it is about and whatever cites it; technical item -> what it implements; proposal -> part-of.
// A record also hangs under its project (last resort), so nothing is unreachable.
export function buildKG(allNodes: GNode[], allLinks: GLink[]): KG {
  // technical issues (kind "issue") stay in the decisions log; they are not on the public map
  const rawNodes = allNodes.filter((r) => (r.kind || r.type) !== "issue");
  const gone = new Set(allNodes.filter((r) => (r.kind || r.type) === "issue").map((r) => r.id));
  const links = allLinks.filter((l) => !gone.has(l.from) && !gone.has(l.to));
  const nodes = new Map<string, GNode>();
  for (const r of rawNodes) {
    const n: GNode = { ...r };
    n.kind = n.kind || n.type || "item";
    n.level = typeof n.level === "number" ? n.level : n.kind === "project" ? 2 : n.kind === "work" ? 4 : 3;
    n.audience = n.audience || "general";
    n.title = n.title || n.id; n.summary = n.summary || "";
    nodes.set(n.id, n);
  }
  const ok = links.filter((l) => nodes.has(l.from) && nodes.has(l.to));
  const out = new Map<string, GLink[]>(), inn = new Map<string, GLink[]>(), parents = new Map<string, string[]>();
  for (const id of nodes.keys()) { out.set(id, []); inn.set(id, []); parents.set(id, []); }
  const addP = (c: string, p: string) => { const a = parents.get(c)!; if (c !== p && !a.includes(p)) a.push(p); };
  for (const l of ok) {
    out.get(l.from)!.push(l); inn.get(l.to)!.push(l);
    const f = nodes.get(l.from)!, t = nodes.get(l.to)!;
    switch (l.type) {
      case "broader": case "about": case "affects": case "case-of": case "implements": addP(l.from, l.to); break;
      case "supports": if (f.kind === "claim") addP(l.from, l.to); break;
      case "part-of": if (f.kind === "proposal") addP(l.from, l.to); break;
      case "cites": if (t.kind === "work") addP(l.to, l.from); break;
    }
  }
  for (const n of nodes.values()) if (n.scope && n.scope !== n.id && nodes.get(n.scope)?.kind === "project" && n.kind !== "project") addP(n.id, n.scope);
  // topic tree must follow `broader` only
  const children = new Map<string, string[]>();
  for (const id of nodes.keys()) children.set(id, []);
  for (const [c, ps] of parents) for (const p of ps) children.get(p)!.push(c);
  addAreas(nodes, out, inn, parents, children);
  return { nodes, links: ok, out, inn, parents, children };
}

// The top of the map shows what the site HAS: the projects, plus a few areas that gather the kinds of content.
// Areas are virtual nodes (kind "area", level 0); they are never counted as items and never searched.
export const AREAS: { key: string; title: string; rep: string; kinds: string[]; top?: (n: GNode) => boolean; summary: string }[] = [
  { key: "goal", title: "Goal and ways", rep: "goal", kinds: ["goal", "way"], summary: "What OSOS is for, and the ways we think can get there." },
  { key: "topics", title: "Topics (wiki)", rep: "topic", kinds: ["topic"], top: (n) => n.level === 1, summary: "The explained ideas, from broad disciplines down to single concepts." },
  { key: "claims", title: "Claims and sources", rep: "claim", kinds: ["claim", "case-study", "bug", "work"], summary: "Statements with their evidence, real cases, flaws found, and the papers and books cited." },
  { key: "questions", title: "Questions and problems", rep: "question", kinds: ["question", "problem"], summary: "What is open, and what went wrong." },
  { key: "ideas", title: "Ideas and proposals", rep: "idea", kinds: ["idea", "proposal"], summary: "Directions to explore and costed plans someone can take up." },
  { key: "decisions", title: "Records and decisions", rep: "decision", kinds: ["decision"], summary: "What has been settled, and why." },
  { key: "explorations", title: "Explorations", rep: "exploration", kinds: ["exploration"], summary: "Experiments that tested the ways and led to decisions." },
];
export const areaId = (key: string) => "area/" + key;
export const areaOfKind = (kind: string) => { const a = AREAS.find((x) => x.kinds.includes(kind)); return a ? areaId(a.key) : null; };
function addAreas(nodes: Map<string, GNode>, out: Map<string, GLink[]>, inn: Map<string, GLink[]>, parents: Map<string, string[]>, children: Map<string, string[]>) {
  for (const a of AREAS) {
    const id = areaId(a.key);
    const members = [...nodes.values()].filter((n) => a.kinds.includes(n.kind) && (!a.top || a.top(n))).map((n) => n.id);
    nodes.set(id, { id, type: "area", kind: "area", scope: null, audience: "general", status: null, level: 0, title: a.title, summary: a.summary, url: "", kinds: a.kinds, rep: a.rep });
    out.set(id, []); inn.set(id, []); parents.set(id, []); children.set(id, members);
  }
}

export async function loadData(): Promise<Data> {
  const [g, r, p, s] = await Promise.all([
    get<{ nodes: GNode[]; links: GLink[] }>("graph.json"),
    get<{ records: Rec[] }>("records.json"),
    get<{ projects: Project[] }>("projects.json"),
    get<{ items: PlanItem[]; generated_at: string; commit: string | null }>("status.json"),
  ]);
  return { g: buildKG(g.nodes, g.links), records: new Map(r.records.map((x) => [x.id, x])), projects: p.projects,
    plan: s.items, generatedAt: s.generated_at, commit: s.commit };
}
export async function loadVersions(): Promise<VersionEntry[]> {
  const v = await get<{ versions: VersionEntry[] }>("versions/index.json");
  return v.versions;
}
export async function loadVersionGraph(e: VersionEntry): Promise<KG> {
  const g = await get<{ nodes: GNode[]; links: GLink[] }>(e.graph.replace(/^\/?(api\/)?/, ""));
  return buildKG(g.nodes, g.links);
}

// ---- kinds, colours ----
export const KIND_ORDER = ["goal", "way", "topic", "project", "proposal", "bug", "claim", "case-study", "question", "problem", "idea", "decision", "work"];
export const KIND_LABEL: Record<string, string> = {
  topic: "Topic", project: "Project", proposal: "Proposal", bug: "Bug", claim: "Claim", "case-study": "Case study", work: "Work",
  question: "Question", problem: "Problem", idea: "Idea", decision: "Decision", goal: "Goal", way: "Way", exploration: "Exploration", area: "Area",
};
export const KIND_PLURAL: Record<string, string> = {
  topic: "Topics", project: "Projects", proposal: "Proposals", bug: "Bugs", claim: "Claims", "case-study": "Case studies", work: "Works",
  question: "Questions", problem: "Problems", idea: "Ideas", decision: "Decisions", goal: "Goals", way: "Ways", exploration: "Explorations", area: "Areas",
};
export const KIND_HINT: Record<string, string> = {
  topic: "A discipline or concept", project: "Work with its own repository", proposal: "A costed plan someone can take up",
  bug: "A flaw found in a theory, claim or institution", claim: "A statement backed by sources", "case-study": "A real example",
  work: "A paper or book that is cited", question: "Something open", problem: "Something that went wrong",
  idea: "A direction to explore", decision: "Something settled", goal: "Something we want, stated so it can be measured", way: "A hypothesis about how to reach a goal", exploration: "An experiment that tested a way",
};
// Okabe-Ito based, readable in light and dark; the kind is always also written as text.
export const KIND_COLOR: Record<string, [string, string]> = {
  topic: ["#0b6e6e", "#5cc8c8"], project: ["#3d4455", "#cfd6e4"], proposal: ["#7a4fb0", "#b79cf0"], bug: ["#c0392b", "#ff7b6b"],
  claim: ["#0072b2", "#56b4e9"], "case-study": ["#8a5a2b", "#d9a66b"], work: ["#8590a2", "#8b95a8"],
  question: ["#1e88c8", "#7cc4f0"], problem: ["#d55e00", "#f08a4b"], idea: ["#b8860b", "#f0c040"], decision: ["#00805f", "#3ccf9f"],
  goal: ["#9c1f6b", "#f08cc8"], way: ["#4a5bc4", "#9fb0ff"], exploration: ["#5a7d1e", "#a8d65c"],
};
export const kindColor = (kind: string, dark = false) => (KIND_COLOR[kind] ?? ["#666b78", "#aab0bd"])[dark ? 1 : 0];
export const kindLabel = (k: string) => KIND_LABEL[k] ?? cap(k.replace(/-/g, " "));
export const cap = (s: string | null | undefined) => (s ? s.charAt(0).toUpperCase() + s.slice(1) : "");
export const kindRank = (k: string) => { const i = KIND_ORDER.indexOf(k); return i < 0 ? 99 : i; };

export function resolveId(g: KG, raw: string | null): string | null {
  if (!raw) return null;
  if (g.nodes.has(raw)) return raw;
  const low = raw.toLowerCase();
  for (const id of g.nodes.keys()) {
    const l = id.toLowerCase();
    if (l === low || l === "osos/" + low || l === "topic/" + low) return id;
  }
  return null;
}
export const shortId = (n: GNode) => (n.type === "record" ? n.display_id ?? n.id : n.title);

export const LINK_OUT: Record<string, string> = {
  "depends-on": "Depends on", "part-of": "Part of", answers: "Answers", supersedes: "Replaces", "relates-to": "Related to", supports: "Supports",
  addresses: "Addresses", broader: "Broader topic", about: "About", cites: "Cites", affects: "Affects", contradicts: "Contradicts",
  "case-of": "Case study of", implements: "Implements",
};
export const LINK_IN: Record<string, string> = {
  "depends-on": "Needed by", "part-of": "Contains", answers: "Answered by", supersedes: "Replaced by", "relates-to": "Related to", supports: "Supported by",
  addresses: "Addressed by", broader: "Narrower topics", about: "Items about this", cites: "Cited by", affects: "Affected by", contradicts: "Contradicted by",
  "case-of": "Case studies", implements: "Implemented by",
};

// topic ids below a topic (via broader), including itself
export function descendants(g: KG, id: string, kinds?: string[]): string[] {
  const seen = new Set<string>([id]), q = [id];
  while (q.length) for (const c of g.children.get(q.pop()!) ?? []) if (!seen.has(c)) { seen.add(c); q.push(c); }
  seen.delete(id);
  return [...seen].filter((x) => !kinds || kinds.includes(g.nodes.get(x)!.kind));
}
export function ancestors(g: KG, id: string): string[] {
  const seen = new Set<string>(), q = [id];
  while (q.length) for (const p of g.parents.get(q.pop()!) ?? []) if (!seen.has(p)) { seen.add(p); q.push(p); }
  return [...seen];
}
