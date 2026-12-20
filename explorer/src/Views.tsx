import { useEffect, useState } from "preact/hooks";
import type { ComponentChildren } from "preact";
import { go, href } from "./router";
import type { Route } from "./router";
import { OpenRow } from "./OpenRow";
import { StoryLines, Strip, useTalk } from "./Discussion";
import type { Around } from "./Discussion";
import { Mark, Path, inLens, isHub, isWritten, lensOf, QUIET, Track, loadViews, neighbours, rungIndex, step, toRec, useInvite, useWide, whereIs } from "./common";
import type { G, Invite, Nb, N, LensRow } from "./common";
import { Ladder, RungScreen } from "./Ladder";
import { GroupScreen } from "./Group";
import { LifeStrip } from "./LifeStrip";
import { Add, Me, Talk, YourTurn, pen, post, useStatus } from "./Add";
import { Propose } from "./Propose";
import { People, Profile } from "./Profile";
import { Outline } from "./Outline";
import { Preview } from "./Preview";
import { ProposalBody, ProposalFacts } from "./Proposal";
import { GraphView, Workspace, isFa, useColors, useW } from "./Workspace";
import { Rich, TagChips } from "./Rich";




// ---- the trail: where you came from, kept in the address ----
const stopsOf = (r: Route) => (r.params.get("via") || "").split(",").filter(Boolean);
const routeOf = (stop: string) => (stop === "t:" ? "/knowledge" : stop.startsWith("g:") ? "/" + stop.slice(2) : stop.startsWith("v:") ? (stop === "v:" ? "/people" : "/v/" + stop.slice(2)) : stop.startsWith("person/") ? "/people/" + stop.slice(7) : "/r/" + stop);
function stopName(g: G, stop: string): string {
  if (stop.startsWith("g:")) return whereIs(g, stop.slice(2))?.title ?? "Back";
  if (stop === "v:") return "People";
  if (stop === "t:") return g.views.find((x) => x.visual === "tree")?.title ?? "Knowledge";
  if (stop.startsWith("v:")) return g.views.find((x) => x.id === stop.slice(2))?.title ?? stop;
  return g.by.get(stop)?.title ?? stop;
}

// the door a top screen belongs to, from the doors the page was given (site/map/views.yml, written into each page by tools/inject_topbar.py): "OSOS › People"
interface NavDoor { label: string; match: string[] }
function DoorTrail({ path }: { path: string }) {
  const doors = ((window as unknown as { OSOS_NAV?: { doors?: NavDoor[] } }).OSOS_NAV?.doors ?? []);
  const here = "/explore/#" + path;
  const d = doors.find((x) => (x.match ?? []).some((m) => m.startsWith("/explore/#") && here.startsWith(m)));
  if (!d) return null;
  return <nav class="trail" aria-label="Where you are"><a href="/en/">OSOS</a><i>›</i><span class="here" aria-current="page">{d.label}</span></nav>;
}

function Trail({ g, via, here }: { g: G; via: string[]; here: string }) {
  const stops = via.filter((s) => s !== here);
  if (!stops.length) return null;
  const shown = stops.slice(-3);
  const off = stops.length - shown.length;
  return (
    <nav class="trail" aria-label="Where you came from">
      {off > 0 && <><span class="muted">…</span><i>›</i></>}
      {shown.map((s, i) => <><a href={href(routeOf(s), { via: stops.slice(0, off + i).join(",") || null })}>{stopName(g, s)}</a><i>›</i></>)}
    </nav>
  );
}



// ---- the Ideas screen: every idea, problem, question and proposal under its category (the author's five), each a link to its note;
// the navigator is on the left and the graph of these kinds on the right, as in the Knowledge workspace ----
// KI4: the kinds come from the view `ideas` of views.yml (today: idea only); questions and problems are listed with the platform project, proposals with their problem
const ideaKinds = (g: G): string[] => g.views.find((x) => x.id === "ideas")?.kinds ?? [];
function IdeasHome({ g, area }: { g: G; area: string }) {
  const W = useW(g), kinds = ideaKinds(g), col = useColors(g);
  const areas = g.nodes.filter((n) => n.kind === "area" && (!area || n.id === "area/" + area));
  return (
    <div class="ideas-home">
      <h1>{W("ideas", "Ideas")}</h1>
      {areas.map((a) => {
        const items = g.nodes.filter((n) => kinds.includes(n.kind) && n.area === a.id.slice(5)).sort((x, y) => x.title.localeCompare(y.title));
        return (
          <section>
            <h2><i class="dot" style={{ background: col.area(a.id.slice(5)) }} aria-hidden="true" /><a href={href("/ideas/" + a.id.slice(5))}>{a.title}</a> <span class="muted">{items.length}</span></h2>
            <ul class="idea-rows">{items.map((n) => <li><a href={href("/r/" + n.id)}>{n.title}</a>{n.sentence && <span class="muted small" dir="auto">{n.sentence}</span>}</li>)}</ul>
          </section>
        );
      })}
    </div>
  );
}

