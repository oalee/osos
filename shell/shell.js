/* The OSOS site shell (was variant A): read on the left, more opens beside it. Plain JS, no dependencies.
   State is the trail of columns, kept in the address: #/osos/propaganda/propaganda~map */
(function () {
  'use strict';
  var SITE = 'https://ososcience.duckdns.org', GIT = SITE + '/git/osos/osos', APP = '/en/_app/';
  var pending = false, data, items = {}, byGraph = {}, cols = document.getElementById('cols');
  var trail = ['osos'];

  var $ = function (id) { return document.getElementById(id); };
  function el(tag, attrs, kids) {
    var e = document.createElement(tag);
    for (var k in (attrs || {})) {
      if (k === 'text') e.textContent = attrs[k];
      else if (k === 'class') e.className = attrs[k];
      else e.setAttribute(k, attrs[k]);
    }
    (kids || []).forEach(function (c) { e.appendChild(typeof c === 'string' ? document.createTextNode(c) : c); });
    return e;
  }

  /* ---------- routing ---------- */
  function validKey(k) { var p = k.split('~'); return p[0] === 'list' ? (p[1] === 'projects' || p[1] === 'thread') : !!items[p[0]]; }
  function readHash() {
    var h = location.hash.replace(/^#\/?/, '');
    var t = h ? h.split('/').filter(Boolean) : [];
    t = t.filter(validKey);
    return t.length ? t : ['osos'];
  }
  function go(t) {
    pending = true;
    var h = '#/' + t.join('/');
    if (t.length === 1 && t[0] === 'osos') h = '#/';
    if (location.hash === h || (h === '#/' && !location.hash)) { trail = t; render(); return; }
    location.hash = h;                      /* hashchange renders; Back undoes a step */
  }
  function openFrom(i, key) {
    if (trail[i + 1] === key && trail.length === i + 2) return;
    go(trail.slice(0, i + 1).concat(key));
  }
  window.addEventListener('hashchange', function () { trail = readHash(); render(); });
  /* the shared top bar (topbar.js) calls these so a search hit or the logo does not reload the page */
  window.ososShell = { open: function (id) { go(id === 'osos' ? ['osos'] : ['osos', id]); window.scrollTo(0, 0); } };

  function visibleCount() { var w = window.innerWidth; return w >= 1100 ? 3 : w >= 760 ? 2 : 1; }

  /* ---------- text ---------- */
  function renderText(text) {
    var f = document.createDocumentFragment(), lines = text.split('\n'), para = [], list = null, quote = [], rows = [];
    function flush() {
      if (para.length) { f.appendChild(el('p', { text: para.join(' ') })); para = []; }
      if (list) { f.appendChild(list); list = null; }
      if (quote.length) { f.appendChild(el('blockquote', { text: quote.join(' ') })); quote = []; }
      if (rows.length) {
        var tb = el('table', { 'class': 'tbl' });
        rows.forEach(function (r, k) {
          if (/^\|[\s:|-]+\|?$/.test(r)) return;
          var cells = r.replace(/^\||\|$/g, '').split('|'), tr = el('tr');
          cells.forEach(function (c) { tr.appendChild(el(k === 0 ? 'th' : 'td', { text: c.trim() })); });
          tb.appendChild(tr);
        });
        f.appendChild(el('div', { 'class': 'tblwrap' }, [tb])); rows = [];
      }
    }
    lines.forEach(function (l) {
      var h = /^(#{1,6})\s+(.*)$/.exec(l);
      if (h) { flush(); f.appendChild(el(h[1].length <= 2 ? 'h3' : 'h4', { 'class': 'sub', text: h[2] })); }
      else if (/^\s*\|/.test(l)) { if (para.length || list || quote.length) flush(); rows.push(l.trim()); }
      else if (/^(- |\d+\. )/.test(l)) {
        if (para.length || quote.length || rows.length) flush();
        var ord = /^\d/.test(l);
        if (list && (list.tagName === 'OL') !== ord) flush();
        if (!list) list = el(ord ? 'ol' : 'ul', { 'class': 'txt' });
        list.appendChild(el('li', { text: l.replace(/^(- |\d+\. )/, '') }));
      }
      else if (/^> ?/.test(l)) { if (para.length || list || rows.length) flush(); quote.push(l.replace(/^> ?/, '')); }
      else if (!l.trim()) flush();
      else if (/^(Figure \(|Table: |Formula: )/.test(l)) { flush(); f.appendChild(el('p', { 'class': 'ainote', text: l.trim() })); }
      else { if (list || quote.length || rows.length) flush(); para.push(l.trim()); }
    });
    flush();
    return f;
  }
  function videoBox(v) {
    var vid = el('video', { controls: 'controls', preload: 'metadata', playsinline: 'playsinline', poster: v.poster, 'aria-label': v.title });
    vid.appendChild(el('source', { src: v.src, type: 'video/mp4' }));
    vid.appendChild(el('track', { kind: 'captions', src: v.vtt, srclang: 'en', label: 'English', 'default': 'default' }));
    return el('div', { 'class': 'video' }, [vid, el('p', { 'class': 'vcap', text: v.title }),
      el('details', {}, [el('summary', { text: 'Read the transcript' }), renderText(v.transcript)])]);
  }
  function finBox(f) {
    var rows = [['Cost of this project on OSOS so far (author time + AI), not the cost of the original study', f.total_amount.toFixed(2) + ' ' + f.currency + ' (' + f.total_hours.toFixed(1) + ' hours)']];
    if (f.month_amount !== f.total_amount) rows.push(['This month (' + f.month + ')', f.month_amount.toFixed(2) + ' ' + f.currency]);
    rows = rows.concat([['Paid by', f.payers.join('; ')],
      ['Not given yet', f.unknown + ' cost' + (f.unknown === 1 ? '' : 's') + ', never guessed']]);
    var dl = el('dl', { 'class': 'fin' });
    rows.forEach(function (r) { dl.appendChild(el('dt', { text: r[0] })); dl.appendChild(el('dd', { text: r[1] })); });
    return el('div', { 'class': 'finbox' }, [dl, el('p', { 'class': 'ainote', text: f.estimate_note + ' Data of ' + f.generated_at.slice(0, 10) + '.' }),
      el('div', { 'class': 'btns' }, [el('a', { href: f.ledger_url, target: '_blank', rel: 'noopener', text: 'The full ledger of this project ↗' }),
        el('a', { href: f.per_task_url, target: '_blank', rel: 'noopener', text: 'Cost per task ↗' })])]);
  }

  /* words in a paragraph that name another item become links that open it beside */
  var ALIASES = {
    'propaganda': ['propaganda'], 'computational-propaganda': ['computational propaganda'],
    'digital-democracy': ['digital democracy', 'e-democracy'], 'manipulation': ['manipulation'],
    'wlf-propaganda': ['Woman Life Freedom'], 'video-explanations': ['video explanations'],
    'wlf-labelling': ['labelling'], 'wlf-research-methodology': ['research methodology']
  };
  function linkWords(text, selfId, colIndex) {
    var frag = document.createDocumentFragment(), used = {}, pairs = [];
    Object.keys(ALIASES).forEach(function (id) {
      if (id === selfId) return;
      ALIASES[id].forEach(function (a) { pairs.push([a, id]); });
    });
    pairs.sort(function (a, b) { return b[0].length - a[0].length; });
    var re = new RegExp('\\b(' + pairs.map(function (p) { return p[0].replace(/[-.*+?^${}()|[\]\\]/g, '\\$&'); }).join('|') + ')\\b', 'gi');
    text.split(/\n\s*\n/).forEach(function (blk) {
      var p = el('p'), last = 0, m;
      blk = blk.replace(/\n/g, ' '); re.lastIndex = 0;
      while ((m = re.exec(blk))) {
        var id = null;
        for (var i = 0; i < pairs.length; i++) if (pairs[i][0].toLowerCase() === m[1].toLowerCase()) { id = pairs[i][1]; break; }
        if (!id || used[id]) continue;
        used[id] = 1;
        p.appendChild(document.createTextNode(blk.slice(last, m.index)));
        var b = el('button', { 'class': 'word', type: 'button', text: m[1], title: 'Open "' + items[id].title + '" beside' });
        b.onclick = (function (id) { return function () { openFrom(colIndex, id); }; })(id);
        p.appendChild(b); last = m.index + m[1].length;
      }
      p.appendChild(document.createTextNode(blk.slice(last)));
      frag.appendChild(p);
    });
    return frag;
  }


  /* ---------- paper chapters: HTML made at build time (math, tables, figures, references) ---------- */
  var docCache = {}, wantAnchor = null, katexLoaded = false;
  function loadKatex() {
    if (katexLoaded) return; katexLoaded = true;
    var l = document.createElement('link'); l.rel = 'stylesheet'; l.href = APP + 'katex/katex.min.css'; document.head.appendChild(l);
  }
  function revealAnchor(root, id) {
    var t = document.getElementById(id); if (!t || !root.contains(t)) return false;
    for (var p = t.parentElement; p && p !== root; p = p.parentElement) if (p.tagName === 'DETAILS') p.open = true;
    if (t.tagName === 'DETAILS') t.open = true;
    t.scrollIntoView({ block: 'start' });
    var f = t.querySelector('summary,a') || t; if (!t.hasAttribute('tabindex')) t.setAttribute('tabindex', '-1'); t.focus({ preventScroll: true });
    return true;
  }
  var CHAPTERS = ['wlf-paper-1', 'wlf-paper-2', 'wlf-paper-3', 'wlf-paper-4', 'wlf-paper-5', 'wlf-paper-6', 'wlf-paper-7', 'wlf-paper-8'];
  function decorateDoc(box, it) {
    var body = box.querySelector('.docbody'); if (!body) return;
    var chap = it.title.split(':')[0], numbered = /^wlf-paper/.test(it.id);
    function toggler(host, where, para) {
      var b = el('button', { type: 'button', 'class': 'fbtoggle', 'aria-expanded': 'false', text: 'Comment on ' + (para ? 'this chapter' : 'this section') }), form = null;
      b.onclick = function () {
        if (!form) { form = feedbackBox(it, where, { para: numbered }); host.insertBefore(form, b.nextSibling); form.hidden = true; }
        form.hidden = !form.hidden; b.setAttribute('aria-expanded', form.hidden ? 'false' : 'true'); if (!form.hidden) form.querySelector('textarea').focus();
      };
      return b;
    }
    var bar = el('div', { 'class': 'pnbar' });
    var chapBox = el('div', { 'class': 'fbhost' });
    chapBox.appendChild(toggler(chapBox, chap, true));
    bar.appendChild(chapBox);
    if (numbered) {
      var nb = el('button', { type: 'button', 'class': 'fbtoggle', 'aria-pressed': 'false', text: 'Show paragraph numbers' });
      nb.onclick = function () { var on = !box.classList.contains('nums'); box.classList.toggle('nums', on); nb.setAttribute('aria-pressed', on ? 'true' : 'false'); nb.textContent = on ? 'Hide paragraph numbers' : 'Show paragraph numbers'; };
      bar.appendChild(nb);
      bar.appendChild(el('a', { 'class': 'fbtoggle', href: '/en/print/#ch' + (it.id.replace('wlf-paper-', '') === '8' ? 'A' : it.id.replace('wlf-paper-', '')), target: '_blank', rel: 'noopener', text: 'Print the paper with numbered paragraphs' }));
    }
    body.insertBefore(bar, body.firstChild);
    var ci = CHAPTERS.indexOf(it.id);
    if (ci >= 0) {      /* previous / next chapter, at the end of the chapter */
      var cn = el('nav', { 'class': 'chapnav', 'aria-label': 'Chapters' });
      function chapBtn(k, cls, lead) {
        var t = items[CHAPTERS[k]] ? items[CHAPTERS[k]].title : CHAPTERS[k];
        var b = el('button', { type: 'button', 'class': cls }, [el('small', { text: lead }), el('strong', { text: t })]);
        b.onclick = function () { var idx = trail.indexOf(it.id); go(trail.slice(0, idx >= 0 ? idx : trail.length).concat(CHAPTERS[k])); window.scrollTo(0, 0); };
        return b;
      }
      if (ci > 0) cn.appendChild(chapBtn(ci - 1, 'prev', '‹ Previous chapter'));
      if (ci < CHAPTERS.length - 1) cn.appendChild(chapBtn(ci + 1, 'next', 'Next chapter ›'));
      body.appendChild(cn);
    }
    Array.prototype.forEach.call(box.querySelectorAll('details.sec'), function (d) {
      var h = d.querySelector('summary h3'), sb = d.querySelector('.secbody');
      if (!h || !sb || /-(references|notes)$/.test(d.id)) return;
      var host = el('div', { 'class': 'fbhost sec' });
      host.appendChild(toggler(host, chap + ', section “' + h.textContent.trim() + '”', false));
      sb.insertBefore(host, sb.firstChild);
    });
  }
  function docBox(it, i) {
    var box = el('div', { 'class': 'doc', 'data-id': it.id, 'aria-busy': 'true' }, [el('p', { 'class': 'ainote', text: 'Loading the chapter…' })]);
    function show(html) {
      box.removeAttribute('aria-busy'); box.innerHTML = html;
      decorateDoc(box, it);
      Array.prototype.forEach.call(box.querySelectorAll('img'), function (m) { m.loading = 'lazy'; m.decoding = 'async'; });
      if (wantAnchor && wantAnchor.col === it.id) { var a = wantAnchor; wantAnchor = null; setTimeout(function () { revealAnchor(box, 'd-' + it.id + '-' + a.anchor); }, 30); }
    }
    loadKatex();
    var done = docCache[it.id] ? Promise.resolve(docCache[it.id]) :
      fetch(APP + 'doc/' + it.id + '.html').then(function (r) { if (!r.ok) throw 0; return r.text(); }).then(function (t) { return (docCache[it.id] = t); });
    done.then(show).catch(function () { box.removeAttribute('aria-busy'); box.textContent = ''; box.appendChild(renderText(it.doc)); });
    box.addEventListener('click', function (e) {
      var b = e.target.closest && e.target.closest('button[data-all]');
      if (b) { Array.prototype.forEach.call(box.querySelectorAll('details.sec'), function (d) { d.open = b.getAttribute('data-all') === 'open'; }); return; }
      var a = e.target.closest && e.target.closest('a');
      if (!a || e.defaultPrevented || e.ctrlKey || e.metaKey || e.shiftKey) return;
      if (a.hasAttribute('data-local')) { e.preventDefault(); revealAnchor(box, a.getAttribute('href').slice(1)); }
      else if (a.hasAttribute('data-col')) {
        e.preventDefault(); var id = a.getAttribute('data-col'), an = a.getAttribute('data-anchor');
        if (id === it.id) { if (an) revealAnchor(box, 'd-' + id + '-' + an); return; }
        var other = cols.querySelector('.doc[data-id="' + id + '"]');
        if (other && !other.closest('.col').classList.contains('hidden') && other.getAttribute('aria-busy') !== 'true') { if (an) revealAnchor(other, 'd-' + id + '-' + an); else other.closest('.col').scrollIntoView(); return; }
        wantAnchor = an ? { col: id, anchor: an } : null; openFrom(i, id);
      }
    });
    return box;
  }

  /* ---------- columns ---------- */
  function openOrOut(n, colIndex) {
    if (n.item && n.item !== '-') openFrom(colIndex, n.item);
    else if (n.url) window.open(n.url, '_blank', 'noopener');
  }
  function kindLabel(k) { return { finances: 'Costs', project: 'Project', proposal: 'Proposal', idea: 'Idea', problem: 'Problem', case: 'Case', explainer: 'Explainer', paper: 'Paper' }[k] || k; }
  function shortTitle(o) { return { 'wlf-propaganda': 'WLF paper', 'wlf-explainer': 'WLF explainer', 'manipulation': 'The problem: manipulation', 'wlf-research-methodology': 'Proposal: methodology', 'wlf-labelling': 'Next: labelling', 'digital-democracy-iran': 'Proposal: Iran' }[o.id] || (o.title.length > 34 ? o.title.slice(0, 32) + '…' : o.title); }

  function stepIndex(id) { var k = -1; data.thread.forEach(function (s, n) { if (k < 0 && s.item === id) k = n; }); return k; }
  function nextStep(id) {
    var t = data.thread, k = -1;
    t.forEach(function (s, n) { if (k < 0 && s.item === id) k = n; });
    if (k < 0) return null;
    for (var n = k + 1; n < t.length; n++) if (!t[n].side) return t[n];
    return null;
  }

  var HOME_LINKS = [['Explore the map', '/explore/'], ['History of ideas', '/en/history/'], ['Finances', '/en/finances/'], ['Decisions', '/en/decisions/'],
    ['Questions', '/en/questions/'], ['All projects', '/en/projects/'], ['How it works', '/en/how-it-works/'], ['About OSOS', '/en/about-osos/']];


  /* ---------- feedback without the editor: e-mail (A), printable paper (C), Git issue (B) ---------- */
  var COMMIT = '';   /* filled from content.json */
  function repoOf(it) { return /^wlf-(paper|method|data)/.test(it.id) ? 'wlf-propaganda' : 'osos'; }
  function feedbackBox(it, where, opts) {
    opts = opts || {};
    var box = el('div', { 'class': 'fb' }), uid = 'fb' + (++fbN);
    box.appendChild(el('h4', { 'class': 'fbh', text: 'Comment on ' + where }));
    box.appendChild(el('p', { 'class': 'ainote', text: 'Nothing is sent from this page. Each button opens your e-mail program or the Git site with your text already filled in; you press send there.' }));
    var pn = null;
    if (opts.para) {
      pn = el('input', { type: 'text', id: uid + 'p', placeholder: 'for example 5.12', 'class': 'fbp', autocomplete: 'off' });
      box.appendChild(el('label', { 'for': uid + 'p', text: 'Paragraph number (optional; show the numbers with the button above the chapter)' })); box.appendChild(pn);
    }
    var ta = el('textarea', { id: uid + 't', rows: '5', placeholder: 'What should change, and why?' });
    box.appendChild(el('label', { 'for': uid + 't', text: 'Your comment' })); box.appendChild(ta);
    var url = SITE + '/en/#/osos/' + it.id;
    function text() {
      var p = pn && pn.value.trim();
      return 'About: ' + where + '\nPage: ' + url + (p ? '\nParagraph: ' + p : '') + '\nPage last changed: ' + it.changed + (COMMIT ? '\nBuild: ' + COMMIT : '') + '\n\n' + ta.value.trim() + '\n';
    }
    function subject() { var p = pn && pn.value.trim(); return 'OSOS comment: ' + where + (p ? ', paragraph ' + p : ''); }
    var mail = el('a', { 'class': 'fbbtn primary', href: '#', text: 'Write an e-mail' });
    var print = el('a', { 'class': 'fbbtn primary', href: '/en/print/', target: '_blank', rel: 'noopener', text: 'Print the paper with numbered paragraphs' });
    var git = el('a', { 'class': 'fbbtn', href: '#', target: '_blank', rel: 'noopener', text: 'Open a Git issue' });
    var cp = el('button', { type: 'button', 'class': 'fbbtn', text: 'Copy the text' });
    var msg = el('span', { 'class': 'ainote', role: 'status' });
    function refresh() {
      mail.href = 'mailto:?subject=' + encodeURIComponent(subject()) + '&body=' + encodeURIComponent(text().slice(0, 1500));
      git.href = SITE + '/git/osos/' + repoOf(it) + '/issues/new?title=' + encodeURIComponent(subject().slice(0, 120)) + '&body=' + encodeURIComponent(text());
    }
    ['input', 'change'].forEach(function (ev) { box.addEventListener(ev, refresh); }); refresh();
    cp.onclick = function () { navigator.clipboard && navigator.clipboard.writeText ? navigator.clipboard.writeText(text()).then(function () { msg.textContent = ' Copied.'; }, function () { msg.textContent = ' Select the text and copy it.'; }) : (msg.textContent = ' Select the text and copy it.'); };
    var row1 = el('div', { 'class': 'btns' }, [mail, print]);
    box.appendChild(row1);
    box.appendChild(el('p', { 'class': 'ainote', text: 'E-mail: the To line stays empty; type the address of the person you are writing to. Print: write the paragraph number (for example 5.12) beside each comment on the sheet at the end, and hand it back.' }));
    box.appendChild(el('div', { 'class': 'btns' }, [git, cp, msg]));
    box.appendChild(el('p', { 'class': 'ainote', text: 'A Git issue is public and needs an account on the OSOS Git site.' }));
    return box;
  }
  var fbN = 0;

  function historyPane(it) {
    var p = el('div', { 'class': 'pane' });
    p.appendChild(el('p', { 'class': 'ainote', text: 'Every saved change to ' + it.file + ' in Git. Last changed ' + it.changed + '.' }));
    var ul = el('ul', { 'class': 'list commits' });
    (it.commits || []).forEach(function (c) {
      ul.appendChild(el('li', {}, [el('a', { href: c.url, target: '_blank', rel: 'noopener' }, [el('small', { text: c.date + ' · ' + c.hash }), el('span', { 'class': 't', text: c.subject })])]));
    });
    if (!(it.commits || []).length) ul.appendChild(el('li', {}, [el('span', { text: 'No saved change is listed for this file yet.' })]));
    p.appendChild(ul);
    p.appendChild(el('div', { 'class': 'btns' }, [
      el('a', { href: GIT + '/commits/branch/main/' + it.file, target: '_blank', rel: 'noopener', text: 'Full history in Git' }),
      el('a', { href: it.site_url, text: 'Same page in the long reader' })]));
    return p;
  }
  function editPane(it) {
    var p = el('div', { 'class': 'pane' });
    p.appendChild(feedbackBox(it, it.kind === 'paper' || /^wlf-paper/.test(it.id) ? it.title.split(':')[0] : '“' + it.title + '”', { para: /^wlf-paper/.test(it.id) }));
    p.appendChild(el('h4', { 'class': 'fbh', text: 'Source of the page (read only)' }));
    var pre = el('pre', { 'class': 'src', tabindex: '0', 'aria-label': 'Source of ' + it.title, text: 'Loading the source…' });
    p.appendChild(pre);
    fetch(APP + 'src/' + it.id + '.txt').then(function (r) { if (!r.ok) throw 0; return r.text(); })
      .then(function (t) { pre.textContent = t; }).catch(function () { pre.textContent = 'The source could not be loaded. Open the file in Git: ' + it.file; });
    return p;
  }

  /* the end of the first case: what it showed, and what to do next */
  function closingCard(i) {
    var d = el('section', { 'class': 'closing', 'aria-labelledby': 'closing-h' });
    d.appendChild(el('h3', { id: 'closing-h', text: 'You have seen the whole case' }));
    d.appendChild(el('p', { text: 'One study, from a problem to a paper, in the open: a stated problem, a proposal, a plain-words video, a paper you can read at three depths, a next step and a public cost. What you learned: every claim has its source and its history, every page says it is an AI draft until a person has checked it, and anyone can comment or correct.' }));
    d.appendChild(el('p', { 'class': 'closing-q', text: 'What you can do now' }));
    var ul = el('ul', { 'class': 'closing-acts' });
    function act(label, small, fn, href) {
      var b = href ? el('a', { href: href }) : el('button', { type: 'button' });
      b.appendChild(el('strong', { text: label })); b.appendChild(el('small', { text: small })); if (fn) b.onclick = fn;
      ul.appendChild(el('li', {}, [b]));
    }
    act('Comment on the paper', 'Every chapter and section has a comment button that needs no account.', function () { go(['osos', 'wlf-propaganda']); window.scrollTo(0, 0); });
    act('Follow the labelling proposal', 'The next step of this research: what could be built next.', function () { openFrom(i, 'wlf-labelling'); });
    act('See the costs', 'The full public ledger, hour by hour.', null, '/en/finances/');
    act('Explore the map', 'How this study connects to other ideas.', null, '/explore/#/map');
    act('Start the case again', 'Back to step 1.', function () { go(['osos', data.thread[0].item]); window.scrollTo(0, 0); });
    d.appendChild(ul);
    return d;
  }

  function itemCol(it, i) {
    var home = i === 0 && it.id === 'osos';
    var col = el('section', { 'class': 'col', 'aria-label': it.title }), c = col;
    var homeIntro = home && trail.length === 1;     /* the first screen says it all; the card below holds only ways to go on */
    if (!home) c.appendChild(el('span', { 'class': 'kind', text: kindLabel(it.kind) }));
    c.appendChild(el('h2', { 'class': homeIntro ? 'sr' : '', text: it.title }));
    var read = el('div', { 'class': 'pane read' }), panes = { read: read };
    var tabs = el('div', { 'class': 'tabs', role: 'tablist', 'aria-label': 'View of ' + it.title });
    function tab(name, label, mk) {
      var b = el('button', { type: 'button', role: 'tab', 'aria-selected': name === 'read' ? 'true' : 'false', text: label });
      b.onclick = function () {
        if (!panes[name]) { panes[name] = mk(); panes[name].hidden = true; col.appendChild(panes[name]); }
        Object.keys(panes).forEach(function (k) { panes[k].hidden = k !== name; });
        Array.prototype.forEach.call(tabs.children, function (x) { x.setAttribute('aria-selected', x === b ? 'true' : 'false'); });
      };
      tabs.appendChild(b);
    }
    tab('read', 'Read'); tab('history', 'History', function () { return historyPane(it); }); tab('edit', 'Source', function () { return editPane(it); });
    if (!home) col.appendChild(tabs);
    col.appendChild(read); c = read;
    if (it.doc) {
      c.appendChild(docBox(it, i));
    } else {
      if (!home) c.appendChild(el('p', { 'class': 'sentence', text: it.sentence }));
      if (!homeIntro) c.appendChild(linkWords(it.paragraph, it.id, i));
    }
    if (it.finance) c.appendChild(finBox(it.finance));
    c.appendChild(el('details', { 'class': 'aichip' }, [el('summary', { text: 'AI draft', title: it.ai_note }), el('span', { text: it.ai_note })]));
    if (it.video) {
      c.appendChild(videoBox(it.video));
    }
    if (it.depth) {
      c.appendChild(el('h3', { text: 'Choose your depth' }));
      var dl = el('ul', { 'class': 'chips' });
      it.depth.forEach(function (d) {
        var b = d.item ? el('button', { type: 'button', text: d.label }) : el('a', { href: d.url, text: d.label + ' ↗', 'class': 'chipa' });
        if (d.item) b.onclick = function () { if (d.item === it.id) return; openFrom(i, d.item); };
        dl.appendChild(el('li', {}, [b]));
      });
      c.appendChild(dl);
    }
    if (it.links) {
      var lb = el('div', { 'class': 'btns' });
      it.links.forEach(function (l) { lb.appendChild(el('a', { href: l.url, text: l.label })); });
      c.appendChild(lb);
    }
    var si = stepIndex(it.id);
    if (si >= 0) {
      var sb = el('button', { type: 'button', 'class': 'stepchip', text: 'Step ' + (si + 1) + ' of ' + data.thread.length + ' in the first case · all steps' });
      sb.onclick = function () { openFrom(i, 'list~thread'); };
      c.appendChild(sb);
    }
    var nx = nextStep(it.id);
    if (nx) {
      var nb = nx.item ? el('button', { type: 'button', 'class': 'next-btn' }) : el('a', { href: nx.url, 'class': 'next-btn' });
      nb.appendChild(el('small', { text: 'Next step in the first case' })); nb.appendChild(el('strong', { text: nx.step + ' ›' }));
      if (nx.item) nb.onclick = function () { openFrom(i, nx.item); };
      c.appendChild(nb);
    }
    if (!nx && si >= 0 && si === data.thread.length - 1) c.appendChild(closingCard(i));
    var rows = el('ul', { 'class': 'rows' });
    [['detail', 'More detail', it.doc ? 0 : it.sections.length],
     ['sources', 'How we know: sources', it.doc ? 0 : it.sources.length],
     ['map', 'Connected ideas', it.neighbours.length],
     ['projects', 'Projects on this', it.projects.length]].forEach(function (r) {
      if (!r[2]) return;
      var key = it.id + '~' + r[0], open = trail[i + 1] === key;
      var b = el('button', { type: 'button', 'aria-expanded': open ? 'true' : 'false' },
        [el('span', { text: r[1] }), el('span', { 'class': 'n', text: r[2] + ' ›' })]);
      b.onclick = function () { openFrom(i, key); };
      rows.appendChild(el('li', {}, [b]));
    });
    c.appendChild(rows);
    if (home) {
      c.appendChild(el('h3', { text: 'Read next' }));
      var chips = el('ul', { 'class': 'chips' });
      data.items.forEach(function (o) {
        if (o.id === 'osos') return;
        var b = el('button', { type: 'button', text: shortTitle(o) });
        b.onclick = function () { openFrom(i, o.id); };
        chips.appendChild(el('li', {}, [b]));
      });
      c.appendChild(chips);
      c.appendChild(el('h3', { text: 'Elsewhere on the site' }));
      var hl = el('div', { 'class': 'btns' });
      HOME_LINKS.forEach(function (l) { hl.appendChild(el('a', { href: l[1], text: l[0] })); });
      c.appendChild(hl);
    }
    return col;
  }

  function panelCol(it, panel, i) {
    var titles = { detail: 'More detail', sources: 'How we know: sources', map: 'Connected ideas', projects: 'Projects on this', file: 'Source file and history' };
    var c = el('section', { 'class': 'col', 'aria-label': titles[panel] + ': ' + it.title });
    c.appendChild(el('span', { 'class': 'kind', text: it.title }));
    c.appendChild(el('h2', { text: titles[panel] }));
    if (panel === 'detail') {
      it.sections.forEach(function (s, k) {
        var d = el('details'); if (k === 0) d.open = true;
        d.appendChild(el('summary', { text: s.heading }));
        d.appendChild(renderText(s.text));
        d.appendChild(el('p', { 'class': 'ainote', text: 'From ' + s.file }));
        c.appendChild(d);
      });
    } else if (panel === 'sources') {
      var ul = el('ul', { 'class': 'list' });
      it.sources.forEach(function (s) {
        ul.appendChild(el('li', {}, [el('a', { href: s.url, target: '_blank', rel: 'noopener' }, [el('span', { 'class': 't', text: s.title })])]));
      });
      c.appendChild(ul);
    } else if (panel === 'map') {
      c.appendChild(el('p', { 'class': 'ainote', text: 'Direct neighbours only. Solid outline: opens here. Dashed: opens on the long reader.' }));
      c.appendChild(mapSvg(it, i));
      if (it.graph_id && it.id !== 'finances') c.appendChild(el('div', { 'class': 'btns' }, [el('a', { href: '/explore/#/map?focus=' + encodeURIComponent(it.graph_id).replace(/%2F/g, '/'), 'class': 'openmap', text: 'Open in the map' })]));
      var l = el('ul', { 'class': 'list' });
      it.neighbours.forEach(function (n) {
        var rel = n.direction === 'out' ? 'this ' + n.type + ' it' : 'it ' + n.type + ' this';
        var b = el('button', { type: 'button' }, [el('span', { 'class': 't', text: n.title }),
          el('small', { text: n.type + (n.direction === 'out' ? ' (this points to it)' : ' (it points to this)') + (n.item === '-' ? ' · long reader' : '') })]);
        b.onclick = function () { openOrOut(n, i); };
        l.appendChild(el('li', {}, [b]));
      });
      c.appendChild(l);
    } else if (panel === 'projects') {
      var pl = el('ul', { 'class': 'list' });
      it.projects.forEach(function (p) {
        var target = byGraph[p.id];
        var b = el('button', { type: 'button' }, [el('span', { 'class': 't', text: p.title }),
          el('small', { text: p.distance === 0 ? 'This is the project' : p.distance === 1 ? 'Directly connected' : 'Connected through ' + (p.distance - 1) + ' other idea' + (p.distance > 2 ? 's' : '') })]);
        b.onclick = function () { if (target) openFrom(i, target); else window.open(p.url, '_blank', 'noopener'); };
        pl.appendChild(el('li', {}, [b]));
      });
      c.appendChild(pl);
    } else if (panel === 'file') {
      c.appendChild(el('p', {}, ['File in Git: ', el('span', { 'class': 'mono', text: it.file })]));
      c.appendChild(el('p', { text: 'Last changed ' + it.changed + '. ' + it.ai_note }));
      c.appendChild(el('div', { 'class': 'btns' }, [
        el('a', { href: GIT + '/src/branch/main/' + it.file, target: '_blank', rel: 'noopener', text: 'Open the file in Git' }),
        el('a', { href: GIT + '/commits/branch/main/' + it.file, target: '_blank', rel: 'noopener', text: 'History' }),
        el('a', { href: it.site_url, target: '_blank', rel: 'noopener', text: 'Same page on the current site' })]));
    }
    return c;
  }

  function mapSvg(it, i) {
    var NS = 'http://www.w3.org/2000/svg';
    var W = window.innerWidth >= 760 ? 430 : Math.max(300, window.innerWidth - 56);
    var H = 320, cx = W / 2, cy = H / 2, rx = W / 2 - 112, ry = 112;
    var svg = document.createElementNS(NS, 'svg');
    svg.setAttribute('viewBox', '0 0 ' + W + ' ' + H); svg.setAttribute('class', 'map');
    svg.setAttribute('role', 'group'); svg.setAttribute('aria-label', 'Map of the ideas next to ' + it.title);
    var n = it.neighbours.length, maxc = Math.floor((W / 2 - rx - 16) / 6);
    function shape(kind, x, y, r) {
      var s;
      if (kind === 'project') { s = document.createElementNS(NS, 'rect'); s.setAttribute('x', x - r); s.setAttribute('y', y - r); s.setAttribute('width', 2 * r); s.setAttribute('height', 2 * r); s.setAttribute('rx', 3); }
      else if (kind === 'bug' || kind === 'problem') { s = document.createElementNS(NS, 'polygon'); s.setAttribute('points', [x + ',' + (y - r - 2), (x + r + 2) + ',' + (y + r), (x - r - 2) + ',' + (y + r)].join(' ')); }
      else { s = document.createElementNS(NS, 'circle'); s.setAttribute('cx', x); s.setAttribute('cy', y); s.setAttribute('r', r); }
      s.setAttribute('class', 'shape'); return s;
    }
    var g = document.createElementNS(NS, 'g');
    it.neighbours.forEach(function (nb, k) {
      var a = -Math.PI / 2 + 2 * Math.PI * k / n, x = cx + rx * Math.cos(a), y = cy + ry * Math.sin(a);
      var ln = document.createElementNS(NS, 'line'); ln.setAttribute('x1', cx); ln.setAttribute('y1', cy); ln.setAttribute('x2', x); ln.setAttribute('y2', y); ln.setAttribute('class', 'edge'); svg.appendChild(ln);
      var node = document.createElementNS(NS, 'g'); node.setAttribute('class', 'node' + (nb.item === '-' ? ' ext' : ''));
      node.setAttribute('tabindex', '0'); node.setAttribute('role', 'link'); node.setAttribute('aria-label', nb.title + ', ' + nb.type);
      node.appendChild(shape(nb.kind, x, y, 8));
      var t = document.createElementNS(NS, 'text'), c = Math.cos(a), lab = nb.title.length > maxc ? nb.title.slice(0, maxc - 1) + '…' : nb.title;
      t.textContent = lab;
      if (c > 0.3) { t.setAttribute('x', x + 13); t.setAttribute('y', y + 4); }
      else if (c < -0.3) { t.setAttribute('x', x - 13); t.setAttribute('y', y + 4); t.setAttribute('text-anchor', 'end'); }
      else { t.setAttribute('x', x); t.setAttribute('text-anchor', 'middle'); t.setAttribute('y', y + (Math.sin(a) < 0 ? -14 : 24)); }
      node.appendChild(t);
      node.addEventListener('click', function () { openOrOut(nb, i); });
      node.addEventListener('keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); openOrOut(nb, i); } });
      g.appendChild(node);
    });
    var cn = document.createElementNS(NS, 'g'); cn.setAttribute('class', 'node center');
    cn.appendChild(shape(it.kind, cx, cy, 11));
    var ct = document.createElementNS(NS, 'text'); ct.textContent = it.title.length > 22 ? it.title.slice(0, 21) + '…' : it.title;
    ct.setAttribute('x', cx); ct.setAttribute('y', cy + 30); ct.setAttribute('text-anchor', 'middle'); ct.setAttribute('font-weight', '700');
    cn.appendChild(ct);
    svg.appendChild(g); svg.appendChild(cn);
    return svg;
  }

  function threadCol(i) {
    var c = el('section', { 'class': 'col', 'aria-label': 'The first case' });
    c.appendChild(el('h2', { text: 'From a problem to a paper' }));
    c.appendChild(el('p', { 'class': 'ainote', text: 'One real case, in reading order. Each step opens beside this list.' }));
    var ol = el('ol', { 'class': 'list steps' });
    data.thread.forEach(function (s) {
      var b, it = s.item && items[s.item];
      if (it) { b = el('button', { type: 'button' }, [el('span', { 'class': 't', text: s.step }), el('small', { text: it.title })]); b.onclick = function () { openFrom(i, s.item); }; ol.appendChild(el('li', {}, [b])); }
      else ol.appendChild(el('li', {}, [el('a', { href: s.url }, [el('span', { 'class': 't', text: s.step }), el('small', { text: s.note })])]));
    });
    c.appendChild(ol);
    return c;
  }

  function listCol(i, kind) {
    if (kind === 'thread') return threadCol(i);
    var c = el('section', { 'class': 'col', 'aria-label': 'Projects' });
    c.appendChild(el('h2', { text: 'Projects' }));
    var ul = el('ul', { 'class': 'list' });
    data.items.filter(function (o) { return o.kind === 'project'; }).forEach(function (o) {
      var b = el('button', { type: 'button' }, [el('span', { 'class': 't', text: o.title }), el('small', { text: o.sentence })]);
      b.onclick = function () { openFrom(i, o.id); };
      ul.appendChild(el('li', {}, [b]));
    });
    c.appendChild(ul);
    c.appendChild(el('p', { 'class': 'ainote' }, ['Other projects (editor, dashboard, Q&A) are on the ', el('a', { href: '/en/projects/', text: 'project list' }), '.']));
    return c;
  }


  /* ---------- the first screen: two wordings, ?home=b shows the second (see dev/options.yml, O-012) ---------- */
  var HOMES = {
    a: { lead: 'A place where research is done in the open: you can read every idea in plain words, see how we know it, see every change, and correct it.',
      three: [['Open science', 'The questions, methods, drafts and mistakes are public, not only the final paper.'],
        ['Open source', 'The text, code and data are free to copy, with their full history.'],
        ['For everyone', 'Each idea is explained simply first; more depth is one click away.']],
      honest: 'Built by one researcher with AI. Every page is an AI draft until a person has reviewed it. ',
      cost: 'Costs are public.',
      btn: ['See it work: one real study, from problem to paper', '8 steps, 2-minute video'] },
    b: { lead: 'OSOS is a website where research is written, checked and explained in the open.',
      three: [['Open science', 'Anyone can see the questions, the drafts and the mistakes, not just the final paper.'],
        ['Open source', 'The text, code and data are free to copy, and every change is recorded.'],
        ['Simple first', 'Each idea starts in plain words; go deeper only if you want to.']],
      honest: 'One researcher built this with AI. Every page is an AI draft until a person checks it. ',
      cost: 'What it costs is public.',
      btn: ['See one real study, start to finish', '8 steps, 2-minute video'] }
  };
  function renderHome() {
    var v = (new URLSearchParams(location.search).get('home') || 'a').toLowerCase(), H = HOMES[v] || HOMES.a;
    var t = $('hero-text'); t.textContent = '';
    t.appendChild(el('h1', { text: 'OSOS: Open Source Open Science' }));
    t.appendChild(el('p', { 'class': 'lead', text: H.lead }));
    var dl = el('dl', { 'class': 'three' });
    H.three.forEach(function (r) { dl.appendChild(el('dt', { text: r[0] })); dl.appendChild(el('dd', { text: r[1] })); });
    t.appendChild(dl);
    t.appendChild(el('p', { 'class': 'honest' }, [H.honest, el('a', { href: '/en/finances/', text: H.cost })]));
    var b = el('button', { type: 'button', 'class': 'thread-btn', id: 'thread-hero' }, [el('strong', { text: H.btn[0] }), el('span', { text: H.btn[1] })]);
    b.onclick = function () { go(['osos', data.thread[0].item]); };
    t.appendChild(b);
    var side = $('homesteps'); side.textContent = '';
    side.appendChild(el('h2', { text: 'The first case in 8 steps' }));
    side.appendChild(el('p', { 'class': 'ainote', text: 'Propaganda around Woman Life Freedom, from the problem to the paper.' }));
    var ol = el('ol', { 'class': 'list steps' });
    data.thread.forEach(function (s) {
      var it = s.item && items[s.item], bt;
      if (it) { bt = el('button', { type: 'button' }, [el('span', { 'class': 't', text: s.step }), el('small', { text: it.title })]); bt.onclick = function () { go(['osos', s.item]); }; ol.appendChild(el('li', {}, [bt])); }
      else ol.appendChild(el('li', {}, [el('a', { href: s.url }, [el('span', { 'class': 't', text: s.step }), el('small', { text: s.note || '' })])]));
    });
    side.appendChild(ol);
  }

  function title(key) {
    var p = key.split('~');
    if (p[0] === 'list') return p[1] === 'thread' ? 'The first case' : 'Projects';
    var it = items[p[0]];
    return p[1] ? { detail: 'More detail', sources: 'Sources', map: 'Connected ideas', projects: 'Projects', file: 'File' }[p[1]] + ' · ' + shortTitle(it) : shortTitle(it);
  }

  function render() {
    if (!data) return;
    cols.textContent = '';
    var vis = visibleCount(), from = Math.max(0, trail.length - vis);
    var lk = trail[trail.length - 1].split('~'), reading = vis > 1 && trail.length > 1 && !lk[1] && lk[0] !== 'list' && !!items[lk[0]].doc;
    cols.classList.toggle('reading', reading);
    if (reading) {
      from = trail.length - 1;
      var rail = el('nav', { 'class': 'rail', 'aria-label': 'Earlier columns' });
      trail.slice(0, -1).forEach(function (k, n) {
        var rb = el('button', { type: 'button', text: title(k), title: 'Bring back: ' + title(k) });
        rb.onclick = function () { go(trail.slice(0, n + 1)); };
        rail.appendChild(rb);
      });
      cols.appendChild(rail);
    }
    trail.forEach(function (key, i) {
      var p = key.split('~'), c;
      if (p[0] === 'list') c = listCol(i, p[1]);
      else if (p[1]) c = panelCol(items[p[0]], p[1], i);
      else c = itemCol(items[p[0]], i);
      if (i < from) c.classList.add('hidden');
      cols.appendChild(c);
    });
    var tr = $('trail'); tr.textContent = '';
    tr.hidden = trail.length < 2;
    var showFrom = vis === 1 ? Math.max(0, trail.length - 2) : 0;
    trail.forEach(function (key, i) {
      if (i < showFrom) return;
      if (i > showFrom) tr.appendChild(el('span', { 'class': 'sep', 'aria-hidden': 'true', text: '›' }));
      var b = el('button', { type: 'button', text: (vis === 1 && i === showFrom && i < trail.length - 1 ? '‹ ' : '') + title(key) });
      if (i === trail.length - 1) b.setAttribute('aria-current', 'true');
      b.onclick = function () { go(trail.slice(0, i + 1)); };
      tr.appendChild(b);
    });
    $('hero').style.display = trail.length > 1 ? 'none' : '';
    if (pending) {
      pending = false;
      var vc = cols.querySelectorAll('.col:not(.hidden)'), last = vc[vc.length - 1], h2 = last && last.querySelector('h2');
      if (last && trail.length > 1) {
        if (h2) { h2.setAttribute('tabindex', '-1'); h2.focus({ preventScroll: true }); }
        var rt = last.getBoundingClientRect();
        if (rt.top < 70 || rt.top > innerHeight - 120) last.scrollIntoView({ block: 'start' });
      }
    }
    document.title = (trail.length > 1 ? title(trail[trail.length - 1]) + ' · OSOS' : 'OSOS: Open Source Open Science');
  }
  window.addEventListener('resize', (function (t) { return function () { clearTimeout(t); t = setTimeout(render, 150); }; })());

  /* ---------- start ---------- */
  fetch(APP + 'content.json').then(function (r) { return r.json(); }).then(function (d) {
    data = d; COMMIT = (d.generated_at || '').slice(0, 10);
    (d.extras || []).forEach(function (o) { items[o.id] = o; });
    d.items.forEach(function (o) { items[o.id] = o; if (o.kind !== 'explainer' && !byGraph[o.graph_id]) byGraph[o.graph_id] = o.id; });
    renderHome();
    trail = readHash();
    render();
  }).catch(function () {
    cols.textContent = 'The content file could not be loaded. Try the long reader: /en/about-osos/.';
  });
})();
