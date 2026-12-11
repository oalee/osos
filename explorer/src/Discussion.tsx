import { useEffect, useState } from "preact/hooks";
import type { ComponentChildren } from "preact";

// The discussion behind a record (docs/PLAN-2026-12-11-DISCUSSIONS.md): three lines on the card, and one strip Said → Challenged → Decided → Recorded in Git
// that ends in the comment row. Reads /api/discussions.json (tools/discussions.py), public words only. A step that is not public is a lock and its note.
// No counts and no record numbers are drawn: a number in a text is replaced by that record's title. Stage names and their order come from the file.
interface Step {
  n: number; type: string; stage: string; at: string; turning: boolean; consent: string; by?: string; by_name?: string; quote?: string; said_in_full?: string; quote_matches_log?: string;
  text?: string; record?: string; state?: string; outcome?: string; because?: string; commit?: string; repo?: string; note?: string;
  source?: { kind?: string; file?: string; anchor?: string };
}
export interface Talk { id: string; story: { said: string; challenged: string; changed: string; state: string }; steps: Step[] }
interface File { log?: { page?: string }; stages: string[]; discussions: Talk[] }
export interface Talks { stages: string[]; logPage: string; by: Map<string, Talk> }
// what the strip needs from the graph of records: a record's title and sentence, the way to it, the page of this record, the base of the Git host
export interface Around { title: (id: string) => string | undefined; sentence: (id: string) => string | undefined; to: (id: string) => string | undefined; page?: string; git?: string }

const STAGE: { [k: string]: string } = { said: "Said", challenged: "Challenged", decided: "Decided", recorded: "Recorded in Git" };
const CARD: [keyof Talk["story"], string, string][] = [["said", "said", "Said"], ["challenged", "challenged", "Challenged"], ["changed", "decided", "Changed"]];
const EMPTY: { [k: string]: string } = { said: "Nobody's words are on record for this.", challenged: "Nothing has challenged it yet. Yours can be the first, below.", decided: "Nothing is decided yet.", recorded: "Not in Git yet." };
const FOLD = 3;      // quiet steps of one stage shown before "Show the earlier ones"

let cache: Promise<Talks | null> | null = null;
export function loadTalks(): Promise<Talks | null> {
  return cache ?? (cache = fetch("/api/discussions.json", { cache: "no-cache" }).then((r) => (r.ok ? r.json() : null)).then((d: File | null) =>
    d ? { stages: d.stages, logPage: d.log?.page ?? "", by: new Map(d.discussions.map((t) => [t.id, t] as [string, Talk])) } : null).catch(() => null));
}
export function useTalk(id: string): { talks: Talks; talk: Talk } | null {
  const [t, setT] = useState<Talks | null>(null);
  useEffect(() => { loadTalks().then(setT); }, []);
  const talk = t?.by.get(id);
  return t && talk ? { talks: t, talk } : null;
}

