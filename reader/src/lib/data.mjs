// Loads everything the reader needs from the build output of the MyST site (site/_build/staging/html):
//   {en,fa}/*.json   per-page mdast written by mystmd (content, references, prev/next)
//   api/*.json       graph, records, projects, status (tools/api.py)
//   nav.json, versions.json   page tree, records about a page, Git history (tools/nav_json.py, tools/versions.py)
// Runs once per build. MyST remains the content compiler; this module only reads its output.
import fs from 'node:fs';
import path from 'node:path';
import { flatten, textOf, hooks } from './mdast.mjs';
import yaml from 'js-yaml';

const DIST = process.env.OSOS_DIST || path.resolve(process.cwd(), '../site/_build/staging/html');
export const SITE = process.env.SITE_URL || 'https://ososcience.duckdns.org';
const FORGE = (process.env.FORGE_BASE || SITE + '/git') + '/osos/osos/commits/branch/main/';
export const EXPLORE = '/explore/';
export const LANGS = ['en', 'fa'];

const readJson = (f, dflt) => { try { return JSON.parse(fs.readFileSync(path.join(DIST, f), 'utf8')); } catch { return dflt; } };
const graph = readJson('api/graph.json');
const records = readJson('api/records.json');
const projects = readJson('api/projects.json');
const status = readJson('api/status.json');
export const finances = readJson('api/finances.json', { projects: [], settings: {}, method: '' });
export const people = readJson('api/people.json', { people: [] }).people;
const viewsJson = readJson('api/graph-views.json', { nodes: [] });   // tools/ideas.py: the life strip of every idea (tools/life_strip.py)
export const lifeWords = viewsJson.life_words || null;
export const lifeOf = (id) => (viewsJson.nodes.find((n) => n.id === id) || {}).life || null;
const qaJson = readJson('api/qa.json', { questions: [] });
const faqJson = readJson('api/faq.json', { faqs: [] });
// K9 fix 4: the problem page (site/problems/<id>.yml, tools/problems.py) that lists a proposal, the strip of a page (api/doors.json), the repo of a proposal (projects/repos.yml)
const ROOTDIR = path.resolve(process.cwd(), '..');   // the repository (the reader runs in reader/)
// Keep gettext keys stable. Resolve only product labels, never a work title
// or a reference to open science as a field.
const {name: brandName, previous} = yaml.load(fs.readFileSync(path.join(ROOTDIR, 'site/brand.yml'), 'utf8'));
export { brandName };
function readerLabel(text, lang) {
  if (!text) return text;
  if (lang === 'fa') {
    if (text.startsWith('مقاله‌ی کامل: سند طراحی ' + previous.fa)) return 'طراحی بستر ' + brandName.fa;
    return text.replaceAll('اوسوس', brandName.fa)
      .replace('سند طراحی ' + previous.fa, 'سند طراحی ' + brandName.fa)
      .replace(previous.fa + ' چگونه انجام می‌دهد', brandName.fa + ' چگونه انجام می‌دهد');
  }
  return text.replace('The vision of ' + previous.en, 'The vision of ' + brandName.en)
    .replace('Why both: ' + previous.en, 'Why both: ' + brandName.en)
    .replace('About ' + previous.en, 'About ' + brandName.en);
}
function localizeText(node, lang) {
  if (node.type === 'text') node.value = readerLabel(node.value, lang);
  else node.children?.forEach(child => localizeText(child, lang));
}
// Only approved public contributions. Never read the pending queue.
const contributions = path.join(ROOTDIR, 'site/map/contributions.yml');
export const publicComments = fs.existsSync(contributions)
  ? yaml.load(fs.readFileSync(contributions, 'utf8'))?.comments || [] : [];
