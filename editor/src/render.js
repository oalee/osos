import { ui } from './i18n.js';
// Shared rendering for the Source preview and the Rich view's read-only boxes:
// KaTeX math, {cite} references from the bibliography, MyST admonitions and figures.
import MarkdownIt from 'markdown-it';
import katex from 'katex';
import 'katex/dist/katex.min.css';
import { protect } from './docmodel.js';

const md = new MarkdownIt({ html: true, linkify: true });
export const ctx = { fileId: null, bib: {}, bibFiles: [], cited: new Set(), labels: {} };

const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
// Parse untrusted Markdown output in an inert template. Keep only the vocabulary
// needed by the two editors. Formulae and figures are rendered separately below.
const MARKUP = new Set(('p h1 h2 h3 h4 h5 h6 ul ol li pre code blockquote hr br strong em b i s sub sup ' +
  'a img abbr table thead tbody tfoot tr th td div span ins del mark kbd').split(' '));
function keepAttribute(tag, name, value) {
  if (name === 'href') return tag === 'a' && /^(?:https?:\/\/|#)[^\s\\\x00-\x1f]+$/i.test(value);
  if (name === 'src') return tag === 'img' && /^api\/asset\?id=[^&\s#]*&p=[^&\s#]+$/.test(value);
  if (name === 'class') return tag === 'code' && /^language-[\w+-]+$/.test(value);
  if (name === 'style') return /^text-align:\s*(left|right|center);?$/.test(value);
  return /^(?:dir|lang|title|alt|start|colspan|rowspan|data-(?:raw[bi]|text|c|ci|tid))$/.test(name);
}
export function sanitize(html) {
  const template = document.createElement('template');
  template.innerHTML = html;
  for (const node of template.content.querySelectorAll('*')) {
    if (node.namespaceURI !== 'http://www.w3.org/1999/xhtml' || !MARKUP.has(node.localName)) {
      node.remove();
      continue;
    }
    for (const attr of [...node.attributes]) {
      if (!keepAttribute(node.localName, attr.name, attr.value)) node.removeAttribute(attr.name);
    }
  }
  return template.innerHTML;
}

export function math(tex, display) {
  try { return katex.renderToString(tex, { displayMode: display, throwOnError: false, trust: false, maxSize: 20, maxExpand: 500, output: 'htmlAndMathml' }); }
  catch { return `<code>${esc(tex)}</code>`; }
}

// ---- citations --------------------------------------------------------------------------------------------
const names = (a) => (a.length <= 1 ? a[0] || '' : a.length === 2 ? `${a[0]} & ${a[1]}` : `${a[0]} et al.`);
function citeOne(key, textual) {
  const e = ctx.bib[key];
  ctx.cited.add(key);
  if (!e) return { label: key, title: ctx.bibFiles.length ? ui`"${key}" is not in the bibliography (${ctx.bibFiles.join(', ')})` : ui('No bibliography file was found for this document'), missing: true };
  const who = names(e.authors) || key;
  return { label: textual ? `${who} (${e.year || 'n.d.'})` : `${who} ${e.year || 'n.d.'}`, title: refText(e), key };
}
export const refText = (e) => `${e.authors.join(', ')}${e.year ? ' (' + e.year + ')' : ''}. ${e.title}${e.venue ? '. ' + e.venue : ''}`;
export function cite(raw) {
  const pd = /^\[-?@[A-Za-z0-9_][^\]\[\n]*\]$/.test(raw);   // Pandoc and MyST style: [@key], [@a; @b], [see @a, p. 3]
  const m = pd ? [raw, 'p', [...raw.matchAll(/@([A-Za-z0-9_][\w:.-]*)/g)].map((x) => x[1].replace(/[.:-]+$/, '')).join(';')] : raw.match(/^\{cite(?::([pt]))?\}`([^`]+)`$/);
  if (!m) return null;
  const textual = m[1] === 't';
  const parts = m[2].split(/\s*[;,]\s*/).filter(Boolean).map((k) => citeOne(k, textual));
  const html = parts.map((p) => `<span class="cite${p.missing ? ' missing' : ''}" tabindex="0" title="${esc(p.title)}">${esc(p.label)}</span>`);
  return textual ? html.join(', ') : '(' + html.join('; ') + ')';
}

// ---- cross-references (MyST roles and [](#label) links) ------------------------------------------------------
/** Numbers for figures, tables, equations and sections of the open file, from the order of its directives. */
export function setLabels(text) {
  const labels = {};
  const body = String(text || '').replace(/^---\n[\s\S]*?\n---[ \t]*(?:\n|$)/, '');
  const ch = (body.match(/^#\s+(?:Chapter|Appendix)\s+([\w.]+)/m) || [])[1] || (String(ctx.fileId || '').match(/(?:^|\/)[^/]*?-(?:paper|chapter|ch)-(\d+)-[^/]*\.md$/) || [])[1];
  const n = { figure: 0, table: 0, equation: 0 };
  const num = (k) => (ch ? `${ch}.${n[k]}` : String(n[k]));
  const lines = body.split('\n');
  for (let i = 0; i < lines.length; i++) {
    const m = lines[i].match(/^\s{0,3}(?::{3,}|`{3,}|~{3,})\s*\{(figure|image|table|math|code-block|code)\}/);
    if (m) {
      const kind = { figure: 'figure', image: 'figure', table: 'table', math: 'equation' }[m[1]];
      if (kind) n[kind]++;
      for (let j = i + 1; j < Math.min(lines.length, i + 8); j++) {
        const l = lines[j].match(/^\s*:label:\s*(\S+)/) || lines[j].match(/^\s*label:\s*(\S+)/);
        if (l && kind) { labels[l[1]] = { kind, text: ({ figure: 'Figure ', table: 'Table ', equation: 'Eq. ' }[kind]) + num(kind), plain: num(kind) }; break; }
        if (/^\s*$/.test(lines[j])) break;
      }
      continue;
    }
    const t = lines[i].match(/^\(([^)\s][^)]*)\)=\s*$/);
    if (t) {
      let h = null;
      for (let j = i + 1; j < Math.min(lines.length, i + 4); j++) { const x = lines[j].match(/^(#{1,6})\s+(.*?)\s*$/); if (x) { h = x[2]; break; } }
      labels[t[1]] = { kind: 'section', text: h ? h.replace(/^(Chapter|Appendix)\s+[\w.]+:\s*/, '') : t[1], plain: h || t[1] };
    }
    const e = lines[i].match(/\$\$\s*\(([^)\s]+)\)\s*$/);
    if (e) { n.equation++; labels[e[1]] = { kind: 'equation', text: 'Eq. ' + num('equation'), plain: num('equation') }; }
  }
  ctx.labels = labels;
}
const chip = (kind, label, title) => `<span class="xref xref-${kind}" title="${esc(title)}">${esc(label)}</span>`;
function xref(target, title, kind) {
  const l = ctx.labels[target];
  if (l) {
    const fmt = title && title.includes('%s') ? title.replace('%s', l.plain) : title && /\{number\}/.test(title) ? title.replace('{number}', l.plain) : null;
    return chip(kind, fmt || (kind === 'ref' && title ? title : l.text), ui`${target}  (cross-reference, kept as written; edit it in Source view)`);
  }
  return chip(kind + ' unresolved', title && !/%s|\{number\}/.test(title) ? title : target, ui`${target}  (cross-reference to another file or an unknown label; kept as written)`);
}
function role(name, content) {
  const m = content.match(/^([\s\S]*?)\s*<([^<>]+)>$/);
  const title = m ? m[1].trim() : '', target = (m ? m[2] : content).trim();
  const base = name.replace(/^\w+:/, '');
  switch (base) {
    case 'numref': case 'ref': case 'eq': case 'doc': case 'prf': return xref(target, title, base === 'eq' ? 'eq' : 'ref');
    case 'math': return math(content, false);
    case 'sub': return `<sub>${esc(content)}</sub>`;
    case 'sup': return `<sup>${esc(content)}</sup>`;
    case 'abbr': { const a = content.match(/^([\s\S]*?)\s*\(([^()]+)\)$/); return a ? `<abbr title="${esc(a[2])}">${esc(a[1])}</abbr>` : esc(content); }
    case 'term': return chip('term', title || target, ui`Glossary term "${target}"`);
    case 'download': return chip('term', title || target, ui`Download ${target}`);
    default: return chip('term', title || target, ui`{${name}} role, kept as written; edit it in Source view`);
  }
}

