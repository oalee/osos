import { useEffect, useState } from "preact/hooks";

// The one action row of every record: comment, or bring an idea (docs/PLAN-2026-12-11-PROFILES-IDEAS.md section 8). Open to everyone, no account:
// the browser can remember a random "pen", the say service derives a public name from it, and everything waits for review before it shows.
interface Mine { id: string; part: string; kind: string; title: string; text: string }
import { mine as fetchMine, pen, usePen } from "./pen";
import { Receipt, Remember } from "./Add";

// mode: "idea" (any record) | "asks" (a problem or question: an idea or a feature that answers it) | "topic" (a place in the knowledge tree) | "unwritten" (a topic nobody wrote yet)
export function OpenRow({ n, kindLabel, open, mode: sort }: { n: { id: string; comments?: { by: string; date: string; text: string }[] }; kindLabel: string; open: boolean; mode: "idea" | "asks" | "topic" | "unwritten" }) {
  const asks = sort === "asks", tree = sort === "topic" || sort === "unwritten";
  const [code, setCode] = useState("");
  const [mode, setMode] = useState<"" | "comment" | "idea" | "offer">("");
  const [remember, setRemember] = useState(false);
  const [as, setAs] = useState("idea");
  const [title, setTitle] = useState(""), [text, setText] = useState("");
  const [mine, setMine] = useState<Mine[]>([]), [name, setName] = useState(""), [on, setOn] = useState<boolean | null>(null), [err, setErr] = useState(""), [busy, setBusy] = useState(false);
  const refresh = () => {
    fetchMine().then((r) => (r.ok ? r.json() : null)).then((j) => {
      setOn(!!(j && j.open)); if (j?.waiting) setMine(j.waiting.filter((m: Mine) => m.part === n.id)); if (j?.name) setName(j.name);
    }).catch(() => setOn(false));
  };
  useEffect(() => { setMode(""); setMine([]); setCode(""); setErr(""); if (open) refresh(); }, [n.id]);
  const send = (e: Event) => {
    e.preventDefault(); setBusy(true); setErr("");
    const body = { project: "open", part: n.id, kind: mode === "comment" ? "comment" : mode === "offer" ? "offer" : tree ? "topic" : as, title, text, link: tree ? "branch" : asks ? "answers" : "relates-to", pen: pen() };
    fetch("/say", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }).then((r) => r.json().then((j) => ({ r, j }))).then(({ r, j }) => {
      setBusy(false);
      if (!r.ok) { setErr(j.error || "That could not be sent."); return; }
      usePen(j.pen, remember); setCode(j.receipt);
      setName(j.pseudonym); setTitle(""); setText(""); setMode(""); refresh();
    }).catch(() => { setBusy(false); setErr("That could not be sent. Please try again."); });
  };
  const undo = (id: string) => {
    fetch("/say", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ project: "open", part: id, kind: "undo", pen: pen() }) }).then(refresh).catch(() => {});
  };
  const comments = n.comments ?? [];
  return (
    <section class="talk">
      <h2>Discussion</h2>
      <Receipt code={code} />
      {comments.map((c) => <p class="cm"><b>{c.by}</b> <time class="muted small">{c.date}</time><br />{c.text}</p>)}
      {mine.map((m) => (
        <p class="cm wait"><b>{name || "You"}</b> <span class="pill">Waiting for review</span><br />{m.title && <><b>{m.title}</b><br /></>}{m.text} <button type="button" class="lk" onClick={() => undo(m.id)}>Take back</button></p>
      ))}
      {(!open || on === false) && <p class="muted small">Comments and ideas open soon.</p>}
      {open && on && !mode && (
        <p class="acts">
          <button type="button" class="ghost" onClick={() => setMode("comment")}>Comment</button>
          <button type="button" class="ghost" onClick={() => setMode("idea")}>{tree ? "Propose a topic here" : asks ? "Propose an idea or feature for this" : "I have an idea for this"}</button>
          {sort === "unwritten" && <button type="button" class="ghost" onClick={() => setMode("offer")}>I can write this</button>}
        </p>
      )}
      {open && on && mode && (
        <form class="say" onSubmit={send}>
          {mode === "idea" && (
            <>
              {asks && <p class="pick"><label><input type="radio" name="as" checked={as === "idea"} onChange={() => setAs("idea")} /> An idea</label> <label><input type="radio" name="as" checked={as === "feature"} onChange={() => setAs("feature")} /> A feature</label></p>}
              <label>{tree ? "The topic, in a few words" : "Your " + (asks ? as : "idea") + " in one sentence"}<input data-similar={!tree && as === "idea" ? "idea" : undefined} type="text" maxLength={140} required minLength={4} value={title} onInput={(e) => setTitle((e.target as HTMLInputElement).value)} /></label>
            </>
          )}
          <label>{mode === "idea" ? "Why, or how (optional)" : mode === "offer" ? "What you would write, and from which sources (optional)" : "Your comment on this " + kindLabel}<textarea rows={3} maxLength={2000} required={mode === "comment"} value={text} onInput={(e) => setText((e.target as HTMLTextAreaElement).value)} /></label>
          <p class="muted small">{name ? "You write as " + name + "." : "You get a made-up name. No account needed."} It shows here, in public, after a person has reviewed it.</p>
          <Remember value={remember} change={setRemember} />
        {err && <p class="err" role="alert">{err}</p>}
          <p class="acts"><button type="submit" class="btn" disabled={busy}>Send</button><button type="button" class="ghost" onClick={() => setMode("")}>Cancel</button></p>
        </form>
      )}
    </section>
  );
}