const doorsIndex = readJson('api/doors.json', { index: {} }).index || {};
export const hasStrip = (p) => !!doorsIndex[p];
const problemPages = new Map();
try { const d = path.join(ROOTDIR, 'site/problems'); for (const f of fs.readdirSync(d)) if (f.endsWith('.yml')) { const y = yaml.load(fs.readFileSync(path.join(d, f), 'utf8')); for (const p of y?.proposals || []) problemPages.set(p.slug, { id: y.id, title: y.title, cost: p.cost || null }); } } catch {}
// C1: the problems whose `knowledge:` lists a topic (computed here from site/problems/*.yml, nothing typed on the wiki page)
const problemList = [];
try { const d = path.join(ROOTDIR, 'site/problems'); for (const f of fs.readdirSync(d).sort()) if (f.endsWith('.yml')) { const y = yaml.load(fs.readFileSync(path.join(d, f), 'utf8')); if (y?.id) problemList.push({ id: y.id, title: y.title, title_fa: y.title_fa || null, order: y.order ?? 99, knowledge: (y.knowledge || []).map((x) => String((x && x.topic) || x).replace(/^\/?(en\/)?wiki-/, '')) }); } } catch {}
export const problemsCiting = (tid) => problemList.filter((p) => p.knowledge.includes(tid)).sort((a, b) => a.order - b.order || a.title.localeCompare(b.title));
export const problemPageOf = (slug) => problemPages.get(slug) || null;
let repoKeys = {}; try { repoKeys = yaml.load(fs.readFileSync(path.join(ROOTDIR, 'projects/repos.yml'), 'utf8')) || {}; } catch {}
export const proposalRepo = (slug) => (repoKeys[slug] ? `/git/osos/${slug}` : null);
export const navJson = readJson('nav.json', {});
export const versionsJson = readJson('versions.json', {});

const WORD = { 'not-started': 'not started', 'in-progress': 'in progress', drafted: 'drafted, not reviewed', 'not-supported': 'not supported' };
export const statusWord = (st) => WORD[st] || st || 'not set';
export const KIND_LABEL = {
  topic: 'Topic', bug: 'Bug', claim: 'Claim', 'case-study': 'Case study', proposal: 'Proposal', exploration: 'Exploration',
  project: 'Project', goal: 'Goal', way: 'Way', work: 'Work', question: 'Question', problem: 'Problem', issue: 'Technical issue', idea: 'Idea', decision: 'Decision',
};
export const KIND_ORDER = ['goal', 'way', 'topic', 'bug', 'claim', 'case-study', 'proposal', 'project', 'question', 'problem', 'idea', 'decision', 'exploration', 'work'];

const OUT = {
  broader: 'Broader topics', about: 'About', cites: 'Cites', addresses: 'Addresses', supports: 'Supports',
  contradicts: 'Contradicts', 'relates-to': 'Related', 'depends-on': 'Depends on', 'part-of': 'Part of',
  'case-of': 'Case of', affects: 'Affects', implements: 'Implements', answers: 'Answers', supersedes: 'Supersedes',
  'asks-about': 'Asks about', 'duplicate-of': 'Duplicate of', became: 'Became', discusses: 'Discusses', serves: 'Serves',
};
const IN = {
  broader: 'Narrower topics', about: 'Items about this', cites: 'Cited by', addresses: 'Addressed by',
  supports: 'Supported by', contradicts: 'Contradicted by', 'relates-to': 'Related', 'depends-on': 'Needed by',
  'part-of': 'Has parts', 'case-of': 'Case studies', affects: 'Affected by', implements: 'Implemented by',
  answers: 'Answered by', supersedes: 'Superseded by',
  'asks-about': 'Questions about this', 'duplicate-of': 'Asked again as', became: 'Came from', discusses: 'Discussed in', serves: 'Served by',
};
const GROUP_ORDER = ['Broader topics', 'Narrower topics', 'Addresses', 'Addressed by', 'Supports', 'Supported by', 'Contradicts', 'Contradicted by', 'Case of', 'Case studies', 'About', 'Items about this', 'Part of', 'Has parts', 'Depends on', 'Needed by', 'Affects', 'Affected by', 'Implements', 'Implemented by', 'Answers', 'Answered by', 'Questions about this', 'Asks about', 'Supersedes', 'Superseded by', 'Related', 'Serves', 'Served by', 'Cites', 'Cited by'];

