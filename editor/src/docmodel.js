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
const KEY = String.raw`@(?=\w)(?:[\w]|[:.#$%&+?<>~/-](?=\w)|\\[_*~])*`;
const unesc = (x) => x.replace(/\\([_*~\[\]])/g, '$1');
export function unescapeCitations(s) {
  if (!s.includes('\\')) return s;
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
const INLINE = /(`+)[^`]*?\1(?!`)|\{[A-Za-z0-9:_.-]+\}(`+)[^`\n]+?\2(?!`)|\[\]\((?:<[^>\n]*>|[^)\s]*)\)|(?<![\\$])\$(?!\$)[^$\n]*[^$\s\\\n]\$(?!\d)|\[\^[^\]\s]+\]|\\\([^\n]*?\\\)/g;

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
      if (!/^\s*\$\$[\s\S]*\$\$\s*$/.test(l)) { j = i + 1; while (j < lines.length && !/\$\$/.test(lines[j])) j++; }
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

/** Apply the change N_old -> N_new to the original source block S, when S differs only by normalisation. */
export function patchBlock(S, nOld, nNew) {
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
