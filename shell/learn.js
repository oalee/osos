/* Education (docs/DESIGN-2026-12-16-PLATFORMS.md section 4). Plain JS. The data and every word come from window.OSOS_LEARN, written by tools/learn_pages.py
   from site/learn/. Ticks and answers stay in localStorage on this device and are never sent. AI draft, not reviewed by a person. */
/* The history timeline on /what-is-science/ (tools/history_timeline.py): the part labels become buttons; choosing one marks the steps that fed it. Enhancement only. */
(function () {
  'use strict';
  var bar = document.querySelector('.hparts'); if (!bar) return;
  var from = {}; try { from = JSON.parse(bar.getAttribute('data-from') || '{}'); } catch (e) {}
  var lists = document.querySelectorAll('.hist'), state = bar.querySelector('.hstate'), cur = null, FAD = '\u06F0\u06F1\u06F2\u06F3\u06F4\u06F5\u06F6\u06F7\u06F8\u06F9';
  var fa = document.documentElement.lang === 'fa';
  function n(x) { x = String(x); return fa ? x.replace(/[0-9]/g, function (c) { return FAD[+c]; }) : x; }
  Array.prototype.forEach.call(document.querySelectorAll('.hist .hpart, .hparts .hpart'), function (sp) {
    var b = document.createElement('button'); b.type = 'button'; b.className = 'hpart'; b.setAttribute('data-part', sp.getAttribute('data-part')); b.setAttribute('aria-pressed', 'false'); b.textContent = sp.textContent;
    sp.parentNode.replaceChild(b, sp);
  });
  function show() {
    var ids = cur ? from[cur] || [] : [];
    Array.prototype.forEach.call(lists, function (l) { l.classList.toggle('hmarking', !!cur); });
    Array.prototype.forEach.call(document.querySelectorAll('.hcard'), function (c) { c.classList.toggle('hmark', ids.indexOf(c.getAttribute('data-step')) >= 0); });
    Array.prototype.forEach.call(document.querySelectorAll('button.hpart'), function (b) { b.setAttribute('aria-pressed', b.getAttribute('data-part') === cur ? 'true' : 'false'); });
    state.textContent = cur ? bar.getAttribute('data-marked').replace('{n}', n(ids.length)) + ' ' + bar.getAttribute('data-clear') : '';
  }
  document.addEventListener('click', function (ev) {
    var b = ev.target.closest && ev.target.closest('button.hpart'); if (!b) return;
    var k = b.getAttribute('data-part'); cur = cur === k ? null : k; show();
  });
})();
(function () {
  'use strict';
  var D = window.OSOS_LEARN; if (!D) return;
  var W = D.words || {}, KEY = 'osos.learn.done';
  function el(tag, attrs, kids) {
    var e = document.createElement(tag);
    for (var k in (attrs || {})) { if (k === 'text') e.textContent = attrs[k]; else if (k === 'class') e.className = attrs[k]; else e.setAttribute(k, attrs[k]); }
    (kids || []).forEach(function (c) { e.appendChild(typeof c === 'string' ? document.createTextNode(c) : c); });
    return e;
  }
  var FAD = '۰۱۲۳۴۵۶۷۸۹';
  function dg(s) { return D.lang === 'fa' ? String(s).replace(/[0-9]/g, function (c) { return FAD[+c]; }) : String(s); }
  function fmt(s, o) { for (var k in o) s = s.replace('{' + k + '}', o[k]); return s; }
  function done() {
    try {
      var values = JSON.parse(localStorage.getItem(KEY));
      if (Array.isArray(values)) return values;
    } catch (e) {}
    return [];
  }
  function tick(key) { var d = done(); if (d.indexOf(key) < 0) { d.push(key); try { localStorage.setItem(KEY, JSON.stringify(d)); } catch (e) {} } }
  var q = new URLSearchParams(location.search);

  /* the path page: a tick on the steps done on this device */
  if (D.mode === 'part') return;
  var B = W.browse;
  if (D.mode === 'path') {
    function progress() {
      var dn = done(), first, count = 0;
      var rows = document.querySelectorAll('.ladder li');
      rows.forEach(function (li, i) {
        var complete = dn.indexOf(li.getAttribute('data-key')) >= 0;
        li.classList.toggle('ldone', complete);
        li.querySelector('.ltick').hidden = !complete;
        if (complete) count++;
        else if (!first) first = i + 1;
      });
      var start = document.querySelector('.lbegin');
      if (!start || !B) return;
      start.href = rows[(first || 1) - 1].querySelector('a').href;
      start.textContent = !first ? B.reset_read : count ? fmt(B.resume, {n:first}) : B.start;
      document.getElementById('lprogress').textContent = !count ? B.saved : first ?
        fmt(B.marked, {n:count, total:rows.length}) : B.completed;
    }
    progress();
    window.addEventListener('pageshow', progress);
    return;
  }

  // Match the site's word folding. Local titles and course context work offline.
  if (B && (D.mode === 'home' || D.mode === 'wiki')) {
    var input = document.getElementById('lq'), results = document.getElementById('lhits');
    var clear = document.getElementById('lclear'), status = document.getElementById('lcount');
    var content = document.getElementById('lbody');
    var catalog = (D.steps || []).map(function (s) {
      return {title:s.title, url:s.url + '?path=' + s.path, kind:fmt(B.lesson, {n:s.n, total:s.total, course:s.pathTitle})};
    }).concat((D.parts || []).map(function (s) {
      return {title:s.title, url:s.url, info:s.info, kind:W['kind_' + s.kind]};
    }), D.library);
    function fold(value) {
      return value.toLowerCase().normalize('NFKD').replace(/\p{M}/gu, '')
        .replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
    }
    catalog.forEach(function (s) {
      s.name = fold(s.title);
      s.words = s.name + ' ' + fold(s.info || '');
    });
    function find(showAll) {
      var raw = input.value.trim(), term = fold(raw);
      results.textContent = status.textContent = '';
      results.hidden = clear.hidden = !raw;
      if (content) content.hidden = !!raw;
      if (!raw) return;
      var terms = term.split(' ');
      var matches = term ? catalog.filter(function (s) {
        return terms.every(function (t) { return s.words.includes(t); });
      }) : [];
      function rank(s) {
        if (s.name === term) return 0;
        if (s.name.startsWith(term)) return 1;
        return terms.every(function (t) { return s.name.includes(t); }) ? 2 : 3;
      }
      matches.sort(function (a,b) { return rank(a)-rank(b); });
      var wiki = D.mode === 'wiki';
      status.textContent = !matches.length ? (wiki ? B.wiki_empty : B.empty) :
        matches.length === 1 ? (wiki ? B.single_wiki : B.single) :
        fmt(wiki ? B.matches_wiki : B.matches, {n:matches.length});
      var shown = showAll ? matches : matches.slice(0,8);
      shown.forEach(function (s) {
        var link = el('a', {href:s.url}, [el('strong', {text:s.title}), el('span', {'class':'lmeta', text:s.kind})]);
        results.appendChild(el('li', {}, [link]));
      });
      if (shown.length < matches.length) {
        var more = el('button', {type:'button', 'class':'lbtn', text:fmt(B.all_results,{n:matches.length})});
        more.onclick = function () { find(true); results.querySelectorAll('a')[shown.length].focus(); };
        results.appendChild(el('li', {}, [more]));
      }
      var query = new URLSearchParams({q:raw});
      results.appendChild(el('li', {}, [el('a', {href:'/' + D.lang + '/search/#' + query, text:B.search_site})]));
    }
    function changed() {
      try { history.replaceState(Object.assign({}, history.state, {lesson: input.value}), ''); } catch (e) {}
      find(false);
    }
    function reset() { input.value = ''; changed(); }
    clear.onclick = function () { reset(); input.focus(); };
    input.addEventListener('input', changed);
    input.form.addEventListener('submit', function (ev) {
      ev.preventDefault();
      if (!results.hidden) results.querySelector('a').focus();
    });
    function navigate(ev) {
      if (results.hidden || ev.isComposing) return;
      if (ev.key === 'Escape') { ev.preventDefault(); clear.onclick(); return; }
      if (ev.key !== 'ArrowDown' && ev.key !== 'ArrowUp') return;
      var controls = [input].concat(Array.from(results.querySelectorAll('a,button')));
      var at = controls.indexOf(ev.target) + (ev.key === 'ArrowDown' ? 1 : -1);
      if (controls[at]) { ev.preventDefault(); controls[at].focus(); }
    }
    input.addEventListener('keydown', navigate);
    results.addEventListener('keydown', navigate);
    var courses = document.querySelector('.lsections a[href$="#courses"]');
    if (courses && content) courses.addEventListener('click', reset);
    window.addEventListener('pageshow', function () {
      input.value = (history.state || {}).lesson || '';
      find(false);
    });
    return;
  }

  /* the Education page: the box searches lesson pages only and says where a hit sits in its path */
  if (D.mode === 'home') {
    var box = document.getElementById('lq'), hits = document.getElementById('lhits'), body = document.getElementById('lbody');
    function findLesson() {
      var t = box.value.trim().toLowerCase(); hits.textContent = '';
      if (!t) { hits.hidden = true; body.hidden = false; return; }
      body.hidden = true; hits.hidden = false;
      var found = D.steps.filter(function (s) { return s.title.toLowerCase().indexOf(t) >= 0; });
      var pf = (D.parts || []).filter(function (s) { return (s.title + ' ' + s.info).toLowerCase().indexOf(t) >= 0; });
      pf.forEach(function (s) {
        hits.appendChild(el('li', {}, [el('a', { href: s.url, text: s.title }), el('span', { 'class': 'lmeta', text: ' ' + W['kind_' + s.kind] })]));
      });
      found.forEach(function (s) {
        var b = s.n - 1, tpl = b === 0 ? W.in_path_0 : b === 1 ? W.in_path_1 : W.in_path;
        hits.appendChild(el('li', {}, [el('a', { href: s.url + '?path=' + s.path, text: s.title }), el('span', { 'class': 'lmeta', text: ' ' + dg(fmt(tpl, { n: s.n, path: s.pathTitle, b: b })) })]));
      });
      if (!found.length && !pf.length) hits.appendChild(el('li', { 'class': 'lnone', text: W.no_hit }));
    }
    box.addEventListener('input', function () {
      history.replaceState(Object.assign({}, history.state, {lesson: box.value}), '');
      findLesson();
    });
    window.addEventListener('pageshow', function () {
      box.value = (history.state || {}).lesson || '';
      findLesson();
    });
    return;
  }

  /* a step page */
  var main = document.querySelector('main') || document.querySelector('[role="main"]'); if (!main) return;
  var article = main.querySelector('article') || main;
  var pid = q.get('path'), path = null, idx = -1;
  (D.paths || []).forEach(function (p) { if (p.id === pid) { path = p; } });
  if (path) path.steps.forEach(function (s, i) { if (s.key === D.key) idx = i; });
  if (idx < 0) path = null;
  var FADIG = function (n) { return document.documentElement.lang === 'fa' ? String(n).replace(/\d/g, function (d) { return '\u06F0\u06F1\u06F2\u06F3\u06F4\u06F5\u06F6\u06F7\u06F8\u06F9'.charAt(d); }) : String(n); };
  var checks = D.checks || [];

  if (path) {
    // Keep the validated course when the reader switches languages mid-lesson.
    document.querySelectorAll('a.langsw, #ob-lang').forEach(function (a) {
      var twin = new URL(a.href, location.href);
      if (twin.pathname.slice(3) !== location.pathname.slice(3)) return;
      twin.searchParams.set('path', path.id);
      a.href = twin.href;
    });
    var steps = path.steps, prev = steps[idx - 1], next = steps[idx + 1], cur = steps[idx];
    var strip = el('nav', { 'class': 'lstrip', 'aria-label': path.title }, [
      el('a', { 'class': 'lpath', href: D.home + path.id + '/', text: path.title }),
      el('span', { 'class': 'lstep', text: dg(fmt(W.step_of, { n: idx + 1, m: steps.length })) }),
      prev ? el('a', { 'class': 'lbtn', rel: 'prev', href: prev.url + '?path=' + path.id, text: '‹ ' + W.prev }) : el('span', { 'class': 'lbtn off', 'aria-hidden': 'true', text: '‹ ' + W.prev }),
      next ? el('a', { 'class': 'lbtn', rel: 'next', href: next.url + '?path=' + path.id, text: W.next + ' ›' }) : el('a', { 'class': 'lbtn', href: D.home + path.id + '/', text: W.back })
    ]);
    if (cur.academic) strip.appendChild(el('span', { 'class': 'lswitch' }, [el('span', { 'aria-current': 'true', text: W.everyone }), ' / ', el('a', { href: cur.academic, text: W.academic })]));
    if (B) {
      var joins = document.querySelector('.ljoins');
      if (joins) joins.hidden = true;
      if (prev) strip.querySelector('[rel=prev]').setAttribute('aria-label', W.prev + ' · ' + prev.title);
      if (next) strip.querySelector('[rel=next]').setAttribute('aria-label', W.next + ' · ' + next.title);
    }
    // The case layout owns its grid. Keep course navigation outside the columns.
    if (main.id === 'case') main.parentNode.insertBefore(strip, main);
    else main.insertBefore(strip, main.firstChild);
    if (checks.length) strip.appendChild(el('a', { 'class': 'lskip', href: '#check', text: W.check_skip }));
  }

  /* an outside video (I-058): a card; the maker's player loads only when the reader taps (no-cookie form), nothing before */
  var o = D.outside;
  if (o && (path || true)) {
    var yt = (o.url.match(/(?:youtu\.be\/|youtube\.com\/(?:watch\?v=|embed\/|shorts\/))([\w-]{11})/) || [])[1];
    var card = el('section', { 'class': 'lvideo', 'aria-label': W.outside }, [
      el('h2', { text: W.outside }),
      el('dl', {}, [
        el('dt', { text: W.outside_by }), el('dd', { text: o.by }), el('dt', { text: W.outside_len }), el('dd', { text: fmt(W.minutes, { n: o.minutes }) }),
        el('dt', { text: W.outside_lang }), el('dd', { text: o.lang }), el('dt', { text: W.outside_cap }), el('dd', { text: o.captions + (/fa|farsi|persian/i.test(o.captions) ? '' : ' (' + W.outside_nocap + ')') }),
        el('dt', { text: W.outside_covers }), el('dd', { text: o.covers })
      ]),
      el('p', { 'class': 'lmeta', text: o.licence + ' · ' + W.outside_note })
    ]);
    var acts = el('p', { 'class': 'lacts' });
    if (yt) {
      var play = el('button', { type: 'button', 'class': 'lbtn', text: W.outside_play });
      play.onclick = function () {
        var f = el('iframe', { src: 'https://www.youtube-nocookie.com/embed/' + yt + '?rel=0', title: o.by, allow: 'encrypted-media; picture-in-picture', allowfullscreen: 'allowfullscreen', referrerpolicy: 'strict-origin-when-cross-origin', loading: 'lazy' });
        play.replaceWith(f);
      };
      acts.appendChild(play);
    }
    acts.appendChild(el('a', { 'class': 'lbtn', href: o.url, rel: 'noopener', target: '_blank', text: W.outside_open }));
    card.appendChild(acts);
    var h1 = article.querySelector('h1'); (h1 && h1.parentNode ? h1.parentNode : article).insertBefore(card, h1 ? h1.nextSibling : article.firstChild);
  }

  /* the questions: shown at the end of the step; the answer comes at once with the reason */
  if (checks.length) {
    var wrapSec = el('section', { 'class': 'lcheck', id: 'check' });
    var sec = el('details', { 'class': 'lcheckbox' }, [el('summary', { text: W.check_n.replace('{n}', FADIG(checks.length)) }), el('p', { 'class': 'lmeta', text: W.check_hint + ' ' + W.ai_draft })]);
    wrapSec.appendChild(sec);
    var openCheck = function () { if (location.hash === '#check') sec.open = true; };
    window.addEventListener('hashchange', openCheck); openCheck();
    var answered = 0;
    checks.forEach(function (c, qi) {
      var fs = el('fieldset', {}, [el('legend', { text: (qi + 1) + '. ' + c.q })]), out = el('p', { 'class': 'lfeed', 'aria-live': 'polite' });
      c.options.forEach(function (op, oi) {
        var id = 'lq' + qi + '-' + oi, inp = el('input', { type: 'radio', name: 'lq' + qi, id: id, value: oi });
        inp.addEventListener('change', function () {
          var ok = oi === c.answer; out.textContent = ''; out.className = 'lfeed ' + (ok ? 'lright' : 'lwrong');
          out.appendChild(el('strong', { text: (ok ? W.right : W.wrong) + ' ' }));
          out.appendChild(document.createTextNode(c.options[c.answer] + '. ' + W.reason + ' ' + c.reason + ' '));
          if (c.anchor) out.appendChild(el('a', { href: '#' + c.anchor, text: B ? B.passage : '↓' }));
          answered++;
        });
        fs.appendChild(el('div', { 'class': 'lopt' }, [inp, el('label', { 'for': id, text: op })]));
      });
      fs.appendChild(out); sec.appendChild(fs);
    });
    article.parentNode.insertBefore(wrapSec, article.nextSibling);
  }

  /* Move on / Stay here (only inside a path) */
  if (path) {
    var go = next ? next.url + '?path=' + path.id : D.home + path.id + '/';
    var mv = el('a', { 'class': 'lbtn lprimary', href: go, text: next ? W.move_on : W.last });
    mv.addEventListener('click', function () { tick(D.key); });
    var stay = el('a', { 'class': 'lbtn', href: '#main', text: W.stay });
    var anchor = document.getElementById('check') || article;
    var box2 = el('section', { 'class': 'lmove' }, [el('p', { 'class': 'lacts' }, [mv, stay]), el('p', { 'class': 'lmeta', text: W.deeper + '. ' + W.deeper_note })]);
    if (B) {
      mv.textContent = next ? B.move : B.finish;
      box2.querySelector('.lmeta').textContent = B.keep;
      if (next) box2.insertBefore(el('p', {'class':'lnext', text:B.next_lesson + ' · ' + next.title}), box2.firstChild);
      if (main.id === 'case') { anchor = main; stay.href = '#case'; }
    }
    var watch = B && main.querySelector('.vp-watch');
    if (watch) watch.appendChild(box2);
    else anchor.parentNode.insertBefore(box2, anchor.nextSibling);
  }
})();