// ---------- content pages (MyST JSON)
export const pages = { en: new Map(), fa: new Map() };
for (const lang of LANGS) {
  const dir = path.join(DIST, lang);
  for (const f of fs.existsSync(dir) ? fs.readdirSync(dir) : []) {
    if (!f.endsWith('.json') || f.startsWith('myst.')) continue;
    let d; try { d = JSON.parse(fs.readFileSync(path.join(dir, f), 'utf8')); } catch { continue; }
    if (!d.mdast) continue;
    const slug = f.replace(/\.json$/, '');
    if (d.frontmatter?.title) d.frontmatter.title = readerLabel(d.frontmatter.title, lang);
    for (const link of Object.values(d.footer?.navigation || {})) {
      if (link?.title) link.title = readerLabel(link.title, lang);
    }
    localizeText(d.mdast, lang);
    pages[lang].set(slug, { lang, slug, fm: d.frontmatter || {}, mdast: d.mdast, refs: d.references || {}, footer: d.footer || {}, loc: d.location || '' });
  }
}
export const hasPage = (slug, lang = 'en') => pages[lang].has(slug);

// ---------- nodes, links
const detail = new Map();
for (const k of ['topics', 'works', 'proposals', 'bugs', 'claims', 'case_studies', 'records', 'explorations']) for (const r of records[k] || []) detail.set(r.id, r);
for (const p of projects.projects) detail.set(p.slug, p);

export const items = []; export const byId = new Map();
export const slugToId = new Map(); // content page slug -> node id (one identity)
const nodeSlug = (n) => {
  const m = /\/en\/([a-z0-9-]+)\/?$/.exec(n.url || '');
  if (m && pages.en.has(m[1])) return m[1];
  if (n.kind === 'topic' && pages.en.has('wiki-' + n.id.split('/')[1])) return 'wiki-' + n.id.split('/')[1];
  if (n.kind === 'proposal' && pages.en.has(n.id.split('/')[1])) return n.id.split('/')[1];
  return null;
};
for (const n of graph.nodes) {
  const it = { ...n, ...(detail.get(n.id) || {}), real: true };
  it.slug = nodeSlug(n);
  if (it.slug) slugToId.set(it.slug, it.id);
  items.push(it); byId.set(it.id, it);
}
export const hrefOf = (id, lang = 'en') => { const it = byId.get(id); if (!it) return `/${lang}/`; if (it.type === 'record') return recHref(id, lang); if (it.kind === 'goal') return `/${lang}/goal/`; if (it.qa_slug) return `/${lang}/questions/${it.qa_slug}/`; return it.slug ? `/${lang}/${it.slug}/` : `/${lang}/item/${id}/`; };
export const itemPages = items.filter((i) => !i.slug && !i.qa_slug && i.type !== 'record');   // records have their own pages: /records/<scope>/<ID>/   // a question with a Q&A page gets /questions/<slug>/ instead

// ---------- records: one page per record (docs/UX.md M2, US-25). Source stays site/decisions.md (MyST); the reader splits its
// rendered tree at the record headings (anchor = the MyST target, e.g. d-001, wlf-propaganda-p-001).
export const recHref = (id, lang = 'en') => `/${lang}/records/${id}/`;
export const recAnchor = (r) => (r.scope === 'osos' ? '' : r.scope + '-') + r.id.split('/')[1].toLowerCase();
export const recordList = (records.records || []).map((r) => ({ ...r, anchor: recAnchor(r), letter: r.id.split('/')[1][0] }));
const anchorToId = new Map(recordList.map((r) => [r.anchor, r.id]));
hooks.rec = (anchor, lang) => (anchorToId.has(anchor) ? recHref(anchorToId.get(anchor), lang) : null);
export const recBlocks = new Map();
{
  let cur = null;
  for (const b of pages.en.has('decisions') ? flatten(pages.en.get('decisions').mdast) : []) {
    if (b.type === 'heading' && b.depth <= 3) { cur = b.depth === 3 && anchorToId.has(b.html_id) ? [] : null; if (cur) recBlocks.set(b.html_id, cur); }
    else if (cur) cur.push(b);
  }
}
// the same split of the Farsi tree (site/decisions.md + locales/fa PO): untranslated sentences stay English and are marked when rendered
export const recBlocksFa = new Map();
{
  let cur = null;
  for (const b of pages.fa.has('decisions') ? flatten(pages.fa.get('decisions').mdast) : []) {
    if (b.type === 'heading' && b.depth <= 3) { cur = b.depth === 3 && anchorToId.has(b.html_id) ? [] : null; if (cur) recBlocksFa.set(b.html_id, cur); }
    else if (cur) cur.push(b);
  }
}
export const decisionsFm = pages.en.get('decisions')?.fm || {};

