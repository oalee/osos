/* Concept A, Notebook: prototype. Reads /api/records.json, /api/finances.json, /en/_app/content.json. Nothing is invented. */
(function () {
  'use strict';
  var $main = document.getElementById('main'), $scrim = document.getElementById('scrim');
  var D = null, state = { filter: 'All', say: {} };

  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function plain(s) { return String(s || '').replace(/\[([^\]]*)\]\([^)]*\)/g, '$1'); }
  function sentences(s, n) { var p = String(s || '').trim().split(/(?<=[.!?])\s+(?=[A-Z"'(])/); return p.slice(0, n).join(' '); }
  function shortSubject(s) { s = String(s || ''); var i = s.indexOf(';'); if (i > 0) s = s.slice(0, i); return s.length > 150 ? s.slice(0, 147).replace(/\s+\S*$/, '') + '…' : s; }
  var MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  function fd(d) { var m = /^(\d{4})-(\d\d)-(\d\d)/.exec(d || ''); return m ? (+m[3]) + ' ' + MON[+m[2] - 1] : 'no date'; }
  function weekStart(d) { var t = new Date(d.slice(0, 10) + 'T00:00:00Z'), wd = (t.getUTCDay() + 6) % 7; t.setUTCDate(t.getUTCDate() - wd); return t.toISOString().slice(0, 10); }
  function addDays(d, n) { var t = new Date(d + 'T00:00:00Z'); t.setUTCDate(t.getUTCDate() + n); return t.toISOString().slice(0, 10); }
  function eur(n) { return '€' + Number(n).toLocaleString('en', { minimumFractionDigits: 2, maximumFractionDigits: 2 }); }
  function whoOf(text) {
    var out = [], t = String(text || ''), m = t.match(/claude-[a-z0-9]+(?:-[a-z0-9]+)*/g) || [];
    if (/\bthe author\b/i.test(t)) out.push({ person: 'the author' });
    m.filter(function (x, i) { return m.indexOf(x) === i; }).forEach(function (x) { out.push({ ai: x }); });
    return out;
  }

  /* ---------- since last visit (kept in this browser, no account) ---------- */
  var prev = sessionStorage.getItem('nb-prev');
  if (prev === null) { prev = localStorage.getItem('nb-last') || ''; sessionStorage.setItem('nb-prev', prev); }
  localStorage.setItem('nb-last', new Date().toISOString());
  function isNew(e) { return !e.local && !!prev && e.date > prev.slice(0, 10); }

  /* ---------- build the model ---------- */
  function build(rec, fin, con) {
    var items = {}; con.items.forEach(function (i) { items[i.id] = i; });
    var cs = con.case, projects = [];
    var finBy = {}; fin.projects.forEach(function (p) { finBy[p.slug] = p; });
    var allCommits = {};
    con.items.forEach(function (it) { (it.commits || []).forEach(function (c) { var m = /\/git\/([^/]+\/[^/]+)\/commit\//.exec(c.url); c.repo = m ? m[1] : ''; allCommits[c.hash] = c; }); });
    var recById = {};
    rec.records.forEach(function (r) { recById[r.display_id] = r; recById[r.id] = r; });
    rec.explorations.forEach(function (r) { recById[r.display_id] = r; recById[r.id] = r; });

    function mkProject(slug, title, sentence, repo, question) {
      var P = { slug: slug, title: title, sentence: sentence, question: question, entries: [], fin: finBy[slug] };
      var E = P.entries;
      rec.explorations.filter(function (x) { return x.scope === slug && x.audience !== 'technical'; }).forEach(function (x) {
        var d = (x.decided || x.started || '').slice(0, 10);
        E.push({ id: 'e-' + x.display_id, kind: x.outcome === 'dropped' ? 'Dropped' : 'Tried', date: d, t: (x.decided || x.started || ''), title: x.title,
          text: sentences(x.summary, 2), who: whoOf(x.decided_by), raw: x, type: 'exploration' });
      });
      rec.records.filter(function (x) { return x.scope === slug && x.audience !== 'technical'; }).forEach(function (x) {
        if (x.kind === 'decision') E.push({ id: 'r-' + x.display_id, kind: 'Decided', date: x.date, t: x.date, title: x.title, text: sentences(x.summary, 2),
          who: whoOf(x.fields && x.fields['How it was decided']), raw: x, type: 'decision' });
        else if (x.kind === 'problem') E.push({ id: 'r-' + x.display_id.replace('/', '-'), kind: 'Raised', date: x.date, t: x.date, title: x.title, text: sentences(x.summary, 2),
          who: whoOf((x.fields || {})['What happened']).filter(function (w) { return w.person; }), raw: x, type: 'problem' });
      });
      rec.proposals.filter(function (x) { return x.scope === slug; }).forEach(function (x) {
        var key = x.id.replace('proposal/', ''), it = items[key];
        P.proposals = (P.proposals || []).concat([x]);
        if (!it) return;
        E.push({ id: 'p-' + key, kind: 'Proposed', date: it.changed, t: it.changed, title: x.title, text: sentences(x.summary, 2), who: whoOf(it.ai_note), cost: x.cost, raw: x, item: it, type: 'proposal' });
      });
      if (slug === cs.project) {
        var w = cs.parts.filter(function (p) { return p.findings; })[0];
        P.findings = (w ? w.findings : []).map(plain);
      }
      var byDay = {};
      Object.keys(allCommits).forEach(function (h) { var c = allCommits[h]; if (c.repo === repo) (byDay[c.date] = byDay[c.date] || []).push(c); });
      Object.keys(byDay).forEach(function (d) {
        var cs2 = byDay[d];
        E.push({ id: 'c-' + d, kind: 'Changed', date: d, t: d + 'T00', title: cs2.length + (cs2.length === 1 ? ' change' : ' changes') + ' saved to the project files', text: 'Latest: ' + shortSubject(cs2[0].subject).replace(/\.$/, '') + '. Each is a saved step in the project\'s Git history.',
          who: [], raw: { commits: cs2 }, type: 'commits' });
      });
      return P;
    }
    var wlf = mkProject('wlf-propaganda', items['wlf-propaganda'].title, items['wlf-propaganda'].sentence, 'osos/wlf-propaganda', cs.question);
    var osos = mkProject('osos', items.osos.title, items.osos.sentence, 'osos/osos', null);
    projects = [wlf, osos];
    projects.forEach(function (P) {
      P.entries.sort(function (a, b) { return a.t < b.t ? 1 : a.t > b.t ? -1 : 0; });
      var openProblem = rec.records.filter(function (x) { return x.scope === P.slug && x.kind === 'problem' && x.status === 'open'; })[0];
      var openQ = rec.records.filter(function (x) { return x.scope === P.slug && x.kind === 'question' && x.status === 'open' && x.audience !== 'technical'; }).length;
      P.open = openProblem ? openProblem.title : (openQ ? openQ + ' open questions, none answered yet' : 'none recorded');
      var pp = (P.proposals || []);
      var nx = pp.filter(function (x) { return /^proposal\//.test(x.part_of || ''); })[0] || pp[0];
      P.next = nx ? nx.title + ' (a proposal, not started)' : 'none recorded';
      P.cost = P.fin ? P.fin.total : null;
    });
    return { projects: projects, rec: rec, fin: fin, con: con, items: items, recById: recById, case: cs };
  }

  /* ---------- views ---------- */
  function kindTag(k) { return '<span class="kind k-' + k + '">' + k + '</span>'; }
  function whoHtml(w) { return w.length ? w.map(function (x) { return x.ai ? '<span><span class="ai">AI</span>' + esc(x.ai) + '</span>' : '<span>' + esc(x.person) + '</span>'; }).join(' ') : '<span>who: not recorded</span>'; }
  function saidFor(slug) { try { return JSON.parse(localStorage.getItem('nb-said') || '[]').filter(function (s) { return s.project === slug; }); } catch (e) { return []; } }
  function entriesOf(P) {
    var said = saidFor(P.slug).map(function (s, i) { return { id: 's-' + s.at, kind: 'Said', date: s.at.slice(0, 10), t: s.at, title: '', text: s.text, who: [{ person: 'you, in this browser' }], type: 'said', local: true }; });
    return said.concat(P.entries);
  }

  function home() {
    var h = '<h1>What moved</h1>';
    var tot = 0, nb = 0;
    D.projects.forEach(function (P) { var n = entriesOf(P).filter(isNew).length; tot += n; if (n) nb++; });
    if (prev) h += '<p class="since"><b>Since your last visit (' + esc(fd(prev)) + '):</b> ' + (tot ? tot + ' new entries in ' + nb + (nb === 1 ? ' notebook' : ' notebooks') + '.' : 'nothing new.') + '</p>';
    else h += '<p class="since plain">First visit. Next time this line says what is new.</p>';
    D.projects.forEach(function (P) {
      var E = entriesOf(P), n = E.filter(isNew).length;
      h += '<section class="block"><h2><a href="#/q/' + P.slug + '">' + esc(P.question || P.title) + '</a></h2>';
      if (!P.question) h += '<p class="lede">' + esc(P.sentence) + '</p>';
      h += statusHtml(P);
      if (P.findings) h += '<p class="fh"><b>What the study found</b> <span class="note">(summarized by AI, from the story)</span></p><ul class="found">' + P.findings.map(function (f) { return '<li>' + esc(f) + '</li>'; }).join('') + '</ul>';
      h += '<ul class="minis">';
      E.slice(0, 3).forEach(function (e) { h += '<li><a href="#/q/' + P.slug + '/' + e.id + '"><span class="d">' + fd(e.date) + '</span><span class="t">' + kindTag(e.kind) + ' ' + esc(e.title || e.text) + (isNew(e) ? '<span class="tag-new">New</span>' : '') + '</span></a></li>'; });
      h += '</ul><a class="openlink" href="#/q/' + P.slug + '">Open the notebook' + (n ? ' · ' + n + ' new' : '') + ' (' + E.length + ' entries) ›</a></section>';
    });
    h += '<p class="note">Each notebook is built from the site\'s own records: explorations, decisions, proposals, the study\'s findings, and saved changes. Entries about technical engineering are left out.</p>';
    $main.innerHTML = h;
  }
  function statusHtml(P) {
    var c = P.cost;
    return '<ul class="status"><li><b>Open problem:</b> ' + esc(P.open) + '</li><li><b>Next step:</b> ' + esc(P.next) + '</li><li><b>Cost so far:</b> ' + (c ? eur(c.amount) + ' (estimate, ' + c.hours + ' hours' + (c.unknown ? '; ' + c.unknown + ' cost not given yet' : '') + ')' : 'not recorded') + '</li></ul>';
  }

  function storyHtml() {
    var cs = D.case, w = cs.parts.filter(function (p) { return p.findings; })[0], pr = cs.parts[0];
    var h = '<section class="story"><h2>Story so far <small>· 5 min · made by ' + esc(cs.made_by) + '; not checked by a person</small></h2>';
    h += '<p>' + esc(sentences(plain(pr.text).replace(/^"[^"]*"\s*/, ''), 3)) + '</p><p><b>What the study found</b></p><ul>';
    w.findings.forEach(function (f) { h += '<li>' + esc(plain(f)) + '</li>'; });
    h += '</ul><p class="note">Findings of the study, not of an AI. Summarized by ' + esc(cs.made_by) + '; reviewed by ' + esc(cs.reviewed_by) + '. The numbers point to paragraphs of the paper.</p><details><summary>Read the whole story (' + cs.parts.length + ' parts)</summary>';
    cs.parts.forEach(function (p) { h += '<div class="part"><h3>' + esc(p.title) + '</h3><p>' + esc(plain(p.text)) + '</p></div>'; });
    h += '</details></section>';
    return h;
  }

  function marginCard(P) {
    var f = P.fin; if (!f) return '';
    var h = '<div class="margin"><p>Running total, ' + esc(P.title) + '</p><p><b class="big">' + eur(f.total.amount) + '</b></p><p>' + f.total.hours + ' hours counted from Git, valued at the author\'s rate. An estimate; nobody was paid this.</p>';
    var known = entriesOf(P).filter(function (e) { return e.cost; }).length;
    h += '<p><a href="#/margin">Every cost, who paid, and what is not counted ›</a></p></div>';
    return h;
  }

  function notebook(slug, eid) {
    var P = D.projects.filter(function (p) { return p.slug === slug; })[0];
    if (!P) { $main.innerHTML = '<p>No such notebook. <a href="#/">Back</a></p>'; return; }
    var E = entriesOf(P), n = E.filter(isNew).length;
    var h = '<p><a class="openlink" href="#/">‹ What moved</a></p><h1>' + esc(P.question || P.title) + '</h1>';
    if (!P.question) h += '<p class="lede">' + esc(P.sentence) + '</p>';
    h += statusHtml(P);
    if (prev) h += '<p class="since">' + (n ? n + ' new since your last visit (' + esc(fd(prev)) + ').' : 'Nothing new since your last visit (' + esc(fd(prev)) + ').') + '</p>';
    h += '<div class="layout"><div class="mainc">';
    if (slug === D.case.project) h += storyHtml();
    // say
    h += '<div class="tools"><button class="btn" type="button" id="say-open">Say something or raise a problem</button></div><div id="say-box"></div>';
    var kinds = ['All'].concat(['Found', 'Raised', 'Proposed', 'Decided', 'Tried', 'Dropped', 'Changed', 'Said'].filter(function (k) { return E.some(function (e) { return e.kind === k; }); }));
    if (kinds.indexOf(state.filter) < 0) state.filter = 'All';
    h += '<div class="tools" role="group" aria-label="Show only">';
    kinds.forEach(function (k) { var c = k === 'All' ? E.length : E.filter(function (e) { return e.kind === k; }).length; h += '<button type="button" class="chip" data-k="' + k + '" aria-pressed="' + (state.filter === k) + '">' + k + ' ' + c + '</button>'; });
    h += '</div>';
    var list = E.filter(function (e) { return state.filter === 'All' || e.kind === state.filter; });
    h += listHtml(list, P, eid) + '</div>';
    h += '<aside class="side" id="side">' + marginCard(P) + '<div id="panel"></div></aside></div>';
    $main.innerHTML = h;
    document.querySelectorAll('.chip').forEach(function (b) { b.onclick = function () { state.filter = b.dataset.k; notebook(slug, null); history.replaceState(null, '', '#/q/' + slug); }; });
    document.getElementById('say-open').onclick = function () { sayBox(P, null); };
    if (eid) panel(P, eid); else closeScrim();
  }
  function listHtml(list, P, eid) {
    if (!list.length) return '<p class="quiet">Nothing here yet.</p>';
    var weeks = {}, order = [];
    list.forEach(function (e) { var w = weekStart(e.date); if (!weeks[w]) { weeks[w] = []; order.push(w); } weeks[w].push(e); });
    var h = '', i, w, lastW = null;
    order.sort().reverse();
    var today = weekStart(new Date().toISOString().slice(0, 10));
    for (i = 0; i < order.length; i++) {
      w = order[i];
      if (i === 0 && today > w && state.filter === 'All') {
        for (var q = today; q > w; q = addDays(q, -7)) h += '<h3 class="week">Week of ' + fd(q) + '</h3><p class="quiet">Quiet week: nothing was recorded.</p>';
      }
      if (lastW) for (var q2 = addDays(lastW, -7); q2 > w; q2 = addDays(q2, -7)) h += '<h3 class="week">Week of ' + fd(q2) + '</h3><p class="quiet">Quiet week: nothing was recorded.</p>';
      h += '<h3 class="week">Week of ' + fd(w) + '</h3><ul class="entries">';
      weeks[w].forEach(function (e) {
        h += '<li class="entry" data-open="' + (e.id === eid) + '"><button type="button" data-e="' + e.id + '"><span class="erow">' + kindTag(e.kind) + '<span>' + fd(e.date) + '</span>' + (isNew(e) ? '<span class="tag-new">New</span>' : '') + '</span>' +
          (e.title ? '<span class="etitle">' + esc(e.title) + '</span>' : '') + '<span class="etext">' + esc(e.text) + '</span><span class="meta">' + whoHtml(e.who) + (e.cost ? '<span>cost: ' + esc(e.cost.length > 70 ? e.cost.slice(0, 68) + '…' : e.cost) + '</span>' : '') + '</span></button></li>';
      });
      h += '</ul>'; lastW = w;
    }
    return h;
  }

  function linkRef(P, id) {
    var r = D.recById[id]; if (!r) return esc(id);
    var disp = r.display_id || id, e = entriesOf(P).filter(function (x) { return x.id === (r.kind === 'exploration' ? 'e-' : 'r-') + disp; })[0];
    var t = esc(disp + ': ' + r.title);
    return e ? '<a href="#/q/' + P.slug + '/' + e.id + '">' + t + '</a>' : t + ' <span class="note">(not shown: technical or other notebook)</span>';
  }
  function sect(label, body) { return body ? '<h3>' + label + '</h3><p>' + esc(body) + '</p>' : ''; }
  function commitsHtml(cs) { return cs && cs.length ? '<h3>Commits</h3><ul>' + cs.map(function (c) { return '<li><a href="' + esc(c.url) + '">' + esc(c.sha || c.hash) + '</a>' + (c.subject ? ' ' + esc(shortSubject(c.subject)) : '') + '</li>'; }).join('') + '</ul>' : ''; }

  function panel(P, eid) {
    var e = entriesOf(P).filter(function (x) { return x.id === eid; })[0], el = document.getElementById('panel');
    if (!e) { el.innerHTML = ''; return; }
    var r = e.raw || {}, h = '<div class="panel sheet" role="dialog" aria-label="Entry"><button class="btn ghost pclose" id="pclose" type="button">Close</button>' + kindTag(e.kind) + ' <span class="note">' + fd(e.date) + '</span><h2>' + esc(e.title || e.text.slice(0, 80)) + '</h2>';
    h += '<h3>What changed</h3><p>' + esc(e.text) + '</p><p class="meta">' + whoHtml(e.who) + '</p>';
    var built = [], led = [];
    if (e.type === 'exploration') {
      h += '<div class="ba"><div><h3>Before: the idea</h3><p>' + esc(r.hypothesis) + '</p></div><div><h3>After: what happened</h3><p>' + esc(r.result) + '</p></div></div>';
      h += sect('What was tried', r.tried) + sect('Outcome', r.outcome_note) + sect('Why', r.reason) + sect('Decided by', r.decided_by);
      built = r.tested || []; led = r.led_to || [];
    } else if (e.type === 'decision') {
      var f = r.fields || {};
      h += '<div class="ba"><div><h3>Before: the situation</h3><p>' + esc(f.Context || '') + '</p></div><div><h3>After: the decision</h3><p>' + esc(f.Decision || r.decision) + '</p></div></div>';
      h += sect('What follows', f.Consequences) + sect('How it was decided', f['How it was decided']) + sect('Status', r.status);
      var rel = ((r.summary || '') + ' ' + (f.Context || '') + ' ' + (f.Consequences || '')).match(/\bD-0\d\d\b/g) || [];
      built = rel.filter(function (x, i) { return rel.indexOf(x) === i && x !== r.display_id; });
    } else if (e.type === 'problem') {
      var f2 = r.fields || {};
      h += sect('What happened', f2['What happened']) + sect('Impact', f2.Impact) + sect('Fix', f2.Fix) + sect('Status', r.status);
    } else if (e.type === 'proposal') {
      h += sect('Cost', r.cost) + (/^proposal\//.test(r.part_of || '') ? '<h3>Built on</h3><p><a href="#/q/' + P.slug + '/p-' + r.part_of.replace(/^proposal\//, '') + '">' + esc(r.part_of) + '</a></p>' : '') + '<p><a href="' + esc(r.page_url) + '">Read the proposal on the site</a></p>' + sect('AI note', (e.item || {}).ai_note);
      h += commitsHtml((e.item.commits || []).map(function (c) { return { url: c.url, hash: c.hash, subject: c.subject }; }).slice(0, 5));
    } else if (e.type === 'finding') {
      h += sect('Made by', r.made_by) + sect('Reviewed by', r.reviewed_by) + '<p class="note">From the two-minute video summary in the story. The numbers link to paragraphs of the paper on the site.</p>';
    } else if (e.type === 'commits') {
      h += commitsHtml(r.commits);
    } else if (e.type === 'said') {
      h += '<p class="note">Kept only in this browser. In the real site a person approves a message before it shows (the story says so on its last part).</p>';
    }
    if (e.type === 'decision') { var me = r.display_id; led = []; entriesOf(P).forEach(function (o) { if (o.raw && o.raw.display_id !== me && o.type === 'decision' && new RegExp('\\b' + me + '\\b').test((o.raw.summary || '') + ' ' + ((o.raw.fields || {}).Context || '') + ' ' + ((o.raw.fields || {}).Consequences || ''))) led.push(o.raw.display_id); }); }
    if (built.length) h += '<h3>Built on</h3><ul>' + built.map(function (x) { return '<li>' + linkRef(P, x) + '</li>'; }).join('') + '</ul>';
    if (led.length) h += '<h3>Led to</h3><ul>' + led.map(function (x) { return '<li>' + linkRef(P, x) + '</li>'; }).join('') + '</ul>';
    if (!built.length && !led.length && e.type !== 'proposal' && e.type !== 'commits' && e.type !== 'said') h += '<h3>Built on / led to</h3><p>No links recorded for this entry.</p>';
    if (e.type === 'exploration') h += commitsHtml(r.commits);
    if ((e.type === 'decision' || e.type === 'problem') && r.url) h += '<h3>Source</h3><p><a href="https://ososcience.duckdns.org' + esc(r.url) + '">The record on the site</a></p>';
    if (r.url && e.type === 'exploration') h += '<p><a href="' + esc(r.url) + '">Open on the site</a></p>';
    h += '<h3>Cost of this step</h3><p>' + (e.cost ? esc(e.cost) : 'Not recorded for this step.') + '</p>';
    h += '<div class="say"><button class="btn ghost" id="say-entry" type="button">Say something about this</button><div id="say-box2"></div></div></div>';
    el.innerHTML = h;
    if (matchMedia('(max-width:899px)').matches) { $scrim.hidden = false; $scrim.onclick = function () { location.hash = '#/q/' + P.slug; }; document.body.style.overflow = 'hidden'; el.firstChild.scrollTop = 0; }
    document.getElementById('pclose').onclick = function () { location.hash = '#/q/' + P.slug; };
    document.getElementById('say-entry').onclick = function () { sayBox(P, e, 'say-box2'); };
    document.getElementById('pclose').focus();
    document.querySelectorAll('.entries button').forEach(function () { });
  }
  function closeScrim() { $scrim.hidden = true; document.body.style.overflow = ''; }

  function sayBox(P, e, target) {
    var box = document.getElementById(target || 'say-box');
    box.innerHTML = '<div class="say"><label for="say-t"><b>' + (e ? 'Say something about this entry' : 'Say something, or raise a problem') + '</b></label><textarea id="say-t" maxlength="600"></textarea>' +
      '<p class="note">Prototype: nothing is sent. It is added to this notebook as a "Said" entry that only you can see, in this browser. On the real site a person approves a message before it shows.</p>' +
      '<button class="btn" id="say-go" type="button">Add to the notebook</button></div>';
    var t = document.getElementById('say-t'); t.focus();
    document.getElementById('say-go').onclick = function () {
      var v = t.value.trim(); if (!v) { t.focus(); return; }
      var all = JSON.parse(localStorage.getItem('nb-said') || '[]');
      all.push({ project: P.slug, text: (e ? 'About "' + (e.title || fd(e.date)) + '": ' : '') + v, at: new Date().toISOString() });
      localStorage.setItem('nb-said', JSON.stringify(all));
      state.filter = 'All'; location.hash = '#/q/' + P.slug; route();
    };
  }

  function margin() {
    var f = D.fin, h = '<p><a class="openlink" href="#/">‹ What moved</a></p><h1>Money and time</h1><p class="lede">' + esc(f.note) + '</p>';
    var ex = D.con.extras.filter(function (x) { return x.kind === 'finances'; })[0];
    f.projects.forEach(function (p) {
      h += '<section class="block"><h2>' + esc(p.title) + '</h2><p><b>' + eur(p.total.amount) + '</b> so far; ' + p.total.hours + ' hours (estimate)</p><div class="tw"><table><thead><tr><th>Month</th><th>What</th><th>Amount</th><th>Paid by</th></tr></thead><tbody>';
      p.lines.forEach(function (l) {
        h += '<tr><td>' + esc(l.month) + '</td><td>' + esc(l.item) + (l.estimate ? ' <span class="note">(estimate)</span>' : '') + '<br><span class="note">' + esc(l.source) + '</span></td><td>' + (l.amount == null ? '<b>not given yet</b>' : eur(l.amount)) + '</td><td>' + esc((l.paid_by || []).map(function (x) { return x.payer; }).join(', ')) + '</td></tr>';
      });
      h += '</tbody></table></div>';
      var pr = D.rec.proposals.filter(function (x) { return x.scope === p.slug; });
      if (pr.length) { h += '<h3>Costs of proposals (not spent)</h3><ul>'; pr.forEach(function (x) { h += '<li><b>' + esc(x.title) + ':</b> ' + esc(x.cost) + '</li>'; }); h += '</ul>'; }
      h += '</section>';
    });
    var nc = [];
    f.projects.forEach(function (p) { p.lines.forEach(function (l) { if (l.amount == null) nc.push(p.title + ': ' + l.item + ' (' + l.source + ')'); }); });
    h += '<section class="block"><h2>Not counted</h2><ul>' + nc.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + (ex ? '<li>' + esc(ex.paragraph) + '</li>' : '') + '</ul>';
    h += '<p class="note">Method: ' + esc(f.method) + '</p></section>';
    var un = D.rec.proposals.filter(function (x) { return !D.items[x.id.replace('proposal/', '')]; });
    $main.innerHTML = h;
  }

  function desk() {
    $main.innerHTML = '<p><a class="openlink" href="#/">‹ What moved</a></p><h1>Writing desk</h1><p class="lede">For invited people. A picture of the layout only.</p>' +
      '<div class="mock"><span class="stamp">Not working</span><p><b>Chapter 5</b></p><div class="par"><b>Paragraph 12</b> (yours)<br>Text being written appears here <span class="cursor"></span></div><div class="par other"><b>Paragraph 13</b> (Writer B, a random name; both sides are blind)<br>The other writer\'s cursor shows here.</div><p class="note">When typing pauses, the desk adds an entry to the notebook: "Chapter 5, paragraph 12 rewritten". It links to the existing editor; it is not a new one.</p></div>';
  }

  /* ---------- routing ---------- */
  function route() {
    if (!D) return;
    var h = location.hash.replace(/^#\/?/, ''), p = h.split('/');
    if (!h && !prev && !sessionStorage.getItem('nb-redir')) { sessionStorage.setItem('nb-redir', '1'); location.replace('#/q/' + D.case.project); return; }
    document.body.style.overflow = '';
    if (p[0] === 'q' && p[1]) notebook(p[1], p[2] || null);
    else if (p[0] === 'margin') { closeScrim(); margin(); }
    else if (p[0] === 'desk') { closeScrim(); desk(); }
    else { closeScrim(); home(); }
    if (p[0] !== 'q') window.scrollTo(0, 0);
  }
  document.addEventListener('click', function (ev) {
    var b = ev.target.closest && ev.target.closest('[data-e]');
    if (b) { var s = location.hash.split('/')[2]; location.hash = '#/q/' + s + '/' + b.dataset.e; }
  });
  document.addEventListener('keydown', function (ev) { if (ev.key === 'Escape' && /^#\/q\/[^/]+\/.+/.test(location.hash)) location.hash = '#/q/' + location.hash.split('/')[2]; });
  window.addEventListener('hashchange', route);

  function j(u) { return fetch(u, { cache: 'no-cache' }).then(function (r) { if (!r.ok) throw new Error(u + ' ' + r.status); return r.json(); }); }
  Promise.all([j('/api/records.json'), j('/api/finances.json'), j('/en/_app/content.json')]).then(function (a) { D = build(a[0], a[1], a[2]); route(); })
    .catch(function (e) { $main.innerHTML = '<p>The site\'s data files could not be read (' + esc(e.message) + '). This prototype shows nothing without them.</p>'; });
})();
