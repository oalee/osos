import type { ComponentChildren } from "preact";
import { toRec } from "./common";
import type { G, N } from "./common";

// R12 (docs/DESIGN-2026-12-16-REVIEWERS.md section 5): [[links]] in note text become links to the record, and tags are chips.
// [[I-003]], [[osos/I-003]] and [[A title of a record]] resolve by id, by the last part of an id, or by title (case and accents ignored);
// [[I-003|my words]] shows "my words". A name that is no record is shown as plain text, not as a broken link. Nothing here names a record.
const fold = (s: string) => s.normalize("NFKD").replace(/\p{M}/gu, "").toLowerCase().replace(/\s+/g, " ").trim();
const index = new WeakMap<G, { id: Map<string, N>; title: Map<string, N> }>();
function lookup(g: G) {
  let x = index.get(g);
  if (!x) {
    x = { id: new Map(), title: new Map() };
    for (const n of g.nodes) {
      x.id.set(fold(n.id), n);
      const tail = fold(n.id.slice(n.id.indexOf("/") + 1));
      if (!x.id.has(tail)) x.id.set(tail, n);
      const t = fold(n.title);
      if (!x.title.has(t)) x.title.set(t, n);
    }
    index.set(g, x);
  }
  return x;
}
export function resolveRef(g: G, ref: string): N | undefined {
  const k = fold(ref), x = lookup(g);
  return g.by.get(ref.trim()) ?? x.id.get(k) ?? x.title.get(k);
}

export type Piece = { text: string } | { ref: string; label: string };
export function pieces(text: string): Piece[] {
  const out: Piece[] = [], re = /\[\[([^\[\]\n]+?)\]\]/g;
  let at = 0, m: RegExpExecArray | null;
  while ((m = re.exec(text))) {
    if (m.index > at) out.push({ text: text.slice(at, m.index) });
    const bar = m[1].indexOf("|"), ref = (bar < 0 ? m[1] : m[1].slice(0, bar)).trim(), label = (bar < 0 ? "" : m[1].slice(bar + 1)).trim();
    out.push({ ref, label });
    at = m.index + m[0].length;
  }
  if (at < text.length) out.push({ text: text.slice(at) });
  return out;
}

export function Rich({ g, text, via, here, none }: { g: G; text: string; via: string[]; here: string; none: string }): ComponentChildren {
  if (!text.includes("[[")) return text;
  return <>{pieces(text).map((p) => {
    if ("text" in p) return p.text;
    const n = resolveRef(g, p.ref);
    if (!n) return <span class="wl-no" title={none}>{p.label || p.ref}</span>;
    // an id alone reads badly in a sentence: show the record's title unless the writer chose words
    const shown = p.label || (resolveRef(g, p.ref)?.title ?? p.ref);
    return <a class="wl" href={toRec(n, via, here)}>{shown}</a>;
  })}</>;
}

// the words a search matches on a record: its title and its tags; "#writing" and "writing" both find the tag
export const tagsOf = (n: N): string[] => (n as N & { tags?: string[] }).tags ?? [];
export function textMatch(n: N, q: string): boolean {
  const k = fold(q.replace(/^#/, ""));
  if (!k) return false;
  return fold(n.title).includes(k) || tagsOf(n).some((t) => fold(t).includes(k));
}
export function TagChips({ n, hrefOf, label }: { n: N; hrefOf: (tag: string) => string; label: string }) {
  const ts = tagsOf(n);
  if (!ts.length) return null;
  return <ul class="tagrow" aria-label={label}>{ts.map((t) => <li><a class="tagchip" href={hrefOf(t)}>#{t}</a></li>)}</ul>;
}