// ---------- questions and answers (api/qa.json, api/faq.json; docs/QA.md)
export const questions = qaJson.questions;
export const qaBySlug = new Map(questions.map((q) => [q.slug, q]));
export const faqs = faqJson.faqs;
export const qaAbout = new Map();      // node id -> questions that ask about it
for (const q of questions) for (const t of q.asks_about || []) (qaAbout.get(t) || qaAbout.set(t, []).get(t)).push(q);
export const questionsAbout = (id) => qaAbout.get(id) || [];
export const ANSWER_LABEL = { 'ai-draft': 'AI draft, not checked by a person', checked: 'Checked by a person', accepted: 'Accepted', contested: 'Contested', superseded: 'Replaced by a newer answer' };
export const QTYPE_LABEL = { fact: 'Fact question', explanation: 'Explanation', 'how-we-chose': 'How we chose', values: 'Values question', research: 'Research question', error: 'Error report' };

export const out = new Map(); export const inn = new Map();
for (const l of graph.links) {
  if (!byId.has(l.from) || !byId.has(l.to)) continue;
  (out.get(l.from) || out.set(l.from, []).get(l.from)).push(l);
  (inn.get(l.to) || inn.set(l.to, []).get(l.to)).push(l);
}

export const snippet = (t, n = 150) => { t = (t || '').trim(); if (t.length <= n) return t; return t.slice(0, t.lastIndexOf(' ', n)) + '…'; };
export const firstSentences = (text, n = 2) => (text.match(/[^.!?]+[.!?]+(\s|$)/g) || [text]).slice(0, n).join('').trim();
const escH = (s) => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const text = (h) => ({ short: `<p>${escH(h)}</p>`, full: `<p>${escH(h)}</p>` });

// ---------- versions of items WITHOUT a content page (reader setting); items with a page get theirs from the page (see page.mjs)
for (const it of items) {
  it.historyPath = 'site/map/graph.yml';
  it.versions = {};
  const V = it.versions;
  it.prov = { label: 'AI draft, not yet reviewed' };
  if (it.kind === 'topic') {
    if (it.definition) { V.plain = text(it.definition); if (it.source_url) V.expert = { short: V.plain.short, full: `<p>${escH(it.definition)}</p><p>Source: <a href="${escH(it.source_url)}" rel="noopener">${escH(it.source_url)}</a></p>` }; }
  } else if (['question', 'problem', 'issue', 'idea', 'decision', 'exploration'].includes(it.kind)) {
    const fields = Object.entries(it.fields || {}).map(([k, v]) => `<dt>${escH(k)}</dt><dd>${escH(v)}</dd>`).join('');
    const claims = (it.claims || []).map((c) => `<li>${escH(c.text)}</li>`).join('');
    V.plain = { short: `<p>${escH(it.summary || '')}</p>`, full: `<p>${escH(it.summary || '')}</p>${fields ? `<dl class="fields">${fields}</dl>` : ''}${claims ? `<h4>Claims in this record</h4><ul>${claims}</ul>` : ''}` };
    it.historyPath = it.kind === 'exploration' ? 'site/explorations.md' : 'site/decisions.md';
  } else if (it.kind === 'goal' || it.kind === 'way') {
    const body = `<p>${escH(it.hypothesis || it.summary || '')}</p><p><b>How it is measured:</b> ${escH(it.measure || 'not set')}</p>${it.kind === 'way' ? `<p><b>Status:</b> ${escH(statusWord(it.status))}. ${escH(it.note || '')} A way counts as supported only when a test with people is linked.</p>` : '<p>Nothing is measured yet.</p>'}`;
    V.plain = { short: `<p>${escH(it.hypothesis || it.summary || '')}</p>`, full: body };
    it.historyPath = 'site/map/graph.yml';
  } else if (['bug', 'claim', 'case-study'].includes(it.kind)) {
    const srcs = (it.sources || []).map((s) => byId.get(s)).filter(Boolean);
    V.plain = text(it.summary || '');
    if (srcs.length) V.expert = { short: V.plain.short, full: `<p>${escH(it.summary)}</p><h4>Sources</h4><ul>${srcs.map((w) => `<li><a href="{L}${w.slug ? '/' + w.slug : '/item/' + w.id}/">${escH(w.title)}</a> (${escH(w.authors || '')}, ${escH(w.year || '')})</li>`).join('')}</ul>` };
  } else if (it.kind === 'work') {
    V.plain = text(it.summary || '');
    if (it.doi) V.expert = { short: V.plain.short, full: `<p>${escH(it.summary)}</p><p>DOI: <a href="https://doi.org/${escH(it.doi)}" rel="noopener">${escH(it.doi)}</a></p>` };
    it.prov.label = 'Reference (from the bibliography)';
  }
}

