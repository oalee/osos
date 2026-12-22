import { useEffect, useRef, useState } from "preact/hooks";
import type { G, N } from "./common";
import { Mark, slugOf, useInvite } from "./common";
import { href } from "./router";

// The Add screen (docs/UX-DESIGN.md section 6, first three choices): comment, an idea, a feature for OSOS. Everything goes through the /say service into the
// private queue. Keep drafts in memory only.
import { mine, pen, usePen } from "./pen";
export { pen };

export function Remember({ value, change }: { value: boolean; change: (v: boolean) => void }) {
  return <label class="check"><input type="checkbox" checked={value} onChange={(e) => change(e.currentTarget.checked)} />
    Remember me on this device. Leave off on a shared device.</label>;
}

export function Receipt({ code }: { code: string }) {
  return code ? <p>Write down your private code <bdi>{code}</bdi>. <a href="/contribute/status/">Check a receipt on this site · Notes and requests</a></p> : null;
}

interface Mine { id: string; part: string; kind: string; title: string; text: string }
interface Status { open: boolean; name: string; waiting: Mine[]; answer_days?: number }

let status: Promise<Status | null> | null = null;
export function loadStatus(fresh = false): Promise<Status | null> {
  if (fresh || !status) {
    status = mine().then((r) => (r.ok ? r.json() : null))
      .then((j) => (j && j.ok ? { open: !!j.open, name: j.name || "", waiting: j.waiting || [], answer_days: j.answer_days } : null)).catch(() => null);
  }
  return status;
}
export function useStatus(): [Status | null | undefined, () => void] {
  const [s, setS] = useState<Status | null | undefined>(undefined);
  const load = (fresh = false) => { loadStatus(fresh).then(setS); };
  useEffect(() => load(), []);
  return [s, () => load(true)];
}
export const post = (body: object) => fetch("/say", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }).then((r) => r.json().then((j) => ({ ok: r.ok, j })));

// the bar at the foot of a record: fixed at the bottom on a phone, a panel at the side on a wide screen. Which acts it offers is data (views.yml `turn:`): two in the bar, the rest behind ⋯
export function YourTurn({ g, n }: { g: G; n: N }) {
  const [s] = useStatus();
  const inv = useInvite();
  const [more, setMore] = useState(false), [msg, setMsg] = useState("");
  const [receipt, setReceipt] = useState("");
  const opener = useRef<HTMLButtonElement>(null);
  const turn = g.turn;
  const set = turn ? (turn.by_kind[n.kind] ?? turn.by_kind[turn.default]) : null;
  const ready = (ids: string[]) => ids.map((id) => ({ id, ...turn!.acts[id] })).filter((x) => x.ready !== false && x.label && (!x.kinds || x.kinds.includes(n.kind)));
  useEffect(() => { if (!more) return; const k = (e: KeyboardEvent) => { if (e.key === "Escape") { setMore(false); opener.current?.focus(); } }; window.addEventListener("keydown", k); return () => window.removeEventListener("keydown", k); }, [more]);
  if (s === undefined || !turn || !set) return null;
  // K1: an invited reviewer writes in the writing space (private to the author and the invited reviewers); the public ways to write are not offered to her here
  if (inv) return (
    <aside class="yt" aria-label="Your turn">
      <p class="small">You review this paper as <b>{inv.pseudonym}</b>. Write in the <a href="/edit/">writing space</a>. What you write there is not public.</p>
    </aside>
  );
  const bar = ready(set.bar), rest = ready(set.more);
  const act = (x: Act) => {
    if (x.action === "metoo") { post({ project: "open", pen: pen(), part: n.id, kind: "metoo" }).then(({ ok, j }) => { if (ok) usePen(j.pen); setReceipt(ok ? j.receipt : ""); setMsg(ok ? "Sent. A person reads it before it shows." : j.error || "That could not be sent."); setMore(false); }); }
  };
  const btn = (x: Act, cls: string) => x.action ? <button type="button" class={"btn " + cls} onClick={() => act(x)}>{x.label}</button> : <a class={"btn " + cls} href={href(x.to!, { on: n.id })}>{x.label}</a>;
  return (
    <aside class="yt" aria-label="Your turn">
      {s && s.open ? (
        <>
          <b class="ytl">Your turn</b>
          {bar.map((x, i) => btn(x, i ? "alt" : ""))}
          {rest.length > 0 && <button type="button" class="btn alt more" ref={opener} aria-haspopup="dialog" aria-expanded={more} aria-label="More ways to take part" onClick={() => setMore(true)}>⋯</button>}
          <ul class="ytside" aria-label="More ways to take part">{rest.map((x) => <li>{x.action ? <button type="button" class="lk" onClick={() => act(x)}>{x.label}</button> : <a href={href(x.to!, { on: n.id })}>{x.label}</a>}</li>)}</ul>
          {msg && <p class="small" role="status">{msg}</p>}
          <Receipt code={receipt} />
          <p class="muted small ytnote">A person reads everything before it shows{s.answer_days ? ", usually within " + s.answer_days + " days" : ""}.</p>
          {more && (
            <div class="sheet" role="dialog" aria-modal="true" aria-label="What do you want to do?">
              <div class="sheetbox">
                <p class="sheeth"><b>What do you want to do?</b><button type="button" class="ghost" autoFocus aria-label="Close" onClick={() => { setMore(false); opener.current?.focus(); }}>✕</button></p>
                <ul>{rest.slice(0, 5).map((x) => (
                  <li>{x.action ? <button type="button" class="sheetrow" onClick={() => act(x)}><b>{x.label}</b><span class="muted small">{x.hint}</span></button>
                    : <a class="sheetrow" href={href(x.to!, { on: n.id })}><b>{x.label}</b><span class="muted small">{x.hint}</span></a>}</li>
                ))}</ul>
              </div>
            </div>
          )}
        </>
      ) : <p class="muted small">Writing opens soon.</p>}
    </aside>
  );
}
interface Act { id: string; label: string; hint?: string; to?: string; action?: string; ready?: boolean; kinds?: string[] }