// ---- screens ----
export function Views({ route }: { route: Route }) {
  const peopleOnly = route.path === "/people" || route.path === "/views";
  const [loaded, setLoaded] = useState<{ graph: G | null; directory: boolean }>();
  const g = loaded && (!loaded.directory || peopleOnly) ? loaded.graph : undefined;
  const inv = useInvite(), wide = useWide();
  useEffect(() => {
    let current = true;
    loadViews(peopleOnly).then(graph => {
      if (current) setLoaded({ graph, directory: peopleOnly });
    });
    return () => { current = false; };
  }, [peopleOnly]);
  useEffect(() => { window.scrollTo(0, 0); }, [route.path]);
  // old addresses go to the nearest new screen: the old ideas view is the Ideas screen, any other old view is the platform
  useEffect(() => {
    if (!g || !route.path.startsWith("/v/")) return;
    const ps = route.path.split("/").filter(Boolean), id = ps[0] === "v" ? ps[1] : "ideas", vd = g.views.find((x) => x.id === id);
    if (vd?.visual === "tree") { go(ps[0] === "v" && ps[2] ? "/r/" + decodeURIComponent(ps.slice(2).join("/")) : "/knowledge", {}, true); return; }
    const area = ps[2];
    if (id === "ideas") go("/ideas" + (area && g.by.has("area/" + area) ? "/" + area : ""), {}, true);
    else go(g.ladder.some((r) => r.id === id) ? "/osos/" + id : "/osos", {}, true);
  }, [g, route.path]);
  useEffect(() => { const t = setTimeout(() => { const h = document.querySelector("main h1"); if (h?.textContent) document.title = h.textContent + " · OSOS"; }, 60); return () => clearTimeout(t); }, [g, route.path]);
  if (g === undefined) return <p class="muted pad" role="status">Loading…</p>;
  if (g === null) return <div class="page ideas"><h1>Ideas</h1><p class="lead">The ideas are not published yet.</p></div>;
  const p = route.path, via = stopsOf(route);
  const ctx = { g, via, wide: false, inv, pg: 0, ver: route.params.get("v"), ws: true };
  // a record opens as a note in the workspace: the navigator on one side, its local graph and its links on the other (D-041)
  const rec = (id: string) => (g.by.has(id) ? <Workspace g={g} n={g.by.get(id)!}><Record {...ctx} n={g.by.get(id)!} /></Workspace> : <Missing />);
  let ws = false;
  // one page per topic: the written version of a topic is shown on the topic's own page
  const home = (id: string) => { const n = g.by.get(id); const t = n && g.nodes.find((x) => x.content === n.id); return t?.id; };
  let body;
  const one = p.startsWith("/r/") ? decodeURIComponent(p.slice(3)) : "";
  if (one && home(one)) { setTimeout(() => go("/r/" + home(one), Object.fromEntries(route.params), true), 0); body = <p class="muted pad" role="status">Loading…</p>; }
  else if (p.startsWith("/r/")) { body = rec(one); ws = g.by.has(one); }
  else if (p.startsWith("/idea/")) { body = rec(decodeURIComponent(p.slice(6))); ws = g.by.has(decodeURIComponent(p.slice(6))); }
  else if (p === "/graph" || p === "/map") { body = <GraphView g={g} params={route.params} />; ws = true; }
  else if (p === "/add/proposal") body = <Propose key={route.params.toString()} g={g} params={route.params} />;
  else if (p === "/add" || p.startsWith("/add/")) body = <Add key={p + "?" + route.params.toString()} g={g} kind={p.slice(5)} params={route.params} />;
  else if (p === "/me") body = <Me />;
  else if (p === "/knowledge") { body = <Workspace g={g} lensKinds={g.lenses?.[0]?.kinds} only="knowledge"><Outline g={g} /></Workspace>; ws = true; }
  else if (p === "/ideas" || p.startsWith("/ideas/")) { body = <Workspace g={g} lensKinds={ideaKinds(g)} only="ideas"><IdeasHome g={g} area={p.slice(7)} /></Workspace>; ws = true; }
  else if (p === "/people" || p === "/views") body = <><DoorTrail path={p} /><People g={g} inv={inv} /></>;
  else if (p.startsWith("/people/")) {
    const parts = p.slice(8).split("/"), who = g.by.get("person/" + decodeURIComponent(parts[0]));
    const w = parts.length > 2 ? whereIs(g, "people/" + p.slice(8)) : null;
    if (!who) body = <Missing />;
    else if (parts.length === 1) { body = <Workspace g={g} n={who}><Profile g={g} p={who} via={via} inv={inv} add={<a class="btn addto" href={href("/add")}>+ Add to this</a>} /></Workspace>; ws = true; }
    else if (w) body = <GroupScreen g={g} w={w} via={via} here={"g:" + p.slice(1)} add={w.by === "area" ? <a class="btn addto" href={href("/add/idea", { area: w.key })}>+ Add to this</a> : undefined} />;
    else body = <Missing />;
  } else if (p === "/osos") body = <><DoorTrail path={p} /><Ladder g={g} /></>;
  else if (p.startsWith("/osos/")) {
    const parts = p.slice(6).split("/"), r = g.ladder.find((x) => x.id === parts[0]), w = r ? whereIs(g, "osos/" + p.slice(6)) : null;
    body = r && w ? (parts.length === 1 ? <RungScreen g={g} r={r} via={via} w={w} /> : <GroupScreen g={g} w={w} via={via} here={"g:" + p.slice(1)} bare={r.bare} />) : <Missing />;
  } else body = <><DoorTrail path={p} /><People g={g} inv={inv} /></>;
  return <div class={"page ideas" + (ws ? " ws-page" : wide ? " wide" : "")}>{body}<Preview g={g} /></div>;
}