// ---- raw pieces ---------------------------------------------------------------------------------------------
const ADM = new Set(['note', 'warning', 'tip', 'important', 'caution', 'danger', 'attention', 'hint', 'error', 'seealso', 'admonition']);
const assetUrl = (src) => `api/asset?id=${encodeURIComponent(ctx.fileId || '')}&p=${encodeURIComponent(src)}`;

function parseDirective(text) {
  const lines = text.split('\n');
  const m = lines[0].match(/^\s{0,3}(:{3,}|`{3,}|~{3,})\s*\{([\w:-]+)\}\s*(.*)$/);
  if (!m) return null;
  let body = lines.slice(1);
  const fence = m[1];
  if (body.length && new RegExp('^\\s{0,3}' + fence[0] + '{' + fence.length + ',}\\s*$').test(body[body.length - 1])) body.pop();
  const opts = {};
  while (body.length && /^\s*:[\w-]+:/.test(body[0])) { const o = body.shift().match(/^\s*:([\w-]+):\s*(.*)$/); opts[o[1]] = o[2]; }
  if (body.length && body[0].trim() === '---') { body.shift(); while (body.length && body[0].trim() !== '---') { const o = body.shift().match(/^\s*([\w-]+):\s*(.*)$/); if (o) opts[o[1]] = o[2]; } body.shift(); }
  return { name: m[2].replace(/^\w+:/, (x) => x), arg: m[3].trim(), opts, body: body.join('\n').replace(/^\n+|\n+$/g, ''), fenceKind: fence[0] };
}

function renderDirective(d) {
  if (ADM.has(d.name)) {
    const title = d.name === 'admonition' ? d.arg || 'Note' : d.name === 'seealso' ? 'See also' : d.name[0].toUpperCase() + d.name.slice(1);
    return `<aside class="adm adm-${d.name}"><div class="adm-title">${esc(title)}</div>${renderMd(d.body)}</aside>`;
  }
  if (d.name === 'figure' || d.name === 'image') {
    const alt = d.opts.alt || (d.body ? d.body.replace(/[*_`]/g, '').slice(0, 120) : '');
    const w = /^\d{1,4}(?:px|em|%)$/.test(d.opts.width) ? ` style="width:${esc(d.opts.width)}"` : '';
    const cap = d.name === 'figure' && d.body ? `<figcaption>${renderMd(d.body)}</figcaption>` : '';
    return `<figure class="fig"><img src="${esc(assetUrl(d.arg))}" alt="${esc(alt)}"${w}>${cap}</figure>`;
  }
  if (d.name === 'table') {
    const lab = d.opts.label && ctx.labels[d.opts.label];
    return `<figure class="tbl"><figcaption>${lab ? `<b>${esc(lab.text)}.</b> ` : ''}${esc(d.arg)}</figcaption>${renderMd(d.body)}</figure>`;
  }
  if (d.name === 'math') return `<div class="math-block">${math(d.body, true)}</div>`;
  if (d.name === 'code-block' || d.name === 'code' || d.name === 'sourcecode') return `<pre class="code"><code>${esc(d.body)}</code></pre>`;
  return `<div class="raw-b"><div class="raw-label">${esc(d.name)}${ui(' (shown as written)')}</div><pre>${esc(d.body)}</pre></div>`;
}

