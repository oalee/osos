import { useEffect, useState } from "preact/hooks";
import type { ComponentChildren } from "preact";
import { go, href } from "./router";
import type { Route } from "./router";
import { OpenRow } from "./OpenRow";
import { StoryLines, Strip, useTalk } from "./Discussion";
import type { Around } from "./Discussion";
import { Mark, isHub, QUIET, RING, Track, loadViews, neighbours, rungIndex, step, toRec, useInvite, useWide, whereIs } from "./common";
import type { G, Invite, Item, Nb, N, ViewDef } from "./common";
import { Ladder, RungScreen } from "./Ladder";
import { GroupScreen } from "./Group";
import { Add, Me, Talk, YourTurn } from "./Add";
import { People, Profile } from "./Profile";




// ---- the trail: where you came from, kept in the address ----
const stopsOf = (r: Route) => (r.params.get("via") || "").split(",").filter(Boolean);
const routeOf = (stop: string) => (stop.startsWith("g:") ? "/" + stop.slice(2) : stop.startsWith("v:") ? (stop === "v:" ? "/people" : "/v/" + stop.slice(2)) : stop.startsWith("person/") ? "/people/" + stop.slice(7) : "/r/" + stop);
function stopName(g: G, stop: string): string {
  if (stop.startsWith("g:")) return whereIs(g, stop.slice(2))?.title ?? "Back";
  if (stop === "v:") return "People";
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

const rest = (total: number, pg: number) => { const r = total - (pg + 1) * RING; return r > 1 ? r : 0; };   // a "More" place is never spent on one last thing

// ---- screens ----
export function Views({ route }: { route: Route }) {
  const [g, setG] = useState<G | null | undefined>(undefined);
  const inv = useInvite(), wide = useWide();
  useEffect(() => { loadViews().then(setG); }, []);
  useEffect(() => { window.scrollTo(0, 0); }, [route.path]);
  // old addresses go to the nearest new screen: the ideas of an area are the author's group, any other old view is the platform
  useEffect(() => {
    if (!g || !(route.path.startsWith("/v/") || route.path.startsWith("/ideas/"))) return;
    const ps = route.path.split("/").filter(Boolean), id = ps[0] === "v" ? ps[1] : "ideas", vd = g.views.find((x) => x.id === id);
    if (vd?.visual === "tree") return;
    const who = g.nodes.find((n) => n.kind === "person" && n.author) ?? g.nodes.find((n) => n.kind === "person");
    const area = ps[0] === "v" ? ps[2] : ps[1];
    if (id === "ideas" && who) go("/people/" + who.id.slice(7) + (area && g.by.has("area/" + area) ? "/area/" + area : ""), {}, true);
    else go(g.ladder.some((r) => r.id === id) ? "/osos/" + id : "/osos", {}, true);
  }, [g, route.path]);
  useEffect(() => { const t = setTimeout(() => { const h = document.querySelector("main h1"); if (h?.textContent) document.title = h.textContent + " · OSOS"; }, 60); return () => clearTimeout(t); }, [g, route.path]);
  if (g === undefined) return <p class="muted pad" role="status">Loading…</p>;
  if (g === null) return <div class="page ideas"><h1>Ideas</h1><p class="lead">The ideas are not published yet.</p></div>;
  const p = route.path, via = stopsOf(route);
  const ctx = { g, via, wide, inv, pg: 0 };
  const rec = (id: string) => (g.by.has(id) ? <Record {...ctx} n={g.by.get(id)!} /> : <Missing />);
  let body;
  if (p.startsWith("/r/")) body = rec(decodeURIComponent(p.slice(3)));
  else if (p.startsWith("/idea/")) body = rec(decodeURIComponent(p.slice(6)));
  else if (p === "/add" || p.startsWith("/add/")) body = <Add key={p + "?" + route.params.toString()} g={g} kind={p.slice(5)} params={route.params} />;
  else if (p === "/me") body = <Me />;
  else if (p === "/people" || p === "/views") body = <><DoorTrail path={p} /><People g={g} inv={inv} /></>;
  else if (p.startsWith("/people/")) {
    const parts = p.slice(8).split("/"), who = g.by.get("person/" + decodeURIComponent(parts[0]));
    const w = parts.length > 2 ? whereIs(g, "people/" + p.slice(8)) : null;
    if (!who) body = <Missing />;
    else if (parts.length === 1) body = <Profile g={g} p={who} via={via} inv={inv} add={<a class="btn addto" href={href("/add")}>+ Add to this</a>} />;
    else if (w) body = <GroupScreen g={g} w={w} via={via} here={"g:" + p.slice(1)} add={w.by === "area" ? <a class="btn addto" href={href("/add/idea", { area: w.key })}>+ Add to this</a> : undefined} />;
    else body = <Missing />;
  } else if (p === "/osos") body = <><DoorTrail path={p} /><Ladder g={g} /></>;
  else if (p.startsWith("/osos/")) {
    const parts = p.slice(6).split("/"), r = g.ladder.find((x) => x.id === parts[0]), w = r ? whereIs(g, "osos/" + p.slice(6)) : null;
    body = r && w ? (parts.length === 1 ? <RungScreen g={g} r={r} via={via} w={w} /> : <GroupScreen g={g} w={w} via={via} here={"g:" + p.slice(1)} bare={r.bare} />) : <Missing />;
  } else {
    const parts = p.startsWith("/v/") ? p.slice(3).split("/") : [g.home];
    const v = g.views.find((x) => x.id === parts[0]);
    if (!v) body = <Missing />;
    else if (v.visual === "tree") body = <Tree {...ctx} v={v} at={parts[1] ? decodeURIComponent(parts.slice(1).join("/")) : null} learn={route.params.get("learn")} />;
    else body = <People g={g} inv={inv} />;
  }
  return <div class={"page ideas" + (wide ? " wide" : "")}>{body}</div>;
}

interface Ctx { g: G; via: string[]; wide: boolean; pg: number; inv: Invite | null }

function Missing() {
  return <><h1>Not found</h1><p class="lead">There is no such page here.</p><a class="btn" href={href("/people")}>Back to the people</a></>;
}


// the neighbours of a record in three rows (docs/UX-DESIGN.md section 5): Why is what sits on a rung above it, What came of it what sits below, Linked the rest
const SHOWN = 9;
function NRow({ g, title, rows, via, here, empty, spine }: { g: G; title: string; rows: (Nb & { n: N; label: string; tone: string })[]; via: string[]; here: string; empty?: ComponentChildren; spine?: "up" | "down" }) {
  const [all, setAll] = useState(false);
  useEffect(() => setAll(false), [here]);
  if (!rows.length && !empty) return null;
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
            {x.n.stage && <span class="ndm"><span class="chipw">{g.stage.get(x.n.stage) ?? x.n.stage}</span></span>}
          </a>
        ))}
      </div>
      {rows.length > SHOWN && !all && <p><button type="button" class="ghost" onClick={() => setAll(true)}>Show more</button></p>}
    </section>
  );
}

