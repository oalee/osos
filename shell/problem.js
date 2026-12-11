/* Problem pages: me too, add your view, build on this, raise a problem. Everything goes to /say (say/server.py) and waits
   for a person to approve it. If /say does not answer, every box says "Writing to the author opens soon." and nothing is sent.
   Counts and approved views appear after the next build, so after sending we say "Received", not a new number. */
(function () {
  'use strict';
  var main = document.getElementById('prob');
  if (!main) return;
  var pid = main.getAttribute('data-id');
  var n = 0, ON = null, waiting = [];
  function el(tag, attrs, kids) {
    var e = document.createElement(tag);
    for (var k in (attrs || {})) { if (k === 'text') e.textContent = attrs[k]; else if (k === 'class') e.className = attrs[k]; else e.setAttribute(k, attrs[k]); }
    (kids || []).forEach(function (c) { if (c) e.appendChild(typeof c === 'string' ? document.createTextNode(c) : c); });
    return e;
  }
  var OFF = 'Writing to the author opens soon.';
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
    if (guest) { nm.value = guest; box.appendChild(el('p', { 'class': 'ainote', text: 'Shown as ' + guest + ' if approved.' })); }
    var hp = el('input', { type: 'text', name: 'website', tabindex: '-1', autocomplete: 'off', 'aria-hidden': 'true' });
    box.appendChild(el('div', { 'class': 'sayhp', 'aria-hidden': 'true' }, [hp]));
    var msg = el('p', { 'class': 'saymsg', role: 'status' }), go = el('button', { type: 'button', 'class': 'saygo', text: spec.button || 'Send' });
    box.appendChild(el('div', { 'class': 'sayrow' }, [go, msg]));
    box.appendChild(el('p', { 'class': 'ainote', text: 'A person reads every message. It is private until the author approves it. No account, no e-mail address, nothing about your device is kept.' }));
    go.onclick = function () {
      var text = ta.value.trim(), title = ti ? ti.value.trim() : ''; msg.textContent = '';
      if (ti && title.length < 4) { msg.textContent = 'Please write a short title.'; ti.focus(); return; }
      if (text.length < (spec.minText || 2)) { msg.textContent = 'Please write a few words.'; ta.focus(); return; }
      go.disabled = true;
      post({ project: 'problems', part: spec.part, kind: spec.kind, target: spec.target || '', title: title, text: text, name: nm.value.trim(), website: hp.value })
        .then(function (a) {
          if (a[0] === 200 && a[1].ok) {
            box.textContent = '';
            var ok = el('p', { 'class': 'sayok', role: 'status', tabindex: '-1', text: 'Received at ' + a[1].time + '. A person will read it. It shows here once approved and the page is rebuilt.' });
            box.appendChild(ok); ok.focus();
          } else { go.disabled = false; msg.textContent = a[1].error || 'It was not sent. Please try again.'; }
        }).catch(function () { go.disabled = false; msg.textContent = 'It was not sent. Please try again.'; });
    };
    return box;
  }
  /* a button that opens a form below it, or the honest "opens soon" line */
  function opener(btn, holder, spec) {
    var open = null;
    btn.onclick = function () {
      if (open) { open.hidden = !open.hidden; btn.setAttribute('aria-expanded', open.hidden ? 'false' : 'true'); return; }
      btn.setAttribute('aria-expanded', 'true');
      var wrap = el('div', {}, [el('p', { 'class': 'ainote', text: 'Checking…' })]); holder.appendChild(wrap); open = wrap;
      probe(function (on) {
        wrap.textContent = '';
        if (!on) wrap.appendChild(el('p', { 'class': 'sayoff', role: 'status', text: OFF }));
        else { var f = form(spec); wrap.appendChild(f); var t = f.querySelector('input,textarea'); if (t) t.focus(); }
      });
    };
  }

  if (pid) {
    var mt = document.getElementById('metoo'), help = document.getElementById('metoohelp'), key = 'osos.metoo.' + pid;
    var done = false; try { done = localStorage.getItem(key) === '1'; } catch (e) {}
    function mark() { mt.setAttribute('aria-pressed', 'true'); mt.disabled = true; mt.querySelector('.mt').textContent = 'You said me too'; help.textContent = 'Received. A person approves it, and the count changes after the next build.'; }
    if (done) mark();
    mt.onclick = function () {
      probe(function (on) {
        if (!on) { help.textContent = OFF; help.setAttribute('role', 'status'); return; }
        mt.disabled = true;
        post({ project: 'problems', part: pid, kind: 'metoo', text: '' }).then(function (a) {
          if (a[0] === 200 && a[1].ok) { try { localStorage.setItem(key, '1'); } catch (e) {} mark(); }
          else { mt.disabled = false; help.textContent = a[1].error || 'It was not sent. Please try again.'; }
        }).catch(function () { mt.disabled = false; help.textContent = 'It was not sent. Please try again.'; });
      });
    };
    opener(document.getElementById('addview'), document.getElementById('viewbox'), { kind: 'view', part: pid, textLabel: 'Your view', textPlaceholder: 'What do you think about this problem, or about how to solve it?' });
    Array.prototype.forEach.call(document.querySelectorAll('button.buildon'), function (b) {
      var holder = el('div', { 'class': 'bobox' }); b.parentNode.parentNode.appendChild(holder);
      opener(b, holder, { kind: 'buildon', part: pid, target: b.getAttribute('data-slug'), textLabel: 'How would you like to build on this?', textPlaceholder: 'What can you do, check or add? You do not need to be an expert.' });
    });
  } else {
    opener(document.getElementById('raise'), document.getElementById('raisebox'), { kind: 'newproblem', part: 'new', title: true, titleLabel: 'The problem in a few words', titlePlaceholder: 'for example: I cannot find out who runs this account', textLabel: 'One or two sentences: what is the problem?', textPlaceholder: 'Say what happens and why it matters to you.', minText: 10, button: 'Send this problem' });
  }
  /* the one Say box, aimed at the project of this problem (docs/CONNECTIONS.md H2) */
  var sb = document.getElementById('saybox');
  if (sb && window.OSOSsay) { sb.textContent = ''; sb.appendChild(window.OSOSsay.form({ project: sb.getAttribute('data-project'), part: sb.getAttribute('data-part') })); }
})();