interface Ctx { g: G; via: string[]; wide: boolean; pg: number; inv: Invite | null; ver: string | null; ws?: boolean }

function Missing() {
  return <><h1>Not found</h1><p class="lead">There is no such page here.</p><a class="btn" href={href("/people")}>Back to the people</a></>;
}


// the neighbours of a record in three rows (docs/UX-DESIGN.md section 5): Why is what sits on a rung above it, What came of it what sits below, Linked the rest
const SHOWN = 9;
function NRow({ g, title, rows, via, here, empty, spine, extra }: { g: G; title: string; rows: (Nb & { n: N; label: string; tone: string })[]; via: string[]; here: string; empty?: ComponentChildren; spine?: "up" | "down"; extra?: ComponentChildren }) {
  const [all, setAll] = useState(false);
  useEffect(() => setAll(false), [here]);
  if (!rows.length && !empty && !extra) return null;
  const shown = all ? rows : rows.slice(0, SHOWN);
  return (
    <section class={"nrow" + (spine ? " spine-" + spine : "")} style={spine ? { "--tone": "var(--t-" + (rows[0]?.tone ?? "related") + ")" } : undefined} aria-labelledby={"n-" + title.replace(/\W/g, "")}>
      <h2 id={"n-" + title.replace(/\W/g, "")}>{title}</h2>
      {!rows.length && empty}
      <div class="ncards">
        {shown.map((x) => (
          <a class={"nd tone-" + x.tone} href={toRec(x.n, via, here)}>
            <span class="rel">{x.label}</span>
            <span class="ndt"><Mark g={g} kind={x.n.kind} />{x.n.title}</span>
            {x.n.stage && <span class="ndm"><span class="chipw">{x.n.kind === "proposal" && x.n.proposal ? (g.path?.words.draft_label ?? "Draft") : g.stage.get(x.n.stage) ?? x.n.stage}</span></span>}
            {x.n.kind === "proposal" && x.n.proposal ? <ProposalFacts g={g} n={x.n} /> : null}
          </a>
        ))}
      </div>
      {extra}
      {rows.length > SHOWN && !all && <p><button type="button" class="ghost" onClick={() => setAll(true)}>Show more</button></p>}
    </section>
  );
}

