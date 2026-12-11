import type { ComponentChildren } from "preact";
import type { G, Invite, N, Section } from "./common";
import { Mark, groupTo, partsOf, personRecs, sectionGroups, slugOf, toRec } from "./common";
import { href } from "./router";
import { Tile, keysOf, linkedWith } from "./Tile";

// S2 People and S3 Profile (docs/UX-DESIGN.md section 3). The sections come from `profile:` in site/map/views.yml; nothing here names a kind, an area or a person.
const initials = (s: string) => s.split(" ").map((w) => w[0]).join("").slice(0, 2).toUpperCase();

// "50 ideas · 103 asks · ...": the counts line of a person, from the words of `profile.counts`
export function CountsLine({ g, p }: { g: G; p: N }) {
  const mine = g.nodes.filter((n) => n.by === p.id);
  const parts = g.profile.counts.map((c) => { const k = mine.filter((n) => n.kind === c.kind).length; return k ? k + " " + (k === 1 ? c.one : c.many) : ""; }).filter(Boolean);
  return parts.length ? <p class="counts">{parts.join(" · ")}</p> : null;
}

export function People({ g, inv }: { g: G; inv: Invite | null }) {
  const people = g.nodes.filter((n) => n.kind === "person" && !n.guest), seats = g.nodes.filter((n) => n.kind === "seat");
  const view = g.views.find((v) => v.visual === "seats");
  return (
    <>
      <h1>{view?.title ?? "People"}</h1>
      {view?.sentence && <p class="lead">{view.sentence}</p>}
      <ul class="pcards">
        {people.map((p) => (
          <li><a class="pcard" href={toRec(p, [], "")}>
            <span class="av">{initials(p.title)}</span>
            <span class="pn"><b>{p.title}</b>{p.vision && g.by.get(p.vision) ? <span class="muted small">{g.by.get(p.vision)!.sentence}</span> : null}</span>
            <CountsLine g={g} p={p} />
          </a></li>
        ))}
        {inv && <li><span class="pcard you"><span class="av">{initials(inv.pseudonym)}</span><span class="pn"><b>You · {inv.pseudonym}</b></span></span></li>}
        {seats.map((s) => <li><a class="pcard empty" href={href("/r/" + s.id)}><span class="av" /><span class="pn"><b>{s.title}</b><span class="muted small">{s.state}</span></span></a></li>)}
      </ul>
    </>
  );
}

function Groups({ g, p, sec, via }: { g: G; p: N; sec: Section; via: string[] }) {
  const groups = sectionGroups(g, p, sec);
  if (!groups.length) return null;
  const { keyOf, titleOf } = keysOf(groups), parts = partsOf(g, sec), lead = p.lead ?? [];
  return (
    <section class="psec" aria-labelledby={"h-" + sec.id}>
      <h2 id={"h-" + sec.id}>{sec.title}</h2>
      <div class={"tiles" + (sec.compact ? " compact" : "")}>
        {groups.map((x) => <Tile g={g} grp={x} parts={parts} lead={lead} compact={sec.compact} link={sec.compact ? null : linkedWith(g, x, keyOf, titleOf)} to={href(groupTo("people/" + slugOf(p.id), sec.route ?? sec.id, x.key), { via: via.join(",") || null })} />)}
      </div>
    </section>
  );
}

export function Profile({ g, p, via, inv, add }: { g: G; p: N; via: string[]; inv: Invite | null; add?: ComponentChildren }) {
  const vision = p.vision ? g.by.get(p.vision) : null, q = p.author ? inv?.question?.text : undefined;
  const lead = (p.lead ?? []).map((id) => g.by.get(id)).filter(Boolean) as N[];
  return (
    <>
      <header class="phead">
        <span class="av big" aria-hidden="true">{initials(p.title)}</span>
        <div>
          <h1>{p.title}</h1>
          <p class="muted small">A pen name. The real name is not stored.</p>
          {vision && <p class="lead">{vision.sentence}</p>}
          <CountsLine g={g} p={p} />
        </div>
        {add}
      </header>
      {q && <section class="psec"><h2>{p.title} asks you</h2><p>{q}</p></section>}
      {g.profile.sections.map((sec) => {
        if (sec.type === "lead") return lead.length ? (
          <section class="psec" aria-labelledby={"h-" + sec.id}>
            <h2 id={"h-" + sec.id}>{sec.title}</h2>
            <ul class="lead-row">{lead.map((n) => <li><a class="card" href={toRec(n, via, p.id)}><span class="ctt"><Mark g={g} kind={n.kind} />{n.title}</span>{n.stage && <span class="chipw">{g.stage.get(n.stage) ?? n.stage}</span>}</a></li>)}</ul>
          </section>
        ) : null;
        if (sec.type === "groups") return <Groups g={g} p={p} sec={sec} via={via} />;
        if (sec.type === "work" && p.work?.length) return (
          <section class="psec" aria-labelledby={"h-" + sec.id}>
            <h2 id={"h-" + sec.id}>{sec.title}</h2>
            <ul class="work">{p.work.map((w) => (
              <li><b>{w.home ? <a href={w.home}>{w.title}</a> : w.title}</b>
                <span class="muted small">{[w.commits ? w.commits + " saved changes" : "", w.hours ? "about " + Math.round(w.hours) + " hours" : ""].filter(Boolean).join(" · ")}{w.costs ? <> · <a href={w.costs}>Costs</a></> : null}</span></li>
            ))}</ul>
          </section>
        );
        return null;
      })}
    </>
  );
}

export { personRecs };
