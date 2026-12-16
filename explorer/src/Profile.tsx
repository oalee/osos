import { useEffect } from "preact/hooks";
import type { ComponentChildren } from "preact";
import type { G, Invite, N } from "./common";
import { Mark, groupTo, personRecs, slugOf, toRec } from "./common";
import { go, href } from "./router";
import { isFa } from "./Workspace";

// People and the profile of a person (docs/UX-DESIGN.md section 3). People is a list of profiles; with one person it opens that profile. A profile is a note in the
// workspace: it is built from the person's file in site/people/ and from the graph (who raised a record, works-on links, the work counts). No empty places.
// Every word is `profile_page.words` in site/map/views.yml, in English and Farsi.
const initials = (s: string) => s.split(" ").map((w) => w[0]).join("").slice(0, 2).toUpperCase();
interface PageCfg { decisions_shown?: number; words?: { en?: Record<string, string>; fa?: Record<string, string> } }
function useWords(g: G) {
  const cfg = ((g as unknown as { profile_page?: PageCfg }).profile_page ?? {}), w = cfg.words ?? {}, fa = isFa();
  return { cfg, W: (k: string, n?: number | string) => ((fa ? w.fa?.[k] : undefined) ?? w.en?.[k] ?? "").replace("{n}", String(n ?? "")) };
}
// the records a person raised: the graph's `by` link runs from the record to the person
const raisedBy = (g: G, p: N) => (g.adj.get(p.id) ?? []).filter((x) => x.type === "by" && !x.out).map((x) => g.by.get(x.id)).filter(Boolean) as N[];
const projectsOf = (g: G, p: N) => (g.adj.get(p.id) ?? []).filter((x) => x.type === "works-on" && x.out).map((x) => g.by.get(x.id)).filter(Boolean) as N[];
const counts = (g: G, p: N, W: ReturnType<typeof useWords>["W"]) => {
  const r = raisedBy(g, p), ideas = r.filter((n) => n.kind === "idea").length, decisions = r.filter((n) => n.kind === "decision").length, projects = projectsOf(g, p).length;
  return [ideas && W("n_ideas", ideas), decisions && W("n_decisions", decisions), projects && W("n_projects", projects)].filter(Boolean).join(" · ");
};
const bio = (g: G, p: N, fa: boolean) => (fa ? (p as unknown as { about_fa?: string }).about_fa : "") || p.sentence || (p.vision ? g.by.get(p.vision)?.sentence : "") || "";

export function People({ g, inv }: { g: G; inv: Invite | null }) {
  const { W } = useWords(g), fa = isFa();
  const people = g.nodes.filter((n) => n.kind === "person" && !n.guest), view = g.views.find((v) => v.visual === "profiles");
  const only = people.length === 1 && !inv ? people[0] : null;
  useEffect(() => { if (only) go("/people/" + slugOf(only.id), {}, true); }, [only?.id]);
  if (only) return <p class="muted pad" role="status">…</p>;
  return (
    <div dir={fa ? "rtl" : undefined}>
      <h1>{fa ? W("people") : view?.title ?? W("people")}</h1>
      <p class="lead">{fa ? W("people_note") : view?.sentence ?? W("people_note")}</p>
      <p><a href={fa ? "/fa/people/" : "/en/people/"}>{fa ? "مردمان دانش" : "People of science"}</a></p>
      <ul class="pcards">
        {people.map((p) => (
          <li><a class="pcard" href={toRec(p, [], "")}>
            <span class="av">{initials(p.title)}</span>
            <span class="pn"><b>{p.title}</b><span class="muted small">{bio(g, p, fa)}</span></span>
            <span class="counts muted small">{counts(g, p, W)}</span>
          </a></li>
        ))}
        {inv && <li><span class="pcard you"><span class="av">{initials(inv.pseudonym)}</span><span class="pn"><b>{inv.pseudonym}</b></span></span></li>}
      </ul>
    </div>
  );
}

const byTitle = (a: N, b: N) => a.title.localeCompare(b.title);
function Row({ n, via, here, extra }: { n: N; via: string[]; here: string; extra?: string }) {
  return <li><a href={toRec(n, via, here)}>{n.title}</a>{extra && <span class="muted small"> {extra}</span>}</li>;
}