// the rows of a lens (views.yml): what a topic is part of, what is inside it, what to learn first, what it is used by
function lensRows(g: G, n: N, lens: NonNullable<ReturnType<typeof lensOf>>, at: "above" | "below") {
  const body = n.content ? g.by.get(n.content) : null, ids = [n.id, ...(body ? [body.id] : [])];
  const all = ids.flatMap((id) => neighbours(g, id)).filter((x) => !ids.includes(x.n.id));
  return lens.rows.filter((r) => r.at === at).map((r: LensRow) => {
    const hit = all.filter((x) => r.links.some((l) => l.type === x.type && l.out === x.out) && (r.written === undefined || isWritten(g, x.n) === r.written) && inLens(lens, x.n));
    const seen = new Set<string>();
    return { r, hit: hit.filter((x) => (seen.has(x.n.id) ? false : (seen.add(x.n.id), true))) };
  }).filter((x) => x.hit.length);
}
function LensRow({ g, n, via, lens, r, hit, cls }: { g: G; n: N; via: string[]; lens: NonNullable<ReturnType<typeof lensOf>>; r: LensRow; hit: ReturnType<typeof neighbours>; cls: string }) {
  const [all, setAll] = useState(false);
  const body = n.content ? g.by.get(n.content) : null;
  return (
        <section class={"nrow" + cls} aria-labelledby={"l-" + r.id}>
          <h2 id={"l-" + r.id}>{r.title}</h2>
          {r.proposals && <p class="muted small">{lens.words.proposal}</p>}
          {r.note && <p class="muted small">{r.note}</p>}
          <div class="ncards">
            {(all ? hit : hit.slice(0, SHOWN)).map((x) => {
              const prop = r.proposals && (x.out ? n.proposed_needs?.includes(x.n.id) || body?.proposed_needs?.includes(x.n.id) : x.n.proposed_needs?.includes(n.id));
              const own = lens.kinds.includes(x.n.kind), done = own && isWritten(g, x.n);
              return (
                <a class={"nd tone-" + x.tone + (prop ? " dashed" : "")} href={toRec(x.n, via, n.id)}>
                  <span class="ndt"><Mark g={g} kind={done ? lens.written_when.kind : x.n.kind} dashed={own && !done} />{x.n.title}</span>
                  <span class="ndm"><span class="chipw">{[own && !done && (r.written === false || r.proposals) ? lens.words.unwritten : "", prop ? lens.words.proposal.split(",")[0] : ""].filter(Boolean).join(" · ")}</span></span>
                </a>
              );
            })}
          </div>
          {hit.length > SHOWN && !all && <p><button type="button" class="ghost" onClick={() => setAll(true)}>Show more</button></p>}
        </section>
  );
}
function LensRows({ g, n, via, lens, rows, spine, at }: { g: G; n: N; via: string[]; lens: NonNullable<ReturnType<typeof lensOf>>; rows: ReturnType<typeof lensRows>; spine?: boolean; at: "above" | "below" }) {
  return <>{rows.map(({ r, hit }, i) => <LensRow g={g} n={n} via={via} lens={lens} r={r} hit={hit} cls={spine && i === 0 ? (at === "above" ? " spine-down" : " spine-up") : ""} />)}</>;
}

// "Also under" the other parents of a subject, and the project the knowledge came from
function TopicHead({ g, n, lens, via }: { g: G; n: N; lens: NonNullable<ReturnType<typeof lensOf>>; via: string[] }) {
  const ids = [n.id, ...(n.content ? [n.content] : [])];
  const ups = [...new Set(ids.flatMap((id) => (g.adj.get(id) ?? []).filter((x) => x.type === "branch" && x.out).map((x) => x.id)))].map((id) => g.by.get(id)!).filter(Boolean);
  const main = ups.find((u) => via.includes(u.id)) ?? ups[0], others = ups.filter((u) => u !== main);
  const proj = ids.flatMap((id) => (g.adj.get(id) ?? []).filter((x) => x.type === "from-project" && x.out)).map((x) => g.by.get(x.id)).filter(Boolean) as N[];
  if (!others.length && !proj.length) return null;
  return (
    <p class="small muted topichead">
      {others.length > 0 && <span>{lens.words.also_under}: {others.map((u, i) => <>{i ? ", " : ""}<a href={toRec(u, ["t:"], "t:")}>{u.title}</a></>)}</span>}
      {proj.length > 0 && <span>{lens.words.from_project}: {proj.map((u, i) => <>{i ? ", " : ""}<a href={toRec(u, ["t:"], "t:")}>{u.title}</a></>)}</span>}
    </p>
  );
}

function KnowledgeTrail({ g, n, lens, via }: { g: G; n: N; lens: NonNullable<ReturnType<typeof lensOf>>; via: string[] }) {
  const up = (id: string) => g.adj.get(id)?.filter((x) => x.type === "branch" && x.out).map((x) => x.id) ?? [];
  const chain: N[] = []; { let cur = n.id; const seen = new Set([cur]); for (;;) { const ups = up(cur).filter((u) => !seen.has(u)); const pick = ups.find((u) => via.includes(u)) ?? ups[0]; if (!pick) break; seen.add(pick); chain.unshift(g.by.get(pick)!); cur = pick; } }
  const shown = chain.slice(-3);
  return <nav class="trail" aria-label="Where you are"><a href={href("/knowledge")}>{lens.words.up}</a><i>›</i>{chain.length > 3 && <><span class="muted">…</span><i>›</i></>}{shown.map((x) => <><a href={toRec(x, ["t:"], "t:")}>{x.title}</a><i>›</i></>)}</nav>;
}

