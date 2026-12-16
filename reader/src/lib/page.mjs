// Turns one MyST page (JSON) into what the page templates need: title, versions for the reader setting, body, references,
// provenance footer, previous/next. One page = one identity: if the page is an item (wiki topic, proposal, project)
// the item model (data.mjs) supplies connections and ways-in.
import { pages, byId, slugToId, firstSentences, pageTitle } from './data.mjs';
import { renderNodes, renderReferences, renderFootnotes, flatten, textOf, unknownTypes } from './mdast.mjs';

const SITE0 = process.env.SITE_URL || 'https://ososcience.duckdns.org';
const esc = (s) => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const h2text = (n) => textOf(n).trim();
const cache = new Map();

function splitSections(blocks) {
  const head = []; const secs = []; let cur = null;
  for (const b of blocks) {
    if (b.type === 'heading' && b.depth === 2) { cur = { title: h2text(b), node: b, blocks: [] }; secs.push(cur); }
    else if (cur) cur.blocks.push(b); else head.push(b);
  }
  return { head, secs };
}

export function buildPage(lang, slug) {
  const key = lang + '/' + slug;
  if (cache.has(key)) return cache.get(key);
  const src = pages[lang].get(slug) || pages.en.get(slug);
  const fallback = !pages[lang].has(slug);
  let blocks = flatten(src.mdast).filter((b) => b.type !== 'comment');
  // testing notice -> one muted line (the first admonition with class osos-testing)
  let testing = '';
  blocks = blocks.filter((b) => { if (b.type === 'admonition' && (b.class || '').includes('osos-testing')) { testing ||= textOf(b.children.filter((c) => c.type !== 'admonitionTitle')).trim(); return false; } return true; });
  // the build's own translation-status box is replaced by the single "not translated yet" notice of the template
  blocks = blocks.filter((b) => !(b.type === 'admonition' && b.kind === 'note' && textOf((b.children || []).find((c) => c.type === 'admonitionTitle')).trim() === 'وضعیت ترجمه'));
  // title: MyST drops the H1 when it equals the frontmatter title; otherwise the H1 stays as the first heading (depth 2)
  let title = src.fm.title || slug;
  const heads = blocks.filter((b) => b.type === 'heading');
  if (heads.length) {
    const min = Math.min(...heads.map((h) => h.depth));
    const atMin = heads.filter((h) => h.depth === min);
    if (min === 2 && atMin.length === 1 && heads[0] === atMin[0] && heads.length > 1 && heads.slice(1).every((h) => h.depth >= 3)) {
      title = h2text(atMin[0]); blocks = blocks.filter((b) => b !== atMin[0]);
      blocks = blocks.map((b) => b.type === 'heading' ? { ...b, depth: b.depth - 1 } : b);
    }
  }
  if (title.length > 90 && src.fm.title) title = src.fm.title;
  // provenance footer: everything after the last thematic break, when short
  let foot = [];
  const lastHr = blocks.map((b) => b.type).lastIndexOf('thematicBreak');
  if (lastHr >= 0 && blocks.length - lastHr <= 3 && blocks.slice(lastHr + 1).every((b) => b.type === 'paragraph')) { foot = blocks.slice(lastHr + 1); blocks = blocks.slice(0, lastHr); }
  // K2: the AI note of a wiki page names a record id (osos/Q-011); the status line and the footer already say it is an AI draft
  blocks = blocks.filter((b) => !(b.type === 'paragraph' && b.children?.[0]?.type === 'emphasis' && /osos\/Q-\d+/.test(textOf(b))));
  const ctx = { lang, cited: new Set(), footRefs: new Set(), footDefs: [], origin: SITE0 };
  const R = (nodes) => renderNodes(nodes, ctx);
  const id = slugToId.get(slug);
  const it = id ? byId.get(id) : null;
  const { head, secs } = splitSections(blocks);
  let versions = null; let lead = ''; const caps = {};
  const secBy = (name) => secs.find((s) => s.title.toLowerCase() === name.toLowerCase());
  const shortOf = (html) => { const t = html.replace(/<[^>]+>/g, ' ').replace(/&nbsp;/g, ' ').replace(/\s+/g, ' ').trim(); return `<p>${firstSentences(t, 2)}</p>`; };
  if (it?.kind === 'topic' && secBy('In plain words') && secBy('From Wikipedia')) {
    const plainS = secBy('In plain words'), wp = secBy('From Wikipedia'), deeper = secBy('Go deeper');
    const isAi = (b) => b.type === 'paragraph' && b.children?.[0]?.type === 'emphasis' && (/^AI draft/.test(textOf(b)) || /osos\/Q-\d+/.test(textOf(b)));   // K2: the note carries a record id (also in Farsi); the page already says "AI draft" in the status line and the footer
    const plainBody = plainS.blocks.filter((b) => !isAi(b));
    const aiNote = plainS.blocks.find(isAi);
    lead = R(head);
    const quote = R(wp.blocks.filter((b) => b.type === 'blockquote'));
    versions = {
      plain: { short: shortOf(R(plainBody)), full: R(plainBody) },
      standard: { short: shortOf(quote), full: R(wp.blocks) },
      expert: { short: shortOf(quote), full: R(wp.blocks) + (deeper ? `<h3>${R(deeper.node.children)}</h3>` + R(deeper.blocks) : '') },
    };
    caps.plain = 'Plain draft'; caps.standard = 'Wikipedia lead'; caps.expert = 'Wikipedia lead and links';
  } else if (it?.kind === 'proposal' && secs.length) {
    const sumS = secs.find((s) => /^1\.\s*summary/i.test(s.title));
    lead = R(head);
    versions = {
      plain: { short: `<p>${esc(it.summary || '')}</p>`, full: `<p>${esc(it.summary || '')}</p>` },
      ...(sumS ? { standard: { short: shortOf(R(sumS.blocks)), full: R(sumS.blocks) } } : {}),
      expert: { short: sumS ? shortOf(R(sumS.blocks)) : `<p>${esc(it.summary || '')}</p>`, full: secs.map((s) => R([s.node]) + R(s.blocks)).join('') },
    };
    caps.plain = 'Summary'; caps.standard = 'Summary section'; caps.expert = 'Full proposal text';
  }
  const main = versions ? '' : R(blocks);
  const refsHtml = renderReferences(src.refs, ctx, ctx.wantBib);
  const footnotes = renderFootnotes(ctx);
  const provHtml = foot.length ? R(foot) : '';
  const nav = src.footer?.navigation || {};
  const t = textOf(head.find((b) => b.type === 'paragraph') || blocks.find((b) => b.type === 'paragraph') || {});
  const headings = versions ? [] : blocks.filter((b) => b.type === 'heading' && b.depth === 2).map((b) => ({ id: b.html_id || b.identifier, text: h2text(b) }));
  if (lang === 'fa' && !/[\u0600-\u06FF]/.test(title)) title = pageTitle(slug, 'fa');
  const untranslated = lang === 'fa' && (fallback || (ctx.enBlocks || 0) > 0);
  const res = { slug, lang, fallback, untranslated, title, desc: t.slice(0, 200), testing, versions, caps, lead, main, refsHtml, footnotes, provHtml, prev: nav.prev, next: nav.next, fm: src.fm, headings, id };
  cache.set(key, res);
  return res;
}
export { unknownTypes };
