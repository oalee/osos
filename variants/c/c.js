/* Variant C: the workbench. Every item is a document with Read / Edit / History. Plain JS.
   Address: #/  (list)   #/<id>   #/<id>/edit   #/<id>/history */
(function () {
  'use strict';
  var SITE = 'https://ososcience.duckdns.org', GIT = SITE + '/git/osos/osos';
  var data, items = {}, app = document.getElementById('app'), filter = 'all';
  var $ = function (id) { return document.getElementById(id); };
  function el(tag, attrs, kids) {
    var e = document.createElement(tag);
    for (var k in (attrs || {})) { if (k === 'text') e.textContent = attrs[k]; else if (k === 'class') e.className = attrs[k]; else e.setAttribute(k, attrs[k]); }
    (kids || []).forEach(function (c) { e.appendChild(typeof c === 'string' ? document.createTextNode(c) : c); });
    return e;
  }
  var KINDS = { finances: 'Cost', project: 'Project', idea: 'Idea', problem: 'Problem', proposal: 'Proposal', explainer: 'Explainer' };

  var themeBtn = $('theme');
  function setTheme(t) { document.documentElement.setAttribute('data-theme', t); themeBtn.textContent = t === 'dark' ? 'Light' : 'Dark'; try { localStorage.setItem('osos-variant-theme', t); } catch (e) {} }
  var saved = null; try { saved = localStorage.getItem('osos-variant-theme'); } catch (e) {}
  setTheme(saved || (matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'));
  themeBtn.onclick = function () { setTheme(document.documentElement.getAttribute('data-theme') === 'dark' ? 'light' : 'dark'); };

  var route = { id: null, tab: 'read' };
  function readHash() {
    var p = location.hash.replace(/^#\/?/, '').split('/').filter(Boolean);
    route = items[p[0]] ? { id: p[0], tab: p[1] === 'edit' || p[1] === 'history' ? p[1] : 'read' } : { id: null, tab: 'read' };
  }
  function go(id, tab) {
    var h = id ? '#/' + id + (tab && tab !== 'read' ? '/' + tab : '') : '#/';
    if (location.hash === h || (h === '#/' && !location.hash)) { readHash(); render(); return; }
    location.hash = h;
  }
  window.addEventListener('hashchange', function () { readHash(); render(); window.scrollTo(0, 0); var h1 = document.querySelector('.doc h1'); if (h1) { h1.setAttribute('tabindex', '-1'); h1.focus({ preventScroll: true }); } });
  $('brand').addEventListener('click', function (e) { e.preventDefault(); go(null); });

  function nextStep(id) {
    var t = data.thread, k = -1;
    t.forEach(function (s, n) { if (k < 0 && s.item === id) k = n; });
    if (k < 0) return null;
    for (var n = k + 1; n < t.length; n++) if (!t[n].side) return t[n];
    return null;
  }
  function renderText(text) {
    var f = document.createDocumentFragment(), lines = text.split('\n'), para = [], list = null, quote = [];
    function flush() {
      if (para.length) { f.appendChild(el('p', { text: para.join(' ') })); para = []; }
      if (list) { f.appendChild(list); list = null; }
      if (quote.length) { f.appendChild(el('blockquote', { text: quote.join(' ') })); quote = []; }
    }
    lines.forEach(function (l) {
      var h = /^(#{1,6})\s+(.*)$/.exec(l);
      if (h) { flush(); f.appendChild(el(h[1].length <= 2 ? 'h3' : 'h4', { 'class': 'sub', text: h[2] })); }
      else if (/^- /.test(l)) { if (para.length || quote.length) flush(); if (!list) list = el('ul', { 'class': 'txt' }); list.appendChild(el('li', { text: l.slice(2) })); }
      else if (/^> ?/.test(l)) { if (para.length || list) flush(); quote.push(l.replace(/^> ?/, '')); }
      else if (!l.trim()) flush();
      else { if (list || quote.length) flush(); para.push(l.trim()); }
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
    var rows = [['So far', f.total_amount.toFixed(2) + ' ' + f.currency + ' (' + f.total_hours.toFixed(1) + ' hours)'],
      ['This month (' + f.month + ')', f.month_amount.toFixed(2) + ' ' + f.currency], ['Paid by', f.payers.join('; ')],
      ['Not given yet', f.unknown + ' cost' + (f.unknown === 1 ? '' : 's') + ', never guessed']];
    var dl = el('dl', { 'class': 'fin' });
    rows.forEach(function (r) { dl.appendChild(el('dt', { text: r[0] })); dl.appendChild(el('dd', { text: r[1] })); });
    return el('div', { 'class': 'finbox' }, [dl, el('p', { 'class': 'ainote', text: f.estimate_note + ' Data of ' + f.generated_at.slice(0, 10) + '.' }),
      el('div', { 'class': 'btns' }, [el('a', { href: f.ledger_url, target: '_blank', rel: 'noopener', text: 'The full ledger of this project ↗' }),
        el('a', { href: f.per_task_url, target: '_blank', rel: 'noopener', text: 'Cost per task ↗' })])]);
  }
  function chip(it) { return el('details', { 'class': 'chip' }, [el('summary', { text: 'AI draft', title: it.ai_note }), el('span', { text: it.ai_note })]); }

  /* ---------- home ---------- */
  function home() {
    app.textContent = '';
    var acts = el('div', { 'class': 'acts' });
    var th = el('button', { type: 'button', 'class': 'btn primary', id: 'thread-hero', text: 'The first case: problem to paper' });
    th.onclick = function () { go(data.thread[0].item); };
    var op = el('button', { type: 'button', 'class': 'btn', id: 'open-project', text: 'Projects' });
    op.onclick = function () { filter = 'project'; render(); document.querySelector('.worklist').scrollIntoView(); };
    acts.appendChild(th); acts.appendChild(op);
    acts.appendChild(el('a', { 'class': 'btn', id: 'start-project', href: SITE + '/en/start-a-project/', target: '_blank', rel: 'noopener', title: 'Opening a project is not open to visitors yet; this page says how it will work', text: 'Start a project ↗' }));
    app.appendChild(el('div', { 'class': 'intro' }, [el('div', {}, [el('h1', { text: 'OSOS: Open Source Open Science' }), el('p', { text: items.osos.sentence })]), acts]));
    var work = el('div', { 'class': 'work' });
    var f = el('nav', { 'class': 'filters', 'aria-label': 'Filter by kind' }, [el('h2', { text: 'Show' })]);
    var ul = el('ul'); var counts = { all: data.items.length };
    data.items.forEach(function (o) { counts[o.kind] = (counts[o.kind] || 0) + 1; });
    ['all', 'project', 'proposal', 'problem', 'idea', 'explainer'].forEach(function (k) {
      if (!counts[k]) return;
      var b = el('button', { type: 'button', 'aria-pressed': filter === k ? 'true' : 'false' }, [el('span', { text: k === 'all' ? 'Everything' : KINDS[k] + 's' }), el('span', { text: String(counts[k]) })]);
      b.onclick = function () { filter = k; render(); };
      ul.appendChild(el('li', {}, [b]));
    });
    f.appendChild(ul); work.appendChild(f);
    var wl = el('section', { 'class': 'worklist' }, [el('h2', { text: 'Being worked on now (latest change first)' })]);
    var rows = el('ul', { 'class': 'rows' });
    data.items.filter(function (o) { return filter === 'all' || o.kind === filter; })
      .sort(function (a, b) { return b.changed < a.changed ? -1 : b.changed > a.changed ? 1 : 0; }).forEach(function (o) {
        var b = el('button', { type: 'button', 'data-id': o.id }, [
          el('span', { 'class': 't' }, [el('strong', { text: o.title }), el('span', { text: o.sentence })]),
          el('span', { 'class': 'k', text: KINDS[o.kind] || o.kind }), el('span', { 'class': 'd', text: o.changed })]);
        b.onclick = function () { go(o.id); };
        rows.appendChild(el('li', {}, [b]));
      });
    wl.appendChild(rows);
    wl.appendChild(el('p', { 'class': 'meta' }, ['More documents are on the ', el('a', { href: SITE + '/en/', text: 'current site' }), '.']));
    work.appendChild(wl); app.appendChild(work);
  }

  /* ---------- document ---------- */
  function openOrOut(n) { if (n.item && n.item !== '-') go(n.item); else window.open(n.url, '_blank', 'noopener'); }
  function doc() {
    var it = items[route.id]; app.textContent = '';
    var cr = el('div', { 'class': 'crumb' }); var cb = el('button', { type: 'button', text: 'Workbench' }); cb.onclick = function () { go(null); };
    cr.appendChild(cb); cr.appendChild(document.createTextNode(' › ' + (KINDS[it.kind] || it.kind) + 's › ' + it.title));
    var d = el('article', { 'class': 'doc' });
    d.appendChild(el('h1', { text: it.title }));
    d.appendChild(el('div', { 'class': 'meta' }, [el('span', { text: KINDS[it.kind] || it.kind }), el('span', { text: 'changed ' + it.changed }), el('span', { text: it.file })]));
    var tabs = el('div', { 'class': 'tabs', role: 'tablist' });
    [['read', 'Read'], ['edit', 'Edit'], ['history', 'History']].forEach(function (t) {
      var b = el('button', { type: 'button', role: 'tab', 'aria-selected': route.tab === t[0] ? 'true' : 'false', text: t[1] });
      b.onclick = function () { go(it.id, t[0]); }; tabs.appendChild(b);
    });
    tabs.appendChild(el('span', { 'class': 'sp' }));
    var th = el('button', { type: 'button', 'class': 'btn', text: 'The first case' }); th.onclick = function () { go(data.thread[0].item); };
    tabs.appendChild(th);
    d.appendChild(tabs);
    var body = el('div', { 'class': 'body' });
    (route.tab === 'read' ? read : route.tab === 'edit' ? edit : history)(it, body);
    d.appendChild(body);
    app.appendChild(cr); app.appendChild(d);
  }

  function read(it, b) {
    b.appendChild(el('p', { 'class': 'lead', text: it.sentence }));
    b.appendChild(chip(it));
    b.appendChild(renderText(it.paragraph));
    if (it.finance) b.appendChild(finBox(it.finance));
    if (it.video) b.appendChild(videoBox(it.video));
    var nx = nextStep(it.id);
    if (nx) {
      var n = nx.item ? el('button', { type: 'button', 'class': 'next' }) : el('a', { href: nx.url, 'class': 'next' });
      n.appendChild(el('small', { text: 'Next step in the first case' })); n.appendChild(el('strong', { text: nx.step + ' ›' }));
      if (nx.item) n.onclick = function () { go(nx.item); };
      b.appendChild(n);
    }
    if (it.depth) {
      b.appendChild(el('h2', { 'class': 'h', text: 'Choose your depth' }));
      var dl = el('ul', { 'class': 'nl' });
      it.depth.forEach(function (x) { var e = x.item ? el('button', { type: 'button' }, [x.label]) : el('a', { href: x.url, target: '_blank', rel: 'noopener' }, [x.label, el('small', { text: 'current site ↗' })]); if (x.item) e.onclick = function () { go(x.item); }; dl.appendChild(el('li', {}, [e])); });
      b.appendChild(dl);
    }
    if (it.kind === 'project') b.appendChild(el('p', { 'class': 'meta' }, [el('button', { type: 'button', 'class': 'btn', disabled: 'disabled', text: 'New document (coming)' })]));
    b.appendChild(el('h2', { 'class': 'h', text: 'Sections' }));
    it.sections.forEach(function (s) {
      b.appendChild(el('details', { 'class': 'sec' }, [el('summary', { text: s.heading }), renderText(s.text), el('p', { 'class': 'src', text: s.file })]));
    });
    b.appendChild(el('h2', { 'class': 'h', text: 'Related' }));
    var nl = el('ul', { 'class': 'nl' });
    it.neighbours.forEach(function (n) {
      var e = n.item !== '-' ? el('button', { type: 'button' }) : el('a', { href: n.url, target: '_blank', rel: 'noopener' });
      e.appendChild(document.createTextNode(n.title)); e.appendChild(el('small', { text: n.type + (n.item === '-' ? ' · site ↗' : '') }));
      if (n.item !== '-') e.onclick = function () { openOrOut(n); };
      nl.appendChild(el('li', {}, [e]));
    });
    b.appendChild(nl);
    b.appendChild(el('h2', { 'class': 'h', text: 'Sources' }));
    var sl = el('ul', { 'class': 'nl' });
    it.sources.forEach(function (s) { sl.appendChild(el('li', {}, [el('a', { href: s.url, target: '_blank', rel: 'noopener', text: s.title })])); });
    b.appendChild(sl);
    b.appendChild(el('h2', { 'class': 'h', text: 'Projects' }));
    var pl = el('ul', { 'class': 'nl' });
    it.projects.forEach(function (p) {
      var target = null; data.items.forEach(function (o) { if (o.graph_id === p.id && o.kind !== 'explainer' && !target) target = o.id; });
      var e = target ? el('button', { type: 'button', text: p.title }) : el('a', { href: p.url, target: '_blank', rel: 'noopener', text: p.title });
      if (target) e.onclick = function () { go(target); };
      pl.appendChild(el('li', {}, [e]));
    });
    b.appendChild(pl);
  }

  function sourceText(it) {
    var t = it.sentence + '\n\n' + it.paragraph;
    it.sections.forEach(function (s) { t += '\n\n## ' + s.heading + '\n\n' + s.text; });
    return t;
  }
  function edit(it, b) {
    var mode = 'source'; try { mode = localStorage.getItem('osos-variant-editmode') || 'source'; } catch (e) {}
    b.appendChild(el('div', { 'class': 'notice' }, [el('strong', { text: 'Editor coming. ' }),
      'This view is read-only for now. On the public site Edit will open the editor read-only with a "Suggest a change" box. On the author\'s machine it will save into Git. Both open the same file: ',
      el('span', { 'class': 'mono', text: it.file }), '.']));
    var host = el('div', { 'class': 'edit' });
    var sw = el('div', { 'class': 'switch', role: 'group', 'aria-label': 'Editor type' });
    function draw() {
      host.textContent = '';
      [['source', 'Source'], ['rich', 'Rich text']].forEach(function (m) {
        var x = el('button', { type: 'button', 'aria-pressed': mode === m[0] ? 'true' : 'false', text: m[1] });
        x.onclick = function () { mode = m[0]; try { localStorage.setItem('osos-variant-editmode', mode); } catch (e) {} draw(); };
        if (!x.parentNode) sw.appendChild(x);
      });
    }
    sw.textContent = '';
    function paint() {
      sw.textContent = '';
      [['source', 'Source'], ['rich', 'Rich text']].forEach(function (m) {
        var x = el('button', { type: 'button', 'aria-pressed': mode === m[0] ? 'true' : 'false', text: m[1] });
        x.onclick = function () { mode = m[0]; try { localStorage.setItem('osos-variant-editmode', mode); } catch (e) {} paint(); pane(); };
        sw.appendChild(x);
      });
    }
    var area = el('div');
    function pane() {
      area.textContent = '';
      if (mode === 'source') {
        var ta = el('textarea', { readonly: 'readonly', 'aria-label': 'Source text (read-only)' }); ta.value = sourceText(it);
        var pv = el('div', { 'class': 'preview' }); pv.appendChild(el('p', { 'class': 'lead', text: it.sentence })); pv.appendChild(renderText(it.paragraph));
        it.sections.forEach(function (s) { pv.appendChild(el('h3', { text: s.heading })); pv.appendChild(renderText(s.text)); });
        area.appendChild(el('div', { 'class': 'panes' }, [ta, pv]));
      } else {
        area.appendChild(el('div', { 'class': 'toolbar' }, ['B', 'I', 'H1', 'H2', 'List', 'Link', 'Quote'].map(function (x) { return el('span', { text: x }); })));
        var pv2 = el('div', { 'class': 'preview', 'aria-label': 'Rich text (read-only)' }); pv2.appendChild(el('p', { 'class': 'lead', text: it.sentence })); pv2.appendChild(renderText(it.paragraph));
        it.sections.forEach(function (s) { pv2.appendChild(el('h3', { text: s.heading })); pv2.appendChild(renderText(s.text)); });
        area.appendChild(pv2);
      }
    }
    paint(); pane();
    b.appendChild(sw); b.appendChild(area);
    b.appendChild(el('p', { 'class': 'meta' }, [el('button', { type: 'button', 'class': 'btn', disabled: 'disabled', text: 'Save (editor coming)' }),
      el('a', { 'class': 'btn', href: GIT + '/src/branch/main/' + it.file, target: '_blank', rel: 'noopener', text: 'Open the file in Git' })]));
  }

  function history(it, b) {
    b.appendChild(el('p', { text: 'Last saved ' + it.changed + '. ' + it.ai_note }));
    b.appendChild(el('div', { 'class': 'notice' }, [el('strong', { text: 'Version slider coming. ' }), 'Until then, every save is a commit in Git: ']));
    b.appendChild(el('p', { 'class': 'meta' }, [
      el('a', { 'class': 'btn', href: GIT + '/commits/branch/main/' + it.file, target: '_blank', rel: 'noopener', text: 'All saved versions of this file' }),
      el('a', { 'class': 'btn', href: GIT + '/src/branch/main/' + it.file, target: '_blank', rel: 'noopener', text: 'Open the file in Git' }),
      el('a', { 'class': 'btn', href: it.site_url, target: '_blank', rel: 'noopener', text: 'Same page on the current site' })]));
  }

  function render() { if (!data) return; if (route.id) doc(); else home(); document.title = (route.id ? items[route.id].title + ' · ' : '') + 'OSOS (variant C)'; }

  var q = $('q'), res = $('results');
  q.addEventListener('input', function () {
    var s = q.value.trim().toLowerCase(); res.textContent = '';
    if (!s || !data) { res.hidden = true; return; }
    data.items.filter(function (o) { return (o.title + ' ' + o.sentence + ' ' + o.paragraph).toLowerCase().indexOf(s) >= 0; }).slice(0, 6).forEach(function (o) {
      var b = el('button', { type: 'button' }, [el('span', { text: o.title }), el('small', { text: o.sentence.slice(0, 90) })]);
      b.onclick = function () { res.hidden = true; q.value = ''; go(o.id); };
      res.appendChild(el('li', {}, [b]));
    });
    res.appendChild(el('li', {}, [el('a', { href: SITE + '/en/', style: 'display:block;padding:8px', text: 'Search all of the current site' })]));
    res.hidden = false;
  });
  document.addEventListener('click', function (e) { if (!e.target.closest('.search')) res.hidden = true; });

  fetch('../content.json').then(function (r) { return r.json(); }).then(function (d) {
    data = d; (d.extras || []).forEach(function (o) { items[o.id] = o; }); d.items.forEach(function (o) { items[o.id] = o; }); readHash(); render();
  }).catch(function () { app.textContent = 'The content file could not be loaded. Try ' + SITE + '/en/'; });
})();