// approved comments of a record, and what this browser sent that still waits
export function Talk({ n }: { n: N }) {
  const [s, reload] = useStatus();
  const mine = (s?.waiting ?? []).filter((m) => m.part === n.id);
  if (!(n.comments?.length) && !mine.length) return null;
  return (
    <section class="talk">
      <h2>Discussion</h2>
      {(n.comments ?? []).map((c) => <p class="cm"><b>{c.by}</b> <time class="muted small">{c.date}</time><br />{c.text}</p>)}
      {mine.map((m) => (
        <p class="cm wait"><b>{s?.name || "You"}</b> <span class="pill">Waiting for review</span><br />{m.text}{" "}
          <button type="button" class="lk" onClick={() => post({ project: "open", part: m.id, kind: "undo", pen: pen() }).then(reload)}>Take back</button></p>
      ))}
    </section>
  );
}

// records with similar words: a record shares at least two words of three letters or more with what was typed
const words = (t: string) => [...new Set(t.toLowerCase().split(/[^\p{L}\p{N}]+/u).filter((w) => w.length > 3))];
export function similar(g: G, text: string, skip?: string): N[] {
  const w = words(text);
  if (text.trim().split(/\s+/).length < 3 || !w.length) return [];
  const kinds = new Set(g.ladder.flatMap((r) => r.kinds));
  return g.nodes.filter((n) => kinds.has(n.kind) && n.id !== skip)
    .map((n) => { const h = new Set(words(n.title + " " + n.sentence)); return { n, k: w.filter((x) => h.has(x)).length }; })
    .filter((x) => x.k >= Math.min(2, w.length)).sort((a, b) => b.k - a.k).slice(0, 5).map((x) => x.n);
}

function Chips<T extends string>({ label, items, value, set }: { label: string; items: { id: T; label: string }[]; value: T | ""; set: (v: T) => void }) {
  return (
    <fieldset class="chips"><legend>{label}</legend>
      {items.map((x) => <button type="button" class="chip" aria-pressed={value === x.id} onClick={() => set(x.id)}>{x.label}</button>)}
    </fieldset>
  );
}

// choose a record by its words (builds on, or the record a comment is on)
function Pick({ g, label, value, set, optional }: { g: G; label: string; value: string; set: (id: string) => void; optional?: boolean }) {
  const [q, setQ] = useState("");
  const cur = value ? g.by.get(value) : null;
  const kinds = new Set(g.ladder.flatMap((r) => r.kinds));
  const hit = q.trim().length > 1 ? g.nodes.filter((n) => kinds.has(n.kind) && n.title.toLowerCase().includes(q.trim().toLowerCase())).slice(0, 5) : [];
  return (
    <div class="pick">
      <label>{label}{optional ? " (optional)" : ""}
        {cur ? <span class="picked"><Mark g={g} kind={cur.kind} />{cur.title} <button type="button" class="lk" onClick={() => set("")}>Change</button></span>
          : <input type="search" value={q} placeholder="a few words of its title" onInput={(e) => setQ((e.target as HTMLInputElement).value)} />}
      </label>
      {!cur && hit.length > 0 && <ul class="hits">{hit.map((n) => <li><button type="button" onClick={() => { set(n.id); setQ(""); }}><Mark g={g} kind={n.kind} />{n.title}</button></li>)}</ul>}
    </div>
  );
}