function Record({ g, via, wide, inv, n, ver, ws }: Ctx & { n: N }) {
  const lens = lensOf(g, n.kind);
  const flip = isHub(g, n.kind);       // a place (an area, an infrastructure) lists everything linked to it in rows
  const every = neighbours(g, n.id);
  const rowsAbove = lens ? lensRows(g, n, lens, "above") : [], rowsBelow = lens ? lensRows(g, n, lens, "below") : [];
  const used = new Set<string>([...rowsAbove, ...rowsBelow].flatMap((x) => x.hit.map((h) => h.n.id)));
  const all = every.filter((x) => flip || !isHub(g, x.n.kind));
  const chips = flip ? [] : every.filter((x) => isHub(g, x.n.kind));
  const mine = rungIndex(g, n.kind);
  const lvl = (x: { n: N }) => (mine < 0 ? -1 : rungIndex(g, x.n.kind));
  const loud = all.filter((x) => !QUIET.has(x.type)), quiet = all.filter((x) => QUIET.has(x.type));
  const why = loud.filter((x) => lvl(x) >= 0 && lvl(x) < mine);
  const waitKey = (x: { n: N; out: boolean; type: string }) => (x.type === "led-to" && x.out ? n.id + "|" + x.n.id : "");
  const came = loud.filter((x) => lvl(x) > mine && !g.waiting_links?.[waitKey(x)]);          // links that wait for their keeper are drawn below, dashed
  const linked = [...loud.filter((x) => !(lvl(x) >= 0 && lvl(x) !== mine)), ...quiet];
  const who = n.by ? g.by.get(n.by) : null;
  const vision = n.vision ? g.by.get(n.vision) : null;
  const k = g.kind.get(n.kind), col = useColors(g), cat = n.area && n.kind !== "area" ? g.by.get("area/" + n.area) : undefined;
  const W = useW(g), rich = (t: string) => <Rich g={g} text={t} via={via} here={n.id} none={W("unresolved", "No note has this name")} />;
  const found = useTalk(n.id);           // the discussion behind this record, when the public record holds one
  const around: Around = { title: (id) => g.by.get(id)?.title, sentence: (id) => g.by.get(id)?.sentence, to: (id) => (g.by.has(id) ? toRec(g.by.get(id)!, via, n.id) : undefined), page: n.url, git: g.git?.base };
  const writable = n.kind !== "area";
  const came_ = found && <Strip talk={found.talk} talks={found.talks} around={around} />;      // the strip ends in the comment row
  const q = undefined as string | undefined;
  const detail = (
    <div class="detail">
      {writable && <YourTurn g={g} n={n} />}
      {q && <section><h2>{n.title} asks you</h2><p>{q}</p></section>}
      {(n.why?.length ?? 0) > 0 && <section><h2>The reason given</h2>{n.why!.map((w) => <p class="quote">{rich(w)}</p>)}</section>}
      {(n.steps?.length ?? 0) > 0 && <section><h2>Step by step</h2><ol class="steps">{n.steps!.map((st) => <li class={"w-" + (st.works ?? "untested")}><b>{st.does}</b>{st.sees && <span>Sees: {st.sees}</span>}{st.breaks && <span class="brk">Stops here: {st.breaks}</span>}<em>{WORKS[st.works ?? ""] ?? st.works}</em></li>)}</ol></section>}
      {n.note && <section><h2>Where it stands today</h2><p>{rich(n.note)}</p></section>}
      {n.accept && <section><h2>Done when</h2><p>{n.accept}</p></section>}
      {(n.made_from?.length ?? 0) > 0 && <section><h2>Made from</h2><p>{n.made_from!.join(" · ")}</p></section>}
      <Knowledge g={g} n={n.content ? g.by.get(n.content) ?? n : n} via={via} ver={ver} />
      {(n.history?.length ?? 0) > 0 && <History g={g} h={n.history!} />}
      {found && !wide ? came_ : null}
      {writable && <Challenged g={g} n={n} />}
      {writable && <Talk n={n} />}
      <Links g={g} n={n} />
    </div>
  );
  return (
    <>
      {lens ? <KnowledgeTrail g={g} n={n} lens={lens} via={via} /> : ws ? null : <Trail g={g} via={via} here={n.id} />}
      {ws && !lens && <header class="nhead"><p class="kind"><Mark g={g} kind={n.kind} />{k?.label}{cat && <> · <span class="ncat"><i class="dot" style={{ background: col.area(cat.id.slice(5)) }} aria-hidden="true" />{cat.title}</span></>}{n.group ? " · " + n.group : ""}</p><h1>{n.title}</h1></header>}
      <div class={wide ? "cols" : ""}>
        <div class={writable ? "has-yt" : ""}>
          {lens ? <LensRows g={g} n={n} via={via} lens={lens} at="above" spine rows={rowsAbove} /> : <NRow g={g} title="Why" spine="down" rows={why} via={via} here={n.id} empty={mine > 0 ? (
            <p class="gap">Not linked to a reason yet. <button type="button" class="ghost" onClick={() => window.dispatchEvent(new CustomEvent("osos-add", { detail: { mode: "comment", on: n.id, text: "A reason for this: " } }))}>Suggest one</button></p>
          ) : undefined} />}
          <div class="pic"><div class="hub">
            <p class={"kind" + (ws && !lens ? " vh" : "")}><Mark g={g} kind={n.kind} />{k?.label}{n.group ? " · " + n.group : ""}{n.contested && <span class="contested">{String(g.challenge_words?.contested ?? "Contested")}</span>}</p>
            {ws && !lens ? null : <h1>{n.title}</h1>}
            {n.sentence && <p class="lead">{rich(n.sentence)}</p>}
            <TagChips n={n} label={W("tags", "Tags")} hrefOf={(t) => href("/graph", { q: "#" + t })} />
            {n.body && n.body.split(/\n{2,}/).map((t) => <p class="nbody">{rich(t)}</p>)}
            {vision && <p class="vis"><b>{vision.title}.</b> {vision.sentence}</p>}
            {lens && <TopicHead g={g} n={n} lens={lens} via={via} />}
            <PersonLine g={g} n={n} who={who} via={via} />
            {n.kind === "idea" && <LifeStrip g={g} n={n} via={via} />}
            {n.path ? <Path g={g} n={n} /> : <Track g={g} n={n} />}
            <DecidedBy g={g} n={n} via={via} />
            {found && <StoryLines talk={found.talk} around={around} />}
            {ws && (n.url || n.kind === "project") && <p class="fullp">{n.url && <a class="btn" href={n.url}>Open the full page</a>}{n.kind === "project" && (repoUrl(g, n) ? <a class="btn" href={repoUrl(g, n)!}>{g.source_words?.button}</a> : <span class="muted small">{g.source_words?.none}</span>)}</p>}
          </div></div>
          {lens ? <LensRows g={g} n={n} via={via} lens={lens} at="below" spine rows={rowsBelow} /> : <NRow g={g} title="What came of it" spine="up" rows={came} via={via} here={n.id} extra={Object.keys(g.waiting_links ?? {}).some((k) => k.startsWith(n.id + "|")) ? <WaitingLinks g={g} n={n} via={via} /> : undefined} />}
          {!ws && <NRow g={g} title="Linked" rows={lens ? linked.filter((x) => !used.has(x.n.id) && x.type !== "branch" && x.type !== "from-project" && x.n.id !== n.content) : linked} via={via} here={n.id} />}
          <Chips g={g} rows={chips} via={via} here={n.id} />
          <ProposalBody g={g} n={n} via={via} />
        </div>
        {detail}
      </div>
      {wide && came_}
    </>
  );
}

