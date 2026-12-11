import type { G, Group, N, Part } from "./common";
import { QUIET, partCounts } from "./common";

// A tile is one group: its name, how many, a bar of how far it has come, the first three titles, and the group it is most linked with (docs/UX-DESIGN.md section 3).
// The whole tile is one link. A bar part has a width by count (at least 8 px), a word on focus and the same words in a hidden sentence.

export function keysOf(groups: Group[]) {
  const keyOf = new Map<string, string>(), titleOf = new Map<string, string>();
  for (const x of groups) { titleOf.set(x.key, x.title); for (const r of x.recs) if (!keyOf.has(r.id)) keyOf.set(r.id, x.key); }
  return { keyOf, titleOf };
}

// the other group with most links to this group's records; nothing when there are none
export function linkedWith(g: G, grp: Group, keyOf: Map<string, string>, titleOf: Map<string, string>): { title: string; n: number } | null {
  const c = new Map<string, number>();
  for (const r of grp.recs) for (const nb of g.adj.get(r.id) ?? []) {
    const k = keyOf.get(nb.id);
    if (k === undefined || k === grp.key || QUIET.has(nb.type)) continue;
    c.set(k, (c.get(k) ?? 0) + 1);
  }
  let best: [string, number] | null = null;
  for (const e of c) if (!best || e[1] > best[1]) best = e;
  return best && best[1] > 0 ? { title: titleOf.get(best[0]) ?? "", n: best[1] } : null;
}

export function sum(parts: Part[], counts: number[]): string {
  return parts.map((p, i) => (counts[i] ? counts[i] + " " + p.label.toLowerCase() : "")).filter(Boolean).join(", ");
}

export function StageParts({ parts, recs }: { parts: Part[]; recs: N[] }) {
  const c = partCounts(parts, recs);
  if (!c.some(Boolean)) return null;
  return (
    <>
      <span class="pbar" aria-hidden="true">{parts.map((p, i) => c[i] > 0 && <span class={"part part-" + i} style={{ flexGrow: String(c[i]) }} title={p.label + ": " + c[i]} />)}</span>
      <span class="vh">{sum(parts, c)}.</span>
    </>
  );
}

interface TileProps { g: G; grp: Group; to: string; parts: Part[]; lead?: string[]; link?: { title: string; n: number } | null; compact?: boolean }
export function Tile({ g, grp, to, parts, lead = [], link, compact }: TileProps) {
  const rank = (n: N) => { const i = lead.indexOf(n.id); return i < 0 ? 99 : i; };
  const first = grp.recs.slice().sort((a, b) => rank(a) - rank(b)).slice(0, 3), more = grp.recs.length - first.length;
  const c = partCounts(parts, grp.recs);
  return (
    <a class={"tile" + (compact ? " compact" : "")} href={to}>
      <span class="th"><span class="tn">{grp.title}</span><span class="tc" aria-label={grp.recs.length + " in this group"}>{grp.recs.length}</span></span>
      <StageParts parts={parts} recs={grp.recs} />
      <span class="tw" aria-hidden="true">{sum(parts, c)}</span>
      {!compact && <span class="tt">{first.map((n) => <span class="ti">{n.title}</span>)}{more > 0 && <span class="tm">+{more} more</span>}</span>}
      {!compact && link && <span class="tl"><i aria-hidden="true">~</i> Linked with {link.title} {link.n}</span>}
    </a>
  );
}