/** HTML for one protected piece (block or inline) from docmodel.protect. */
export function renderRaw(kind, text) {
  if (kind === 'i') {
    const c = cite(text); if (c) return c;
    let m;
    if ((m = text.match(/^\{([A-Za-z0-9:_.-]+)\}(`+)([\s\S]+?)\2$/))) return role(m[1], m[3]);
    if ((m = text.match(/^\[\]\((?:<([^>]*)>|([^)\s]*))\)$/))) { const t = m[1] ?? m[2]; return t[0] === '#' ? xref(t.slice(1), '', 'ref') : chip('ref', t.replace(/^https?:\/\//, ''), t); }
    if ((m = text.match(/^\$([\s\S]+)\$$/))) return math(m[1], false);
    if ((m = text.match(/^\\\(([\s\S]+)\\\)$/))) return math(m[1], false);
    if (/^\[\^/.test(text)) return `<sup class="fnref" title="${ui('Footnote')} ${esc(text.slice(2, -1))}">${esc(text.slice(2, -1))}</sup>`;
    return `<code class="raw-i">${esc(text)}</code>`;
  }
  const t = text.trim();
  let m;
  if ((m = t.match(/^\$\$([\s\S]*)\$\$(?:\s*\(([^)\s]+)\))?$/))) {
    const no = m[2] && ctx.labels[m[2]] && !/\\tag\b/.test(m[1]) ? `<span class="eqno">(${esc(ctx.labels[m[2]].plain)})</span>` : '';
    return `<div class="math-block">${math(m[1].trim(), true)}${no}</div>`;
  }
  if (t.startsWith('<!--')) return `<div class="html-comment" title="${ui('HTML comment, kept as written')}"></div>`;
  const d = parseDirective(t);
  if (d) return renderDirective(d);
  const f = t.match(/^(`{3,}|~{3,})\s*([\w+-]*)\n([\s\S]*?)\n?\1\s*$/);
  if (f) return `<pre class="code"><code>${esc(f[3])}</code></pre>`;
  return `<pre class="code"><code>${esc(t)}</code></pre>`;
}

/** Markdown fragment to HTML with all protected pieces rendered. */
export function renderMd(src) {
  const p = protect(src);
  const root = document.createElement('div');
  root.innerHTML = sanitize(md.render(p.html));
  for (const n of root.querySelectorAll('div[data-rawb], span[data-rawi]')) {
    const kind = n.localName === 'div' ? 'b' : 'i';
    const raw = p.raws[Number(n.getAttribute('data-raw' + kind))];
    if (raw?.kind === kind) n.outerHTML = renderRaw(kind, raw.text);
    else n.remove();
  }
  return root.innerHTML;
}

export function refsSection() {
  const keys = [...ctx.cited].filter((k) => ctx.bib[k]);
  if (!keys.length) return '';
  return `<section class="refs"><h4>References cited here</h4><ol>${keys.map((k) => `<li id="ref-${esc(k)}">${esc(refText(ctx.bib[k]))}</li>`).join('')}</ol></section>`;
}
