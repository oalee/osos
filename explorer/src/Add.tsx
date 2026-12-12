import { useEffect, useState } from "preact/hooks";
import type { G, N } from "./common";
import { Mark, slugOf } from "./common";
import { href } from "./router";

// The Add screen (docs/UX-DESIGN.md section 6, first three choices): comment, an idea, a feature for OSOS. Everything goes through the /say service into the
// private queue; nothing shows in public before a person has read it. A draft is kept in this browser until it is sent, so a reload or a closed service loses nothing.
export const PEN = "osos.pen", DRAFT = "osos.draft";
export const pen = () => { try { return localStorage.getItem(PEN) || ""; } catch { return ""; } };
interface Mine { id: string; part: string; kind: string; title: string; text: string }
interface Status { open: boolean; name: string; waiting: Mine[] }

let status: Promise<Status | null> | null = null;
export function loadStatus(fresh = false): Promise<Status | null> {
  if (fresh || !status) {
    const p = pen();
    status = fetch("/say" + (p ? "?mine=" + encodeURIComponent(p) : ""), { cache: "no-store" }).then((r) => (r.ok ? r.json() : null))
      .then((j) => (j && j.ok ? { open: !!j.open, name: j.name || "", waiting: j.waiting || [] } : null)).catch(() => null);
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

// the bar at the foot of a record: fixed at the bottom on a phone, a panel at the side on a wide screen
export function YourTurn({ n }: { n: N }) {
  const [s] = useStatus();
  if (s === undefined) return null;
  return (
    <aside class="yt" aria-label="Your turn">
      {s && s.open ? (
        <>
          <b class="ytl">Your turn</b>
          <a class="btn" href={href("/add/comment", { on: n.id })}>Comment</a>
          <a class="btn alt" href={href("/add/idea", { on: n.id })}>Build on this</a>
          {n.kind === "idea" && <a class="btn alt" href={href("/add/proposal", { on: n.id })}>Draft a proposal</a>}
        </>
      ) : <p class="muted small">Writing opens soon.</p>}
    </aside>
  );
}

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

type Kind = "comment" | "idea" | "feature";
interface Form { kind: Kind; on: string; area: string; builds: string; title: string; text: string; why: string; persona: string; infra: string; mood: string }
const EMPTY: Form = { kind: "comment", on: "", area: "", builds: "", title: "", text: "", why: "", persona: "", infra: "", mood: "" };
const MOODS = [{ id: "wrong", label: "This is wrong", say: "I think this is wrong. " }, { id: "missing", label: "Something is missing", say: "Something is missing here. " }, { id: "agree", label: "I agree", say: "I agree. " }];

export function Add({ g, kind, params }: { g: G; kind: string; params: URLSearchParams }) {
  const [s, reload] = useStatus();
  const [f, setF] = useState<Form>(() => {
    let d: Partial<Form> = {};
    try { d = JSON.parse(localStorage.getItem(DRAFT) || "{}"); } catch { /* no draft */ }
    const k = (["comment", "idea", "feature"].includes(kind) ? kind : d.kind || "") as Kind | "";
    const start = { ...EMPTY, ...(k && d.kind === k ? d : {}), kind: (k || "comment") as Kind };
    for (const key of ["on", "area", "text"] as const) { const v = params.get(key); if (v) start[key] = v; }
    if (params.get("on") && start.kind === "idea") start.builds = params.get("on")!;
    if (params.get("on") && start.kind === "idea") start.on = "";
    return start;
  });
  const [chosen, setChosen] = useState(!!kind);
  const [busy, setBusy] = useState(false), [err, setErr] = useState(""), [sent, setSent] = useState<{ id: string; name: string; pen: string; back: string } | null>(null);
  const set = (p: Partial<Form>) => { const n = { ...f, ...p }; setF(n); try { localStorage.setItem(DRAFT, JSON.stringify(n)); } catch { /* no storage: the draft lasts until the page closes */ } };
  useEffect(() => { setChosen(!!kind); }, [kind]);
  const areas = g.nodes.filter((n) => n.kind === "area"), personas = g.nodes.filter((n) => n.kind === "persona"), infras = g.nodes.filter((n) => n.kind === "infrastructure");
  const text = f.kind === "idea" ? f.title : f.kind === "feature" ? f.title + " " + f.text : "";
  const like = f.kind === "comment" ? [] : similar(g, text, f.builds);
  const on = f.on ? g.by.get(f.on) : null;
  const ok = s?.open === true;
  const choose = (k: Kind) => { set({ kind: k }); history.replaceState(null, "", location.pathname + location.search + href("/add/" + k, { on: params.get("on"), area: params.get("area") })); setChosen(true); };

  const send = (e: Event) => {
    e.preventDefault(); setErr("");
    let body: Record<string, string>;
    if (f.kind === "comment") {
      if (!f.on) return setErr("Choose the record your comment is on.");
      const say = MOODS.find((m) => m.id === f.mood)?.say ?? "";
      body = { part: f.on, kind: "comment", text: (say + f.text).trim() };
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
      try { localStorage.setItem(PEN, j.pen); localStorage.removeItem(DRAFT); } catch { /* no storage */ }
      window.scrollTo(0, 0); setSent({ id: j.id, name: j.pseudonym, pen: j.pen, back: f.on || f.builds }); setF({ ...EMPTY, kind: f.kind }); reload();
    }).catch(() => { setBusy(false); setErr("That could not be sent. Your draft is kept here."); });
  };

  if (sent) return <Sent g={g} sent={sent} back={sent.back} />;
  return (
    <div class="addp">
      <h1>Add</h1>
      {s !== undefined && !ok && <p class="notice small" role="status">Writing opens soon. You can write now; your draft is kept in this browser.</p>}
      {!chosen ? (
        <ul class="choices">
          {([["comment", "Comment", "On a record: say what is wrong, missing, or that you agree."], ["idea", "An idea", "One sentence, in the area it belongs to."], ["feature", "A feature for OSOS", "As a kind of user, I want something, so that."]] as [Kind, string, string][])
            .map(([k, t, d]) => <li><button type="button" class="choice" onClick={() => choose(k)}><b>{t}</b><span class="muted small">{d}</span></button></li>)}
        </ul>
      ) : (
        <form class="say addf" onSubmit={send}>
          <h2>{f.kind === "comment" ? "Comment" : f.kind === "idea" ? "An idea" : "A feature for OSOS"}</h2>
          {f.kind === "comment" && (
            <>
              <Pick g={g} label="On which record" value={f.on} set={(id) => set({ on: id })} />
              {on && <p class="muted small">{on.sentence}</p>}
              <Chips label="Optional" items={MOODS} value={f.mood as string} set={(v) => set({ mood: f.mood === v ? "" : v })} />
              <label>Your comment<textarea rows={4} maxLength={2000} required value={f.text} onInput={(e) => set({ text: (e.target as HTMLTextAreaElement).value })} /></label>
            </>
          )}
          {f.kind === "idea" && (
            <>
              <label>Your idea in one sentence<input type="text" maxLength={140} minLength={4} required value={f.title} onInput={(e) => set({ title: (e.target as HTMLInputElement).value })} /></label>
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
              <p><b>Is it one of these?</b> Add your voice instead.</p>
              <ul>{like.map((n) => <li><span><Mark g={g} kind={n.kind} />{n.title}</span> <button type="button" class="ghost" onClick={() => { set({ kind: "comment", on: n.id, mood: "agree", text: "" }); }}>I agree</button></li>)}</ul>
            </div>
          )}
          <p class="muted small">{s?.name ? "You write as " + s.name + ". " : "You get a made-up name; no account, and your address is not stored. "}A person reads it first; it is public once approved.</p>
          {err && <p class="err" role="alert">{err}</p>}
          <p class="acts"><button type="submit" class="btn" disabled={busy || !ok}>{ok ? "Send for review" : "Writing opens soon"}</button><a class="ghost" href={f.on ? href("/r/" + f.on) : "#/people"} onClick={() => { /* the draft stays */ }}>Cancel</a></p>
        </form>
      )}
    </div>
  );
}

function Sent({ g, sent, back }: { g: G; sent: { id: string; name: string; pen: string }; back: string }) {
  const [msg, setMsg] = useState("");
  const [undone, setUndone] = useState(false);
  const copy = () => { (navigator.clipboard?.writeText(sent.pen) ?? Promise.reject()).then(() => setMsg("Copied."), () => setMsg("Your key: " + sent.pen)); };
  const undo = () => post({ project: "open", part: sent.id, kind: "undo", pen: pen() }).then(() => setUndone(true));
  const rec = back ? g.by.get(back) : null;
  return (
    <div class="addp">
      <h1>{undone ? "Taken back" : "Sent for review"}</h1>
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
      <p class="muted small">{s?.name ? "You are " + s.name + ". " : ""}The name lives in this browser and cannot be recovered without the key.</p>
      {s === undefined ? <p class="muted">Loading…</p> : !s?.waiting.length ? <p class="muted">Nothing is waiting for review.</p> : (
        <ul class="mine">{s.waiting.map((m) => (
          <li><b>{m.title || m.text}</b><span class="pill">Waiting for review</span>{" "}
            <button type="button" class="lk" onClick={() => post({ project: "open", part: m.id, kind: "undo", pen: pen() }).then(reload)}>Take back</button></li>
        ))}</ul>
      )}
    </div>
  );
}