// the links that wait for the keeper of this record (a idea built on it, not yet answered), drawn dashed with their words; the keeper answers here when this browser's pen name is hers;
// a link answered "Not linked" is folded with its reason and stays on the other record's own page
// The record's own dated history, newest first; five show, the rest open under one button (docs/ANSWERS-2026-12-12.md, Q4).
function History({ g, h }: { g: G; h: { date: string; text: string }[] }) {
  const sw = (isFa() ? g.source_words_fa : g.source_words) ?? g.source_words ?? {};
  const rows = h.map((x, i) => ({ x, i })).sort((a, b) => (b.x.date || "").localeCompare(a.x.date || "") || a.i - b.i).map((r) => r.x);
  const li = (x: { date: string; text: string }) => <li><time>{x.date}</time><span>{x.text.charAt(0).toUpperCase() + x.text.slice(1)}</span></li>;
  const rest = rows.slice(5);
  return <section class="histsec"><h2>{sw.history ?? "History"}</h2>
    <ol class="hist">{rows.slice(0, 5).map(li)}</ol>
    {rest.length > 0 && <details class="histmore"><summary>{(sw.history_more ?? "Show {n} older").replace("{n}", String(rest.length))}</summary><ol class="hist">{rest.map(li)}</ol></details>}
  </section>;
}

