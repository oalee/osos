/* Invited guests: the greeting, the author's question, and the reply box on a record page (tools/field.py pages).
   The invite token travels in the address (?i=...) and is kept for this visit; every link inside the field keeps it.
   Replies go to /say (say/server.py), which refuses them without a valid invite. No token, no box. */
(function () {
  'use strict';
  var KEY = 'osos.chipin', tok = '';
  try {
    var m = /[?&]i=([A-Za-z0-9_-]{16,80})/.exec(location.search);
    if (m) { tok = m[1]; try { sessionStorage.setItem(KEY, tok); } catch (e) {} history.replaceState(null, '', location.pathname); }
    else { try { tok = sessionStorage.getItem(KEY) || ''; } catch (e) {} }
  } catch (e) {}
  function el(tag, attrs, kids) {
    var e = document.createElement(tag);
    for (var k in (attrs || {})) { if (k === 'text') e.textContent = attrs[k]; else if (k === 'class') e.className = attrs[k]; else e.setAttribute(k, attrs[k]); }
    (kids || []).forEach(function (c) { if (c) e.appendChild(typeof c === 'string' ? document.createTextNode(c) : c); });
    return e;
  }
  var root = document.getElementById('chip'); if (!root) return;
  var who = document.getElementById('whoami'), startq = document.getElementById('startq'), box = document.getElementById('replybox');
  function closed(msg) { if (box) { box.textContent = ''; box.appendChild(el('p', { 'class': 'muted', text: msg })); } }
  if (!tok) { closed('Replies through this guest link require an invitation.'); return; }
  fetch('/say?invite=' + encodeURIComponent(tok), { cache: 'no-store' }).then(function (r) { if (!r.ok) throw 0; return r.json(); }).then(function (j) {
    var inv = j && j.invite;
    if (!inv) { try { sessionStorage.removeItem(KEY); } catch (e) {} closed('Replies through this guest link require an invitation.'); return; }
    if (who) { who.hidden = false; who.textContent = ''; who.appendChild(document.createTextNode('You are here as ')); who.appendChild(el('b', { text: inv.pseudonym })); who.appendChild(document.createTextNode('. Your real name is not stored.')); }
    var q = inv.question || {};
    if (startq && q.text && !root.getAttribute('data-record')) {
      startq.hidden = false; startq.textContent = '';
      var href = q.record ? '/en/record/' + q.record.replace('/', '-').toLowerCase() + '/' : null;
      if (href) startq.appendChild(el('a', { 'class': 'cbtn', href: href, text: 'Start here: ' + q.text }));
      else {
        var who2 = root.getAttribute('data-profile-name');
        if (who2) startq.appendChild(el('span', { 'class': 'cqwho', text: who2 + ' asks' }));
        startq.appendChild(el('span', { 'class': 'lead cq', text: q.text }));
      }
    }
    var bl = document.getElementById('backlink');
    if (bl && inv.field) { try { JSON.parse(root.getAttribute('data-fields') || '[]').forEach(function (f) { if (f[0] === inv.field) { bl.href = '/en/field/' + f[0] + '/'; bl.textContent = '\u2039 ' + f[1]; } }); } catch (e) {} }
    if (bl && inv.profile && !inv.field) { bl.href = '/en/profile/' + inv.profile + '/'; bl.textContent = '\u2039 Back to the ideas'; }
    if (root.getAttribute('data-record') && box) reply(inv);
  }).catch(function () { closed('Replying is not open right now.'); });

  function reply(inv) {
    var rec = root.getAttribute('data-record'), ver = root.getAttribute('data-version') || '', kind = '', sent = null;
    box.textContent = '';
    var wrap = el('div', { 'class': 'rbox' });
    wrap.appendChild(el('h2', { text: 'Your reply' }));
    var kinds = el('div', { 'class': 'rkinds', role: 'group', 'aria-label': 'What kind of reply' }), btns = [];
    [['wrong', 'Something is wrong'], ['missing', 'Something is missing'], ['agree', 'I agree']].forEach(function (k) {
      var b = el('button', { type: 'button', 'class': 'rkind', 'aria-pressed': 'false', text: k[1] });
      b.onclick = function () { kind = k[0]; btns.forEach(function (x) { x.setAttribute('aria-pressed', x === b ? 'true' : 'false'); }); show(); };
      btns.push(b); kinds.appendChild(b);
    });
    wrap.appendChild(kinds);
    var fields = el('div', {}), t1 = el('textarea', { id: 'r1', maxlength: '2000' }), t2 = el('textarea', { id: 'r2', maxlength: '2000' });
    var l1 = el('label', { 'for': 'r1' }), l2 = el('label', { 'for': 'r2', text: 'What should it say instead? (optional)' });
    fields.appendChild(l1); fields.appendChild(t1); fields.appendChild(l2); fields.appendChild(t2);
    fields.hidden = true; wrap.appendChild(fields);
    var msg = el('p', { 'class': 'rmsg', role: 'status' }), go = el('button', { type: 'button', 'class': 'cbtn', text: 'Send' });
    var row = el('div', { 'class': 'rrow' }, [go, msg]); row.hidden = true; wrap.appendChild(row);
    wrap.appendChild(el('p', { 'class': 'muted', text: 'The author reads it first. It shows here under ' + inv.pseudonym + ' when he approves it.' }));
    function show() {
      fields.hidden = false; row.hidden = false; msg.textContent = '';
      l1.textContent = kind === 'wrong' ? 'What is wrong?' : kind === 'missing' ? 'What is missing?' : 'Why? (optional)';
      t2.hidden = l2.hidden = kind !== 'wrong';
    }
    go.onclick = function () {
      var text = t1.value.trim();
      if (kind !== 'agree' && text.length < 2) { msg.textContent = 'Please write a few words.'; t1.focus(); return; }
      go.disabled = true; msg.textContent = '';
      fetch('/say', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ project: 'reply', part: rec, kind: kind, text: text, proposed: kind === 'wrong' ? t2.value.trim() : '', version: ver, invite: tok }) })
        .then(function (r) { return r.json().catch(function () { return {}; }).then(function (j) { return [r.status, j]; }); })
        .then(function (a) {
          if (a[0] === 200 && a[1].ok) { sent = a[1]; done(); }
          else { go.disabled = false; msg.textContent = a[1].error || 'It was not sent. Please try again.'; }
        }).catch(function () { go.disabled = false; msg.textContent = 'It was not sent. Please try again.'; });
    };
    function done() {
      box.textContent = '';
      var p = el('p', { 'class': 'rdone', role: 'status', tabindex: '-1' });
      p.appendChild(document.createTextNode('Sent. The author reads it first; it shows here under ' + inv.pseudonym + ' when he approves it. '));
      var u = el('button', { type: 'button', text: 'Undo' });
      u.onclick = function () {
        u.disabled = true;
        fetch('/say', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ project: 'reply', part: sent.id, kind: 'undo', invite: tok }) })
          .then(function () { reply(inv); });
      };
      p.appendChild(u); box.appendChild(p); p.focus({ preventScroll: true });
    }
    box.appendChild(wrap);
  }
  /* inside the field the token is kept by the session, so links stay plain */
})();
