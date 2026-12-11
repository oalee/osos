/* Ask: prototype of concept C. No AI. Answers are looked up by word overlap
   over claims, topic definitions, drafted Q&A and findings, and stitched here. */
(function () {
  'use strict';
  var BASE = '';
  var CASE_URL = 'https://ososcience.duckdns.org/en/wlf-overview/';
  var S = { units: [], byId: {}, nodes: {}, links: [], items: [], itemByGraph: {}, qa: [], idf: {}, ver: '', gen: '', ready: false };
  var main = document.getElementById('main'), panel = document.getElementById('panel');

  /* ---------- helpers ---------- */
  function h(tag, attrs, kids) {
    var e = document.createElement(tag);
    for (var k in (attrs || {})) {
      if (k === 'class') e.className = attrs[k];
      else if (k === 'text') e.textContent = attrs[k];
      else if (k.slice(0, 2) === 'on') e.addEventListener(k.slice(2), attrs[k]);
      else if (attrs[k] !== null && attrs[k] !== undefined && attrs[k] !== false) e.setAttribute(k, attrs[k]);
    }
    [].concat(kids || []).forEach(function (c) {
      if (c === null || c === undefined || c === false) return;
      e.appendChild(typeof c === 'string' ? document.createTextNode(c) : c);
    });
    return e;
  }
  function ext(href, text) { return h('a', { href: href, target: '_blank', rel: 'noopener', text: text }); }
  function ls(k, d) { try { var v = localStorage.getItem(k); return v ? JSON.parse(v) : d; } catch (e) { return d; } }
  function lsSet(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* private mode */ } }
  function clean(t) { return String(t || '').replace(/\[([^\]]*)\]\([^)]*\)/g, '$1').replace(/\s+/g, ' ').trim(); }
  function short(t, n) { t = clean(t); return t.length > n ? t.slice(0, n - 1).replace(/\s+\S*$/, '') + '…' : t; }

  var STOP = 'the and for are was were what which who whom how why when where does did can could would should will with from that this these those about into over than then them they their there have has had not but you your yours our ours its his her she him any all some such just also very much more most many get got let tell say said show please explain want like know mean means thing things people person study studies'.split(' ');
  var STOPSET = {}; STOP.forEach(function (w) { STOPSET[w] = 1; });
  // "study" and "people" are too common to count as evidence; they stay out of matching.
  var ALIAS = { wlf: 'woman life freedom', tweets: 'twitter', tweet: 'twitter', found: 'find', findings: 'finding', iranian: 'iran', iranians: 'iran', paid: 'pay', pays: 'pay', cost: 'cost', costs: 'cost', funded: 'pay', money: 'pay', ai: 'ai' };
  function stem(w) {
    if (ALIAS[w] && ALIAS[w].indexOf(' ') < 0) w = ALIAS[w];
    if (w.length > 5 && /ies$/.test(w)) return w.slice(0, -3) + 'y';
    if (w.length > 5 && /(ing|ion)$/.test(w)) w = w.slice(0, -3);
    else if (w.length > 4 && /ed$/.test(w)) w = w.slice(0, -2);
    else if (w.length > 4 && /es$/.test(w)) w = w.slice(0, -2);
    else if (w.length > 3 && /s$/.test(w) && !/ss$/.test(w)) w = w.slice(0, -1);
    if (w.length > 4 && /e$/.test(w)) w = w.slice(0, -1);
    return w;
  }
  function toks(t, isQuery) {
    t = String(t || '').toLowerCase().replace(/[’']/g, '');
    if (isQuery) t = t.replace(/\b(this|here|platform|site|website)\b/g, 'osos');
    t = t.replace(/\bwlf\b/g, 'woman life freedom');
    t = t.replace(/\bvtaiwan\b/g, 'vtaiwan taiwan');
    var out = {}, parts = t.split(/[^a-z0-9]+/);
    parts.forEach(function (w) {
      if (!w || STOPSET[w] || (w.length < 3 && w !== 'ai')) return;
      out[stem(w)] = 1;
    });
    return out;
  }

  /* ---------- data ---------- */
  function getJSON(u) { return fetch(u).then(function (r) { if (!r.ok) throw new Error(u + ' ' + r.status); return r.json(); }); }
  function topicsOf(id) {
    var out = [];
    S.links.forEach(function (l) { if (l.from === id && (l.type === 'about' || l.type === 'asks-about') && /^topic\//.test(l.to)) out.push(l.to); });
    return out;
  }
  function workTitle(id) { var n = S.nodes[id]; return n ? { title: n.title, url: n.url || n.source_url } : { title: id, url: null }; }

  function build(g, q, c) {
    S.ver = (g.commit || '').slice(0, 7); S.gen = g.generated_at || '';
    g.nodes.forEach(function (n) { S.nodes[n.id] = n; });
    S.links = g.links;
    S.items = c.items;
    c.items.forEach(function (it) { if (it.graph_id) (S.itemByGraph[it.graph_id] = S.itemByGraph[it.graph_id] || []).push(it); S.itemByGraph[it.id] = S.itemByGraph[it.id] || [it]; });
    S.case = c.case;
    var U = [];
    function add(u) { u.tk = toks(u.title + ' ' + (u.extra || '')); u.bk = toks(u.text + ' ' + (u.extra || '')); S.byId[u.id] = u; U.push(u); }
    g.nodes.forEach(function (n) {
      if (n.kind === 'claim') {
        var tps = topicsOf(n.id);
        add({ id: n.id, kind: 'claim', title: n.title, text: n.summary, extra: tps.map(function (t) { return S.nodes[t] ? S.nodes[t].title : ''; }).join(' '),
          topics: tps, node: n });
      } else if (n.kind === 'topic' && n.definition) {
        add({ id: n.id, kind: 'topic', title: n.title, text: n.definition, topics: [n.id], node: n });
      } else if (n.kind === 'question' && n.status === 'open' && n.audience === 'general') {
        add({ id: n.id, kind: 'openq', title: n.title, text: n.summary, node: n });
      }
    });
    // each problem's own sentence (case problem part, and the problem records)
    (c.case.parts || []).forEach(function (p) {
      if (p.id === 'problem') add({ id: 'problem/wlf', kind: 'problem', title: 'The problem behind the Woman Life Freedom study', text: clean(p.text),
        extra: 'cannot tell true truth iran online twitter protest hashtags woman life freedom mahsa amini propaganda', topics: ['topic/woman-life-freedom', 'topic/propaganda'], url: CASE_URL });
    });
    // checked sentences from the case (the first study)
    (c.case.parts || []).forEach(function (p) {
      (p.findings || []).forEach(function (f, i) {
        add({ id: 'finding/wlf/' + i, kind: 'finding', title: 'Woman Life Freedom study finding', text: clean(f),
          extra: 'woman life freedom study found finding result iran persian twitter propaganda groups hashtags',
          topics: ['topic/woman-life-freedom', 'topic/propaganda', 'topic/computational-propaganda'], url: CASE_URL, part: p.id });
      });
    });
    q.questions.forEach(function (x) {
      if (!x.full || !/\[C\d+/.test(x.full)) return; // technical answers are left out
      var claims = {}; (x.claims || []).forEach(function (cl) { claims[cl.id] = cl; });
      var paras = x.full.split(/\n\n+/).map(function (p) {
        var ids = []; p.replace(/\[(C\d+(?:[,\s]+C\d+)*)\]/g, function (m, a) { a.split(/[,\s]+/).forEach(function (i) { if (ids.indexOf(i) < 0) ids.push(i); }); return ''; });
        return { text: clean(p.replace(/\[[^\]]*\]/g, '')), claimIds: ids };
      }).filter(function (p) { return p.claimIds.length; });
      var qu = { id: 'qa/' + x.slug, kind: 'qa', title: x.title, text: x.short, extra: '', qa: x, paras: paras, claims: claims, topics: (x.asks_about || []).filter(function (a) { return /^topic\//.test(a); }) };
      add(qu);
      S.qa.push(qu);
      (x.claims || []).forEach(function (cl) {
        add({ id: cl.full_id, kind: 'qaclaim', title: x.title, text: cl.statement, claim: cl, qa: x, topics: qu.topics });
      });
    });
    c.items.forEach(function (it) { if (it.sentence) add({ id: 'page/' + it.id, kind: 'page', title: it.title, text: it.sentence, item: it, topics: [] }); });
    S.units = U;
    var df = {};
    U.forEach(function (u) { var seen = {}; Object.keys(u.tk).concat(Object.keys(u.bk)).forEach(function (w) { if (!seen[w]) { seen[w] = 1; df[w] = (df[w] || 0) + 1; } }); });
    S.idf = function (w) { return Math.log(1 + U.length / (df[w] || 0.5)); };
    S.df = df;
  }

  /* ---------- matching ---------- */
  function score(qt, u) {
    var qs = Object.keys(qt), tot = 0, got = 0, hits = [];
    qs.forEach(function (w) {
      var i = S.idf(w); tot += i;
      if (u.tk[w] || u.bk[w]) { got += i * (u.tk[w] ? 1.5 : 1); hits.push(w); }
    });
    if (!tot) return { s: 0, cov: 0, hits: [] };
    var cov = Math.min(1, got / tot);
    return { s: got * (0.4 + cov) * (u.kind === 'qa' ? 1.6 : 1), cov: cov, hits: hits };
  }
  function search(q) {
    var qt = toks(q, true), res = [];
    S.units.forEach(function (u) { var r = score(qt, u); if (r.s > 0) res.push({ u: u, s: r.s, cov: r.cov, hits: r.hits }); });
    res.sort(function (a, b) { return b.s - a.s; });
    return { qt: qt, res: res };
  }
  var ANSWERABLE = { problem: 1, claim: 1, topic: 1, finding: 1, qa: 1, qaclaim: 1 };
  function compose(q) {
    var sr = search(q), res = sr.res.filter(function (r) { return ANSWERABLE[r.u.kind]; });
    if (!res.length) return { ok: false, sr: sr };
    var top = res[0];
    var titleHits = Object.keys(sr.qt).filter(function (w) { return top.u.tk[w]; }).length;
    var titleOK = top.u.kind === 'claim' && titleHits >= 2 && top.cov >= 0.4;
    if (!titleOK && (top.cov < 0.55 || top.hits.length < 1 || (Object.keys(sr.qt).length > 2 && top.hits.length < 2))) return { ok: false, sr: sr };
    var sentences = [];
    if (top.u.kind === 'qa' && top.cov >= 0.5) {
      top.u.paras.slice(0, 3).forEach(function (p) {
        sentences.push({ text: p.text, refs: p.claimIds.map(function (i) { var cl = top.u.claims[i]; return { id: cl.full_id, unit: S.byId[cl.full_id] }; }) });
      });
      return { ok: true, q: q, main: top.u, sentences: sentences, units: [top.u], sr: sr };
    }
    var used = {}, units = [];
    res.forEach(function (r) {
      if (units.length >= 3 || r.s < top.s * 0.55 || (r.cov < 0.45 && r !== top)) return;
      var key = clean(r.u.text).slice(0, 60);
      if (used[key]) return;
      if (r.u.kind === 'qa') return;
      used[key] = 1; units.push(r.u);
      sentences.push({ text: clean(r.u.text), kind: r.u.kind, refs: [{ id: r.u.id, unit: r.u }] });
    });
    if (!sentences.length) return { ok: false, sr: sr };
    return { ok: true, q: q, main: units[0], sentences: sentences, units: units, sr: sr };
  }
  function allUnitsOf(a) {
    var out = [], seen = {};
    a.sentences.forEach(function (s) { s.refs.forEach(function (r) { if (!seen[r.id]) { seen[r.id] = 1; out.push(r.unit); } }); });
    return out;
  }
  function relatedNodeIds(units) {
    var ids = {};
    units.forEach(function (u) {
      (u.topics || []).forEach(function (t) { ids[t] = 1; });
      if (u.qa) (u.qa.asks_about || []).forEach(function (t) { ids[t] = 1; });
      if (u.kind === 'finding' || u.kind === 'problem') ids['wlf-propaganda'] = 1;
      if (u.kind === 'claim') S.links.forEach(function (l) { if (l.from === u.id && (l.type === 'supports' || l.type === 'about')) ids[l.to] = 1; });
      if (u.kind === 'topic') ids[u.id] = 1;
    });
    return Object.keys(ids);
  }

  /* ---------- panel ---------- */
  function kindLabel(u) {
    return { claim: 'Claim with a source', qaclaim: 'Claim from a drafted answer', topic: 'Topic definition', problem: 'The problem, in a person\'s words', finding: 'Finding of the first study', qa: 'Drafted answer', openq: 'Open question', page: 'Page' }[u.kind] || u.kind;
  }
  function sourcesOf(u) {
    var out = [];
    if (u.kind === 'claim') (u.node.sources || []).forEach(function (w) { out.push(workTitle(w)); });
    if (u.kind === 'claim' && !out.length && u.node.source_url) out.push({ title: 'Source link', url: u.node.source_url });
    if (u.kind === 'qaclaim') (u.claim.sources || []).forEach(function (s) { out.push({ title: s.title, url: s.url }); });
    if (u.kind === 'topic' && u.node.source_url) out.push({ title: 'Where the definition comes from', url: u.node.source_url });
    if (u.kind === 'finding' || u.kind === 'problem') out.push({ title: 'The Woman Life Freedom case page on OSOS', url: u.url });
    if (u.kind === 'qa') (u.qa.claims || []).forEach(function (cl) { (cl.sources || []).forEach(function (s) { out.push({ title: s.title, url: s.url }); }); });
    return out;
  }
  function reviewLine(u) {
    if (u.kind === 'qaclaim' || u.kind === 'qa') return 'Written by AI (' + ((u.qa || u.claim).made_by || 'AI') + '); not yet checked by a person.';
    if (u.kind === 'finding' || u.kind === 'problem') return 'Taken from the case page. Made by AI; not yet checked by a person.';
    if (u.kind === 'claim') return 'Kept with its source in the OSOS graph. Review by a person: not recorded in the data.';
    if (u.kind === 'topic') return 'Topic definition in the OSOS graph. Review by a person: not recorded in the data.';
    return '';
  }
  function evidence(u, full) {
    var d = h('div', { class: 'src' });
    var src = sourcesOf(u);
    if (u.kind === 'qaclaim' && u.claim.quote) d.appendChild(h('p', { class: 'small' }, ['The source says: “' + short(u.claim.quote, 220) + '”']));
    if (u.kind === 'claim' && u.node.note) d.appendChild(h('p', { class: 'small', text: u.node.note }));
    if (src.length) {
      var ul = h('ul', { class: 'plain small' });
      src.slice(0, full ? 20 : 4).forEach(function (s) { ul.appendChild(h('li', null, [s.url ? ext(s.url, short(s.title, 140)) : short(s.title, 140)])); });
      d.appendChild(ul);
    } else d.appendChild(h('p', { class: 'small', text: 'No source link is recorded for this one.' }));
    if (u.kind === 'qaclaim') d.appendChild(h('p', { class: 'small muted', text: 'Certainty: ' + (u.claim.certainty || 'not rated') + '.' }));
    d.appendChild(h('p', { class: 'small muted', text: reviewLine(u) }));
    return d;
  }
  function openPanel(u, from) {
    panel.hidden = false; panel.innerHTML = '';
    panel.appendChild(h('button', { class: 'close', onclick: closePanel, text: 'Close' }));
    panel.appendChild(h('p', { class: 'small' }, [h('span', { class: 'kind', text: kindLabel(u) })]));
    panel.appendChild(h('p', { text: clean(u.text) }));
    panel.appendChild(evidence(u, true));
    if (u.kind === 'claim' || u.kind === 'qaclaim') panel.appendChild(h('p', null, [h('a', { href: '#/claim?id=' + encodeURIComponent(u.id), text: 'Open the claim page' })]));
    if (u.url) panel.appendChild(h('p', null, [ext(u.url, 'Open the study')]));
    panel.setAttribute('tabindex', '-1'); panel.focus({ preventScroll: true });
    if (from) from.setAttribute('aria-expanded', 'true');
  }
  function closePanel() { panel.hidden = true; panel.innerHTML = ''; }

  /* ---------- trail ---------- */
  function trail() { return ls('ask.trail', []); }
  function addTrail(q) { var t = trail().filter(function (x) { return x.q !== q; }); t.push({ q: q, v: S.ver, d: new Date().toISOString().slice(0, 10) }); lsSet('ask.trail', t.slice(-30)); }

  /* ---------- screens ---------- */
  function setMain(nodes) { main.innerHTML = ''; [].concat(nodes).forEach(function (n) { if (n) main.appendChild(n); }); closePanel(); window.scrollTo(0, 0); }
  function askBox(val) {
    var inp = h('input', { type: 'text', id: 'q', name: 'q', value: val || '', placeholder: 'Ask in your own words', 'aria-label': 'Your question', autocomplete: 'off', enterkeyhint: 'search' });
    var f = h('form', { class: 'askbox', onsubmit: function (e) { e.preventDefault(); var v = inp.value.trim(); if (v) go('#/a?q=' + encodeURIComponent(v)); } }, [inp, h('button', { type: 'submit', text: 'Ask' })]);
    return f;
  }
  function go(hash) { if (location.hash === hash) route(); else location.hash = hash; }

  function home() {
    var six = ['do-bots-change-what-people-talk-about', 'what-is-propaganda', 'what-is-osos', 'how-did-vtaiwan-work', 'who-pays-for-osos', 'how-is-ai-used'];
    var list = h('ul', { class: 'chips' });
    six.forEach(function (sl) {
      var x = S.byId['qa/' + sl]; if (!x) return;
      list.appendChild(h('li', null, [h('button', { onclick: function () { go('#/a?q=' + encodeURIComponent(x.title)); }, text: x.title })]));
    });
    var wlfBtn = h('a', { class: 'btn primary', href: CASE_URL, text: 'Follow the study in 5 minutes' });
    setMain([
      h('div', { class: 'warn', text: 'Exploration. Anyone can ask; the answer is put together from claims that have a source. No AI writes it.' }),
      h('h1', { text: 'What do you want to know?' }),
      askBox(''),
      h('p', { class: 'muted small' }, ['Try: ', h('a', { href: '#/a?q=' + encodeURIComponent('What did the Woman Life Freedom study find?'), text: '“What did the Woman Life Freedom study find?”' }), ' · ', h('a', { href: '#/new', text: "What's new since my last visit" })]),
      h('h2', { text: 'Questions that already have an answer' }),
      list,
      h('p', { class: 'muted small', text: 'These were written in advance as examples; no reader asked them yet. Answers are AI drafts, not yet checked by a person.' }),
      h('div', { class: 'card' }, [
        h('h2', { text: 'Or follow a study' }),
        h('p', { text: S.case.question }),
        h('p', { class: 'muted small', text: 'The first case on OSOS: the problem, a two-minute video, what was found, what it cost.' }),
        wlfBtn
      ])
    ]);
  }

  var MODES = [['simpler', 'Simpler'], ['detail', 'More detail'], ['know', 'How do we know?'], ['disagree', 'Who disagrees?']];

  function answer(q, mode) {
    if (/\b(what'?s|what is|anything) new\b|\b(changed|new) since\b|last visit/i.test(q)) return go('#/new');
    var a = compose(q);
    if (!a.ok) { addNone(q); return none(q, a.sr); }
    addTrail(q);
    var units = allUnitsOf(a);
    var body = h('div', { class: 'answer', id: 'ans' });
    var back = null;
    if (!mode) mode = 'base';
    if (mode === 'base') renderBase(a, body);
    else if (mode === 'simpler') renderSimpler(a, units, body);
    else if (mode === 'detail') renderDetail(a, units, body);
    else if (mode === 'know') renderKnow(a, body);
    else if (mode === 'disagree') renderDisagree(a, units, body);
    var follow = h('div', { class: 'follow' });
    MODES.forEach(function (m) {
      follow.appendChild(h('button', { class: 'btn', 'aria-pressed': mode === m[0] ? 'true' : 'false', onclick: function () { lsSet('osos.explain', mode === m[0] ? 'base' : m[0]); go('#/a?q=' + encodeURIComponent(q) + (mode === m[0] ? '' : '&m=' + m[0])); }, text: m[1] }));
    });
    var n = units.length;
    var qaCount = a.main.kind === 'qa' ? a.main.claims && Object.keys(a.main.claims).length : n;
    setMain([
      h('p', { class: 'muted small' }, [h('a', { href: '#/', text: '← New question' })]),
      h('h1', { text: q }),
      body, follow,
      h('p', { class: 'prov' }, ['Put together by word matching from ' + (a.main.kind === 'qa' ? a.sentences.length + ' sentences of a drafted answer and its ' + qaCount + ' claims' : n + ' claim' + (n === 1 ? '' : 's') + ' and definition' + (n === 1 ? '' : 's')) + '. No AI wrote this. Cost: €0.00. Not yet checked by a person.']),
      h('div', { class: 'warn', text: 'Prototype: answers come from claims with a source, not an AI. If this is not what you meant, ask again with other words.' }),
      askBox('')
    ]);
    var f = document.getElementById('q'); if (f) f.placeholder = 'Ask something else';
  }

  function renderBase(a, body) {
    a.sentences.forEach(function (s) {
      var p = h('p', null, [s.kind ? h('span', { class: 'kind', text: { claim: 'claim', topic: 'definition', finding: 'finding', problem: 'problem' }[s.kind] || '' }) : null, s.text]);
      s.refs.forEach(function (r, i) {
        var b = h('button', { class: 'mark', 'aria-label': 'Source of this sentence' + (s.refs.length > 1 ? ' ' + (i + 1) : ''), 'aria-expanded': 'false', text: '[' + (a.sentences.indexOf(s) + 1) + (s.refs.length > 1 ? String.fromCharCode(97 + i) : '') + ']' });
        b.addEventListener('click', function () { openPanel(r.unit, b); });
        p.appendChild(b);
      });
      body.appendChild(p);
    });
  }
  function topicDefs(a, units) {
    var ids = relatedNodeIds(units).filter(function (t) { return /^topic\//.test(t) && S.byId[t]; });
    // keep topics whose words also appear in the question, then others
    var qt = toks(a.q);
    ids.sort(function (x, y) { return score(qt, S.byId[y]).s - score(qt, S.byId[x]).s; });
    return ids.slice(0, 3).map(function (t) { return S.byId[t]; });
  }
  function renderSimpler(a, units, body) {
    var defs = topicDefs(a, units);
    if (units.every(function (u) { return u.kind === 'finding' || u.kind === 'problem'; })) {
      body.appendChild(h('p', { text: 'Nothing simpler yet. This is already the plain version the study page uses. Try “More detail” for the fuller wording.' })); return;
    }
    body.appendChild(h('p', { class: 'small muted', text: 'Simpler: what the main words mean, one sentence each.' }));
    if (!defs.length) { body.appendChild(h('p', { text: 'There is no plainer wording for this in the data yet. The first answer is the simplest we have.' })); return; }
    defs.forEach(function (d, i) {
      var p = h('p', null, [h('strong', { text: d.title + ': ' }), clean(d.text)]);
      var b = h('button', { class: 'mark', 'aria-label': 'Source of this definition', 'aria-expanded': 'false', text: '[' + (i + 1) + ']' });
      b.addEventListener('click', function () { openPanel(d, b); });
      p.appendChild(b); body.appendChild(p);
    });
  }
  function renderDetail(a, units, body) {
    var caseUnits = units.filter(function (u) { return u.kind === 'finding' || u.kind === 'problem'; });
    if (caseUnits.length && caseUnits.length === units.length) {
      var part = (S.case.parts || []).filter(function (p) { return p.id === (caseUnits[0].part || 'problem'); })[0];
      body.appendChild(h('p', { class: 'small muted', text: 'More detail: the same part of the study page, in its standard and expert wording.' }));
      [['standard', 'Standard wording'], ['expert', 'Expert wording']].forEach(function (lv) {
        var v = part && part[lv[0]]; if (!v) return;
        var d = h('details', lv[0] === 'standard' ? { open: '' } : null, [h('summary', { text: lv[1] })]);
        if (v.text && part.id === 'problem') d.appendChild(h('p', { text: clean(v.text) }));
        (v.findings || []).forEach(function (f) { d.appendChild(h('p', { text: clean(f) })); });
        if (v.text && part.id !== 'problem' && !(v.findings || []).length) d.appendChild(h('p', { text: clean(v.text) }));
        body.appendChild(d);
      });
      body.appendChild(h('p', null, [ext(CASE_URL, 'Open the study page')]));
      return;
    }
    var ids = relatedNodeIds(units), items = [], seen = {};
    var order = ids.slice();
    // topics asked about first, then other nodes
    order.forEach(function (id) { (S.itemByGraph[id] || []).forEach(function (it) { if (!seen[it.id]) { seen[it.id] = 1; items.push(it); } }); });
    items = items.slice(0, 2);
    body.appendChild(h('p', { class: 'small muted', text: 'More detail: the longer text OSOS already has on this.' }));
    if (!items.length) {
      if (a.main.kind === 'qa') { a.main.qa.full.split(/\n\n+/).forEach(function (p) { body.appendChild(h('p', { text: clean(p.replace(/\[[^\]]*\]/g, '')) })); }); return; }
      body.appendChild(h('p', { text: 'There is no longer text for this in the data yet. Try “How do we know?” to see the source.' })); return;
    }
    items.forEach(function (it) {
      body.appendChild(h('h2', { text: it.title }));
      clean(it.paragraph || '').length && String(it.paragraph).split(/\n\n+/).forEach(function (p) { body.appendChild(h('p', { text: clean(p) })); });
      (it.sections || []).slice(0, 4).forEach(function (sec, i) {
        var d = h('details', i === 0 ? { open: '' } : null, [h('summary', { text: sec.heading })]);
        String(sec.text || '').split(/\n\n+/).slice(0, 4).forEach(function (p) { if (!/^#+\s/.test(p)) d.appendChild(h('p', { text: clean(p) })); });
        body.appendChild(d);
      });
      body.appendChild(h('p', { class: 'small muted', text: (it.ai_note || '') }));
      if (it.site_url) body.appendChild(h('p', null, [ext(it.site_url, 'Read the whole page')]));
    });
  }
  function renderKnow(a, body) {
    body.appendChild(h('p', { class: 'small muted', text: 'How do we know? Each sentence with where it comes from.' }));
    a.sentences.forEach(function (s, i) {
      body.appendChild(h('p', null, [h('strong', { text: (i + 1) + '. ' }), short(s.text, 220)]));
      s.refs.forEach(function (r) { body.appendChild(evidence(r.unit, false)); });
    });
  }
  function opposing(u) {
    var out = [];
    if (u.kind === 'claim') S.links.forEach(function (l) {
      if (l.type !== 'contradicts') return;
      var o = l.from === u.id ? l.to : (l.to === u.id ? l.from : null);
      if (o && S.byId[o] && !out.some(function (x) { return x.id === o; })) out.push({ id: o, text: S.byId[o].text, unit: S.byId[o] });
    });
    if (u.kind === 'qaclaim') (u.claim.counter_claims || []).forEach(function (cc) { out.push({ id: cc.id, text: cc.statement, reply: cc.reply, status: cc.status, src: cc.source_url, srcTitle: cc.source_title }); });
    return out;
  }
  function renderDisagree(a, units, body) {
    body.appendChild(h('p', { class: 'small muted', text: 'Who disagrees? Claims in the data that say something different.' }));
    var any = false;
    units.forEach(function (u) {
      opposing(u).forEach(function (o) {
        any = true;
        body.appendChild(h('div', { class: 'src' }, [
          h('p', { class: 'small muted', text: 'Against: ' + short(u.text, 110) }),
          h('p', { text: clean(o.text) }),
          o.reply ? h('p', { class: 'small', text: 'Reply in the draft (' + (o.status || '') + '): ' + o.reply }) : null,
          o.src ? h('p', { class: 'small' }, [ext(o.src, short(o.srcTitle || 'Source', 100))]) : null,
          o.unit ? h('p', { class: 'small' }, [h('a', { href: '#/claim?id=' + encodeURIComponent(o.id), text: 'Open that claim' })]) : null
        ]));
      });
    });
    if (!any) {
      body.appendChild(h('p', { text: 'No claim in the data disagrees with these. That does not mean everyone agrees; it means nobody has recorded an objection yet.' }));
      body.appendChild(h('p', { class: 'small' }, ['If you disagree, open the source mark under the answer and use “Open the claim page”, then “This is wrong”.']));
    }
  }

  /* ---------- screen 4: nobody has answered this yet ---------- */
  function addNone() { /* nothing stored for unanswered questions except the me-too count, set on tap */ }
  function none(q, sr) {
    var near = sr.res.filter(function (r) { return r.u.kind !== 'page' && r.cov > 0.34; }).slice(0, 3);
    var open = sr.res.filter(function (r) { return r.u.kind === 'openq' && r.cov > 0.34; }).slice(0, 2);
    var mt = ls('ask.metoo', {}), key = q.toLowerCase().trim();
    var count = mt[key] || 0;
    var meBtn = h('button', { class: 'btn', id: 'metoo' });
    function lab() { meBtn.textContent = 'Me too · ' + (count ? count : 'be the first'); meBtn.setAttribute('aria-pressed', mt[key] ? 'true' : 'false'); }
    lab();
    meBtn.addEventListener('click', function () { if (!mt[key]) { mt[key] = 1; count = 1; lsSet('ask.metoo', mt); lab(); note.textContent = 'Counted in this browser only. This prototype has no shared counter, so no one else sees it.'; } });
    var note = h('p', { class: 'small muted' });
    var sendNote = h('p', { class: 'small', hidden: '' });
    var asked = h('button', { class: 'btn', text: 'Ask the people working on this', onclick: function () { sendNote.hidden = false; sendNote.textContent = 'Prototype: nothing is sent from this page. In the real thing your question would go to the people working on this, and you would see their answer here.'; } });
    var nearList = h('ul', { class: 'chips' });
    near.forEach(function (r) {
      nearList.appendChild(h('li', null, [h('button', { onclick: function () { if (r.u.kind === 'claim' || r.u.kind === 'qaclaim') go('#/claim?id=' + encodeURIComponent(r.u.id)); else if (r.u.kind === 'qa') go('#/a?q=' + encodeURIComponent(r.u.title)); else openPanel(r.u); }, text: short(r.u.title + ': ' + r.u.text, 150) })]));
    });
    var oq = open.map(function (r) { return h('p', null, [h('span', { class: 'kind', text: 'already an open question' }), r.u.node.display_id + ' ' + r.u.title.replace(/[?.]+$/, '') + ' ', ext(r.u.node.url, 'See it')]); });
    setMain([
      h('p', { class: 'muted small' }, [h('a', { href: '#/', text: '← New question' })]),
      h('h1', { text: 'Nobody has answered this yet' }),
      h('p', { class: 'card' }, ['You asked: “', q, '”']),
      h('p', { text: 'The claims and definitions with a source here do not answer that. Rather than guess, this page stops.' }),
      h('div', { class: 'row' }, [meBtn, asked]), note, sendNote,
      h('h2', { text: 'The nearest things OSOS does know' }),
      near.length ? nearList : h('p', { class: 'muted', text: 'Nothing close. The data holds 53 claims, mostly about Taiwan, the platform and propaganda.' }),
      oq.length ? h('div', null, oq) : null,
      h('h2', { text: 'Where a question like this goes' }),
      h('ol', { class: 'stages' }, [h('li', { class: 'on', text: 'Open question (you are here)' }), h('li', { text: 'Problem' }), h('li', { text: 'Proposal' })]),
      h('p', { class: 'small muted', text: 'In the real thing an unanswered question is kept as an open question, others can join it, and when enough people share it, it becomes a problem and then a research proposal. Here nothing is saved on a server.' }),
      askBox('')
    ]);
    document.getElementById('q').placeholder = 'Try other words';
  }

  /* ---------- trail ---------- */
  function b64(o) { return btoa(unescape(encodeURIComponent(JSON.stringify(o)))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, ''); }
  function unb64(s) { s = s.replace(/-/g, '+').replace(/_/g, '/'); while (s.length % 4) s += '='; return JSON.parse(decodeURIComponent(escape(atob(s)))); }
  function trailScreen(shared) {
    var t = shared ? shared.q.map(function (q) { return { q: q }; }) : trail();
    var list = h('ul', { class: 'chips' });
    t.slice().reverse().forEach(function (x) { list.appendChild(h('li', null, [h('button', { onclick: function () { go('#/a?q=' + encodeURIComponent(x.q)); }, text: x.q })])); });
    var out = [h('h1', { text: shared ? 'A trail shared with you' : 'Your trail' })];
    if (shared) {
      out.push(h('p', { text: shared.q.length + ' question' + (shared.q.length === 1 ? '' : 's') + '.' }));
      if (shared.v && S.ver && shared.v !== S.ver) out.push(h('div', { class: 'warn', text: 'The data has changed since this link was made (version ' + shared.v + ', now ' + S.ver + '). The answers are put together again and may differ. This prototype does not keep old versions.' }));
      else out.push(h('p', { class: 'small muted', text: 'Same data version (' + shared.v + ') as when the link was made.' }));
    } else out.push(h('p', { class: 'small muted', text: 'The questions of your visits, kept in this browser only. No account.' }));
    out.push(t.length ? list : h('p', { class: 'muted', text: 'Empty so far. Ask a question and it appears here.' }));
    if (!shared && t.length) {
      var linkBox = h('input', { type: 'text', readonly: '', 'aria-label': 'Link to this trail', hidden: '', style: 'width:100%;padding:10px;font:inherit;border:1px solid #d9d6cc;border-radius:6px' });
      out.push(h('div', { class: 'row' }, [
        h('button', { class: 'btn primary', text: 'Share this trail', onclick: function () {
          var u = location.origin + location.pathname + '#/t?d=' + b64({ v: S.ver, q: t.map(function (x) { return x.q; }) });
          linkBox.value = u; linkBox.hidden = false; linkBox.select();
          if (navigator.clipboard) navigator.clipboard.writeText(u).catch(function () {});
        } }),
        h('button', { class: 'btn', text: 'Clear my trail', onclick: function () { lsSet('ask.trail', []); route(); } })
      ]), linkBox);
    }
    if (shared) out.push(h('p', null, [h('button', { class: 'btn', text: 'Add these to my trail', onclick: function () { shared.q.forEach(addTrail); go('#/trail'); } })]));
    setMain(out);
  }

  /* ---------- claim page ---------- */
  function claimScreen(id) {
    var u = S.byId[id];
    if (!u) return setMain([h('h1', { text: 'Claim not found' }), h('p', null, [h('a', { href: '#/', text: 'Back to the box' })])]);
    var text = clean(u.text);
    var sup = [], con = [];
    if (u.kind === 'claim') S.links.forEach(function (l) {
      if (l.from === u.id && l.type === 'supports') sup.push(l.to);
      if (l.type === 'contradicts' && (l.from === u.id || l.to === u.id)) con.push(l.from === u.id ? l.to : l.from);
    });
    var used = [];
    S.qa.forEach(function (qu) {
      var hit = qu.qa.asks_about && qu.qa.asks_about.indexOf(u.id) >= 0;
      if (u.kind === 'qaclaim' && u.qa.slug === qu.qa.slug) hit = true;
      if (hit) used.push(qu);
    });
    trail().forEach(function (x) { var a = compose(x.q); if (a.ok && allUnitsOf(a).some(function (y) { return y.id === u.id; }) && !used.some(function (z) { return z.title === x.q; })) used.push({ title: x.q, trailOnly: true }); });
    function nodeLine(i) { var n = S.nodes[i]; return n ? (S.byId[i] && S.byId[i].kind === 'claim' ? h('a', { href: '#/claim?id=' + encodeURIComponent(i), text: n.title }) : (n.url ? ext(n.url, n.title) : n.title)) : i; }
    var hist = u.kind === 'qaclaim' ? (u.qa.history || []).map(function (e) { return h('li', { text: e.date + ': ' + e.event + ' by ' + e.by }); }) : [];
    var wrong = h('textarea', { rows: '3', 'aria-label': 'What is wrong with this claim' });
    var wnote = h('p', { class: 'small muted' });
    var ccs = u.kind === 'qaclaim' ? (u.claim.counter_claims || []) : [];
    setMain([
      h('p', { class: 'muted small' }, [h('a', { href: 'javascript:history.back()', text: '← Back' })]),
      h('p', { class: 'small' }, [h('span', { class: 'kind', text: kindLabel(u) })]),
      h('h1', { text: text }),
      h('h2', { text: 'Sources' }), evidence(u, true),
      h('h2', { text: 'Who checked it' }), h('p', { text: reviewLine(u) }),
      u.kind === 'qaclaim' ? h('p', { class: 'small muted', text: 'Certainty: ' + (u.claim.certainty || 'not rated') + '.' }) : null,
      h('h2', { text: 'What it supports and contradicts' }),
      sup.length ? h('ul', { class: 'plain' }, sup.map(function (i) { return h('li', null, ['Supports ', nodeLine(i)]); })) : null,
      con.length ? h('ul', { class: 'plain' }, con.map(function (i) { return h('li', null, ['Contradicts ', nodeLine(i)]); })) : null,
      ccs.length ? h('ul', { class: 'plain' }, ccs.map(function (c) { return h('li', null, ['Counter-claim: ' + short(c.statement, 200) + ' (' + c.status + ')']); })) : null,
      (!sup.length && !con.length && !ccs.length) ? h('p', { class: 'muted', text: 'Nothing recorded in the data.' }) : null,
      h('h2', { text: 'Answers that use it' }),
      used.length ? h('ul', { class: 'plain' }, used.map(function (z) { return h('li', null, [h('a', { href: '#/a?q=' + encodeURIComponent(z.title), text: z.title })]); })) : h('p', { class: 'muted', text: 'None yet.' }),
      h('h2', { text: 'History' }),
      hist.length ? h('ul', { class: 'plain' }, hist) : h('p', { class: 'muted', text: 'No history recorded for this claim. The data was built ' + S.gen.slice(0, 10) + ' (version ' + S.ver + ').' }),
      u.qa && u.qa.history_url ? h('p', { class: 'small' }, [ext(u.qa.history_url, 'Full history of the draft')]) : null,
      h('h2', { text: 'This is wrong' }),
      wrong,
      h('p', null, [h('button', { class: 'btn', text: 'Save my note', onclick: function () { var n = ls('ask.wrong', {}); n[u.id] = wrong.value; lsSet('ask.wrong', n); wnote.textContent = 'Saved in this browser only. This prototype sends nothing; on OSOS the author would read it before it is shown.'; } })]), wnote
    ]);
  }

  /* ---------- what's new ---------- */
  function newScreen() {
    var last = ls('ask.last', null), today = new Date().toISOString().slice(0, 10);
    var items = S.items.filter(function (i) { return i.changed; }).sort(function (a, b) { return a.changed < b.changed ? 1 : -1; });
    var fresh = last ? items.filter(function (i) { return i.changed > last; }) : items.slice(0, 5);
    var out = [h('h1', { text: "What's new" })];
    out.push(h('p', { class: 'muted small', text: last ? 'Pages changed after your last visit here (' + last + '). The date is kept in this browser.' : 'This is your first visit, so these are the five pages changed most recently. The date of this visit is now kept in this browser.' }));
    if (!fresh.length) out.push(h('p', { text: 'Nothing has changed since ' + last + '.' }));
    else fresh.forEach(function (i) {
      out.push(h('div', { class: 'card' }, [h('p', { class: 'small muted', text: 'Changed ' + i.changed }), h('h2', { text: i.title }), h('p', { text: clean(i.sentence) }), i.site_url ? h('p', null, [ext(i.site_url, 'Open')]) : null]));
    });
    out.push(h('p', { class: 'small muted', text: 'Ask lists changed pages by date only. It cannot say what changed in them; that is where this concept is weakest.' }));
    setMain(out);
    lsSet('ask.last', today);
  }

  /* ---------- router ---------- */
  function route() {
    if (!S.ready) return;
    var hs = location.hash || '#/', i = hs.indexOf('?'), path = i < 0 ? hs : hs.slice(0, i), p = new URLSearchParams(i < 0 ? '' : hs.slice(i + 1));
    var tl = document.getElementById('trail-link'); tl.textContent = 'My trail' + (trail().length ? ' (' + trail().length + ')' : '');
    if (path === '#/a' && p.get('q')) return answer(p.get('q'), p.get('m'));
    if (path === '#/trail') return trailScreen();
    if (path === '#/t') { try { return trailScreen(unb64(p.get('d'))); } catch (e) { return trailScreen(); } }
    if (path === '#/claim') return claimScreen(p.get('id'));
    if (path === '#/new') return newScreen();
    home();
  }
  window.addEventListener('hashchange', route);

  Promise.all([getJSON(BASE + '/api/graph.json'), getJSON(BASE + '/api/qa.json'), getJSON(BASE + '/en/_app/content.json')]).then(function (r) {
    build(r[0], r[1], r[2]); S.ready = true; window.__ask = { S: S, compose: compose, search: search }; route();
  }).catch(function (e) {
    main.innerHTML = ''; main.appendChild(h('p', { class: 'warn', text: 'Could not load the data (' + e.message + '). Reload to try again.' }));
  });
})();
