import { useEffect, useState } from "preact/hooks";
import { href } from "./router";
import type { Route } from "./router";

// The read-only ideas view and profiles (docs/PLAN-2026-12-11-PROFILES-IDEAS.md item 3). Reads /api/ideas.json (tools/ideas.py).
// Every screen: at most 10 rows, one filled button, plain titles, no codes. Nothing here names an idea, area or person.
interface Row { kind: string; text: string; id?: string; open?: boolean }
interface Rel { head: string; rows: { id: string; title: string; bank: boolean }[] }
interface Idea {
  id: string; title: string; sentence: string; area: string; state: string; why: Row[]; related: Rel[];
  open_questions: number; proposals: { title: string; status: string; slug: string }[]; replies: number;
}
interface Area { id: string; title: string; sentence: string; ideas: string[] }
interface Person {
  id: string; slug: string; name: string; author: boolean; about: string | null; vision: { title: string; statement: string } | null;
  lead: string[]; projects: { slug: string; title: string }[];
}
interface IdeasData { areas: Area[]; ideas: Idea[]; people: Person[] }
interface Invite { pseudonym: string; question?: { text?: string } }

const PAGE = 10;
const KEY = "osos.chipin";   // the same visit-long token the invited-reply pages keep (shell/chipin.js)

let cache: Promise<IdeasData | null> | null = null;
export function loadIdeas(): Promise<IdeasData | null> {
  return cache ?? (cache = fetch("/api/ideas.json", { cache: "no-cache" }).then((r) => (r.ok ? (r.json() as Promise<IdeasData>) : null)).catch(() => null));
}

// An invite link keeps its token in ?i=; it is moved to this visit's storage and taken out of the address.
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

const meta = (i: Idea) => [
  i.open_questions ? i.open_questions + (i.open_questions === 1 ? " open question" : " open questions") : "",
  i.proposals.length ? i.proposals.length + (i.proposals.length === 1 ? " proposal" : " proposals") : "",
  i.replies ? i.replies + (i.replies === 1 ? " reply" : " replies") : "",
].filter(Boolean).join(" · ");

function IdeaRow({ i }: { i: Idea }) {
  const m = meta(i);
  return (
    <li><a class="irow" href={href("/idea/" + i.id)}>
      <span class="it">{i.title}</span><span class="is">{i.sentence}</span>{m && <span class="im">{m}</span>}
    </a></li>
  );
}

function Rows({ children }: { children: preact.ComponentChildren }) { return <ul class="irows">{children}</ul>; }

export function Ideas({ route }: { route: Route }) {
  const [d, setD] = useState<IdeasData | null | undefined>(undefined);
  const inv = useInvite();
  useEffect(() => { loadIdeas().then(setD); }, []);
  useEffect(() => { window.scrollTo(0, 0); }, [route.path, route.params.get("pg")]);
  if (d === undefined) return <p class="muted pad" role="status">Loading…</p>;
  if (d === null) return <div class="page ideas"><h1>Ideas</h1><p class="lead">The ideas are not published yet.</p></div>;
  const idea = (id: string) => d.ideas.find((x) => x.id === id);
  const author = d.people.find((p) => p.author) ?? d.people[0];
  const p = route.path;
  let body;
  if (p.startsWith("/idea/")) {
    const it = idea(p.slice(6));
    body = it ? <IdeaPage d={d} it={it} author={author} /> : <Missing />;
  } else if (p.startsWith("/people/")) {
    const who = d.people.find((x) => x.slug === decodeURIComponent(p.slice(8)));
    body = who ? <Profile d={d} who={who} inv={inv} /> : <Missing />;
  } else if (p === "/ideas/areas") {
    body = <Areas d={d} />;
  } else if (p.startsWith("/ideas/")) {
    const a = d.areas.find((x) => x.id === p.slice(7));
    body = a ? <AreaPage d={d} a={a} pg={Math.max(0, +(route.params.get("pg") ?? 0) || 0)} /> : <Missing />;
  } else {
    body = author ? <Profile d={d} who={author} inv={inv} /> : <Missing />;
  }
  return <div class="page ideas">{body}</div>;
}

function Missing() {
  return <><h1>Not found</h1><p class="lead">There is no such page in the ideas.</p><a class="btn" href={href("/ideas")}>Back to the ideas</a></>;
}

