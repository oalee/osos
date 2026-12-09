// Loads the OSOS JSON API + Markdown bodies into one item model. Runs once per build.
import fs from 'node:fs';
import path from 'node:path';
import yaml from 'js-yaml';
import { marked } from 'marked';

const ROOT = process.env.OSOS_ROOT || path.resolve(process.cwd(), '../..');
const API = path.join(ROOT, 'site/_build/html/api');
const LIVE = 'https://ososcience.duckdns.org';
const FORGEJO = LIVE + '/git/osos/osos/commits/branch/main/';
export const EXPLORE = '/explore/';
const SYNTH = parseInt(process.env.SYNTH || '0', 10);

const readJson = (f) => JSON.parse(fs.readFileSync(path.join(API, f), 'utf8'));
const graph = readJson('graph.json');
const records = readJson('records.json');
const projects = readJson('projects.json');
const status = readJson('status.json');
const fa = JSON.parse(fs.readFileSync(path.resolve('src/data/fa.json'), 'utf8'));

export const KIND_LABEL = {
  topic: 'Topic', bug: 'Bug', claim: 'Claim', 'case-study': 'Case study', proposal: 'Proposal',
  project: 'Project', work: 'Work', question: 'Question', problem: 'Problem', idea: 'Idea', decision: 'Decision',
};
export const KIND_ORDER = ['topic', 'bug', 'claim', 'case-study', 'proposal', 'project', 'question', 'problem', 'idea', 'decision', 'work'];

export const pathOf = (id, kind) => (kind === 'project' ? 'project/' + id : id);
export const hrefOf = (id) => '/' + pathOf(id, byId.get(id)?.kind) + '/';

const OUT = {
  broader: 'Broader topics', about: 'About', cites: 'Cites', addresses: 'Addresses', supports: 'Supports',
  contradicts: 'Contradicts', 'relates-to': 'Related', 'depends-on': 'Depends on', 'part-of': 'Part of',
  'case-of': 'Case of', affects: 'Affects', implements: 'Implements', answers: 'Answers', supersedes: 'Supersedes',
};
const IN = {
  broader: 'Narrower topics', about: 'Items about this', cites: 'Cited by', addresses: 'Addressed by',
  supports: 'Supported by', contradicts: 'Contradicted by', 'relates-to': 'Related', 'depends-on': 'Needed by',
  'part-of': 'Has parts', 'case-of': 'Case studies', affects: 'Affected by', implements: 'Implemented by',
  answers: 'Answered by', supersedes: 'Superseded by',
};
const GROUP_ORDER = ['Broader topics', 'Narrower topics', 'Addresses', 'Addressed by', 'Supports', 'Supported by', 'Contradicts', 'Contradicted by', 'Case of', 'Case studies', 'About', 'Items about this', 'Part of', 'Has parts', 'Depends on', 'Needed by', 'Affects', 'Affected by', 'Implements', 'Implemented by', 'Answers', 'Answered by', 'Supersedes', 'Superseded by', 'Related', 'Cites', 'Cited by'];

// ---------- nodes
const detail = new Map();
for (const k of ['topics', 'works', 'proposals', 'bugs', 'claims', 'case_studies', 'records'])
  for (const r of records[k] || []) detail.set(r.id, r);
for (const p of projects.projects) detail.set(p.slug, p);

export const items = [];
export const byId = new Map();
for (const n of graph.nodes) {
  const it = { ...n, ...(detail.get(n.id) || {}), real: true };
  it.path = pathOf(it.id, it.kind);
  items.push(it); byId.set(it.id, it);
}

// ---------- links
export const out = new Map(); export const inn = new Map();
const addLink = (l) => {
  if (!byId.has(l.from) || !byId.has(l.to)) return;
  (out.get(l.from) || out.set(l.from, []).get(l.from)).push(l);
  (inn.get(l.to) || inn.set(l.to, []).get(l.to)).push(l);
};
graph.links.forEach(addLink);

