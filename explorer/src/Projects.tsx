import { useMemo, useState } from "preact/hooks";
import { Data, GNode, cap, descendants } from "./data";
import { go, href } from "./router";
import { Badge } from "./Panel";
import { DoorRow, useDoors } from "./doors";
export { Badge };

const ORDER = ["active", "proposal", "idea", "paused", "done"];
const PAGE = 25;

interface Item {
  id: string; kind: "project" | "proposal"; title: string; status: string; summary: string; topics: string[]; chips: string[];
  text: { title: string; slug: string; topics: string; body: string; anc: string }; page: string | null; repo: string | null; cost: string | null; help: boolean;
}

function buildItems(data: Data): Item[] {
  const g = data.g, items: Item[] = [];
  const topicsOf = (id: string) => (g.out.get(id) ?? []).filter((l) => l.type === "about").map((l) => l.to);
  const anc = (ts: string[]) => {
    const seen = new Set<string>(), q = [...ts];
    while (q.length) for (const p of g.parents.get(q.pop()!) ?? []) if (!seen.has(p) && g.nodes.get(p)?.kind === "topic") { seen.add(p); q.push(p); }
    return [...seen].map((x) => g.nodes.get(x)!.title).join(" ");
  };
  // context: the project a proposal belongs to (and what it is part of) lend their title and topics, at low weight
  const ctx = (n: GNode) => {
    const ps = [n.scope, ...(g.out.get(n.id) ?? []).filter((l) => l.type === "part-of").map((l) => l.to)].filter((x): x is string => !!x && x !== n.id);
    return ps.map((p) => (g.nodes.get(p)?.title ?? "") + " " + topicsOf(p).map((t) => g.nodes.get(t)?.title ?? "").join(" ")).join(" ");
  };
  for (const n of g.nodes.values()) {
    if (n.kind !== "project" && n.kind !== "proposal") continue;
    const pr = data.projects.find((p) => p.slug === n.id);
    const ts = topicsOf(n.id), tn = ts.map((t) => g.nodes.get(t)!.title);
    const free = pr?.topics ?? n.topics ?? [];
    const summary = pr?.goal || n.summary;
    items.push({
      id: n.id, kind: n.kind, title: n.title, status: n.status ?? "idea", summary, topics: ts, chips: tn.length ? tn : free.map(cap),
      text: { title: n.title.toLowerCase(), slug: n.id.toLowerCase(), topics: (tn.join(" ") + " " + free.join(" ")).toLowerCase(), body: (summary + " " + (n.cost ?? "")).toLowerCase(), anc: (anc(ts) + " " + ctx(n)).toLowerCase() },
      page: pr?.wiki_url ?? n.page_url ?? null, repo: pr?.repo_url ?? null, cost: n.cost ?? null,
      help: !!(pr && (pr.needs_help || pr.funding)),
    });
  }
  return items;
}

export function rank(it: Item, words: string[]): number {
  let s = 0;
  for (const w of words) {
    let ws = 0;
    if (it.text.title.includes(w)) ws += it.text.title.startsWith(w) ? 9 : 6;
    if (it.text.slug.includes(w)) ws += 3;
    if (it.text.topics.includes(w)) ws += 4;
    if (it.text.body.includes(w)) ws += 2;
    if (it.text.anc.includes(w)) ws += 1;
    if (!ws) return 0;
    s += ws;
  }
  return s;
}

