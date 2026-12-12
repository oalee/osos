import type { ComponentChildren } from "preact";
import type { G, Group, N, Part, Where } from "./common";
import { Mark, QUIET, groupRecords, recDate, toRec } from "./common";
import { href } from "./router";
import { StageParts } from "./Tile";

// The group screen (docs/UX-DESIGN.md section 3): every record of a tile as a card, in thread order. A record that came from, or needs, another
// sits under it, indented, joined by a line in the link's colour with the link's word on it. One component for a person's group and for a rung of the platform.
export interface Entry { n: N; depth: number; label?: string; tone?: string; pend?: boolean }

// roots are records with no parent inside the group; children sit under their parent to `threads.depth`, then flat; ties by date, then title
export function threadsOf(g: G, recs: N[]): Entry[][] {
  const inside = new Set(recs.map((r) => r.id)), defs = g.threads?.links ?? [], maxDepth = g.threads?.depth ?? 3;
  const parent = new Map<string, { id: string; label: string; tone: string; pend: boolean }>();
  for (const r of recs) {
    for (const d of defs) {
      const hit = (g.adj.get(r.id) ?? []).find((x) => x.type === d.type && x.out === (d.parent === "to") && x.id !== r.id && inside.has(x.id));
      if (hit) {
        const w = g.waiting_links?.[d.parent === "to" ? r.id + "|" + hit.id : hit.id + "|" + r.id];      // a link nobody has answered is drawn dashed with its word; a declined one is not drawn here
        if (w?.state === "not-linked") continue;
        parent.set(r.id, { id: hit.id, label: w ? g.wait_words?.link ?? d.label : d.label, tone: g.rel.get(d.type)?.tone ?? "related", pend: !!w });
        break;
      }
    }
  }
  const order = (a: N, b: N) => recDate(a).localeCompare(recDate(b)) || a.title.localeCompare(b.title);
  const kids = new Map<string, N[]>();
  for (const r of recs) { const p = parent.get(r.id); if (p) (kids.get(p.id) ?? kids.set(p.id, []).get(p.id)!).push(r); }
  const seen = new Set<string>(), out: Entry[][] = [];
  const walk = (n: N, depth: number, acc: Entry[]) => {
    if (seen.has(n.id)) return;
    seen.add(n.id);
    const p = parent.get(n.id);
    acc.push({ n, depth: Math.min(depth, maxDepth - 1), label: depth ? p?.label : undefined, tone: depth ? p?.tone : undefined, pend: depth ? p?.pend : false });
    for (const k of (kids.get(n.id) ?? []).sort(order)) walk(k, depth + 1, acc);
  };
  for (const r of recs.filter((x) => !parent.has(x.id)).sort(order)) { const acc: Entry[] = []; walk(r, 0, acc); out.push(acc); }
  for (const r of recs.slice().sort(order)) if (!seen.has(r.id)) { const acc: Entry[] = []; walk(r, 0, acc); out.push(acc); }   // a loop of records: the first one opens it
  return out;
}

interface Ctx { g: G; via: string[]; here: string; keyOf: Map<string, string>; titleOf: Map<string, string>; mine: string; owner?: string; bare?: { kind: string; text: string } }
// an idea linked into another group ends with a chip that says where
function away(c: Ctx, n: N): { to: string; text: string } | null {
  for (const nb of c.g.adj.get(n.id) ?? []) {
    const k = c.keyOf.get(nb.id);
    if (k === undefined || k === c.mine || QUIET.has(nb.type)) continue;
    const o = c.g.by.get(nb.id)!;
    return { to: toRec(o, c.via, c.here), text: c.titleOf.get(k) + ": " + o.title };
  }
  return null;
}

function Card({ c, e }: { c: Ctx; e: Entry }) {
  const { g } = c, n = e.n, out = away(c, n);
  return (
    <li class={"tc d" + e.depth + (e.label ? " child tone-" + e.tone : "") + (e.pend ? " pend" : "")} style={e.tone ? { "--tone": "var(--t-" + e.tone + ")" } : undefined}>
      {e.label && <span class="tlab">{e.label}</span>}
      <a class="card" href={toRec(n, c.via, c.here)}>
        <span class="ctt"><Mark g={g} kind={n.kind} />{n.title}</span>
        {n.stage && <span class="chipw">{g.stage.get(n.stage) ?? n.stage}</span>}
        {c.owner && n.by && n.by !== c.owner && <span class="byname">by {g.by.get(n.by)?.title}</span>}
        {e.pend && !(c.owner && n.by && n.by !== c.owner) && <span class="byname">{g.wait_words?.by} {g.by.get(n.by ?? "")?.title}</span>}
      </a>
      {c.bare && !(g.adj.get(n.id) ?? []).some((x) => g.by.get(x.id)?.kind === c.bare!.kind) && <span class="bare">{c.bare.text}</span>}
      {out && <a class="away" href={out.to}><span aria-hidden="true">→ </span>{out.text}</a>}
    </li>
  );
}

function Threads({ c, recs }: { c: Ctx; recs: N[] }) {
  return <ul class="threads">{threadsOf(c.g, recs).map((t) => <li class="thread"><ul>{t.map((e) => <Card c={c} e={e} />)}</ul></li>)}</ul>;
}

export function Back({ items }: { items: { label: string; to: string }[] }) {
  return <nav class="trail" aria-label="Where you came from">{items.map((x) => <><a href={href(x.to)}>{x.label}</a><i>›</i></>)}</nav>;
}

// above the limit a group splits by the next facet that makes more than one part: no "More" page
export function GroupScreen({ g, w, via, here, add, bare }: { g: G; w: Where; via: string[]; here: string; add?: ComponentChildren; bare?: { kind: string; text: string } }) {
  const rule = g.group_rule ?? { limit: 24, then: [] };
  const c: Ctx = { g, via, here, keyOf: w.keyOf, titleOf: w.titleOf, mine: w.key, owner: w.owner, bare };
  let parts: Group[] | null = null;
  if (w.recs.length > rule.limit) for (const f of rule.then) if (f !== w.by) { const x = groupRecords(g, f, w.recs); if (x.length > 1) { parts = x; break; } }
  return (
    <>
      <Back items={w.back} />
      <header class="ghead">
        <h1>{w.title}</h1>
        {w.sentence && <p class="lead">{w.sentence}</p>}
        <div class="gbar"><StageParts parts={w.parts as Part[]} recs={w.recs} /></div>
        {add}
      </header>
      {parts ? parts.map((x) => <section><h2>{x.title}</h2><Threads c={c} recs={x.recs} /></section>) : <Threads c={c} recs={w.recs} />}
    </>
  );
}
