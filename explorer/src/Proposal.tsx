import { useState } from "preact/hooks";
import type { ComponentChildren } from "preact";
import type { G, N } from "./common";
import { toRec } from "./common";
import { href } from "./router";

// A proposal drawn from its record (site/proposals/<slug>.yml, tools/proposals.py; docs/DESIGN-2026-12-12-CONTRIBUTE.md 7.3 and 7.5).
// Every number arrives already written out by the tool; nothing here computes money or names a proposal.
export interface Prop {
  goal: { plain: string; expert: string }; method: { plain: string; expert: string }; offered_to?: string; idea: string; opened?: string | null; last_call_until?: string | null; becomes?: string | null;
  drafted_by?: string | null; reviewed_by_person: boolean; deliverables: { id: number | string; title: string; criterion: string; due: string; status: string }[]; months?: number; start?: string | null;
  cost: { note?: string; rows: { kind: string; item: string; hours?: string; range: string; source: string; checked: boolean }[]; not_estimated: string[]; asked: string };
  funding: { state: string; funded: number; spent: number; funders: { name: string; amount?: string; date?: string }[]; note: string };
  safety: { needed: boolean; reviewed: boolean; intro: string; rules: string[]; threats: number };
  open_questions: string[]; claims: { id: string; text: string; ref: string }[]; questions: { id: string; name: string; text: string }[]; methods: { title: string; answers: string; text: string }[];
}

// [text](url) and **bold** in the words of the record; a link to a page of the site is kept as written
export function Md({ t }: { t: string }) {
  const out: ComponentChildren[] = [];
  const re = /\[([^\]]+)\]\(([^)]+)\)|\*\*([^*]+)\*\*/g;
  let i = 0, m: RegExpExecArray | null;
  const clean = t.replace(/\s*\[@[^\]]*\]/g, "").replace(/\\\$/g, "$");
  while ((m = re.exec(clean))) {
    if (m.index > i) out.push(clean.slice(i, m.index));
    out.push(m[1] ? (/^https?:/.test(m[2]) ? <a href={m[2]}>{m[1]}</a> : <>{m[1]}</>) : <b>{m[3]}</b>);
    i = m.index + m[0].length;
  }
  out.push(clean.slice(i));
  return <>{out}</>;
}

const euro = (s: string) => s;

