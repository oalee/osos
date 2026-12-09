// Types and loading for the read-only JSON API (tools/api.py writes /api/*.json at every build).
export interface GNode {
  id: string; type: "project" | "record"; kind: string; scope: string; audience: "general" | "feature" | "technical";
  status: string; title: string; url: string; summary: string; display_id?: string; topics?: string[];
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
  finance: unknown; records: number; updated: string | null;
}
export interface PlanItem { id: string; phase: string; step: string; status: string; note: string }
export interface Data {
  nodes: Map<string, GNode>; links: GLink[]; adj: Map<string, Set<string>>; records: Map<string, Rec>;
  projects: Project[]; plan: PlanItem[]; generatedAt: string; commit: string | null;
}

async function get<T>(name: string): Promise<T> {
  const r = await fetch("/api/" + name + ".json", { cache: "no-cache" });
  if (!r.ok) throw new Error("/api/" + name + ".json: HTTP " + r.status);
  return r.json();
}

export async function loadData(): Promise<Data> {
  const [g, r, p, s] = await Promise.all([
    get<{ nodes: GNode[]; links: GLink[]; generated_at: string; commit: string | null }>("graph"),
    get<{ records: Rec[] }>("records"),
    get<{ projects: Project[] }>("projects"),
    get<{ items: PlanItem[]; generated_at: string; commit: string | null }>("status"),
  ]);
  const nodes = new Map(g.nodes.map((n) => [n.id, n]));
  const adj = new Map<string, Set<string>>();
  for (const n of g.nodes) adj.set(n.id, new Set());
  for (const l of g.links) { adj.get(l.from)?.add(l.to); adj.get(l.to)?.add(l.from); }
  return { nodes, links: g.links, adj, records: new Map(r.records.map((x) => [x.id, x])), projects: p.projects,
    plan: s.items, generatedAt: s.generated_at, commit: s.commit };
}

export const KINDS = ["question", "problem", "idea", "decision", "project"] as const;
export const KIND_LABEL: Record<string, string> = { question: "Question", problem: "Problem", idea: "Idea", decision: "Decision", project: "Project" };
export const KIND_PLURAL: Record<string, string> = { question: "Questions", problem: "Problems", idea: "Ideas", decision: "Decisions", project: "Projects" };
// Okabe-Ito based, readable in both colour schemes; kind is also always written as text.
export const KIND_COLOR: Record<string, [string, string]> = {
  question: ["#0072b2", "#56b4e9"], problem: ["#d55e00", "#f08a4b"], idea: ["#b8860b", "#f0c040"],
  decision: ["#00805f", "#3ccf9f"], project: ["#444b5a", "#cfd6e4"],
};
export const cap = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);

export function resolveId(data: Data, raw: string | null): string | null {
  if (!raw) return null;
  if (data.nodes.has(raw)) return raw;
  const low = raw.toLowerCase();
  for (const id of data.nodes.keys()) {
    if (id.toLowerCase() === low || id.toLowerCase() === "osos/" + low) return id;
  }
  return null;
}
export const shortId = (n: GNode) => (n.type === "record" ? n.display_id ?? n.id : n.title);