// ---------- derived per-item helpers
// K-extra: a Knowledge page lists world knowledge only (docs/DESIGN-2026-12-16-KNOWLEDGE-IDEAS.md section 3). `subject` on a node wins; until the
// graph carries it, the kinds that are the platform's own plans and records (projects, proposals, ideas, decisions, questions...) count as platform.
const PLATFORM_KINDS = new Set(['project', 'proposal', 'idea', 'decision', 'question', 'exploration', 'issue', 'way', 'goal']);
export const isWorld = (o) => (o.subject ? o.subject === 'world' : !PLATFORM_KINDS.has(o.kind));
export function platformCount(it) {
  const seen = new Set();
  for (const l of [...(out.get(it.id) || []), ...(inn.get(it.id) || [])]) { const o = byId.get(l.from === it.id ? l.to : l.from); if (o && !isWorld(o)) seen.add(o.id); }
  return seen.size;
}
// the Farsi name of a topic: the title of Farsi Wikipedia's article on it (data/wiki/<topic>.json), else null
export const faTitleOf = (o) => { if (o?.kind !== 'topic') return null; const w = wikiLangs(o.id.split('/')[1]); return w?.fa?.title || null; };
export function groups(it, cap = 10, only = null) {
  const g = new Map();
  const put = (label, other) => { if (only && !only(other)) return; (g.get(label) || g.set(label, []).get(label)).push(other); };
  for (const l of out.get(it.id) || []) put(OUT[l.type] || l.type, byId.get(l.to));
  for (const l of inn.get(it.id) || []) put(IN[l.type] || l.type, byId.get(l.from));
  return [...g.entries()].sort((a, b) => (GROUP_ORDER.indexOf(a[0]) + 1 || 99) - (GROUP_ORDER.indexOf(b[0]) + 1 || 99))
    .map(([label, arr]) => ({ label, total: arr.length, rows: arr.slice(0, cap) }));
}
export function argumentsOf(it) {
  const pro = [], con = [];
  for (const l of inn.get(it.id) || []) { const o = byId.get(l.from); if (o?.kind === 'claim') (l.type === 'supports' ? pro : l.type === 'contradicts' ? con : []).push(o); }
  for (const l of out.get(it.id) || []) { const o = byId.get(l.to); if (it.kind === 'claim' && l.type === 'supports') pro.push({ ...o, _note: 'this claim supports' }); if (it.kind === 'claim' && l.type === 'contradicts') con.push({ ...o, _note: 'this claim contradicts' }); }
  return { pro, con };
}
export function timelineOf(it, lang = 'en') {
  const fa = lang === 'fa';
  const rows = [];
  if (it.date) rows.push({ when: it.date, what: fa ? `${faStrings.kinds[it.kind]}: ${faStrings.tlRecorded}` : `${KIND_LABEL[it.kind]} recorded`, status: it.status });
  const ws = new Set();
  for (const l of [...(inn.get(it.id) || []), ...(out.get(it.id) || [])]) {
    const o = byId.get(l.from === it.id ? l.to : l.from);
    if (o?.kind === 'work' && o.year) ws.add(o);
  }
  for (const w of ws) rows.push({ when: String(w.year), what: w.title, id: w.id, by: w.authors });
  if (it.kind === 'project' && it.updated) rows.push({ when: it.updated.slice(0, 10), what: fa ? faStrings.tlLast : 'Last change to the project' });
  return rows.sort((a, b) => a.when.localeCompare(b.when));
}
export function breadcrumb(it) {
  const chain = []; let cur = it; const seen = new Set();
  while (cur && !seen.has(cur.id)) {
    seen.add(cur.id);
    const up = (out.get(cur.id) || []).find((l) => l.type === 'broader' || (it.kind !== 'topic' && l.type === 'part-of'));
    cur = up ? byId.get(up.to) : null;
    if (cur && cur.kind !== 'work') chain.unshift(cur);
  }
  return chain;
}
export function nextStep(it) {
  const narrower = (inn.get(it.id) || []).find((l) => l.type === 'broader');
  if (narrower) return { title: byId.get(narrower.from).title, id: narrower.from };
  const any = [...(out.get(it.id) || []), ...(inn.get(it.id) || [])].find((l) => byId.get(l.to)?.kind !== 'work' && l.to !== it.id);
  if (any) return { title: byId.get(any.to).title, id: any.to };
  return null;
}
export const mapUrl = (it) => `${EXPLORE}#/map?focus=${it.id}`;
export const historyUrl = (it) => FORGE + (it.historyPath || 'site/map/graph.yml');
export const stats = { nodes: graph.nodes.length, links: graph.links.length, status: status.items, commit: graph.commit, generated: graph.generated_at };

