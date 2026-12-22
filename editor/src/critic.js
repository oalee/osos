// CriticMarkup: parse, convert to HTML, accept/reject. Same grammar as tools/strip_critic.py.
//   {++add++}  {--del--}  {~~old~>new~~}  {==highlight==}{>>comment<<}  {>>comment<<}
const NB = '(?:(?!\\n[ \\t]*\\n)[\\s\\S])*?'; // no blank line inside one markup
const CAP = '(' + NB + ')';
const SRC =
  `\\{\\+\\+${CAP}\\+\\+\\}|\\{--${CAP}--\\}|\\{~~${CAP}~>${CAP}~~\\}|\\{==${CAP}==\\}((?:\\{>>${NB}<<\\})*)|\\{>>${CAP}<<\\}`;

export const ID_RE = /^[cs][a-z0-9]{4,8}$/;
export const newId = (kind) => kind + Math.random().toString(36).slice(2, 7).padEnd(5, 'x');
export const COMMENT_SEP = '<<}{>>'; // replies are further {>>..<<} right after the first one

/** Ranges of the text where markup must be left alone: front matter, code fences, inline code. */
export function protectedRanges(text) {
  const ranges = [];
  const lines = text.split('\n');
  let off = 0, i = 0;
  if (lines[0] === '---') {
    let j = 1, o = lines[0].length + 1;
    while (j < lines.length && !/^---\s*$/.test(lines[j])) { o += lines[j].length + 1; j++; }
    if (j < lines.length) { ranges.push([0, o + lines[j].length]); i = j + 1; off = o + lines[j].length + 1; }
  }
  let fence = null, fstart = 0;
  for (; i < lines.length; i++) {
    const l = lines[i];
    if (fence) {
      const m = l.match(/^\s{0,3}(`{3,}|~{3,})\s*$/);
      if (m && m[1][0] === fence[0] && m[1].length >= fence.length) { ranges.push([fstart, off + l.length]); fence = null; }
    } else {
      const m = l.match(/^\s{0,3}(`{3,}|~{3,})/);
      if (m) { fence = m[1]; fstart = off; }
      else {
        const re = /(`+)[^`\n]*?\1(?!`)/g; let c;
        while ((c = re.exec(l))) ranges.push([off + c.index, off + c.index + c[0].length]);
      }
    }
    off += l.length + 1;
  }
  if (fence) ranges.push([fstart, text.length]);
  return ranges;
}

export function findCritic(text) {
  const zones = protectedRanges(text);
  const re = new RegExp(SRC, 'g');
  const out = [];
  let m;
  while ((m = re.exec(text))) {
    const start = m.index, end = start + m[0].length;
    if (zones.some(([a, b]) => start >= a && start < b)) continue;
    let it;
    if (m[1] !== undefined) it = { type: 'add', text: m[1] };
    else if (m[2] !== undefined) it = { type: 'del', text: m[2] };
    else if (m[3] !== undefined) it = { type: 'sub', old: m[3], new: m[4] };
    else if (m[5] !== undefined) it = { type: 'hl', text: m[5], comments: [...m[6].matchAll(/\{>>([\s\S]*?)<<\}/g)].map((x) => x[1]) };
    else it = { type: 'cmt', comments: [m[7]] };
    out.push({ ...it, start, end, raw: m[0], index: out.length });
  }
  // thread ids: {==x==}{>>c1abc<<} (comment) and {++x++}{>>s1abc<<} (suggestion: the id mark follows it directly)
  out.forEach((it, i) => {
    if (it.type === 'hl') { it.ids = it.comments.filter((x) => ID_RE.test(x)); it.id = it.ids[0]; }
    const n = out[i + 1];
    if (['add', 'del', 'sub'].includes(it.type) && n && n.type === 'cmt' && n.start === it.end && ID_RE.test(n.comments[0])) { it.id = n.comments[0]; it.idEnd = n.end; n.hidden = true; }
  });
  return out;
}

/** Give every suggestion mark without an id one (a new id mark right behind it). Returns the new text. */
export function ensureIds(text) {
  const items = findCritic(text);
  let out = text;
  for (const it of items.filter((x) => ['add', 'del', 'sub'].includes(x.type) && !x.id).reverse()) out = out.slice(0, it.end) + `{>>${newId('s')}<<}` + out.slice(it.end);
  return out;
}

export const splitComment = (s) => (s || '').split(COMMENT_SEP);
export function parseComment(s) {
  const m = s.match(/^([^:\n]{1,40}?):\s+([\s\S]*)$/);
  return m ? { who: m[1], body: m[2] } : { who: '', body: s };
}

const esc = (s) => s.replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;');

/** Replace the markup by inline HTML. mode 'editor' feeds Tiptap, 'preview' adds source indexes. */
export function criticToHtml(text, mode = 'editor') {
  const items = findCritic(text);
  let out = '', pos = 0;
  for (const it of items) {
    out += text.slice(pos, it.start);
    pos = it.end;
    const ci = (mode === 'preview' ? ` data-ci="${it.index}"` : '') + (it.id ? ` data-tid="${it.id}"` : '');
    if (it.hidden && mode === 'preview') continue;
    const enc = (c) => encodeURIComponent(c.join(COMMENT_SEP));
    if (it.type === 'add') out += `<ins data-c="add"${ci}>${it.text}</ins>`;
    else if (it.type === 'del') out += `<del data-c="del"${ci}>${it.text}</del>`;
    else if (it.type === 'sub') out += `<del data-c="del"${ci}>${it.old}</del><ins data-c="add"${ci}>${it.new}</ins>`;
    else if (it.type === 'hl') out += `<mark data-c="cmt" data-text="${enc(it.comments)}"${ci}>${it.text}</mark>`;
    else out += `<span data-c="point" data-text="${enc(it.comments)}"${ci}></span>`;
  }
  return out + text.slice(pos);
}

export function resolveItem(text, index, action) {
  const it = findCritic(text)[index];
  if (!it) return text;
  let rep;
  const accept = action === 'accept';
  if (it.type === 'add') rep = accept ? it.text : '';
  else if (it.type === 'del') rep = accept ? '' : it.text;
  else if (it.type === 'sub') rep = accept ? it.new : it.old;
  else if (it.type === 'hl') rep = it.text;
  else rep = '';
  return text.slice(0, it.start) + rep + text.slice(it.idEnd || it.end);
}

export function replyTo(text, index, reply) {
  const it = findCritic(text)[index];
  if (!it) return text;
  return text.slice(0, it.end) + `{>>${cleanComment(reply)}<<}` + text.slice(it.end);
}

export const cleanComment = (s) => s.replace(/<<\}|\{>>/g, '').replace(/\n[ \t]*\n/g, '\n').trim();

/** Markup for a selection: kind comment | delete | insert | replace. */
export function markupFor(kind, sel, extra) {
  if (kind === 'comment') return sel ? `{==${sel}==}{>>${cleanComment(extra)}<<}` : `{>>${cleanComment(extra)}<<}`;
  if (kind === 'delete') return `{--${sel}--}`;
  if (kind === 'insert') return `{++${extra}++}`;
  return `{~~${sel}~>${extra}~~}`;
}

/** Put a comment mark with this id around a unique quote or context match. */
export function addCommentMark(text, quote, before, id) {
  if (!quote) return null;
  const zones = protectedRanges(text), marks = findCritic(text);
  const ok = (i) => !zones.some(([a, b]) => i >= a && i < b) && !marks.some((m) => i >= m.start && i < m.end);
  const matches = [], hits = [];
  let from = 0, i;
  while ((i = text.indexOf(quote, from)) >= 0) {
    if (ok(i)) {
      matches.push(i);
      if (before && text.slice(Math.max(0, i - before.length), i) === before) hits.push(i);
    }
    from = i + 1;
  }
  const best = hits.length === 1 ? hits[0] : matches.length === 1 ? matches[0] : -1;
  if (best < 0) return null;
  return text.slice(0, best) + `{==${quote}==}{>>${id}<<}` + text.slice(best + quote.length);
}

/** Take one thread off a highlighted comment mark (the mark stays while other threads use it). */
export function removeThreadMark(text, it, tid) {
  if (it.ids.length === 1 && it.comments.length === 1) return text.slice(0, it.start) + it.text + text.slice(it.end);
  const raw = it.raw.replace(`{>>${tid}<<}`, '');
  return text.slice(0, it.start) + raw + text.slice(it.end);
}
