import { useEffect, useState } from "preact/hooks";
import type { G } from "./common";
import { href } from "./router";
import { PEN, loadStatus, pen, post } from "./Add";

// "Draft a proposal" (docs/DESIGN-2026-12-12-CONTRIBUTE.md 7.4): the nine questions of docs/proposal-template.md in its words (views.yml propose_form), one per screen on a phone,
// deliverables as rows. A draft is kept in this browser and can be sent unfinished. No amount and no pledge anywhere: money is not open.
interface Row { title: string; criterion: string; due: string }
interface Draft { title: string; answers: Record<string, string>; rows: Row[]; at_risk: boolean; step: number }
const key = (idea: string) => "osos.draft.proposal." + idea;
const blank = (): Draft => ({ title: "", answers: {}, rows: [{ title: "", criterion: "", due: "" }], at_risk: false, step: 0 });

export function Propose({ g, params }: { g: G; params: URLSearchParams }) {
  const f = g.propose_form;
  const idea = params.get("on") ?? "";
  const rec = g.by.get(idea);
  const [d, setD] = useState<Draft>(() => { try { return { ...blank(), ...JSON.parse(localStorage.getItem(key(idea)) || "{}") }; } catch { return blank(); } });
  const [open, setOpen] = useState<boolean | undefined>(undefined);
  const [err, setErr] = useState(""), [busy, setBusy] = useState(false), [sent, setSent] = useState<{ name: string } | null>(null);
  useEffect(() => { loadStatus().then((s) => setOpen(!!s?.open)); }, []);
  if (!f) return <div class="addp"><h1>…</h1></div>;
  const qs = f.questions, last = qs.length;      // screens: 0 the title, 1..9 the questions, then the deliverables and the send
  const total = last + 2;
  const set = (p: Partial<Draft>) => { const n = { ...d, ...p }; setD(n); try { localStorage.setItem(key(idea), JSON.stringify(n)); } catch { /* the draft lasts until the page closes */ } };
  const go = (s: number) => { set({ step: Math.max(0, Math.min(total - 1, s)) }); window.scrollTo(0, 0); };
  const setRow = (i: number, p: Partial<Row>) => set({ rows: d.rows.map((r, j) => (j === i ? { ...r, ...p } : r)) });
  const send = (e: Event) => {
    e.preventDefault(); setErr("");
    if (!rec) return setErr("Choose the idea this is for.");
    setBusy(true);
    post({ project: "open", pen: pen(), part: idea, kind: "proposal", title: d.title, ...d.answers, deliverables: d.rows.filter((r) => r.title.trim()), at_risk: d.at_risk })
      .then(({ ok, j }) => {
        setBusy(false);
        if (!ok) return setErr(j.error || "That could not be sent. Your draft is kept here.");
        try { localStorage.setItem(PEN, j.pen); localStorage.removeItem(key(idea)); } catch { /* no storage */ }
        setSent({ name: j.pseudonym });
      }).catch(() => { setBusy(false); setErr("That could not be sent. Your draft is kept here."); });
  };
  if (sent) return <div class="addp"><h1>{f.sent.split(".")[0]}</h1><p class="lead">{sent.name}. {f.sent}</p><p><a href={href("/me")}>See what I sent</a>{rec && <> · <a href={href("/r/" + rec.id)}>Back to {rec.title}</a></>}</p></div>;
  const s = d.step;
  return (
    <div class="addp">
      <h1>{f.title}</h1>
      {rec && <p class="muted small">{f.for}: <a href={href("/r/" + rec.id)}>{rec.title}</a></p>}
      {open === false && <p class="notice small" role="status">Writing opens soon. You can write now; your draft is kept in this browser.</p>}
      <form class="say addf" onSubmit={send}>
        <p class="muted small" role="status">{f.step.replace("{n}", String(s + 1)).replace("{total}", String(total))}</p>
        {s === 0 && (<>
          <p class="muted small">{f.intro}</p>
          <label>{f.name_label}<input type="text" maxLength={140} minLength={4} required value={d.title} onInput={(e) => set({ title: (e.target as HTMLInputElement).value })} /></label>
          <p class="muted small">{f.name_hint}</p>
        </>)}
        {s >= 1 && s <= last && (() => {
          const q = qs[s - 1];
          return (<>
            <label>{s}. {q.label}<textarea rows={6} maxLength={6000} value={d.answers[q.field] ?? ""} onInput={(e) => set({ answers: { ...d.answers, [q.field]: (e.target as HTMLTextAreaElement).value } })} /></label>
            <p class="muted small">{q.example}</p>
            {q.field === "risks" && <label class="check"><input type="checkbox" checked={d.at_risk} onChange={(e) => set({ at_risk: (e.target as HTMLInputElement).checked })} /> {f.at_risk}</label>}
          </>);
        })()}
        {s === last + 1 && (<>
          <fieldset class="rows"><legend>{f.deliverables.label}</legend>
            <p class="muted small">{f.deliverables.hint}</p>
            {d.rows.map((r, i) => (
              <div class="drow">
                <label>{f.deliverables.what}<input type="text" maxLength={140} value={r.title} onInput={(e) => setRow(i, { title: (e.target as HTMLInputElement).value })} /></label>
                <label>{f.deliverables.check}<input type="text" maxLength={300} value={r.criterion} onInput={(e) => setRow(i, { criterion: (e.target as HTMLInputElement).value })} /></label>
                <label>{f.deliverables.due}<input type="text" maxLength={40} value={r.due} placeholder="month 3" onInput={(e) => setRow(i, { due: (e.target as HTMLInputElement).value })} /></label>
                {d.rows.length > 1 && <button type="button" class="ghost" onClick={() => set({ rows: d.rows.filter((_, j) => j !== i) })}>{f.deliverables.remove}</button>}
              </div>
            ))}
            <button type="button" class="ghost" onClick={() => set({ rows: [...d.rows, { title: "", criterion: "", due: "" }] })}>{f.deliverables.add}</button>
          </fieldset>
          <p class="muted small">{f.fund}</p>
          <p class="muted small">{f.licence}</p>
        </>)}
        <p class="muted small">{f.save}</p>
        {err && <p class="err" role="alert">{err}</p>}
        <p class="acts">
          {s > 0 && <button type="button" class="ghost" onClick={() => go(s - 1)}>{f.back}</button>}
          {s < total - 1 ? <button key="next" type="button" class="btn" onClick={() => go(s + 1)}>{f.next}</button> : <button key="send" type="submit" class="btn" disabled={busy || open === false}>{open === false ? "Writing opens soon" : f.send}</button>}
        </p>
      </form>
    </div>
  );
}