export function Projects({ data, params }: { data: Data; params: URLSearchParams }) {
  const g = data.g;
  const q = params.get("q") ?? "", status = params.get("status") ?? "", topic = params.get("topic") ?? "", kind = params.get("kind") ?? "";
  const cost = params.get("cost") === "1", help = params.get("help") === "1";
  const [shown, setShown] = useState(PAGE);
  const items = useMemo(() => buildItems(data), [data]);
  const doors = useDoors();
  const set = (patch: Record<string, string>) => { setShown(PAGE); go("/projects", { q, status, topic, kind, cost: cost ? "1" : "", help: help ? "1" : "", ...patch }, true); };
  const topicSet = useMemo(() => topic && g.nodes.has(topic) ? new Set([topic, ...descendants(g, topic, ["topic"])]) : null, [topic, g]);
  const statuses = ORDER.filter((s) => items.some((i) => i.status === s)).concat([...new Set(items.map((i) => i.status))].filter((s) => !ORDER.includes(s)));
  const hasCost = items.some((i) => i.cost), hasHelp = items.some((i) => i.help);
  const words = q.toLowerCase().split(/\s+/).filter(Boolean);
  const results = useMemo(() => {
    const r = items.filter((i) => (!kind || i.kind === kind) && (!status || i.status === status) && (!topicSet || i.topics.some((t) => topicSet.has(t)))
      && (!cost || i.cost) && (!help || i.help)).map((i) => [words.length ? rank(i, words) : 1, i] as const).filter(([s]) => s > 0);
    return r.sort((a, b) => b[0] - a[0] || ORDER.indexOf(a[1].status) - ORDER.indexOf(b[1].status) || a[1].title.localeCompare(b[1].title)).map((x) => x[1]);
  }, [items, q, kind, status, topicSet, cost, help]);

  // browse by topic: level 1-2 topics as a tree with counts
  const tree = useMemo(() => {
    const tops = [...g.nodes.values()].filter((n) => n.kind === "topic" && n.level <= 2);
    const ids = new Set(tops.map((t) => t.id));
    const kids = new Map<string, GNode[]>(), roots: GNode[] = [];
    for (const t of tops) {
      const p = (g.parents.get(t.id) ?? []).find((x) => ids.has(x));
      if (p) kids.set(p, [...(kids.get(p) ?? []), t]); else roots.push(t);
    }
    const count = (id: string) => { const s = new Set([id, ...descendants(g, id, ["topic"])]); return items.filter((i) => i.topics.some((t) => s.has(t))).length; };
    const sort = (a: GNode[]) => a.sort((x, y) => x.level - y.level || x.title.localeCompare(y.title));
    const node = (t: GNode, depth: number): preact.JSX.Element => {
      const c = count(t.id), k = sort(kids.get(t.id) ?? []);
      return (
        <li>
          <a href={href("/projects", { q, status, kind, topic: t.id })} aria-current={topic === t.id ? "true" : undefined} class={c ? "" : "zero"}>{t.title}<span class="n">{c}</span></a>
          {k.length > 0 && depth < 6 && <ul>{k.map((x) => node(x, depth + 1))}</ul>}
        </li>
      );
    };
    return sort(roots).map((r) => node(r, 0));
  }, [g, items, topic, q, status, kind]);

  const nActive = [q, status, topic, kind, cost ? "1" : "", help ? "1" : ""].filter(Boolean).length;
  const page = results.slice(0, shown);
  return (
    <div class="page find">
      <h1>Find projects and proposals</h1>
      <p class="lead">Search by what you care about. Projects are work with a repository; proposals are plans anyone can take up.</p>
      <div class="find-grid">
        <div class="find-main">
          <form class="bar" role="search" onSubmit={(e) => e.preventDefault()}>
            <label class="grow"><span class="lab">Search</span>
              <input type="search" value={q} placeholder="Title, goal, topic or summary, for example propaganda" onInput={(e) => set({ q: (e.target as HTMLInputElement).value })} /></label>
            <label><span class="lab">Kind</span>
              <select value={kind} onChange={(e) => set({ kind: (e.target as HTMLSelectElement).value })}>
                <option value="">Projects and proposals</option><option value="project">Projects</option><option value="proposal">Proposals</option></select></label>
            <label><span class="lab">Status</span>
              <select value={status} onChange={(e) => set({ status: (e.target as HTMLSelectElement).value })}>
                <option value="">Any status</option>{statuses.map((s) => <option value={s}>{cap(s)}</option>)}</select></label>
            {(hasCost || hasHelp) && <div class="checks">
              {hasCost && <label class="check"><input type="checkbox" checked={cost} onChange={(e) => set({ cost: (e.target as HTMLInputElement).checked ? "1" : "" })} />Has a cost estimate</label>}
              {hasHelp && <label class="check"><input type="checkbox" checked={help} onChange={(e) => set({ help: (e.target as HTMLInputElement).checked ? "1" : "" })} />Needs help or funding</label>}
            </div>}
          </form>
          <p class="count" role="status" aria-live="polite">
            {results.length} of {items.length} found{topic && g.nodes.has(topic) ? " in topic “" + g.nodes.get(topic)!.title + "”" : ""}
            {nActive > 0 && <> · <a href={href("/projects")}>Clear search and filters</a></>}
          </p>
          {results.length === 0 && <p class="empty">Nothing matches. Try fewer words, or <a href={href("/projects")}>clear the filters</a>.</p>}
          <ul class="rows">
            {page.map((i) => (
              <li class="row" id={"p-" + i.id}>
                <div class="row-head"><h2>{i.title}</h2><span class="kindtag">{cap(i.kind)}</span><Badge status={i.status} /></div>
                <p class="one">{i.summary}</p>
                <ul class="tags" aria-label="Topics">{i.chips.slice(0, 5).map((c) => <li><span>{c}</span></li>)}{i.chips.length > 5 && <li><span>+{i.chips.length - 5}</span></li>}</ul>
                <p class="links">
                  {i.page ? <a href={i.page}>Open page</a> : <span class="muted">No page yet</span>}
                  {doors?.projects[i.id] && <a href={doors.projects[i.id].home}>Project home</a>}
                  {i.repo && <a href={i.repo}>Git repository</a>}
                  <a href={href("/map", { focus: i.id })}>Show in map</a>
                </p>
                {doors?.projects[i.id] && <DoorRow p={doors.projects[i.id]} />}
              </li>
            ))}
          </ul>
          {results.length > shown && <p><button class="ghost" onClick={() => setShown(shown + PAGE)}>Show {Math.min(PAGE, results.length - shown)} more</button></p>}
        </div>
        <aside class="browse" aria-label="Browse by topic">
          <h2>Browse by topic</h2>
          <p class="hint">Disciplines and main topics, with how many projects and proposals sit under each.</p>
          {topic && <p><a href={href("/projects", { q, status, kind })}>All topics</a></p>}
          <ul class="ttree">{tree}</ul>
        </aside>
      </div>
    </div>
  );
}