type Kind = "comment" | "idea" | "feature" | "challenge" | "problem" | "solution" | "offer";
const KINDS: Kind[] = ["comment", "idea", "feature", "challenge", "problem", "solution", "offer"];
interface Form { kind: Kind; on: string; sub: string; area: string; builds: string; title: string; text: string; why: string; source: string; persona: string; infra: string }
const EMPTY: Form = { kind: "comment", on: "", sub: "", area: "", builds: "", title: "", text: "", why: "", source: "", persona: "", infra: "" };
const HEAD: Record<Kind, string> = { comment: "Comment", idea: "An idea", feature: "A feature for OSOS", challenge: "Challenge", problem: "Raise a problem", solution: "Offer a solution", offer: "I can do part of this" };

export function Add({ g, kind, params }: { g: G; kind: string; params: URLSearchParams }) {
  const [s, reload] = useStatus();
  const [f, setF] = useState<Form>(() => {
    const start = { ...EMPTY, kind: (KINDS.includes(kind as Kind) ? kind : "comment") as Kind };
    for (const key of ["on", "area", "text", "sub"] as const) { const v = params.get(key); if (v) start[key] = v; }
    if (params.get("on") && start.kind === "idea") { start.builds = params.get("on")!; start.on = ""; }
    return start;
  });
  const [remember, setRemember] = useState(false);
  const [chosen, setChosen] = useState(!!kind);
  const [busy, setBusy] = useState(false), [err, setErr] = useState(""), [sent, setSent] = useState<{ id: string; name: string; receipt: string; pen: string; back: string } | null>(null);
  const set = (p: Partial<Form>) => setF({ ...f, ...p });
  useEffect(() => { setChosen(!!kind); }, [kind]);
  const areas = g.nodes.filter((n) => n.kind === "area"), personas = g.nodes.filter((n) => n.kind === "persona"), infras = g.nodes.filter((n) => n.kind === "infrastructure");
  const text = f.kind === "idea" || f.kind === "problem" || f.kind === "solution" ? f.title : f.kind === "feature" ? f.title + " " + f.text : "";
  const remote = (f.kind === "idea" || f.kind === "problem") && document.querySelector('script[src="/en/_app/scale-live.js"]');
  const like = remote || f.kind === "comment" || f.kind === "challenge" || f.kind === "offer" ? [] : similar(g, text, f.builds || f.on);
  const on = f.on ? g.by.get(f.on) : null;
  const said = f.kind === "challenge" && on ? (on.challenges ?? []).slice(-3) : [];      // so she adds, and does not repeat
  const ok = s?.open === true;
  const choose = (k: string) => { if (KINDS.includes(k as Kind)) set({ kind: k as Kind }); history.replaceState(null, "", location.pathname + location.search + href("/add/" + k, { on: params.get("on"), area: params.get("area") })); setChosen(true); };

  const send = (e: Event) => {
    e.preventDefault(); setErr("");
    let body: Record<string, string>;
    if (f.kind === "comment" || f.kind === "offer") {
      if (!f.on) return setErr("Choose the record your comment is on.");
      body = { part: f.on, kind: f.kind, text: f.text.trim(), ...(f.sub ? { sub: f.sub } : {}) };
    } else if (f.kind === "challenge") {
      if (!f.on) return setErr("Choose the record you are challenging.");
      body = { part: f.on, kind: "challenge", text: f.text.trim(), source: f.source.trim(), ...(f.sub ? { sub: f.sub } : {}) };
    } else if (f.kind === "problem") {
      body = { part: f.on || "new", kind: "problem", title: f.title, text: f.text };
    } else if (f.kind === "solution") {
      if (!f.on) return setErr("Choose the problem this answers.");
      body = { part: f.on, kind: "solution", title: f.title, text: f.text };
    } else if (f.kind === "idea") {
      const area = f.area || (f.builds ? g.by.get(f.builds)?.area ?? "" : "");
      if (!area) return setErr("Choose the area it belongs to.");
      body = { part: f.builds || "area/" + area, kind: "idea", title: f.title, text: f.why, link: f.builds ? "builds-on" : "relates-to", area };
    } else {
      const p = personas.find((x) => x.id === f.persona);
      if (!p || !f.infra) return setErr("Choose the kind of user and the infrastructure.");
      body = { part: "infrastructure/" + slugOf(f.infra), kind: "feature", title: f.title, persona: slugOf(f.persona), text: "As " + p.title.toLowerCase() + ", I want " + f.title.replace(/^i want /i, "") + (f.text ? ", so that " + f.text : "") + "." };
    }
    setBusy(true);
    post({ project: "open", pen: pen(), ...body }).then(({ ok: good, j }) => {
      setBusy(false);
      if (!good) return setErr(j.error || "That could not be sent. Your draft is kept here.");
      usePen(j.pen, remember);
      window.scrollTo(0, 0); setSent({ id: j.id, name: j.pseudonym, pen: j.pen, receipt: j.receipt, back: f.on || f.builds }); setF({ ...EMPTY, kind: f.kind }); reload();
    }).catch(() => { setBusy(false); setErr("That could not be sent. Your draft is kept here."); });
  };

  if (sent) return <Sent g={g} sent={sent} back={sent.back} />;
  const ch = g.add_choices;
  return (
    <div class="addp">
      <h1>{chosen ? HEAD[f.kind] : "Add"}</h1>
      {s !== undefined && !ok && <p class="notice small" role="status">Writing opens soon. You can write now; keep this page open while you write.</p>}
      {!chosen ? (
        <>
          <p class="lead">{ch?.question ?? "What do you want to add?"}</p>
          <ul class="choices">
            {(ch?.items ?? []).map((x) => <li><button type="button" class="choice" onClick={() => choose(x.id)}><b>{x.label}</b><span class="muted small">{x.hint}</span></button></li>)}
          </ul>
        </>
      ) : (
        <form class="say addf" onSubmit={send}>
          {(f.kind === "comment" || f.kind === "offer" || f.kind === "challenge" || f.kind === "solution" || (f.kind === "problem" && f.on)) && (
            <>
              <Pick g={g} label={f.kind === "solution" ? "The problem it answers" : f.kind === "problem" ? "About which record" : "On which record"} value={f.on} set={(id) => set({ on: id })} optional={f.kind === "problem"} />
              {on && <p class="muted small">{on.sentence}</p>}
              {f.sub && <p class="muted small">About: {f.sub.replace(/^deliverable-/, "deliverable ")}</p>}
            </>
          )}
          {f.kind === "problem" && !f.on && <Pick g={g} label="About which record" value={f.on} set={(id) => set({ on: id })} optional />}
          {f.kind === "comment" && <label>Your comment<textarea rows={4} maxLength={2000} required value={f.text} onInput={(e) => set({ text: (e.target as HTMLTextAreaElement).value })} /></label>}
          {f.kind === "offer" && <label>Which part you can do<textarea rows={4} maxLength={2000} required value={f.text} onInput={(e) => set({ text: (e.target as HTMLTextAreaElement).value })} /></label>}
          {f.kind === "challenge" && (
            <>
              <label>What is wrong or missing?<textarea rows={5} maxLength={2000} required value={f.text} onInput={(e) => set({ text: (e.target as HTMLTextAreaElement).value })} /></label>
              <label>What backs this? (you may skip)<input type="text" maxLength={300} value={f.source} placeholder="a link, a number, a paper, where you saw it" onInput={(e) => set({ source: (e.target as HTMLInputElement).value })} /></label>
              {said.length > 0 && (
                <div class="like" role="region" aria-label="Already said on this record">
                  <p><b>Already said on this record</b></p>
                  <ul>{said.map((c) => <li><span class="small">“{c.text.length > 110 ? c.text.slice(0, 110) + "…" : c.text}”</span></li>)}</ul>
                </div>
              )}
            </>
          )}
          {(f.kind === "problem" || f.kind === "solution") && (
            <>
              <label>{f.kind === "problem" ? "The problem in one sentence" : "Your solution in one sentence"}<input data-similar={f.kind === "problem" ? "problem" : undefined} type="text" maxLength={140} minLength={4} required value={f.title} onInput={(e) => set({ title: (e.target as HTMLInputElement).value })} /></label>
              <label>{f.kind === "problem" ? "Who is affected, and how? (optional)" : "How would it work? (optional)"}<textarea rows={3} maxLength={2000} value={f.text} onInput={(e) => set({ text: (e.target as HTMLTextAreaElement).value })} /></label>
            </>
          )}
          {f.kind === "idea" && (
            <>
              <label>Your idea in one sentence<input data-similar="idea" type="text" maxLength={140} minLength={4} required value={f.title} onInput={(e) => set({ title: (e.target as HTMLInputElement).value })} /></label>
              <Chips label="Its area" items={areas.map((a) => ({ id: slugOf(a.id), label: a.title }))} value={f.area} set={(v) => set({ area: v })} />
              <Pick g={g} label="It builds on" value={f.builds} set={(id) => set({ builds: id })} optional />
              <label>Why, or how (optional)<textarea rows={3} maxLength={2000} value={f.why} onInput={(e) => set({ why: (e.target as HTMLTextAreaElement).value })} /></label>
            </>
          )}
          {f.kind === "feature" && (
            <>
              <Chips label="As" items={personas.map((a) => ({ id: a.id, label: a.title }))} value={f.persona} set={(v) => set({ persona: v })} />
              <label>I want<input type="text" maxLength={140} minLength={4} required value={f.title} placeholder="to read a paper in plain words" onInput={(e) => set({ title: (e.target as HTMLInputElement).value })} /></label>
              <label>So that<input type="text" maxLength={300} value={f.text} onInput={(e) => set({ text: (e.target as HTMLInputElement).value })} /></label>
              <Chips label="Which infrastructure" items={infras.map((a) => ({ id: a.id, label: a.title }))} value={f.infra} set={(v) => set({ infra: v })} />
            </>
          )}
          {like.length > 0 && (
            <div class="like" role="region" aria-label="Similar records">
              <p><b>Is it one of these?</b> Say it there instead.</p>
              <ul>{like.map((n) => <li><span><Mark g={g} kind={n.kind} />{n.title}</span> <button type="button" class="ghost" onClick={() => { set({ kind: "comment", on: n.id, text: "" }); }}>Comment there</button></li>)}</ul>
            </div>
          )}
          <Remember value={remember} change={setRemember} />
          <p class="muted small">{s?.name ? "You write as " + s.name + ". " : "You get a made-up name. No account needed. "}A person reads it before it shows{s?.answer_days ? ", usually within " + s.answer_days + " days" : ""}. It is public once approved.</p>
          {err && <p class="err" role="alert">{err}</p>}
          <p class="acts"><button type="submit" class="btn" disabled={busy || !ok}>{ok ? "Send" : "Writing opens soon"}</button><a class="ghost" href={f.on ? href("/r/" + f.on) : "#/people"}>Cancel</a></p>
        </form>
      )}
    </div>
  );
}