function Profile({ d, who, inv }: { d: IdeasData; who: Person; inv: Invite | null }) {
  const lead = who.lead.map((id) => d.ideas.find((x) => x.id === id)).filter(Boolean) as Idea[];
  const q = who.author ? inv?.question?.text : undefined;
  return (
    <>
      {inv && <p class="whoami">You are here as <b>{inv.pseudonym}</b>. Your real name is not stored.</p>}
      <h1>{who.name}</h1>
      <p class="muted small">The real name is not stored.</p>
      {who.vision && <p class="vision"><span class="vl">Vision: {who.vision.title}</span>{who.vision.statement}</p>}
      {who.about && <p>{who.about}</p>}
      {q && <p class="iq"><span class="vl">{who.name} asks</span>{q}</p>}
      {lead[0] && <p><a class="btn" href={href("/idea/" + lead[0].id)}>Start with the first idea</a></p>}
      {lead.length > 0 && <><h2>Lead ideas</h2><Rows>{lead.map((i) => <IdeaRow i={i} />)}</Rows></>}
      {d.areas.length > 0 && (
        <Rows><li><a class="irow" href={href("/ideas/areas")}><span class="it">By area</span><span class="is">{d.areas.length} areas, {d.ideas.length} ideas</span></a></li></Rows>
      )}
      {who.projects.length > 0 && (
        <><h2>Projects</h2><Rows>{who.projects.slice(0, PAGE).map((pr) => <li><a class="irow" href={"/en/projects/" + pr.slug + "/"}><span class="it">{pr.title}</span></a></li>)}</Rows></>
      )}
    </>
  );
}

function Areas({ d }: { d: IdeasData }) {
  return (
    <>
      <p class="crumb"><a href={href("/ideas")}>‹ Ideas</a></p>
      <h1>By area</h1>
      <Rows>{d.areas.slice(0, PAGE).map((a) => (
        <li><a class="irow" href={href("/ideas/" + a.id)}><span class="it">{a.title} <span class="n">{a.ideas.length}</span></span><span class="is">{a.sentence}</span></a></li>
      ))}</Rows>
    </>
  );
}

function AreaPage({ d, a, pg }: { d: IdeasData; a: Area; pg: number }) {
  const ids = a.ideas.slice(pg * PAGE, pg * PAGE + PAGE);
  const more = a.ideas.length - (pg + 1) * PAGE;
  return (
    <>
      <p class="crumb"><a href={href("/ideas/areas")}>‹ By area</a></p>
      <h1>{a.title}</h1>
      <p class="lead">{a.sentence}</p>
      <Rows>{ids.map((id) => d.ideas.find((x) => x.id === id)).filter(Boolean).map((i) => <IdeaRow i={i as Idea} />)}</Rows>
      {more > 0 && <p><a class="btn ghost" href={href("/ideas/" + a.id, { pg: String(pg + 1) })}>More ({more})</a></p>}
      {pg > 0 && <p><a href={href("/ideas/" + a.id, { pg: pg > 1 ? String(pg - 1) : null })}>‹ Earlier ideas</a></p>}
    </>
  );
}

function Fold({ title, n, open, children }: { title: string; n?: number; open?: boolean; children: preact.ComponentChildren }) {
  return (
    <details class="fold" open={open}>
      <summary>{title}{n ? <span class="n"> {n}</span> : null}</summary>
      <div class="fb">{children}</div>
    </details>
  );
}

function IdeaPage({ d, it, author }: { d: IdeasData; it: Idea; author?: Person }) {
  const area = d.areas.find((a) => a.id === it.area);
  const reasons = it.why.filter((w) => w.kind === "why");
  const probs = it.why.filter((w) => w.kind !== "why");
  const related = it.related.filter((r) => r.rows.length);
  const relN = related.reduce((n, r) => n + r.rows.length, 0);
  return (
    <>
      <p class="crumb"><a href={area ? href("/ideas/" + area.id) : href("/ideas")}>‹ {area ? area.title : "Ideas"}</a></p>
      <h1>{it.title}</h1>
      <p class="lead">{it.sentence}</p>
      <p class="small muted">{[author ? "By " + author.name : "", area?.title ?? "", it.state].filter(Boolean).join(" · ")}</p>
      {(reasons.length > 0 || probs.length > 0) && (
        <Fold title="Why" open>
          {reasons.map((w) => <p>{w.text}</p>)}
          {probs.length > 0 && <><h3>Problems and questions around it ({probs.length})</h3>
            <ul class="plain">{probs.slice(0, PAGE).map((w) => <li>{w.text}{w.open ? <span class="muted"> · open</span> : null}</li>)}</ul></>}
        </Fold>
      )}
      {relN > 0 && (
        <Fold title="Related" n={relN}>
          {related.map((r) => (
            <>
              {(related.length > 1 || r.head !== "Related") && <h3>{r.head}</h3>}
              <ul class="plain">{r.rows.slice(0, PAGE).map((x) => <li>{x.bank ? <a href={href("/idea/" + x.id)}>{x.title}</a> : x.title}</li>)}</ul>
            </>
          ))}
          <p><a href={href("/map", { focus: it.id })}>See on the map</a></p>
        </Fold>
      )}
      {it.proposals.length > 0 && (
        <Fold title="Proposals" n={it.proposals.length}>
          <ul class="plain">{it.proposals.slice(0, PAGE).map((x) => <li><a href={"/en/projects/" + x.slug + "/"}>{x.title}</a>{x.status ? <span class="muted"> · {x.status}</span> : null}</li>)}</ul>
        </Fold>
      )}
    </>
  );
}