function Record({ g, via, wide, inv, n }: Ctx & { n: N }) {
  const seat = n.kind === "seat", flip = isHub(g, n.kind);       // a place (an area, an infrastructure) lists everything linked to it in rows
  const every = neighbours(g, n.id);
  const all = every.filter((x) => flip || !isHub(g, x.n.kind));
  const chips = flip ? [] : every.filter((x) => isHub(g, x.n.kind));
  const mine = rungIndex(g, n.kind);
  const lvl = (x: { n: N }) => (mine < 0 ? -1 : rungIndex(g, x.n.kind));
  const loud = all.filter((x) => !QUIET.has(x.type)), quiet = all.filter((x) => QUIET.has(x.type));
  const why = loud.filter((x) => lvl(x) >= 0 && lvl(x) < mine), came = loud.filter((x) => lvl(x) > mine);
  const linked = [...loud.filter((x) => !(lvl(x) >= 0 && lvl(x) !== mine)), ...quiet];
  const who = n.by ? g.by.get(n.by) : null;
  const vision = n.vision ? g.by.get(n.vision) : null;
  const k = g.kind.get(n.kind);
  const found = useTalk(n.id);           // the discussion behind this record, when the public record holds one
  const around: Around = { title: (id) => g.by.get(id)?.title, sentence: (id) => g.by.get(id)?.sentence, to: (id) => (g.by.has(id) ? toRec(g.by.get(id)!, via, n.id) : undefined), page: n.url, git: g.git?.base };
  const writable = !seat && n.kind !== "area";
  const came_ = found && <Strip talk={found.talk} talks={found.talks} around={around} />;      // the strip ends in the comment row
  const q = undefined as string | undefined;
  const detail = (
    <div class="detail">
      {writable && <YourTurn n={n} />}
      {q && <section><h2>{n.title} asks you</h2><p>{q}</p></section>}
      {(n.why?.length ?? 0) > 0 && <section><h2>The reason given</h2>{n.why!.map((w) => <p class="quote">{w}</p>)}</section>}
      {(n.steps?.length ?? 0) > 0 && <section><h2>Step by step</h2><ol class="steps">{n.steps!.map((st) => <li class={"w-" + (st.works ?? "untested")}><b>{st.does}</b>{st.sees && <span>Sees: {st.sees}</span>}{st.breaks && <span class="brk">Stops here: {st.breaks}</span>}<em>{WORKS[st.works ?? ""] ?? st.works}</em></li>)}</ol></section>}
      {n.note && <section><h2>Where it stands today</h2><p>{n.note}</p></section>}
      {n.accept && <section><h2>Done when</h2><p>{n.accept}</p></section>}
      {(n.made_from?.length ?? 0) > 0 && <section><h2>Made from</h2><p>{n.made_from!.join(" · ")}</p></section>}
      <Knowledge g={g} n={n} via={via} />
      {!found && (n.history?.length ?? 0) > 0 && <section><h2>Its story so far</h2><ol class="hist">{n.history!.map((h) => <li><time>{h.date}</time><span>{h.text.charAt(0).toUpperCase() + h.text.slice(1)}</span></li>)}</ol></section>}
      {found && !wide ? came_ : null}
      {writable && <Talk n={n} />}
      <Links g={g} n={n} />
    </div>
  );
  return (
    <>
      <Trail g={g} via={via} here={n.id} />
      <div class={wide ? "cols" : ""}>
        <div class={writable ? "has-yt" : ""}>
          <NRow g={g} title="Why" spine="down" rows={why} via={via} here={n.id} empty={mine > 0 ? (
            <p class="gap">Not linked to a reason yet. <button type="button" class="ghost" onClick={() => window.dispatchEvent(new CustomEvent("osos-add", { detail: { mode: "comment", on: n.id, text: "A reason for this: " } }))}>Suggest one</button></p>
          ) : undefined} />
          <div class="pic"><div class="hub">
            <p class="kind"><Mark g={g} kind={n.kind} dashed={seat} />{k?.label}{n.group ? " · " + n.group : ""}</p>
            <h1>{n.title}</h1>
            {seat && <p class="lead">{n.state}. Their ideas will appear here when they join; nothing is shown for them until then.</p>}
            {n.sentence && <p class="lead">{n.sentence}</p>}
            {vision && <p class="vis"><b>{vision.title}.</b> {vision.sentence}</p>}
            {who && <p class="byl">By <a href={toRec(who, via, n.id)}>{who.title}</a></p>}
            <Track g={g} n={n} />
            {found && <StoryLines talk={found.talk} around={around} />}
          </div></div>
          <NRow g={g} title="What came of it" spine="up" rows={came} via={via} here={n.id} />
          <NRow g={g} title="Linked" rows={linked} via={via} here={n.id} />
          <Chips g={g} rows={chips} via={via} here={n.id} />
        </div>
        {detail}
      </div>
      {wide && came_}
    </>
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
