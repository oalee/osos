import { Data, Project, cap } from "./data";
import { go, href } from "./router";

const ORDER = ["active", "proposal", "idea", "paused", "done"];
const SORTS: [string, string][] = [["status", "Status"], ["name", "Name"], ["recent", "Recently changed"]];

export function Badge({ status }: { status: string }) {
  return <span class={"badge s-" + status.toLowerCase().replace(/\s+/g, "-")}>{cap(status)}</span>;
}

function match(p: Project, q: string) {
  const t = (p.title + " " + p.goal + " " + p.topics.join(" ") + " " + p.slug).toLowerCase();
  return q.toLowerCase().split(/\s+/).filter(Boolean).every((w) => t.includes(w));
}

export function Projects({ data, params }: { data: Data; params: URLSearchParams }) {
  const q = params.get("q") ?? "";
  const status = params.get("status") ?? "";
  const topic = params.get("topic") ?? "";
  const sort = params.get("sort") ?? "status";
  const set = (patch: Record<string, string>) =>
    go("/projects", { q, status, topic, sort: sort === "status" ? "" : sort, ...patch }, true);
  const topics = [...new Set(data.projects.flatMap((p) => p.topics))].sort();
  const statuses = ORDER.filter((s) => data.projects.some((p) => p.status === s));
  const title = (slug: string) => data.projects.find((p) => p.slug === slug)?.title ?? slug;

  const list = data.projects
    .filter((p) => (!q || match(p, q)) && (!status || p.status === status) && (!topic || p.topics.includes(topic)))
    .sort((a, b) => {
      if (sort === "name") return a.title.localeCompare(b.title);
      if (sort === "recent") return (b.updated ?? "").localeCompare(a.updated ?? "") || a.title.localeCompare(b.title);
      return ORDER.indexOf(a.status) - ORDER.indexOf(b.status) || a.title.localeCompare(b.title);
    });

  return (
    <div class="page">
      <h1>Projects</h1>
      <p class="lead">Every OSOS project, how far it has got, and how projects depend on each other.</p>
      <form class="bar" role="search" onSubmit={(e) => e.preventDefault()}>
        <label class="grow">
          <span class="lab">Search projects</span>
          <input type="search" value={q} placeholder="Search by title, goal or topic" onInput={(e) => set({ q: (e.target as HTMLInputElement).value })} />
        </label>
        <label>
          <span class="lab">Status</span>
          <select value={status} onChange={(e) => set({ status: (e.target as HTMLSelectElement).value })}>
            <option value="">All statuses</option>
            {statuses.map((s) => <option value={s}>{cap(s)}</option>)}
          </select>
        </label>
        <label>
          <span class="lab">Topic</span>
          <select value={topic} onChange={(e) => set({ topic: (e.target as HTMLSelectElement).value })}>
            <option value="">All topics</option>
            {topics.map((t) => <option value={t}>{cap(t)}</option>)}
          </select>
        </label>
        <label>
          <span class="lab">Sort by</span>
          <select value={sort} onChange={(e) => set({ sort: (e.target as HTMLSelectElement).value })}>
            {SORTS.map(([v, l]) => <option value={v}>{l}</option>)}
          </select>
        </label>
      </form>
      <p class="count" role="status" aria-live="polite">{list.length} of {data.projects.length} projects</p>
      {list.length === 0 && (
        <p class="empty">No project matches. <a href={href("/projects")}>Clear the search and filters</a>.</p>
      )}
      <ul class="cards">
        {list.map((p) => {
          const done = p.deliverables.filter((d) => (d.status ?? "").toLowerCase() === "done").length;
          return (
            <li class="card" id={"p-" + p.slug}>
              <div class="card-head">
                <h2>{p.title}</h2>
                <Badge status={p.status} />
              </div>
              <p class="goal">{p.goal}</p>
              <ul class="tags" aria-label="Topics">{p.topics.map((t) => <li><a href={href("/projects", { topic: t })}>{t}</a></li>)}</ul>
              <dl class="facts">
                <dt>Related projects</dt>
                <dd>
                  {p.related.length === 0 ? "None recorded yet" : (
                    <ul class="plain">
                      {p.related.map((r) => (
                        <li>{cap(r.label)} <a href={href("/projects", { q: title(r.project) })}>{title(r.project)}</a></li>
                      ))}
                    </ul>
                  )}
                </dd>
                <dt>Deliverables</dt>
                <dd>
                  {p.deliverables.length === 0 ? "No deliverables recorded yet" : (
                    <>
                      <progress max={p.deliverables.length} value={done} aria-label="Deliverables done" />
                      <span> {done} of {p.deliverables.length} done</span>
                    </>
                  )}
                </dd>
                <dt>Finances</dt>
                <dd class="muted" data-finance={p.slug}>Not filled in yet</dd>
              </dl>
              <p class="links">
                {p.wiki_url ? <a href={p.wiki_url}>Wiki page</a> : <span class="muted">No wiki page yet</span>}
                {p.repo_url ? <a href={p.repo_url}>Git repository</a> : <span class="muted">Repository not created yet</span>}
                <a href={href("/map", { focus: p.slug })}>Show in map</a>
              </p>
            </li>
          );
        })}
      </ul>
    </div>
  );
}
