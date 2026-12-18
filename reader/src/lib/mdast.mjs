// Renders mystmd's per-page JSON (mdast, already transformed by MyST: directives resolved, math rendered with KaTeX,
// citations and cross references resolved) to HTML. ~35 node types occur in the OSOS pages; unknown ones fall back to
// their children and are reported at build time.
const esc = (s) => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
export const unknownTypes = new Map();
// data.mjs sets hooks.rec(anchor, lang) -> URL of the record page for a decisions.md anchor (one page per record), or null
export const hooks = { rec: null };

// internal URL from the MyST JSON ("/wlf-method", "/decisions#i-005") to the language-prefixed public URL
function internal(url, lang) {
  if (url === "/contribute/tasks/" || url === "/contribute/tasks") return `/${lang}/contribute/tasks/`;
  const m = /^\/([^/#?]*)([#?].*)?$/.exec(url);
  if (!m) return url;
  if (m[1] === 'decisions' && m[2]?.startsWith('#') && hooks.rec) { const r = hooks.rec(m[2].slice(1), lang); if (r) return r; }
  if (m[1] === 'en' || m[1] === 'fa' || m[1] === 'explore' || m[1] === 'api' || m[1] === 'git') return url;
  return `/${lang}/${m[1]}${m[1] ? '/' : ''}${m[2] || ''}`;
}

export function textOf(n) {
  if (!n) return '';
  if (Array.isArray(n)) return n.map(textOf).join('');
  if (n.type === 'text' || n.type === 'inlineCode') return n.value || '';
  if (n.type === 'math' || n.type === 'inlineMath') return n.value || '';
  return textOf(n.children);
}

export function renderNodes(nodes, ctx) { return (nodes || []).map((n) => renderNode(n, ctx)).join(''); }

// Farsi pages fall back to English where a sentence is untranslated: mark those blocks lang=en dir=ltr (never mixed silently)
export const enAttr = (n, ctx) => { if (ctx.lang === 'fa' && !/[\u0600-\u06FF]/.test(textOf(n)) && textOf(n).trim()) { ctx.enBlocks = (ctx.enBlocks || 0) + 1; return ' lang="en" dir="ltr"'; } return ''; };
export function renderNode(n, ctx) {
  const kids = () => renderNodes(n.children, ctx);
  switch (n.type) {
    case 'root': case 'block': return kids();
    case 'text': return esc(n.value);
    case 'paragraph': return `<p${enAttr(n, ctx)}>${kids()}</p>`;
    case 'heading': {
      const d = Math.min(Math.max((n.depth || 2), 2), 6);
      const id = n.html_id || n.identifier;
      return `<h${d}${id ? ` id="${esc(id)}"` : ''}${enAttr(n, ctx)}>${kids()}</h${d}>`;
    }
    case 'strong': return `<strong>${kids()}</strong>`;
    case 'emphasis': return `<em>${kids()}</em>`;
    case 'delete': return `<del>${kids()}</del>`;
    case 'inlineCode': return `<code>${esc(n.value)}</code>`;
    case 'code': return `<pre><code${n.lang ? ` class="language-${esc(n.lang)}"` : ''}>${esc(n.value)}</code></pre>`;
    case 'break': return '<br>';
    case 'thematicBreak': return '<hr>';
    case 'blockquote': return `<blockquote>${kids()}</blockquote>`;
    case 'list': return n.ordered ? `<ol${n.start && n.start !== 1 ? ` start="${n.start}"` : ''}>${kids()}</ol>` : `<ul>${kids()}</ul>`;
    case 'listItem': return `<li${enAttr(n, ctx)}>${kids()}</li>`;
    case 'link': {
      const u = n.url || '';
      const ext = /^https?:/.test(u) && !u.startsWith(ctx.origin || '\0');
      const href = ext ? u : internal(u, ctx.lang);
      return `<a href="${esc(href)}"${ext ? ' rel="noopener"' : ''}>${kids()}</a>`;
    }
    case 'table': return `<div class="tablewrap" tabindex="0" role="region" aria-label="${esc(ctx.tableLabel || 'Table')}"><table>${renderTable(n, ctx)}</table></div>`;
    case 'tableRow': return `<tr>${kids()}</tr>`;
    case 'tableCell': {
      const tag = n.header ? 'th' : 'td';
      return `<${tag}${n.align ? ` style="text-align:${n.align}"` : ''}>${kids()}</${tag}>`;
    }
    case 'image': {
      const w = n.width && /^\d+%?$/.test(n.width) ? n.width : null;
      return `<img src="${esc(n.url)}" alt="${esc(n.alt || '')}" loading="lazy"${w ? ` style="max-width:${/%$/.test(w) ? w : w + 'px'}"` : ''}>`;
    }
    case 'container': {
      const id = n.html_id || n.identifier;
      if (n.kind === 'table') {
        const cap = (n.children || []).find((c) => c.type === 'caption');
        const rest = (n.children || []).filter((c) => c.type !== 'caption');
        return `<figure class="tblfig"${id ? ` id="${esc(id)}"` : ''}>${cap ? renderNode(cap, ctx) : ''}${renderNodes(rest, ctx)}</figure>`;
      }
      return `<figure${id ? ` id="${esc(id)}"` : ''}>${kids()}</figure>`;
    }
    case 'caption': return `<figcaption>${renderNodes(n.children, ctx).replace(/^<p>|<\/p>$/g, '')}</figcaption>`;
    case 'captionNumber': return `<span class="capnum">${kids()}</span> `;
    case 'math': return n.html ? `<div class="math">${n.html}</div>` : `<pre class="math">${esc(n.value)}</pre>`;
    case 'inlineMath': return n.html || `<code>${esc(n.value)}</code>`;
    case 'citeGroup': {
      const inner = (n.children || []).map((c) => renderNode(c, ctx)).join('; ');
      return n.kind === 'parenthetical' ? `(${inner})` : inner;
    }
    case 'cite': {
      ctx.cited?.add(n.label || n.identifier);
      return `<a class="cite" href="#ref-${esc(n.label || n.identifier)}">${kids()}</a>`;
    }
    case 'crossReference': {
      const id = n.html_id || n.identifier;
      let href;
      const rr = n.url === '/decisions' && id && hooks.rec ? hooks.rec(id, ctx.lang) : null;
      if (rr) href = rr;
      else if (n.url) href = internal(n.url, ctx.lang).replace(/#.*$/, '') + (id ? '#' + id : '');
      else href = '#' + id;
      return `<a class="xref" href="${esc(href)}">${kids() || esc(n.label || '')}</a>`;
    }
    case 'footnoteReference': {
      ctx.footRefs?.add(n.identifier);
      return `<sup class="fnref"><a id="fnref-${esc(n.identifier)}" href="#fn-${esc(n.identifier)}">${esc(n.enumerator || n.identifier)}</a></sup>`;
    }
    case 'footnoteDefinition': {
      ctx.footDefs?.push(`<li id="fn-${esc(n.identifier)}" value="${esc(n.enumerator || n.identifier)}">${renderNodes(n.children, ctx).replace(/<\/p>$/, ` <a href="#fnref-${esc(n.identifier)}" aria-label="Back to text">↩</a></p>`)}</li>`);
      return '';
    }
    case 'admonition': {
      if ((n.class || '').includes('osos-testing')) { ctx.testing = ctx.testing || textOf((n.children || []).filter((c) => c.type !== 'admonitionTitle')); return ''; }
      const title = (n.children || []).find((c) => c.type === 'admonitionTitle');
      const rest = (n.children || []).filter((c) => c.type !== 'admonitionTitle');
      const heading = title ? renderNodes(title.children, ctx) : esc(n.kind || 'Note');
      return `<aside class="adm adm-${esc(n.kind || 'note')}"><p class="adm-t">${ctx.lang === 'fa' && /^note$/i.test(heading) ? 'یادداشت' : heading}</p>${renderNodes(rest, ctx)}</aside>`;
    }
    case 'grid': return `<div class="cards">${kids()}</div>`;
    case 'card': {
      const link = n.url || n.link;
      const body = kids();
      return link ? `<a class="card" href="${esc(/^https?:/.test(link) ? link : internal(link, ctx.lang))}">${body}</a>` : `<div class="card">${body}</div>`;
    }
    case 'comment': case 'cardTitle_': return '';
    case 'bibliography': ctx.wantBib = true; return '<!--bib-->';
    case 'definitionList': return `<dl>${kids()}</dl>`;
    case 'definitionTerm': return `<dt>${kids()}</dt>`;
    case 'definitionDescription': return `<dd>${kids()}</dd>`;
    case 'subscript': return `<sub>${kids()}</sub>`;
    case 'superscript': return `<sup>${kids()}</sup>`;
    case 'html': return '';
    default:
      unknownTypes.set(n.type, (unknownTypes.get(n.type) || 0) + 1);
      return n.children ? `<div class="x-${esc(n.type)}">${kids()}</div>` : '';
  }
}

function renderTable(n, ctx) {
  const rows = n.children || [];
  const isHead = (r) => (r.children || []).length && r.children.every((c) => c.header);
  const head = rows.filter((r, i) => i === 0 && isHead(r));
  const body = rows.slice(head.length);
  return (head.length ? `<thead>${renderNodes(head, ctx)}</thead>` : '') + `<tbody>${renderNodes(body, ctx)}</tbody>`;
}

// References list (HTML from the MyST citation data), only the entries cited on this page unless `all`.
export function renderReferences(refs, ctx, all = false) {
  const data = refs?.cite?.data || {}; const order = refs?.cite?.order || Object.keys(data);
  const ids = order.filter((k) => data[k] && (all || ctx.cited?.has(k)));
  if (!ids.length) return '';
  return `<ol class="refs">${ids.map((k) => `<li id="ref-${esc(k)}">${data[k].html}</li>`).join('')}</ol>`;
}

export function renderFootnotes(ctx) {
  return ctx.footDefs?.length ? `<ol class="footnotes">${ctx.footDefs.join('')}</ol>` : '';
}

// Walk top-level nodes (flattening the single block) into a list of {type, ...} so callers can split by h2.
export function flatten(root) {
  const out = [];
  const go = (n) => { if (n.type === 'root' || n.type === 'block') (n.children || []).forEach(go); else out.push(n); };
  go(root);
  return out;
}