// ---------- "five places" (docs/UX.md 5.1, 9.4): every content page belongs to one
export const PLACES = [
  { key: 'start', main: 'wiki-propaganda', subs: ['what-is-science', 'what-is-open-science', 'what-is-open-source', 'open-source-open-science', 'vision', 'wiki'] },
  { key: 'explore', main: null, href: EXPLORE, subs: ['projects', 'idea-map'] },
  { key: 'progress', main: 'goal', subs: ['goal', 'roadmap', 'finances'] },
  { key: 'records', main: 'decisions', subs: ['decisions', 'questions', 'explorations', 'how-it-works', 'provenance', 'translations'] },
  { key: 'take', main: 'contribute', subs: ['contribute', 'faq', 'ask', 'start-a-project', 'code-of-conduct'] },
];
export function placeOf(slug, it) {
  if (!slug) return it ? 'explore' : null;
  for (const p of PLACES) if (p.subs.includes(slug)) return p.key;
  if (slug === 'about') return 'start';
  if (slug.startsWith('wiki-')) return null;   // K1: a wiki topic is Knowledge; no Education sub-row
  if (slug.startsWith('wiki')) return 'start';
  return 'explore'; // projects, proposals, paper chapters
}
import faStrings from '../i18n/fa.json';
const hasFaChars = (t) => /[\u0600-\u06FF]/.test(t || '');
const READER_PAGES = { goal: 'Goal and progress', questions: 'Questions', faq: 'Common questions (FAQ)', ask: 'Asking: how it will work', finances: 'Finances' };
// Title of a content page. Farsi: the PO translation when there is one; otherwise the menu-page title from i18n/fa.json (AI draft); else English.
export const pageTitle = (slug, lang) => {
  const p = pages[lang].get(slug) || pages.en.get(slug);
  const t = READER_PAGES[slug] && !p ? READER_PAGES[slug] : (p?.fm?.title || slug);
  if (lang === 'fa' && !hasFaChars(t) && faStrings.titles[slug]) return faStrings.titles[slug];
  return t;
};