function Sent({ g, sent, back }: { g: G; sent: { id: string; name: string; receipt: string; pen: string }; back: string }) {
  const [msg, setMsg] = useState("");
  const [undone, setUndone] = useState(false);
  const copy = () => { (navigator.clipboard?.writeText(sent.pen) ?? Promise.reject()).then(() => setMsg("Copied."), () => setMsg("Your key: " + sent.pen)); };
  const undo = () => post({ project: "open", part: sent.id, kind: "undo", pen: sent.pen }).then(({ ok }) => ok ? setUndone(true) : setMsg("Could not take it back."));
  const rec = back ? g.by.get(back) : null;
  return (
    <div class="addp">
      <h1>{undone ? "Taken back" : "Sent for review"}</h1>
      {!undone && <Receipt code={sent.receipt} />}
      {!undone && <p class="lead">You are {sent.name} here. A person reads it first; it is public once approved.</p>}
      <p class="muted small">{sent.name} is a name made up for this browser. Keep the key to write as the same name later; without it the name cannot be recovered.</p>
      <p class="acts"><button type="button" class="btn alt" onClick={copy}>Copy my key</button>{!undone && <button type="button" class="ghost" onClick={undo}>Undo</button>}</p>
      {msg && <p class="small" role="status">{msg}</p>}
      <p><a href={href("/me")}>See what I sent</a>{rec && <> · <a href={href("/r/" + rec.id)}>Back to {rec.title}</a></>}</p>
    </div>
  );
}

// what this browser sent and is waiting for review
export function Me() {
  const [s, reload] = useStatus();
  return (
    <div class="addp">
      <h1>What I sent</h1>
      <a href="/contribute/status/">Check a receipt</a>
      <p class="muted small">{s?.name ? "You are " + s.name + ". " : ""}Keep your key to use this name again.</p>
      {s === undefined ? <p class="muted">Loading…</p> : !s?.waiting.length ? <p class="muted">Nothing is waiting for review.</p> : (
        <ul class="mine">{s.waiting.map((m) => (
          <li><b>{m.title || m.text}</b><span class="pill">Waiting for review</span>{" "}
            <button type="button" class="lk" onClick={() => post({ project: "open", part: m.id, kind: "undo", pen: pen() }).then(reload)}>Take back</button></li>
        ))}</ul>
      )}
    </div>
  );
}
