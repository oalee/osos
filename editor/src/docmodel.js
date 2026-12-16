// Round-trip support for the Rich text view: keep front matter, MyST blocks, math and every untouched
// paragraph byte-for-byte; only changed blocks are re-serialised.
import MarkdownIt from 'markdown-it';
import { criticToHtml } from './critic.js';

const md = new MarkdownIt({ html: true });

export function splitFront(text) {
  const m = text.match(/^---\n[\s\S]*?\n---[ \t]*(?:\n|$)/);
  return m ? { front: m[0], body: text.slice(m[0].length) } : { front: '', body: text };
}

/** The Markdown serialiser escapes [ ] _ * ~ in text. Pandoc citations ([@key], [@a; @b], [-@key], @key) must come back as written,
 *  or the paper changes (and a reviewer's save is refused). Undo the escapes inside citations only. */
const KEY = String.raw`@(?=\w)(?:[\w]|[:.#$%&+?<>~/-](?=\w)|\\_)*`;
const unesc = (x) => x.replace(/\\([_*~\[\]])/g, '$1');
export function unescapeCitations(s) {
  if (!s.includes('\\')) return s;
  if (s.includes('`')) return s.split(/((`+)[^`]*?\2(?!`))/).map((x, i) => (i % 3 === 0 ? unescapeOne(x) : i % 3 === 1 ? x : '')).join('');
  return unescapeOne(s);
}
function unescapeOne(s) {
  let out = '', i = 0, m;
  const open = /\\\[(?=-?@)/g;
  while ((m = open.exec(s))) {
    const close = s.indexOf('\\]', open.lastIndex);
    if (close < 0 || /\n/.test(s.slice(open.lastIndex, close)) || close - open.lastIndex > 400) continue;
    out += s.slice(i, m.index) + '[' + unesc(s.slice(open.lastIndex, close)) + ']';
    i = open.lastIndex = close + 2;
  }
  out += s.slice(i);
  return out.replace(new RegExp('(?<![\\w\\\\])' + KEY, 'g'), unesc);
}

const encAttr = (s) => encodeURIComponent(s);
const INLINE = /(`+)[^`]*?\1(?!`)|\{[A-Za-z0-9:_.-]+\}(`+)[^`\n]+?\2(?!`)|\[\]\((?:<[^>\n]*>|[^)\s]*)\)|(?<![\\$])\$(?!\$)[^$\n]*[^$\s\\\n]\$(?!\d)|\[\^[^\]\s]+\]|\[-?@[A-Za-z0-9_][^\]\[\n]*\](?!\()|\\\([^\n]*?\\\)/g;

/** Replace MyST directives, fences, display math and inline math/roles by placeholders. */
export function protect(body) {
  const raws = [];
  const lines = body.split('\n');
  const S = [], M = [];
  let needBlank = false, i = 0;
  const pushBoth = (s, m) => { S.push(s); M.push(m); };
  const pushRaw = (block) => {
    const id = raws.length; raws.push({ kind: 'b', text: block });
    if (S.length && S[S.length - 1].trim() !== '') pushBoth('⟦-⟧', '');
    pushBoth(`⟦b:${id}⟧`, `<div data-rawb="${id}" data-text="${encAttr(block)}"></div>`);
    needBlank = true;
  };
  while (i < lines.length) {
    const l = lines[i];
    let m;
    if ((m = l.match(/^\s{0,3}(`{3,}|~{3,})/))) {
      let j = i + 1;
      while (j < lines.length) { const c = lines[j].match(/^\s{0,3}(`{3,}|~{3,})\s*$/); if (c && c[1][0] === m[1][0] && c[1].length >= m[1].length) break; j++; }
      const end = Math.min(j, lines.length - 1);
      pushRaw(lines.slice(i, end + 1).join('\n')); i = end + 1; continue;
    }
    if ((m = l.match(/^(:{3,})\s*(\{|[A-Za-z][\w-]*)/))) {
      const n = m[1].length; let depth = 1, j = i + 1;
      const stack = [n];
      while (j < lines.length && stack.length) {
        const o = lines[j].match(/^(:{3,})\s*(\{|[A-Za-z][\w-]*)/);
        const c = lines[j].match(/^(:{3,})\s*$/);
        if (o) stack.push(o[1].length);
        else if (c && c[1].length >= stack[stack.length - 1]) stack.pop();
        j++;
      }
      if (!stack.length) { pushRaw(lines.slice(i, j).join('\n')); i = j; continue; }
    }
    if (/^<!--/.test(l)) {
      let j = i; while (j < lines.length && !/-->/.test(lines[j])) j++;
      if (j < lines.length) { pushRaw(lines.slice(i, j + 1).join('\n')); i = j + 1; continue; }
    }
    if (/^\s*\$\$/.test(l)) {
      let j = i;
      if (!/^\s*\$\$[\s\S]*\$\$\s*(?:\([^)\s]+\))?\s*$/.test(l)) { j = i + 1; while (j < lines.length && !/\$\$/.test(lines[j])) j++; }
      if (j < lines.length) { pushRaw(lines.slice(i, j + 1).join('\n')); i = j + 1; continue; }
    }
    // normal line: protect inline pieces
    let s = '', mm = '', pos = 0, r;
    INLINE.lastIndex = 0;
    while ((r = INLINE.exec(l))) {
      s += l.slice(pos, r.index); mm += l.slice(pos, r.index); pos = r.index + r[0].length;
      if (r[1]) { s += r[0]; mm += r[0]; continue; } // inline code stays
      const id = raws.length; raws.push({ kind: 'i', text: r[0] });
      s += `⟦i:${id}⟧`; mm += `<span data-rawi="${id}" data-text="${encAttr(r[0])}"></span>`;
    }
    s += l.slice(pos); mm += l.slice(pos);
    if (needBlank && l.trim() !== '') pushBoth('⟦-⟧', '');
    needBlank = false;
    pushBoth(s, mm); i++;
  }
  const pre = S.join('\n');
  return { raws, pre, html: criticToHtml(M.join('\n'), 'editor') };
}

export function expand(text, raws) {
  return text.replace(/⟦-⟧\n/g, '').replace(/⟦[bi]:(\d+)⟧/g, (_, n) => (raws[+n] ? raws[+n].text : ''));
}

/** Top-level blocks of `pre` (with the placeholder lines) using markdown-it line maps. */
export function splitBlocks(preS, htmlForMap) {
  const tokens = md.parse(htmlForMap, {});
  const starts = tokens.filter((t) => t.level === 0 && t.map).map((t) => t.map[0]);
  const lines = preS.split('\n');
  const chunk = (a, b) => (b <= a ? '' : lines.slice(a, b).join('\n') + (b < lines.length ? '\n' : ''));   // an empty range is empty (it used to give a lone newline: an empty first line)
  const blocks = [];
  const prefix = starts.length ? chunk(0, starts[0]) : preS;
  starts.forEach((s, k) => {
    const e = k + 1 < starts.length ? starts[k + 1] : lines.length;
    const t = chunk(s, e);
    const body = t.replace(/(?:\s|⟦-⟧)+$/, '');
    blocks.push({ body, trail: t.slice(body.length) });
  });
  return { prefix, blocks };
}

function lcs(a, b) {
  let s = 0; while (s < a.length && s < b.length && a[s] === b[s]) s++;
  let e = 0; while (e < a.length - s && e < b.length - s && a[a.length - 1 - e] === b[b.length - 1 - e]) e++;
  const A = a.slice(s, a.length - e), B = b.slice(s, b.length - e);
  const n = A.length, m = B.length;
  const t = Array.from({ length: n + 1 }, () => new Uint16Array(m + 1));
  for (let i = n - 1; i >= 0; i--) for (let j = m - 1; j >= 0; j--) t[i][j] = A[i] === B[j] ? t[i + 1][j + 1] + 1 : Math.max(t[i + 1][j], t[i][j + 1]);
  const pairs = [];
  for (let i = 0; i < s; i++) pairs.push([i, i]);
  let i = 0, j = 0;
  while (i < n && j < m) {
    if (A[i] === B[j]) { pairs.push([s + i, s + j]); i++; j++; } else if (t[i + 1][j] >= t[i][j + 1]) i++; else j++;
  }
  for (let k = 0; k < e; k++) pairs.push([a.length - e + k, b.length - e + k]);
  return pairs;
}

/** Review markup only: comment/highlight/suggestion pieces (a piece may be half of a mark, the rest sits around existing text). */
const MARKUP = /^(?:\{==|==\}|\{>>[\s\S]*?<<\}|\{\+\+[\s\S]*?\+\+\}|\{--|--\}|\{~~|~>[\s\S]*?~~\}|\{\+\+|\+\+\})+$/;

/** A change that only ADDS text (a comment or suggestion mark around words): put the added pieces into S at the matching places,
 *  so the block's own prefix (`#####`, `1.  `, extra spaces) and everything else stays as written. null when it does not apply. */
function patchInsertions(S, nOld0, nNew0) {
  // emphasis marks may move when a mark splits a run (*a [b](u)*  ->  *a* [*b*](u)): leave all of them to S, compare the rest
  const nOld = nOld0.replace(/\*/g, ''), nNew = nNew0.replace(/\*/g, '');
  const n = nOld.length;
  if (!n || S.length > 60000 || nNew.length > 60000) return null;
  const OPT = /[\\\s\u00a0*_]/;   // what the serialiser adds or drops: escapes, spacing, emphasis marks
  const sPos = new Array(n).fill(-1);
  if (S.length * n <= 4e6) lcs(S, nOld).forEach(([i, j]) => (sPos[j] = i));
  else {   // long block: walk both texts once (S may have extra characters; nOld may lack some escapes)
    let i = 0, j = 0;
    while (j < n && i < S.length) { if (S[i] === nOld[j]) sPos[j++] = i++; else if (OPT.test(nOld[j])) j++; else i++; }
  }
  for (let j = 0; j < n; j++) if (sPos[j] < 0 && !OPT.test(nOld[j])) return null;   // only escapes, spacing and emphasis marks may be missing from S
  if (sPos.every((x) => x < 0)) return null;
  const b = lcs(nOld, nNew); if (b.length !== n) return null;        // nNew is not nOld plus added text
  const nPos = new Array(n); b.forEach(([i, j]) => (nPos[i] = j));
  const nextS = (k) => { while (k < n && sPos[k] < 0) k++; return k < n ? sPos[k] : S.length; };
  const prevS = (k) => { while (k >= 0 && sPos[k] < 0) k--; return k >= 0 ? sPos[k] + 1 : 0; };
  const at = new Map();   // position in S -> text to insert there (in order)
  let marks = 0;
  for (let k = 0; k <= n; k++) {
    const from = k === 0 ? 0 : nPos[k - 1] + 1, to = k === n ? nNew.length : nPos[k];
    if (to <= from) continue;
    const text = nNew.slice(from, to);
    if (!MARKUP.test(text)) return null;   // an author's own typing (a star, a word): the normal path writes it
    marks++;
    const pos = k === 0 ? nextS(0) : k === n ? prevS(n - 1) : text[0] === '{' ? nextS(k) : prevS(k - 1);
    at.set(pos, (at.get(pos) || '') + text);
  }
  if (!marks) return null;   // nothing but review markup counts as an insertion
  let out = '';
  for (let i = 0; i <= S.length; i++) { if (at.has(i)) out += at.get(i); if (i < S.length) out += S[i]; }
  const cnt = (t, x) => t.split(x).length - 1;   // a serialiser slip can lose half of a mark: then do not patch
  for (const [o, c] of [['{==', '==}'], ['{++', '++}'], ['{--', '--}'], ['{~~', '~~}']]) if (cnt(out, o) - cnt(S, o) !== cnt(out, c) - cnt(S, c)) return null;
  return out;
}

/** The opposite: a change that only REMOVES review markup (a resolved comment). Take just those comments out of S
 *  ({==text==}{>>id<<} becomes text; the rest stays byte for byte). The serialiser may put a mark elsewhere than the source has it,
 *  so the comment is found in S by its own text, not by position. null when it does not apply. */
function patchRemovals(S, nOld0, nNew0) {
  const nOld = nOld0.replace(/\*/g, ''), nNew = nNew0.replace(/\*/g, '');
  const n = nOld.length;
  if (!n || nNew.length >= n || S.length > 2e6) return null;
  const b = lcs(nOld, nNew);   // lcs trims the common prefix and suffix first: cheap for one removed mark
  if (b.length !== nNew.length) return null;   // nNew is not nOld minus something
  const kept = new Array(n).fill(false); b.forEach(([i]) => (kept[i] = true));
  const notes = [];   // the {>>...<<} pieces that went away
  let any = false;
  for (let j = 0; j < n;) {
    if (kept[j]) { j++; continue; }
    let e = j; while (e < n && !kept[e]) e++;
    const run = nOld.slice(j, e);
    if (!/^(?:\{==|==\}|\{>>[\s\S]*?<<\})+$/.test(run)) return null;   // only comment marks are removed here; suggestions are accepted or rejected by the normal path
    for (const m of run.matchAll(/\{>>[\s\S]*?<<\}/g)) notes.push(m[0]);
    any = true; j = e;
  }
  if (!any || !notes.length) return null;
  let out = S;
  for (const note of notes) {
    const at = out.indexOf(note); if (at < 0) return null;
    let a = at, z = at + note.length;
    // the group of notes that follows one ==}  (==}{>>c1<<}{>>c2<<})
    let g0 = at; while (g0 >= 3 && out.startsWith('<<}', g0 - 3)) { const k0 = out.lastIndexOf('{>>', g0 - 1); if (k0 < 0) break; g0 = k0; }
    const closes = out.slice(0, g0).endsWith('==}');
    let g1 = z; while (out.startsWith('{>>', g1)) { const k = out.indexOf('<<}', g1); if (k < 0) break; g1 = k + 3; }
    const others = (out.slice(g0, g1).split('{>>').length - 1) - 1;
    if (others > 0 || !closes) { out = out.slice(0, a) + out.slice(z); continue; }   // other notes stay on the mark, or a bare note
    // remove ==} + the group, and the matching {==
    const closeAt = g0 - 3;
    let depth = 1, k = closeAt;
    while (k > 0 && depth > 0) { k--; if (out.startsWith('==}', k)) depth++; else if (out.startsWith('{==', k)) depth--; }
    if (depth !== 0) return null;
    let inner = out.slice(k + 3, closeAt);
    const ls = out.lastIndexOf('\n', k - 1) + 1;
    if (/^[ \t>]*$/.test(out.slice(ls, k))) {   // the text now opens the line: a bare "1. " or "- " there would turn into a list, as it did before the mark was added
      const m = /^(\d+)([.)]\s)/.exec(inner); if (m) inner = m[1] + '\\' + inner.slice(m[1].length); else if (/^[-+#]+\s/.test(inner)) inner = '\\' + inner;
    }
    out = out.slice(0, k) + inner + out.slice(g1);
  }
  const cnt = (t, x) => t.split(x).length - 1;
  if (cnt(out, '{==') !== cnt(out, '==}')) return null;
  return out;
}

/** Apply the change N_old -> N_new to the original source block S, when S differs only by normalisation. */
export function patchBlock(S, nOld, nNew) {
  const ins = patchInsertions(S, nOld, nNew); if (ins !== null) return ins;
  const rem = patchRemovals(S, nOld, nNew); if (rem !== null) return rem;
  if (S === nOld) return nNew;
  let p = 0; while (p < nOld.length && p < nNew.length && nOld[p] === nNew[p]) p++;
  let s = 0; while (s < nOld.length - p && s < nNew.length - p && nOld[nOld.length - 1 - s] === nNew[nNew.length - 1 - s]) s++;
  const oldMid = nOld.slice(p, nOld.length - s), newMid = nNew.slice(p, nNew.length - s);
  // anchors: text right before / after the change that is free of escapes, so it can be found in S
  const pick = (get, find) => { for (const n of [40, 24, 12, 6]) { const x = get(n); if (!x.includes('\\') && find(x) >= 0) return x; } return null; };
  const A = p === 0 ? '' : pick((n) => nOld.slice(Math.max(0, p - n), p), (x) => S.indexOf(x));
  if (A === null) return nNew;
  const from = A ? S.indexOf(A) + A.length : 0;
  const B = s === 0 ? '' : pick((n) => nOld.slice(nOld.length - s, nOld.length - s + n), (x) => S.indexOf(x, from));
  if (B === null) return nNew;
  const ib = B ? S.indexOf(B, from) : S.length;
  const strip = (x) => x.replace(/[\\\s]/g, '');
  if (strip(S.slice(from, ib)) !== strip(oldMid)) return nNew;
  return S.slice(0, from) + newMid + S.slice(ib);
}

/** Merge the editor's current blocks into the baseline; unchanged blocks keep their original text. */
export function reconcile(base, newN) {
  const pairs = lcs(base.N, newN);
  const pieces = []; // {body, trail, n}
  let i = 0, j = 0;
  const flush = (i1, j1) => {
    const oldCount = i1 - i, newCount = j1 - j;
    for (let k = 0; k < newCount; k++) {
      const n = newN[j + k];
      if (oldCount === newCount) {
        const o = base.blocks[i + k];
        pieces.push({ body: patchBlock(o.body, base.N[i + k], n), trail: o.trail, n });
      } else pieces.push({ body: n, trail: '\n\n', n });
    }
  };
  for (const [a, b] of pairs) {
    flush(a, b);
    pieces.push({ ...base.blocks[a], n: newN[b] });
    i = a + 1; j = b + 1;
  }
  flush(base.N.length, newN.length);
  pieces.forEach((p, k) => {
    if (k < pieces.length - 1 && !p.trail.includes('\n')) p.trail = '\n\n';
  });
  if (pieces.length) pieces[pieces.length - 1].trail = base.blocks.length ? base.blocks[base.blocks.length - 1].trail : '\n';
  return pieces;
}

export const joinPieces = (prefix, pieces) => prefix + pieces.map((p) => p.body + p.trail).join('');