// the project an item belongs to (part-of / addresses chain, or the project scope of a record id), for the "Project:" line
export function projectOf(it) {
  if (it.kind === 'project') return null;
  const seen = new Set([it.id]); let frontier = [it];
  for (let d = 0; d < 4; d++) {
    const next = [];
    for (const n of frontier) {
      const sc = n.scope && n.scope !== 'osos' ? byId.get(n.scope) : null;
      if (sc?.kind === 'project') return sc;
      for (const l of out.get(n.id) || []) if (['part-of', 'addresses', 'answers', 'implements'].includes(l.type) && !seen.has(l.to)) { seen.add(l.to); const o = byId.get(l.to); if (o.kind === 'project') return o; next.push(o); }
    }
    frontier = next;
  }
  return null;
}

// ---------- Wikipedia language versions (tools/wiki_langs.py writes `langs` into data/wiki/<topic>.json)
const WIKI_DATA = process.env.OSOS_WIKI_DATA || path.resolve(process.cwd(), '../data/wiki');
export function wikiLangs(topic) {
  try { return JSON.parse(fs.readFileSync(path.join(WIKI_DATA, topic + '.json'), 'utf8')).langs || null; } catch { return null; }
}
const langName = new Intl.DisplayNames(['en'], { type: 'language', fallback: 'code' });
export function wikiLangList(l) {
  const wp = (code, title) => `https://${code}.wikipedia.org/wiki/${encodeURIComponent(title.replace(/ /g, '_'))}`;
  return Object.entries(l?.links || {}).map(([code, title]) => { let n = code; try { n = langName.of(code) || code; } catch {} return { code, name: n, title, url: wp(code, title) }; })
    .sort((a, b) => a.name.localeCompare(b.name));
}

// ---------- idea views (docs/UX.md 8.4-8.6): site/timelines/<topic>.yml holds dated events, an argument tree and a model comparison.
// Validated by tools/idea_map.py --check. Every event names a work of the graph; works give the source link.
const TL_DIR = process.env.OSOS_TIMELINES || path.resolve(process.cwd(), '../site/timelines');
const ideaFiles = new Map();
try {
  for (const f of fs.readdirSync(TL_DIR)) if (f.endsWith('.yml')) { const d = yaml.load(fs.readFileSync(path.join(TL_DIR, f), 'utf8')); if (d?.topic) ideaFiles.set('topic/' + d.topic, d); }
} catch { /* no timelines folder: no idea views */ }
const workOf = (key) => { const w = byId.get('work/' + String(key).toLowerCase()); return w ? { key, id: w.id, title: w.title, authors: w.authors, year: w.year, href: w.source_url || w.url, doi: !!w.doi } : { key, title: key, href: null }; };
const REL_BACK = { 'builds-on': 'builtOnBy', challenges: 'challengedBy', supersedes: 'supersededBy' };
export function ideaViewsOf(it) {
  const d = ideaFiles.get(it.id); if (!d) return null;
  const evs = [...d.events].sort((a, b) => a.year - b.year);
  const byEv = new Map(evs.map((e) => [e.id, e]));
  const short = (e) => `${workOf(e.work).authors || e.id} ${e.year}`;
  const laneKeys = Object.keys(d.lanes);
  // grid rows: time never runs backwards down the page; an event sits below what it builds on or challenges and below the previous one in its lane
  const row = new Map(), laneLast = {};
  for (const e of evs) {
    const earlier = Math.max(1, ...evs.filter((x) => row.has(x.id) && x.year < e.year).map((x) => row.get(x.id)));
    const tgt = Math.max(0, ...(e.links || []).map((l) => row.get(l.to) || 0));
    const r = Math.max((laneLast[e.lane] || 0) + 1, tgt + 1, earlier);
    row.set(e.id, r); laneLast[e.lane] = r;
  }
  const events = evs.map((e) => ({
    ...e, work: workOf(e.work), laneName: d.lanes[e.lane], laneNo: laneKeys.indexOf(e.lane) + 1, row: row.get(e.id),
    rel: [...(e.links || []).map((l) => ({ type: l.type, to: l.to, label: short(byEv.get(l.to)) })),
      ...evs.flatMap((x) => (x.links || []).filter((l) => l.to === e.id).map((l) => ({ type: REL_BACK[l.type], to: x.id, label: short(x) })))],
  }));
  const wk = (a) => (a.works || []).map(workOf);
  const node = (id) => (id && byId.get(id) ? { id, title: byId.get(id).title } : null);
  const tree = (n) => ({ ...n, node: node(n.node), sources: wk(n), because: (n.because || []).map(tree), but: (n.but || []).map(tree), however: (n.however || []).map(tree) });
  const evRef = (id) => ({ id, label: short(byEv.get(id)) });
  const refs = (a) => (a || []).map((x) => ({ text: x.text, events: x.events.map(evRef) }));
  return {
    topic: d.topic, curator: d.curator, reviewed: !!d.reviewed, lanes: d.lanes, laneKeys, events, kinds: ['theory', 'finding', 'challenge', 'method'],
    now: { ...d.now, events: (d.now.events || []).map(evRef) },
    arguments: (d.arguments || []).map((a) => ({ ...tree(a), node: node(a.claim) })),
    models: (d.models || []).map((m) => ({ ...m, name: d.lanes[m.lane], evidence: refs(m.evidence), challenges: refs(m.challenges), sources: (m.sources || []).map((i) => ({ ...evRef(i), work: workOf(byEv.get(i).work) })) })),
  };
}

