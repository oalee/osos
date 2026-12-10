// Shared rendering for the Source preview and the Rich view's read-only boxes:
// KaTeX math, {cite} references from the bibliography, MyST admonitions and figures.
import MarkdownIt from 'markdown-it';
import katex from 'katex';
import 'katex/dist/katex.min.css';
import { protect } from './docmodel.js';

const md = new MarkdownIt({ html: true, linkify: true });
export const ctx = { fileId: null, bib: {}, bibFiles: [], cited: new Set() };

const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const BAD_TAGS = ['script', 'iframe', 'object', 'embed', 'style', 'link', 'meta', 'base', 'form'];
export function sanitize(html) {
  const doc = new DOMParser().parseFromString(`<div>${html}</div>`, 'text/html');
  doc.querySelectorAll(BAD_TAGS.join(',')).forEach((n) => n.remove());
  doc.querySelectorAll('*').forEach((n) => [...n.attributes].forEach((a) => {
    if (/^on/i.test(a.name) || (/^(href|src|xlink:href)$/i.test(a.name) && /^\s*javascript:/i.test(a.value))) n.removeAttribute(a.name);
  }));
  return doc.body.firstChild.innerHTML;
}

export function math(tex, display) {
  try { return katex.renderToString(tex, { displayMode: display, throwOnError: false, output: 'htmlAndMathml' }); }
  catch { return `<code>${esc(tex)}</code>`; }
}

// ---- citations --------------------------------------------------------------------------------------------
const names = (a) => (a.length <= 1 ? a[0] || '' : a.length === 2 ? `${a[0]} & ${a[1]}` : `${a[0]} et al.`);
function citeOne(key, textual) {
  const e = ctx.bib[key];
  ctx.cited.add(key);
  if (!e) return { label: key, title: ctx.bibFiles.length ? `"${key}" is not in the bibliography (${ctx.bibFiles.join(', ')})` : 'No bibliography file was found for this document', missing: true };
  const who = names(e.authors) || key;
  return { label: textual ? `${who} (${e.year || 'n.d.'})` : `${who} ${e.year || 'n.d.'}`, title: refText(e), key };
}
export const refText = (e) => `${e.authors.join(', ')}${e.year ? ' (' + e.year + ')' : ''}. ${e.title}${e.venue ? '. ' + e.venue : ''}`;
export function cite(raw) {
  const m = raw.match(/^\{cite(?::([pt]))?\}`([^`]+)`$/);
  if (!m) return null;
  const textual = m[1] === 't';
  const parts = m[2].split(/\s*[;,]\s*/).filter(Boolean).map((k) => citeOne(k, textual));
  const html = parts.map((p) => `<span class="cite${p.missing ? ' missing' : ''}" tabindex="0" title="${esc(p.title)}">${esc(p.label)}</span>`);
  return textual ? html.join(', ') : '(' + html.join('; ') + ')';
}

// ---- raw pieces ---------------------------------------------------------------------------------------------
const ADM = new Set(['note', 'warning', 'tip', 'important', 'caution', 'danger', 'attention', 'hint', 'error', 'seealso', 'admonition']);
const assetUrl = (src) => (/^(https?:|data:)/.test(src) ? src : `/api/asset?id=${encodeURIComponent(ctx.fileId || '')}&p=${encodeURIComponent(src)}`);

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
    const w = d.opts.width ? ` style="width:${esc(d.opts.width)}"` : '';
    const cap = d.name === 'figure' && d.body ? `<figcaption>${renderMd(d.body)}</figcaption>` : '';
    return `<figure class="fig"><img src="${esc(assetUrl(d.arg))}" alt="${esc(alt)}"${w} onerror="this.replaceWith(Object.assign(document.createElement('div'),{className:'fig-missing',textContent:'Image not found: ${esc(d.arg)}'}))">${cap}</figure>`;
  }
  if (d.name === 'math') return `<div class="math-block">${math(d.body, true)}</div>`;
  if (d.name === 'code-block' || d.name === 'code' || d.name === 'sourcecode') return `<pre class="code"><code>${esc(d.body)}</code></pre>`;
  return `<div class="raw-b"><div class="raw-label">${esc(d.name)} (shown as written)</div><pre>${esc(d.body)}</pre></div>`;
}

/** HTML for one protected piece (block or inline) from docmodel.protect. */
export function renderRaw(kind, text) {
  if (kind === 'i') {
    const c = cite(text); if (c) return c;
    let m;
    if ((m = text.match(/^\$([\s\S]+)\$$/))) return math(m[1], false);
    if ((m = text.match(/^\\\(([\s\S]+)\\\)$/))) return math(m[1], false);
    if (/^\[\^/.test(text)) return `<sup class="fnref">${esc(text.slice(2, -1))}</sup>`;
    return `<code class="raw-i">${esc(text)}</code>`;
  }
  const t = text.trim();
  let m;
  if ((m = t.match(/^\$\$([\s\S]*)\$\$$/))) return `<div class="math-block">${math(m[1].trim(), true)}</div>`;
  if (t.startsWith('<!--')) return `<div class="html-comment" title="HTML comment, kept as written"></div>`;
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
  root.querySelectorAll('div[data-rawb]').forEach((n) => {
    const r = p.raws[+n.getAttribute('data-rawb')];
    n.outerHTML = sanitize(renderRaw('b', r.text));
  });
  root.querySelectorAll('span[data-rawi]').forEach((n) => {
    const r = p.raws[+n.getAttribute('data-rawi')];
    n.outerHTML = sanitize(renderRaw('i', r.text));
  });
  return root.innerHTML;
}

export function refsSection() {
  const keys = [...ctx.cited].filter((k) => ctx.bib[k]);
  if (!keys.length) return '';
  return `<section class="refs"><h4>References cited here</h4><ol>${keys.map((k) => `<li id="ref-${esc(k)}">${esc(refText(ctx.bib[k]))}</li>`).join('')}</ol></section>`;
}