function WaitingLinks({ g, n, via }: { g: G; n: N; via: string[] }) {
  const w = g.wait_words ?? {}, [s, reload] = useStatus();
  const [no, setNo] = useState<string | null>(null), [why, setWhy] = useState(""), [err, setErr] = useState("");
  const mine = Object.entries(g.waiting_links ?? {}).filter(([k]) => k.startsWith(n.id + "|"));
  if (!mine.length) return null;
  const me = g.by.get(g.by.get(n.id)?.by ?? "")?.title, keeper = !!s?.name && s.name === me;
  const answer = (child: string, state: string) => post({ project: "open", pen: pen(), part: n.id, kind: "answer", state, reason: why, target: child }).then(({ ok, j }) => { if (ok) { setNo(null); setWhy(""); reload(); setErr("Sent. A person reads it before it shows."); } else setErr(j.error || "That could not be sent."); });
  const open = mine.filter(([, x]) => x.state === "proposed"), declined = mine.filter(([, x]) => x.state === "not-linked");
  return (
    <>
      {open.map(([k, x]) => { const c = g.by.get(k.split("|")[1])!; return (
        <div class="pendw">
          <a class="nd pend" href={toRec(c, via, n.id)}>
            <span class="rel">{w.link} · {w.by} {g.by.get(x.by)?.title}</span>
            <span class="ndt"><Mark g={g} kind={c.kind} />{c.title}</span>
            <span class="ndm small muted">{w.since} {x.since}{x.overdue ? " · " + w.overdue : ""}</span>
          </a>
          {keeper && (no === c.id ? (
            <form class="say" onSubmit={(e) => { e.preventDefault(); answer(c.id, "not-linked"); }}>
              <label>{w.reason}<input type="text" required maxLength={500} value={why} onInput={(e) => setWhy((e.target as HTMLInputElement).value)} /></label>
              <p class="acts"><button type="submit" class="btn">{w.send}</button> <button type="button" class="ghost" onClick={() => setNo(null)}>Cancel</button></p>
            </form>
          ) : <p class="acts"><button type="button" class="btn alt" onClick={() => answer(c.id, "linked")}>{w.answer_link}</button> <button type="button" class="ghost" onClick={() => setNo(c.id)}>{w.answer_no}</button></p>)}
        </div>); })}
      {err && <p class="small" role="status">{err}</p>}
      {declined.length > 0 && (
        <details class="declined"><summary>{w.declined_title} ({declined.length})</summary>
          {declined.map(([k, x]) => <p class="small"><a href={toRec(g.by.get(k.split("|")[1])!, via, n.id)}>{g.by.get(k.split("|")[1])?.title}</a>: <b>{w.declined}</b>, {x.reason}. {w.declined_note}</p>)}
        </details>
      )}
    </>
  );
}