// ---------- markdown bodies (wiki topics, proposals)
const mdLinks = (html) => html
  .replace(/href="(?:\.\/)?wiki-([a-z0-9-]+)\.md"/g, 'href="/topic/$1/"')
  .replace(/href="\.\.\/decisions\.md#([a-z]+)-(\d+)"/g, (_, a, b) => `href="/osos/${a.toUpperCase()}-${b}/"`)
  .replace(/href="\.\.\/decisions\.md#([a-z0-9-]+?)-([pqdi])-(\d+)"/g, (_, s, a, b) => `href="/${s}/${a.toUpperCase()}-${b}/"`)
  .replace(/href="(\.\.\/)?([a-z-]+)\.md"/g, 'href="/proposal/$2/"')
  .replace(/href="https:\/\/ososcience\.duckdns\.org\/explore\/#/g, 'href="/explore/#')
  .replace(/\[@([a-z0-9]+)\]/g, '<a href="/work/$1/">[$1]</a>');
const md = (s) => mdLinks(marked.parse(s, { async: false }));
const stripTags = (s) => s.replace(/<[^>]+>/g, '').replace(/&amp;/g, '&').replace(/&#39;/g, "'").replace(/&quot;/g, '"');
export const snippet = (t, n = 150) => { t = (t || '').trim(); if (t.length <= n) return t; return t.slice(0, t.lastIndexOf(' ', n)) + '…'; };
export const firstSentences = (text, n = 2) => (text.match(/[^.!?]+[.!?]+(\s|$)/g) || [text]).slice(0, n).join('').trim();

function parseMd(file) {
  const raw = fs.readFileSync(file, 'utf8');
  const m = raw.match(/^---\n([\s\S]*?)\n---\n([\s\S]*)$/);
  const fm = m ? yaml.load(m[1]) : {};
  const body = m ? m[2] : raw;
  const sections = {}; let cur = '_head';
  for (const line of body.split('\n')) {
    const h = line.match(/^## (.*)/);
    if (h) { cur = h[1].trim(); sections[cur] = ''; } else sections[cur] = (sections[cur] || '') + line + '\n';
  }
  return { fm, body, sections };
}

const wikiDir = path.join(ROOT, 'site/wiki');
const propDir = path.join(ROOT, 'site/proposals');
const have = (p) => fs.existsSync(p);
const reviewedLabel = (prov) => !prov ? null : (prov.human_reviewed ? 'Reviewed by a person' : 'AI draft, not yet reviewed');

for (const it of items) {
  it.historyPath = 'site/map/graph.yml';
  it.versions = {}; // difficulty -> {short, full}
  const prov = { label: 'AI draft, not yet reviewed', reviewed: false };
  const V = it.versions;
  const text = (h) => ({ short: `<p>${h}</p>`, full: `<p>${h}</p>` });
  if (it.kind === 'topic') {
    const slug = it.id.split('/')[1];
    const f = path.join(wikiDir, `wiki-${slug}.md`);
    if (have(f)) {
      const { fm, sections } = parseMd(f);
      it.historyPath = `site/wiki/wiki-${slug}.md`;
      const plainMd = (sections['In plain words'] || '').split('\n').filter((l) => l.trim() && !l.startsWith('*AI draft')).join('\n');
      const plainTxt = plainMd.replace(/\*+/g, '').trim();
      const wp = (sections['From Wikipedia'] || '');
      const quote = wp.split('\n').filter((l) => l.startsWith('>')).map((l) => l.replace(/^>\s?/, '')).join(' ');
      const source = wp.split('\n').find((l) => l.startsWith('*Source:*')) || '';
      const deeper = sections['Go deeper'] || '';
      if (plainTxt) V.plain = { short: `<p>${firstSentences(plainTxt, 2)}</p>`, full: md(plainMd) };
      if (quote) V.standard = { short: `<p>${firstSentences(quote, 2)}</p>`, full: `<blockquote>${md(quote)}</blockquote>${md(source)}` };
      const works = (inn.get(it.id) || []).filter((l) => l.type === 'about' && l.from.startsWith('work/')).map((l) => byId.get(l.from));
      const worksHtml = works.length ? `<h4>Works about this topic</h4><ul>${works.map((w) => `<li><a href="/${w.path}/">${w.title}</a> (${w.authors}, ${w.year})</li>`).join('')}</ul>` : '';
      V.expert = { short: `<p>${firstSentences(quote || plainTxt, 1)} <em>Full links below.</em></p>`, full: (quote ? `<blockquote>${md(quote)}</blockquote>` : '') + md(source) + md('### Go deeper\n' + deeper.replace(/^Next:.*$/m, '')) + worksHtml };
      it.wiki = { prov: reviewedLabel(fm.options?.provenance), made: fm.options?.provenance?.made_by, source: fm.options?.wiki?.source };
      if (!fm.options?.provenance?.human_reviewed) prov.reviewed = false;
      if (fm.options?.wiki?.source) it.sourceUrl = fm.options.wiki.source;
    } else if (it.definition) {
      V.plain = text(it.definition);
      if (it.source_url) V.expert = { short: text(it.definition).short, full: `<p>${it.definition}</p><p>Source: <a href="${it.source_url}">${it.source_url}</a></p>` };
    }
  } else if (['question', 'problem', 'idea', 'decision'].includes(it.kind)) {
    const fields = Object.entries(it.fields || {}).map(([k, v]) => `<dt>${k}</dt><dd>${marked.parseInline(String(v))}</dd>`).join('');
    const claims = (it.claims || []).map((c) => `<li>${c.text}</li>`).join('');
    V.plain = { short: `<p>${it.summary || ''}</p>`, full: `<p>${it.summary || ''}</p>${fields ? `<dl class="fields">${fields}</dl>` : ''}${claims ? `<h4>Claims in this record</h4><ul>${claims}</ul>` : ''}` };
    it.historyPath = 'site/decisions.md';
    it.date = it.date;
  } else if (it.kind === 'proposal') {
    const slug = it.id.split('/')[1];
    const f = path.join(propDir, `${slug}.md`);
    V.plain = text(it.summary || '');
    if (have(f)) {
      const { fm, sections, body } = parseMd(f);
      it.historyPath = `site/proposals/${slug}.md`;
      if (sections['1. Summary']) V.standard = { short: `<p>${firstSentences(stripTags(marked.parseInline(sections['1. Summary'].trim())), 2)}</p>`, full: md(sections['1. Summary']) };
      V.expert = { short: V.standard?.short || V.plain.short, full: md(body.replace(/^# .*\n/, '')) };
      it.cost = it.cost;
    }
  } else if (it.kind === 'project') {
    V.plain = text(it.goal || it.summary || '');
    const rel = (it.related || []).map((r) => `<li>${r.label}: <a href="/project/${r.project}/">${byId.get(r.project)?.title || r.project}</a></li>`).join('');
    V.standard = { short: V.plain.short, full: `<p>${it.goal}</p><p>Status: <strong>${it.status}</strong>. Records: ${it.records}. Last change ${String(it.updated || '').slice(0, 10)}.</p>${rel ? `<ul>${rel}</ul>` : ''}` };
    it.historyPath = `site/projects/${it.id}`;
    it.repoUrl = it.repo_url;
  } else if (['bug', 'claim', 'case-study'].includes(it.kind)) {
    const srcs = (it.sources || []).map((s) => byId.get(s)).filter(Boolean);
    V.plain = text(it.summary || '');
    if (srcs.length) V.expert = { short: V.plain.short, full: `<p>${it.summary}</p><h4>Sources</h4><ul>${srcs.map((w) => `<li><a href="/${w.path}/">${w.title}</a> (${w.authors || ''}, ${w.year || ''})</li>`).join('')}</ul>` };
  } else if (it.kind === 'work') {
    V.plain = text(it.summary || '');
    if (it.doi) V.expert = { short: V.plain.short, full: `<p>${it.summary}</p><p>DOI: <a href="https://doi.org/${it.doi}">${it.doi}</a></p>` };
  }
  if (it.kind === 'project' || it.kind === 'work') prov.label = it.kind === 'work' ? 'Reference (from the bibliography)' : 'Project description (AI drafted)';
  if (['bug', 'claim', 'case-study', 'proposal'].includes(it.kind)) prov.label = 'AI draft, not yet reviewed';
  it.prov = prov;
}

// ---------- synthetic scale items
if (SYNTH > 0) {
  const kinds = ['topic', 'claim', 'work', 'proposal', 'decision', 'bug', 'case-study', 'question'];
  const lorem = 'people systems evidence research method open knowledge democracy network trust media study data model language public power measure policy design source review'.split(' ');
  let seed = 42; const rnd = () => (seed = (seed * 1664525 + 1013904223) % 4294967296) / 4294967296;
  const words = (n) => Array.from({ length: n }, () => lorem[Math.floor(rnd() * lorem.length)]).join(' ');
  const real = items.filter((i) => i.kind === 'topic');
  const types = ['broader', 'about', 'supports', 'relates-to', 'cites'];
  for (let i = 0; i < SYNTH; i++) {
    const kind = kinds[i % kinds.length];
    const id = `synth/s${i}`;
    const sum = words(30) + '.';
    const it = { id, kind, title: 'Synthetic ' + kind + ' ' + words(3), summary: sum, real: false, path: id, status: null, level: 3, historyPath: 'site/map/graph.yml', versions: { plain: { short: `<p>${sum}</p>`, full: `<p>${sum}</p><p>${words(80)}.</p>` }, standard: { short: `<p>${sum}</p>`, full: `<p>${words(150)}.</p>` } }, prov: { label: 'AI draft, not yet reviewed', reviewed: false } };
    items.push(it); byId.set(id, it);
    const pool = i > 20 && rnd() < 0.7 ? items[Math.floor(rnd() * items.length)] : real[Math.floor(rnd() * real.length)];
    for (let k = 0; k < 4; k++) {
      const tgt = k === 0 ? real[Math.floor(rnd() * real.length)] : items[Math.floor(rnd() * items.length)];
      if (tgt.id !== id) addLink({ from: id, type: types[Math.floor(rnd() * types.length)], to: tgt.id });
    }
  }
}

// ---------- derived per-item helpers
export function groups(it, cap = 10) {
  const g = new Map();
  const put = (label, other) => { (g.get(label) || g.set(label, []).get(label)).push(other); };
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
export function timelineOf(it) {
  const rows = [];
  if (it.date) rows.push({ when: it.date, what: `${KIND_LABEL[it.kind]} recorded`, status: it.status });
  const ws = new Set();
  for (const l of [...(inn.get(it.id) || []), ...(out.get(it.id) || [])]) {
    const o = byId.get(l.from === it.id ? l.to : l.from);
    if (o?.kind === 'work' && o.year) ws.add(o);
  }
  for (const w of ws) rows.push({ when: String(w.year), what: w.title, href: '/' + w.path + '/', by: w.authors });
  if (it.kind === 'project' && it.updated) rows.push({ when: it.updated.slice(0, 10), what: 'Last change to the project' });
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
  if (narrower) return { label: 'Next: ' + byId.get(narrower.from).title, href: hrefOf(narrower.from) };
  const any = [...(out.get(it.id) || []), ...(inn.get(it.id) || [])].find((l) => byId.get(l.to)?.kind !== 'work' && l.to !== it.id);
  if (any) return { label: 'Next: ' + byId.get(any.to).title, href: hrefOf(any.to) };
  return null;
}
export const mapUrl = (it) => `${EXPLORE}#/map?focus=${it.id}`;
export const historyUrl = (it) => FORGEJO + it.historyPath;
export const faOf = (id) => fa.items[id];
export const faUi = fa.ui;
export const stats = { nodes: graph.nodes.length, links: graph.links.length, status: status.items, commit: graph.commit, generated: graph.generated_at };
export const LIVE_URL = LIVE;
export const searchDocs = () => items.map((i) => ({ id: i.id, path: i.path, kind: i.kind, title: i.title, text: i.summary || i.definition || '', status: i.status || '', hist: i.historyPath }));