// plain words: a record number becomes that record's title, a commit hash or a note on sources in brackets is dropped
function plain(text: string, scope: string, a: Around): string {
  return text
    .replace(/\s*\((?:commit )?[0-9a-f]{7,40}\)/g, "")
    .replace(/\s*\(the author's instructions of [^()]*(?:\([^()]*\)[^()]*)*\)/g, "")
    .replace(/\b[A-Z]{1,2}-\d{3}\b/g, (id) => { const t = a.title(scope + "/" + id); return t ? "“" + t + "”" : "another record"; });
}
const cap = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);
const when = (at: string) => at.slice(0, 10) + (at.length > 10 ? " " + at.slice(11, 16) : "");

function Lock() {
  return <svg viewBox="0 0 16 16" width="12" height="12" aria-hidden="true"><rect x="3" y="7" width="10" height="7" rx="1.5" fill="currentColor" /><path d="M5.2 7V5a2.8 2.8 0 0 1 5.6 0v2" fill="none" stroke="currentColor" stroke-width="1.6" /></svg>;
}

// the three lines on the card of a record; a tap goes down to the strip
export function StoryLines({ talk, around }: { talk: Talk; around: Around }) {
  const scope = talk.id.split("/")[0], locked = talk.steps.some((s) => s.consent !== "public");
  const go = () => { const el = document.getElementById("came"); if (el) { el.scrollIntoView({ behavior: "smooth", block: "start" }); (el.querySelector("h2") as HTMLElement | null)?.focus({ preventScroll: true }); } };
  return (
    <button type="button" class="how3" onClick={go} aria-label="How this came about. Go to the trail.">
      {CARD.map(([k, stage, label]) => (
        <span class={"hl s-" + stage}><i class="dot" aria-hidden="true">{k === "said" && locked && <Lock />}</i><b>{label}</b><span>{plain(talk.story[k], scope, around)}</span></span>
      ))}
    </button>
  );
}

function Point({ s, scope, talks, around, open, toggle }: { s: Step; scope: string; talks: Talks; around: Around; open: boolean; toggle: () => void }) {
  if (s.consent !== "public") return <li class="pt lock"><i class="dot" aria-hidden="true"><Lock /></i><span class="ptb"><b>Not public</b><span class="sub">{s.note}</span></span></li>;
  const t = (x?: string) => plain(x ?? "", scope, around);
  const src = s.source ?? {};
  let title = "", sub = "", body: ComponentChildren = null, link: ComponentChildren = null;
  const log = src.kind === "log" && src.anchor && talks.logPage ? <a href={talks.logPage + "#" + src.anchor}>In the log</a> : null;
  const page = around.page ? <a href={around.page}>The record</a> : null;
  if (s.type === "message" || s.type === "quote") {
    const edited = !!s.quote && !!s.said_in_full && s.quote_matches_log !== "exact";
    title = "The author"; sub = "“" + (s.quote ?? s.said_in_full ?? "") + "”";
    body = <>
      {s.quote && <figure><figcaption>{edited ? "As quoted in the record (spelling corrected, parts cut)" : s.said_in_full ? "Word for word" : "As quoted in the record"}</figcaption><blockquote>{s.quote}</blockquote></figure>}
      {s.said_in_full && (edited || !s.quote) && <figure><figcaption>As written, the whole message</figcaption><blockquote>{s.said_in_full}</blockquote></figure>}
      {s.type === "quote" && <p class="muted small">These words are in the record only; the public log does not hold this message.</p>}
    </>;
    link = log ?? page;
  } else if (s.type === "prompt") {
    title = "An instruction for an AI worker"; sub = "Written by the AI coordinator from the author's words";
    link = src.file ? <a href={"/" + src.file.replace(/^provenance\//, "provenance-files/")}>The instruction</a> : null;
  } else if (s.type === "challenge" || s.type === "decision" || s.type === "tried") {
    const to = s.record ? around.to(s.record) : undefined, sen = s.record ? around.sentence(s.record) : undefined;
    title = cap(t(s.text)); sub = s.type === "challenge" ? "A question raised on it" + (s.state ? " · " + s.state : "") : s.type === "tried" ? "Something tried" + (s.outcome ? " · " + s.outcome : "") : "A decision" + (s.state ? " · " + s.state : "");
    body = <>{sen && sen !== s.text && <p>{sen}</p>}{s.because && <p><b>Why:</b> {t(s.because)}</p>}</>;
    link = to ? <a href={to}>{s.type === "challenge" ? "Open the question" : s.type === "tried" ? "Open what was tried" : "Open the decision"}</a> : page;
  } else if (s.type === "comment") {
    title = s.by_name || "A reader"; sub = "“" + (s.quote ?? "") + "”";
    body = <>{s.text && <p><b>{s.text}</b></p>}<blockquote>{s.quote}</blockquote></>;
  } else if (s.type === "commit") {
    return <li class="pt quiet"><i class="dot" aria-hidden="true" /><span class="ptb"><span class="sub"><time>{when(s.at)}</time> Saved in Git</span></span>{around.git && s.repo && s.commit && <a class="go" href={around.git + "/" + s.repo + "/commit/" + s.commit}>The commit</a>}</li>;
  } else {
    // a line of the record's own history: all of it is already on the line, nothing to open
    return <li class={"pt" + (s.turning ? " turn" : " quiet")}><i class="dot" aria-hidden="true" /><span class="ptb"><span class={s.turning ? "ptt" : "sub"}>{cap(t(s.text))}</span><time>{when(s.at)}</time></span></li>;
  }
  return (
    <li class={"pt" + (s.turning ? " turn" : "") + (open ? " open" : "")}>
      <button type="button" class="ptk" aria-expanded={open} onClick={toggle}>
        <i class="dot" aria-hidden="true" />
        <span class="ptb"><span class="ptt">{title}</span>{!open && sub && <span class="sub">{sub}</span>}<time>{when(s.at)}</time></span>
        <i class="chev" aria-hidden="true">{open ? "−" : "+"}</i>
      </button>
      {open && <div class="ptx">{body}{link && <p class="small links">{link}</p>}</div>}
    </li>
  );
}

// the strip; its last part is whatever is passed as children (the comment row)
export function Strip({ talk, talks, around, children }: { talk: Talk; talks: Talks; around: Around; children?: ComponentChildren }) {
  const [open, setOpen] = useState<number | null>(null), [all, setAll] = useState<string | null>(null);
  useEffect(() => { setOpen(null); setAll(null); }, [talk.id]);
  const scope = talk.id.split("/")[0];
  return (
    <section class="came" id="came">
      <h2 tabIndex={-1}>How this came about</h2>
      <p class="muted small">{talk.story.state === "generated" ? "Put together by a tool from the public record, not written by a person. " : ""}Tap a point to read the words.</p>
      <ol class="strip">
        {talks.stages.map((st) => {
          const rows = talk.steps.filter((s) => s.stage === st), quiet = rows.filter((s) => !s.turning && s.consent === "public");
          const hide = all === st || quiet.length <= FOLD ? new Set<number>() : new Set(quiet.slice(0, quiet.length - FOLD).map((s) => s.n));
          return (
            <li class={"stg s-" + st + (rows.length ? "" : " none")}>
              <h3><i class="dot" aria-hidden="true" />{STAGE[st] ?? st}</h3>
              <ul>
                {!rows.length && <li class="pt empty"><i class="dot" aria-hidden="true" /><span class="ptb"><span class="sub">{EMPTY[st] ?? "Nothing yet."}</span></span></li>}
                {hide.size > 0 && <li class="pt quiet"><i class="dot" aria-hidden="true" /><button type="button" class="lk" onClick={() => setAll(st)}>Show the earlier ones</button></li>}
                {rows.filter((s) => !hide.has(s.n)).map((s) => <Point s={s} scope={scope} talks={talks} around={around} open={open === s.n} toggle={() => setOpen(open === s.n ? null : s.n)} />)}
              </ul>
            </li>
          );
        })}
        {children && <li class="stg s-you"><h3><i class="dot" aria-hidden="true" />Your turn</h3>{children}</li>}
      </ol>
    </section>
  );
}