export function Profile({ g, p, via, add }: { g: G; p: N; via: string[]; inv: Invite | null; add?: ComponentChildren }) {
  const { cfg, W } = useWords(g), fa = isFa(), raised = raisedBy(g, p);
  const ideas = raised.filter((n) => n.kind === "idea"), decisions = raised.filter((n) => n.kind === "decision").sort(byTitle), projects = projectsOf(g, p);
  const areas = g.nodes.filter((n) => n.kind === "area");
  const groups = areas.map((a) => ({ a, recs: ideas.filter((n) => n.area === slugOf(a.id)).sort(byTitle) })).filter((x) => x.recs.length);
  const rest = ideas.filter((n) => !areas.some((a) => slugOf(a.id) === n.area));
  const shown = cfg.decisions_shown ?? 6, work = p.work ?? [], changes = work.reduce((a, w) => a + (w.commits ?? 0), 0);
  const measure = W("measure"), at = measure.indexOf("I-052"), idea = g.by.get("osos/I-052");
  return (
    <div class="profile" dir={fa ? "rtl" : undefined}>
      <header class="phead">
        <span class="av big" aria-hidden="true">{initials(p.title)}</span>
        <div>
          <h1>{p.title}</h1>
          {(p as unknown as { role?: string }).role && <p class="muted small">{(p as unknown as { role?: string }).role} · {W("pen_name")}</p>}
          <p class="lead">{bio(g, p, fa)}</p>
          <p class="muted small pcount">{counts(g, p, W)}{changes ? " · " + changes + " " + W("changes") : ""}</p>
        </div>
        {add}
      </header>

      {groups.length > 0 && (
        <section class="psec" aria-labelledby="h-ideas">
          <h2 id="h-ideas">{W("ideas")}</h2>
          <p class="muted small">{W("ideas_note")}</p>
          {groups.map(({ a, recs }) => (
            <div class="pgroup">
              <h3><a href={href(groupTo("people/" + slugOf(p.id), "area", slugOf(a.id)), { via: via.join(",") || null })}>{a.title}</a> <span class="muted small">{recs.length}</span></h3>
              <ul class="plist">{recs.map((n) => <Row n={n} via={via} here={p.id} />)}</ul>
            </div>
          ))}
          {rest.length > 0 && <div class="pgroup"><ul class="plist">{rest.sort(byTitle).map((n) => <Row n={n} via={via} here={p.id} />)}</ul></div>}
        </section>
      )}

      {projects.length > 0 && (
        <section class="psec" aria-labelledby="h-projects">
          <h2 id="h-projects">{W("projects")}</h2>
          <ul class="pprojects">{projects.map((n) => {
            const w = work.find((x) => x.home && n.url && n.url.replace(/^\/(en|fa)/, "") === x.home), bits = [w?.commits ? w.commits + " " + W("changes") : "", w?.hours ? W("hours", Math.round(w.hours)) : ""].filter(Boolean).join(" · ");
            return <li><a class="card" href={toRec(n, via, p.id)}><span class="ctt"><Mark g={g} kind={n.kind} />{n.title}</span><span class="muted small">{n.sentence}</span>{bits && <span class="muted small">{bits}</span>}</a></li>;
          })}</ul>
        </section>
      )}

      {decisions.length > 0 && (
        <section class="psec" aria-labelledby="h-decisions">
          <h2 id="h-decisions">{W("decisions")}</h2>
          <p class="muted small">{W("decisions_note")}</p>
          <ul class="plist">{decisions.slice(0, shown).map((n) => <Row n={n} via={via} here={p.id} extra={n.stage ? g.stage.get(n.stage) ?? "" : ""} />)}</ul>
          {decisions.length > shown && <details class="pmore"><summary>{W("show_all", decisions.length)}</summary><ul class="plist">{decisions.slice(shown).map((n) => <Row n={n} via={via} here={p.id} extra={n.stage ? g.stage.get(n.stage) ?? "" : ""} />)}</ul></details>}
        </section>
      )}

      {work.length > 0 && (
        <section class="psec" aria-labelledby="h-work">
          <h2 id="h-work">{W("work")}</h2>
          <ul class="work">{work.map((w) => (
            <li><b>{w.home ? <a href={w.home}>{w.title}</a> : w.title}</b>
              <span class="muted small">{[w.commits ? w.commits + " " + W("changes") : "", w.hours ? W("hours", Math.round(w.hours)) : ""].filter(Boolean).join(" · ")}</span></li>
          ))}</ul>
        </section>
      )}

      {measure && <p class="muted small pmeasure">{at < 0 || !idea ? measure : <>{measure.slice(0, at)}<a href={toRec(idea, via, p.id)}>I-052</a>{measure.slice(at + 5)}</>}</p>}
    </div>
  );
}

export { personRecs };