// the facts on a proposal's card under "What came of it": credit is split, the money is the proposal's own three numbers, the safety case is said when it is missing
export function ProposalFacts({ g, n }: { g: G; n: N }) {
  const p = n.proposal as Prop | undefined, w = g.path?.words ?? {};
  if (!p) return null;
  const idea = n.idea_by ? g.by.get(n.idea_by) : null, drafter = n.drafted_by ? g.by.get(n.drafted_by) : null;
  return (
    <span class="pfacts">
      {idea && <span>{w.idea_by} {idea.title} · {drafter ? w.drafted_by + " " + drafter.title : w.drafted_ai + " " + idea.title}</span>}
      <span>{p.deliverables.length} {w.deliverables}{p.months ? " · " + p.months + " " + w.months : ""}</span>
      {p.cost.asked && <span>{w.asked}: {p.cost.asked}{p.cost.not_estimated.length ? " (" + p.cost.not_estimated.length + " items not estimated)" : ""}</span>}
      <span>{w.funded}: {p.funding.state === "unfunded" ? g.proposal_words?.none ?? "none" : p.funding.funded}</span>
      {p.safety.needed && !p.safety.reviewed && <span class="warn"><span aria-hidden="true">⚠ </span>{w.safety_missing}</span>}
    </span>
  );
}
export function ProposalBody({ g, n, via }: { g: G; n: N; via: string[] }) {
  const p = n.proposal as Prop | undefined;
  const [deep, setDeep] = useState(false);
  if (!p) return null;
  const idea = g.by.get(p.idea);
  const pl = g.proposal_words ?? {};
  return (
    <div class="prop">
      <p class="two" role="group" aria-label={pl.reading ?? "Reading"}>
        <button type="button" aria-pressed={!deep} onClick={() => setDeep(false)}>{pl.plain ?? "Plain"}</button>
        <button type="button" aria-pressed={deep} onClick={() => setDeep(true)}>{pl.expert ?? "Expert"}</button>
      </p>
      <section class="flat"><h2>{pl.goal ?? "Goal"}</h2><p><Md t={deep ? p.goal.expert : p.goal.plain} /></p></section>
      <section class="flat"><h2>{pl.method ?? "Method"}</h2><p><Md t={deep ? p.method.expert : p.method.plain} /></p>
        {deep && <ol class="claims">{p.methods.map((m) => <li><b>{m.title}</b> ({m.answers}). <Md t={m.text} /></li>)}</ol>}
      </section>
      {p.safety.needed && (
        <section class={"safety" + (p.safety.reviewed ? "" : " open")} aria-labelledby={"sf-" + n.id}>
          <h2 id={"sf-" + n.id}><span aria-hidden="true">⚠ </span>{pl.safety ?? "Safety, first"}: <span class="chipw">{p.safety.reviewed ? pl.safety_done ?? "reviewed" : pl.safety_open ?? "Not reviewed by anyone yet"}</span></h2>
          <p>{p.safety.intro}</p>
          <details><summary>{pl.rules ?? "Rules and stop rules"} ({p.safety.rules.length})</summary><ul class="claims">{p.safety.rules.map((r) => <li><Md t={r} /></li>)}</ul></details>
          {!p.safety.reviewed && <p class="small"><b>{pl.safety_gate ?? "This proposal cannot leave Draft until this is done."}</b></p>}
        </section>
      )}
      <section aria-labelledby={"dl-" + n.id}>
        <h2 id={"dl-" + n.id}>{pl.deliverables ?? "Deliverables"} ({p.deliverables.length})</h2>
        <ol class="deliv">{p.deliverables.map((d) => (
          <li id={"deliverable-" + d.id}><b>{d.title}</b><span class="dn">{pl.done_when ?? "Done when"}: {d.criterion}</span><span class="due">{d.due}</span>
            {(n.comments ?? []).filter((c) => c.sub === "deliverable-" + d.id).map((c) => <span class="rowcm small"><b>{c.by}</b> <time class="muted">{c.date}</time>: {c.text}</span>)}
            <details class="rowact"><summary aria-label={"More on " + d.title}>⋯</summary>
              <a href={href("/add/comment", { on: n.id, sub: "deliverable-" + d.id })}>Comment</a>
              <a href={href("/add/challenge", { on: n.id, sub: "deliverable-" + d.id })}>Challenge this row</a>
            </details></li>
        ))}</ol>
      </section>
      <section aria-labelledby={"co-" + n.id}>
        <h2 id={"co-" + n.id}>{pl.cost ?? "Cost"}</h2>
        {p.cost.note && <p class="muted small">{p.cost.note}</p>}
        <ul class="costrows">{p.cost.rows.map((r) => (
          <li><span class="ci"><Md t={r.item} /></span> <b>{euro(r.range)}</b>{r.hours && <span class="muted small"> · {r.hours}</span>}
            {!r.checked && <span class="pill">{pl.not_verified ?? "not verified"}</span>}
            <span class="muted small cs"><Md t={r.source} /></span></li>
        ))}</ul>
        <p class="gap">{pl.not_estimated ?? "Not estimated"} ({p.cost.not_estimated.length}): {p.cost.not_estimated.join(", ")}.</p>
        <p><b>{pl.asked ?? "Asked"}: {p.cost.asked}</b> · {pl.funded ?? "Funded"}: {p.funding.state === "unfunded" ? pl.none ?? "none" : p.funding.funded} · {pl.spent ?? "Spent"}: €{p.funding.spent}</p>
      </section>
      <section class="flat">
        <details><summary>{pl.open_questions ?? "Open questions"} ({p.open_questions.length})</summary><ul class="claims">{p.open_questions.map((q) => <li>{q}</li>)}</ul></details>
        <details><summary>{pl.rests_on ?? "What this rests on"} ({p.claims.length} {pl.claims ?? "claims, AI drafts"})</summary>
          <ul class="claims">{p.claims.map((c) => <li><b>{c.id}</b> {g.by.has(c.ref) ? <a href={toRec(g.by.get(c.ref)!, via, n.id)}>{c.text}</a> : c.text}</li>)}</ul></details>
      </section>
      <section class="fund" aria-labelledby={"fd-" + n.id}>
        <h2 id={"fd-" + n.id}>{g.path?.words.fund_row}</h2>
        <p class="small">{g.path?.words.fund_why} {(g.path?.words.fund_links as string[] | undefined)?.map((r, i) => g.by.has(r) ? <>{i ? ", " : ""}<a href={toRec(g.by.get(r)!, via, n.id)}>{r.split("/")[1]}</a></> : null)}</p>
        <p><a class="btn alt" href={href("/add/offer", { on: n.id })}>{g.path?.words.part_do}</a></p>
      </section>
      {idea && <p class="small muted">{pl.answers ?? "Answers the idea"}: <a href={toRec(idea, via, n.id)}>{idea.title}</a></p>}
    </div>
  );
}