// the challenges on a record: each with its reason, whether it has a source, and the keeper's answer under it; an answer never removes it (older ones fold after the newest three)
function Challenged({ g, n }: { g: G; n: N }) {
  const w = g.challenge_words ?? {}, rows = n.challenges ?? [];
  const [all, setAll] = useState(false);
  if (!rows.length) return null;
  const shown = all ? rows : rows.slice(-3);
  const st = (w.states ?? {}) as Record<string, string>;
  return (
    <section class="chals" aria-labelledby={"ch-" + n.id}>
      <h2 id={"ch-" + n.id}>{String(w.title ?? "Challenged")}</h2>
      {rows.length > shown.length && <p><button type="button" class="ghost" onClick={() => setAll(true)}>{String(w.folded)} ({rows.length - shown.length})</button></p>}
      {shown.map((c) => (
        <div class={"chal" + (c.answer ? "" : " open")}>
          <p class="small"><span aria-hidden="true">! </span><b>{c.by}</b> · {c.date} · {c.source ? String(w.with_source) : String(w.no_source)} · <b>{c.answer ? String(w.answered) : String(w.open)}</b></p>
          <p>{c.text}</p>
          {c.source && <p class="small muted">{/^https?:\/\//.test(c.source) ? <a href={c.source}>{c.source}</a> : c.source}</p>}
          {c.answer && <p class="ans small"><b>{st[c.answer.state] ?? c.answer.state}{c.answer.reason ? ": " + c.answer.reason : ""}</b> · {c.answer.by}, {c.answer.date}</p>}
        </div>
      ))}
    </section>
  );
}

// who decides, read from data (site/map/places.yml): the line, the sentence about the process, and the link to where the rule and its change are
function DecidedBy({ g, n, via }: { g: G; n: N; via: string[] }) {
  const d = n.decider;
  if (!d || !d.line) return null;
  const to = d.link ? g.by.get(d.link) : null;
  return (
    <div class="decby">
      <p><b>{d.line}</b>{to && <> <a href={toRec(to, via, n.id)} aria-label={g.decides?.more}>{g.decides?.more} <span aria-hidden="true">▸</span></a></>}</p>
      {d.process && <p class="muted small">{d.process}</p>}
    </div>
  );
}

// the line under the title: who raised the record (a link to the profile), where it first came from, and, apart, that an AI wrote it down (docs/DESIGN-2026-12-12-CONTRIBUTE.md 7.1)
const DAY = (d: string) => (/^\d{4}-\d\d-\d\d/.test(d) ? new Date(d.slice(0, 10) + "T12:00:00Z").toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" }) : d);
function PersonLine({ g, n, who, via }: { g: G; n: N; who?: N | null; via: string[] }) {
  const pl = g.person_line, full = !!pl && pl.kinds.includes(n.kind);
  if (!who && !full && !n.idea_by) return null;
  const word = (o: NonNullable<N["origin"]>[number]) => (pl?.where[o.where] ?? "").replace("{year}", o.year ?? "");
  const rows = n.origin ?? [];
  const ai = full && /AI/.test(n.made_by ?? "") ? n.made_by!.replace(/\s*\(AI\)|^AI:\s*/g, "").trim() : "";
  return (
    <div class="byl">
      {n.kind === "proposal" && n.idea_by ? (
        <p>{g.path?.words.idea_by} <a href={toRec(g.by.get(n.idea_by)!, via, n.id)}>{g.by.get(n.idea_by)?.title}</a>{" · "}
          {n.drafted_by && g.by.get(n.drafted_by) ? <>{g.path?.words.drafted_by} <a href={toRec(g.by.get(n.drafted_by)!, via, n.id)}>{g.by.get(n.drafted_by)!.title}</a></>
            : <>{g.path?.words.drafted_ai} {g.by.get(n.idea_by)?.title}</>}</p>
      ) : <p>
        {who && <>{n.by_how === "kept" ? pl?.kept ?? "Kept by" : pl?.by ?? "By"} <a href={toRec(who, via, n.id)}>{who.title}</a></>}
        {full && rows.length === 0 && <>{who ? " · " : ""}<span class="muted">{pl!.none}</span></>}
      </p>}
      {full && rows.length > 0 && (
        <p class="origin muted small">{rows.map((o, i) => (
          <>{i ? " · " : ""}{o.where === "site" ? "" : o.where === "record" ? "recorded " : (i === 0 ? pl!.first : pl!.again) + " "}<time dateTime={o.date}>{DAY(o.date)}</time>{" "}
            {o.link ? <a href={o.link}>{word(o)}</a> : word(o)}</>))}
        </p>
      )}
      {ai !== "" || (full && /AI/.test(n.made_by ?? "")) ? <p class="aiby muted small">{pl!.ai}{ai && ai !== "unknown" ? " (" + ai + ")" : ""}</p> : null}
    </div>
  );
}

// the places a record belongs to (an area, an infrastructure, a kind of user) as one line of chips: each with the word of its link
function Chips({ g, rows, via, here }: { g: G; rows: { n: N; label: string }[]; via: string[]; here: string }) {
  if (!rows.length) return null;
  const by = new Map<string, N[]>();
  for (const x of rows) (by.get(x.label) ?? by.set(x.label, []).get(x.label)!).push(x.n);
  return (
    <p class="chiprow" aria-label="Places this belongs to">
      {[...by].map(([label, ns]) => <span class="chipgrp"><b>{label}</b>{ns.map((m) => <a class="chip" href={toRec(m, via, here)}><Mark g={g} kind={m.kind} />{m.title}</a>)}</span>)}
    </p>
  );
}

const WORKS: Record_<string> = { yes: "Works", part: "Works in part", no: "Does not work yet", untested: "Built, not tried by a person" };
type Record_<T> = { [k: string]: T };

// the same foot on every record: try it, the full page, and its source in the public Git record (made from the record's own file)
const repoUrl = (g: G, n: N) => (n.repo && g.git ? g.git.base + "/" + n.repo : null);
function Links({ g, n }: { g: G; n: N }) {
  const src = g.git && (n.repo ? g.git.base + "/" + n.repo : n.file ? g.git.base + "/" + g.git.repo + "/src/branch/main/" + n.file : null);
  if (!n.url && !n.try_url && !src) return null;
  return <p class="small links">{n.try_url && <a href={n.try_url}>Try it</a>}{n.url && <a href={n.url}>Open the full page</a>}{src && <a href={src}>Source in Git</a>}</p>;
}

// ---- the written knowledge of a topic: plain words first, then the claims with their sources ----
const SETTING = "osos.explain";   // the reader's Simple / More detail setting, the same one the story and project pages keep
function Knowledge({ g, n, via, ver }: { g: G; n: N; via: string[]; ver?: string | null }) {
  const more = () => { try { const v = localStorage.getItem(SETTING); return v === "standard" || v === "expert"; } catch { return false; } };
  const [deep, setDeepState] = useState(ver ? ver === "expert" : more());
  useEffect(() => setDeepState(ver ? ver === "expert" : more()), [n.id, ver]);
  const setDeep = (on: boolean) => { setDeepState(on); go(location.hash.replace(/^#/, "").split("?")[0], { ...Object.fromEntries(new URLSearchParams(location.hash.split("?")[1] ?? "")), v: on ? "expert" : "plain" }, true); };
  if (!n.layman?.length && !n.claims?.length) return null;
  const both = (n.layman?.length ?? 0) > 0 && (n.claims?.length ?? 0) > 0;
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
    </>
  );
}
