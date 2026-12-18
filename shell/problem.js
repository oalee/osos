/* Problem pages. Three jobs (the positions of station 3 are the third; see below).
   1. The rail: marks the station in view (the rail is plain links, so the page works without this).
   2. Writing: me too, add your view, build on this, the Say box. Everything goes to /say (say/server.py) and waits for a person
      to approve it. The page holds no such control; they are put into their empty slots only when /say answers. While
      writing is off, nothing is drawn and nothing says "opens soon". Words come from site/problems-words.yml (data-words).
   Counts and approved views appear after the next build, so after sending we say "Received", not a new number. */
(function () {
  'use strict';
  var main = document.getElementById('prob');
  if (!main) return;
  var pid = main.getAttribute('data-id');
  var T = {}; try { T = JSON.parse(main.getAttribute('data-words') || '{}'); } catch (x) {}
  function fmt(t, o) { return String(t || '').replace(/\{(\w+)\}/g, function (m, k) { return o[k]; }); }
  var n = 0, ON = null, waiting = [];
  function el(tag, attrs, kids) {
    var e = document.createElement(tag);
    for (var k in (attrs || {})) { if (k === 'text') e.textContent = attrs[k]; else if (k === 'class') e.className = attrs[k]; else e.setAttribute(k, attrs[k]); }
    (kids || []).forEach(function (c) { if (c) e.appendChild(typeof c === 'string' ? document.createTextNode(c) : c); });
    return e;
  }
  function probe(cb) {
    if (ON !== null) return cb(ON);
    waiting.push(cb);
    if (waiting.length > 1) return;
    fetch('/say', { cache: 'no-store' }).then(function (r) { if (!r.ok) throw 0; return r.json(); })
      .then(function (j) { if (!j || j.ok !== true) throw 0; ON = true; })
      .catch(function () { ON = false; })
      .then(function () { var w = waiting; waiting = []; w.forEach(function (f) { f(ON); }); });
  }
  function post(body) {
    return fetch('/say', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })
      .then(function (r) { return r.json().catch(function () { return {}; }).then(function (j) { return [r.status, j]; }); });
  }
  /* a form: spec = {kind, part, target, title (bool), titleLabel, textLabel, textPlaceholder, minText, send} */
  function form(spec) {
    var uid = 'pf' + (++n), box = el('div', { 'class': 'sayform' });
    var ti = null;
    if (spec.title) {
      ti = el('input', { type: 'text', id: uid + 'ti', 'class': 'saytext', maxlength: '120', autocomplete: 'off', placeholder: spec.titlePlaceholder || '' });
      box.appendChild(el('label', { 'for': uid + 'ti', text: spec.titleLabel })); box.appendChild(ti);
    }
    var ta = el('textarea', { id: uid + 't', rows: '4', maxlength: '2000', 'class': 'saytext', placeholder: spec.textPlaceholder || '' });
    box.appendChild(el('label', { 'for': uid + 't', text: spec.textLabel })); box.appendChild(ta);
    var nm = { value: '' };   /* no free-text name: a guest pseudonym from the shared generator (stream D) when it is on the page */
    var guest = window.OSOSguest && window.OSOSguest.name ? window.OSOSguest.name() : '';
    if (guest) { nm.value = guest; box.appendChild(el('p', { 'class': 'ainote', text: fmt(T.shown_as, { name: guest }) })); }
    var hp = el('input', { type: 'text', name: 'website', tabindex: '-1', autocomplete: 'off', 'aria-hidden': 'true' });
    box.appendChild(el('div', { 'class': 'sayhp', 'aria-hidden': 'true' }, [hp]));
    var msg = el('p', { 'class': 'saymsg', role: 'status' }), go = el('button', { type: 'button', 'class': 'saygo', text: spec.button || T.send });
    box.appendChild(el('div', { 'class': 'sayrow' }, [go, msg]));
    box.appendChild(el('p', { 'class': 'ainote', text: T.form_note }));
    go.onclick = function () {
      var text = ta.value.trim(), title = ti ? ti.value.trim() : ''; msg.textContent = '';
      if (ti && title.length < 4) { msg.textContent = T.title_short; ti.focus(); return; }
      if (text.length < (spec.minText || 2)) { msg.textContent = T.text_short; ta.focus(); return; }
      go.disabled = true;
      post({ project: 'problems', part: spec.part, kind: spec.kind, target: spec.target || '', title: title, text: text, name: nm.value.trim(), website: hp.value })
        .then(function (a) {
          if (a[0] === 200 && a[1].ok) {
            box.textContent = '';
            var ok = el('p', { 'class': 'sayok', role: 'status', tabindex: '-1', text: fmt(T.received, { time: a[1].time }) });
            box.appendChild(ok); ok.focus();
          } else { go.disabled = false; msg.textContent = a[1].error || T.sending_failed; }
        }).catch(function () { go.disabled = false; msg.textContent = T.sending_failed; });
    };
    return box;
  }
  /* a button that opens a form below it; it exists only while writing is on */
  function opener(label, holder, spec, cls) {
    var btn = el('button', { type: 'button', 'class': cls, 'aria-expanded': 'false', text: label }), open = null;
    holder.appendChild(btn);
    var box = el('div', {}); holder.appendChild(box);
    btn.onclick = function () {
      if (open) { open.hidden = !open.hidden; btn.setAttribute('aria-expanded', open.hidden ? 'false' : 'true'); return; }
      btn.setAttribute('aria-expanded', 'true');
      var f = form(spec); box.appendChild(f); open = f; var t = f.querySelector('input,textarea'); if (t) t.focus();
    };
  }
  function slots(name) { return Array.prototype.slice.call(document.querySelectorAll('.slot[data-slot="' + name + '"]')); }

  function writing() {
    if (!pid) return;
    slots('metoo').forEach(function (h) {

      var mt = el('button', { type: 'button', 'class': 'metoo', 'aria-pressed': 'false' }, [el('span', { 'class': 'mt', text: T.metoo })]);
      var help = el('span', { 'class': 'metoohelp', text: T.metoo_help });
      function mark() { mt.setAttribute('aria-pressed', 'true'); mt.disabled = true; mt.querySelector('.mt').textContent = T.metoo_done; help.textContent = T.metoo_received; }
      mt.onclick = function () {
        mt.disabled = true;
        post({ project: 'problems', part: pid, kind: 'metoo', text: '' }).then(function (a) {
          if (a[0] === 200 && a[1].ok) { mark(); }
          else { mt.disabled = false; help.textContent = a[1].error || T.sending_failed; }
        }).catch(function () { mt.disabled = false; help.textContent = T.sending_failed; });
      };
      h.appendChild(mt); h.appendChild(help);
    });
    slots('addview').forEach(function (h) {
      opener(T.addview, h, { kind: 'view', part: pid, textLabel: T.your_view, textPlaceholder: T.view_ph }, 'addview');
    });
    slots('buildon').forEach(function (h) {
      opener(T.buildon, h, { kind: 'buildon', part: pid, target: h.getAttribute('data-slug'), textLabel: T.build_label, textPlaceholder: T.build_ph }, 'buildon');
    });
    slots('say').forEach(function (h) {   /* the one Say box, aimed at the project of this problem (docs/CONNECTIONS.md H2) */
      if (!window.OSOSsay) return;
      h.appendChild(el('h3', { 'class': 'sub', text: T.say_h }));
      h.appendChild(window.OSOSsay.form({ project: h.getAttribute('data-project'), part: h.getAttribute('data-part') }));
    });
  }
  if (slots('metoo').length || slots('addview').length || slots('buildon').length || slots('say').length) probe(function (on) { if (on) writing(); });

  /* positions (station 3): one at a time, answers kept in localStorage on this device only. Nothing here sends anything.
     Without this script the page shows every position with its reasons as a plain list. */
  var box = document.getElementById('posbox');
  if (box) (function () {
    var items = Array.prototype.slice.call(box.querySelectorAll('li.pos')), key = 'osos.pos.' + pid, mine = {}, cur = 0;
    try { mine = JSON.parse(localStorage.getItem(key) || '{}') || {}; } catch (x) { mine = {}; }
    var remember = el('input', {type: 'checkbox'});
    box.querySelector('.posnav').appendChild(el('label', {}, [remember,
      document.documentElement.lang === 'fa' ? ' پاسخ‌ها روی این دستگاه بماند' : ' Remember my answers on this device']));
    function save() { if (remember.checked) try { localStorage.setItem(key, JSON.stringify(mine)); } catch (x) {} }
    remember.onchange = function () {
      if (remember.checked) save();
      else try { localStorage.removeItem(key); } catch (x) {}
    };
    var CH = [['agree', T.pos_agree], ['disagree', T.pos_disagree], ['unsure', T.pos_unsure]];
    var back = el('button', { type: 'button', 'class': 'posbtn', text: '\u2039 ' + T.pos_back });
    var next = el('button', { type: 'button', 'class': 'posbtn', text: T.pos_next + ' \u203a' });
    box.querySelector('.posnav').appendChild(back); box.querySelector('.posnav').appendChild(next);
    var you = box.querySelector('.posyou');
    function paint(li) {
      var sid = li.getAttribute('data-id');
      Array.prototype.forEach.call(li.querySelectorAll('.posctl .choice'), function (b) { b.setAttribute('aria-pressed', mine[sid] === b.getAttribute('data-v') ? 'true' : 'false'); });
    }
    items.forEach(function (li) {
      var sid = li.getAttribute('data-id'), ctl = li.querySelector('.posctl'), grp = el('div', { role: 'group', 'aria-label': T.pos_group, 'class': 'choices' });
      CH.forEach(function (c) {
        var b = el('button', { type: 'button', 'class': 'choice', 'data-v': c[0], 'aria-pressed': 'false', text: c[1] });
        b.onclick = function () {
          if (mine[sid] === c[0]) delete mine[sid]; else { mine[sid] = c[0]; li.classList.add('open'); tog.textContent = T.pos_hide; tog.setAttribute('aria-expanded', 'true'); }
          save(); paint(li); summary();
        };
        grp.appendChild(b);
      });
      var tog = el('button', { type: 'button', 'class': 'posbtn soft', 'aria-expanded': 'false', text: T.pos_show });
      tog.onclick = function () { var o = li.classList.toggle('open'); tog.textContent = o ? T.pos_hide : T.pos_show; tog.setAttribute('aria-expanded', o ? 'true' : 'false'); };
      ctl.appendChild(grp); ctl.appendChild(tog); paint(li);
      if (mine[sid]) { li.classList.add('open'); tog.textContent = T.pos_hide; tog.setAttribute('aria-expanded', 'true'); }
    });
    function summary() {
      you.textContent = '';
      var c = { agree: 0, disagree: 0, unsure: 0 }, k = 0, rest = [];
      items.forEach(function (li, i) {
        var v = mine[li.getAttribute('data-id')]; if (!v) return; c[v]++; k++;
        if (v === 'disagree' && li.getAttribute('data-props')) rest.push(i + 1);
      });
      you.appendChild(el('h3', { 'class': 'sub', text: T.you_h }));
      you.appendChild(el('p', { 'class': 'muted', text: T.you_local }));
      if (!k) { you.appendChild(el('p', { text: T.you_none })); return; }
      you.appendChild(el('p', { 'class': 'yousum', text: fmt(T.you_sum, { k: k, n: items.length, a: c.agree, d: c.disagree, u: c.unsure }) }));
      rest.forEach(function (n) {
        you.appendChild(el('p', { 'class': 'yourest' }, [fmt(T.you_rest, { n: n }) + ' ', el('a', { href: '#proposals', text: '\u203a' })]));
      });
      var clr = el('button', { type: 'button', 'class': 'posbtn soft', text: T.you_clear });
      clr.onclick = function () { mine = {}; try { localStorage.removeItem(key); } catch (x) {} items.forEach(paint); summary(); var m = el('p', { 'class': 'saymsg', role: 'status', text: T.you_cleared }); you.appendChild(m); };
      you.appendChild(clr);
    }
    function show(i) {
      cur = Math.max(0, Math.min(items.length - 1, i));
      items.forEach(function (li, j) { li.classList.toggle('cur', j === cur); });
      back.disabled = cur === 0; next.disabled = cur === items.length - 1;
    }
    back.onclick = function () { show(cur - 1); };
    next.onclick = function () { show(cur + 1); };
    function fromHash() { var m = /^#pos-(\w+)$/.exec(location.hash || ''); if (m) items.forEach(function (li, j) { if (li.getAttribute('data-id') === m[1]) show(j); }); }
    window.addEventListener('hashchange', fromHash);
    box.classList.add('js'); show(0); summary(); fromHash();
  })();

  /* scroll-spy: the station nearest the top of the screen is "current" in the rail */
  var links = Array.prototype.slice.call(document.querySelectorAll('.prail a[data-st]'));
  if (links.length && 'IntersectionObserver' in window) {
    var secs = links.map(function (a) { return document.getElementById(a.getAttribute('data-st')); }).filter(Boolean), cur = null;
    function setCur(id) {
      if (id === cur) return; cur = id;
      links.forEach(function (a) { if (a.getAttribute('data-st') === id) a.setAttribute('aria-current', 'true'); else a.removeAttribute('aria-current'); });
    }
    function pick() {
      var best = secs[0], line = window.innerHeight * 0.3;
      secs.forEach(function (s) { if (s.getBoundingClientRect().top <= line) best = s; });
      if (window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 4) best = secs[secs.length - 1];   /* the last station may be too short to reach the top */
      setCur(best.id);
    }
    var io = new IntersectionObserver(pick, { threshold: [0, 0.1, 0.5, 1] });
    secs.forEach(function (s) { io.observe(s); });
    window.addEventListener('scroll', pick, { passive: true });
    pick();
  }
})();