// ---------- goal view (docs/UX.md 8.3, US-102): goal -> ways -> proposals, projects, explorations -> deliverables.
// Built from the `serves` links (way -> goal; project, proposal, exploration, idea -> way) and `part_of`; deliverables come from
// the proposals' details pages (tools/api.py). Nothing is measured yet: `current` stays null and the page says "not measured".
const sources = (id) => (inn.get(id) || []).filter((l) => l.type === 'serves').map((l) => byId.get(l.from)).filter(Boolean);
const propById = new Map((projects.proposals || []).map((p) => [p.id, p]));
function rowOf(it, lang) {
  const kids = [];
  const dels = (propById.get(it.id)?.deliverables || []);
  // proposals that are part of this item and do not serve a way themselves
  for (const k of items) if (k.kind === 'proposal' && k.part_of === it.id && !(out.get(k.id) || []).some((l) => l.type === 'serves')) kids.push(rowOf(k, lang));
  for (const d of dels) kids.push({ id: d.id, kind: 'deliverable', title: d.title, status: d.status, measure: d.measure, due: d.due, current: d.current, statusText: d.status_text, href: null, children: [] });
  let measure = it.measure || null, note = null;
  if (it.kind === 'proposal') { measure = dels.length ? null : 'none'; note = { n: dels.length }; }
  if (it.kind === 'project') measure = 'none';
  if (it.kind === 'exploration') { measure = 'none'; note = { outcome: it.outcome }; }
  if (it.kind === 'idea') { measure = 'none'; }
  const status = it.kind === 'exploration' ? (it.outcome || it.status) : it.kind === 'idea' ? 'idea: ' + (it.status || 'proposed') : it.status;
  return { id: it.id, kind: it.kind, title: it.title, status, measure, note, href: hrefOf(it.id, lang), children: kids };
}
export function goalTree(lang = 'en') {
  return items.filter((i) => i.kind === 'goal').map((g) => ({
    id: g.id, kind: 'goal', title: g.title, status: 'not measured', measure: g.measure, statement: g.summary, href: hrefOf(g.id, lang),
    children: sources(g.id).filter((w) => w.kind === 'way').sort((a, b) => (parseInt(a.id.split('-').pop()) || 0) - (parseInt(b.id.split('-').pop()) || 0)).map((w) => ({
      id: w.id, kind: 'way', label: w.label, title: w.title, status: w.status, measure: w.measure, hypothesis: w.hypothesis, note: w.note, href: hrefOf(w.id, lang),
      children: sources(w.id).filter((x) => x.kind !== 'way').map((x) => rowOf(x, lang)),
    })),
  }));
}
