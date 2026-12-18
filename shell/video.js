/* The video page (tools/video_pages.py): the pipeline picture opens one step at a time, a scene's picture plays that scene,
   and "Suggest a change" sends a word-by-word change of a scene's text to the message door (say/server.py, project "open",
   kind "edit": field, base, old, new; text = why). Without this file the page still reads: every step is open, and
   "Suggest a change" is a link to the text in Git. No cookies; the pen name key is the one the Explorer uses. */
(function () {
  'use strict';
  var D = {}; try { D = JSON.parse(document.getElementById('vp-data').textContent); } catch (e) { return; }
  var W = D.w || {}, PEN = 'osos.pen';
  document.documentElement.classList.add('vp-js');
  function el(tag, attrs, kids) {
    var e = document.createElement(tag);
    for (var k in (attrs || {})) { if (k === 'text') e.textContent = attrs[k]; else if (k === 'class') e.className = attrs[k]; else e.setAttribute(k, attrs[k]); }
    (kids || []).forEach(function (c) { if (c) e.appendChild(typeof c === 'string' ? document.createTextNode(c) : c); });
    return e;
  }

  /* ---- the pipeline: one open step (the script at first); a second press closes it */
  var nodes = [].slice.call(document.querySelectorAll('.vp-node'));
  function show(btn, on) {
    btn.setAttribute('aria-expanded', on ? 'true' : 'false');
    var p = document.getElementById(btn.getAttribute('aria-controls')); if (p) p.hidden = !on;
  }
  nodes.forEach(function (b, i) {
    show(b, i === 0);
    b.addEventListener('click', function () {
      var open = b.getAttribute('aria-expanded') === 'true';
      nodes.forEach(function (x) { show(x, false); });
      show(b, !open);
    });
    b.addEventListener('keydown', function (ev) {   /* arrow keys move along the row, in reading direction */
      var rtl = document.documentElement.dir === 'rtl', step = 0;
      if (ev.key === 'ArrowRight' || ev.key === 'ArrowDown') step = (ev.key === 'ArrowRight' && rtl) ? -1 : 1;
      if (ev.key === 'ArrowLeft' || ev.key === 'ArrowUp') step = (ev.key === 'ArrowLeft' && rtl) ? 1 : -1;
      if (step && nodes[i + step]) { ev.preventDefault(); nodes[i + step].focus(); }
    });
  });

  /* ---- a scene's picture plays that scene */
  var video = document.getElementById('vp-video');
  [].forEach.call(document.querySelectorAll('.vp-play'), function (b) {
    if (!video) return;
    b.addEventListener('click', function () {
      video.scrollIntoView({ block: 'center' });
      var t = parseFloat(b.getAttribute('data-t')) || 0;
      var go = function () { video.currentTime = t; var p = video.play(); if (p && p.catch) p.catch(function () {}); video.focus(); };
      if (video.readyState >= 1) go(); else { video.addEventListener('loadedmetadata', go, { once: true }); video.load(); }
    });
  });

  /* ---- word diff: longest common run of words; what left is <del>, what came is <ins> */
  function words(s) { return s.trim().split(/\s+/).filter(Boolean); }
  function diff(a, b) {
    var n = a.length, m = b.length, t = [], i, j;
    for (i = 0; i <= n; i++) { t.push(new Uint16Array(m + 1)); }
    for (i = n - 1; i >= 0; i--) for (j = m - 1; j >= 0; j--) t[i][j] = a[i] === b[j] ? t[i + 1][j + 1] + 1 : Math.max(t[i + 1][j], t[i][j + 1]);
    var out = []; i = 0; j = 0;
    function push(k, w) { var l = out[out.length - 1]; if (l && l[0] === k) l[1].push(w); else out.push([k, [w]]); }
    while (i < n && j < m) { if (a[i] === b[j]) { push('same', a[i]); i++; j++; } else if (t[i + 1][j] >= t[i][j + 1]) push('del', a[i++]); else push('ins', b[j++]); }
    while (i < n) push('del', a[i++]);
    while (j < m) push('ins', b[j++]);
    return out;
  }
  function drawDiff(box, oldT, newT) {
    box.textContent = '';
    if (words(oldT).join(' ') === words(newT).join(' ')) { box.className = 'vp-diff vp-empty'; box.textContent = W.sg_none; return false; }
    box.className = 'vp-diff';
    diff(words(oldT), words(newT)).forEach(function (r) {
      var txt = r[1].join(' ');
      box.appendChild(r[0] === 'same' ? document.createTextNode(txt) : el(r[0], { text: txt }));
      box.appendChild(document.createTextNode(' '));
    });
    return true;
  }

  /* ---- is sending open here? one question for the page */
  var state = null, waiting = [];
  function probe(cb) {
    if (state) return cb(state);
    waiting.push(cb); if (waiting.length > 1) return;
    fetch('/say', { cache: 'no-store' }).then(function (r) { if (!r.ok) throw 0; return r.json(); })
      .then(function (j) { state = { open: !!(j && j.ok && j.open && !j.paused_until && (j.kinds || []).indexOf(D.kind) >= 0) }; })
      .catch(function () { state = { open: false }; })
      .then(function () { var w = waiting; waiting = []; w.forEach(function (f) { f(state); }); });
  }
  function pen() { try { return localStorage.getItem(PEN + '.consent') === '1' ? localStorage.getItem(PEN) || '' : ''; } catch (e) { return ''; } }

  /* ---- suggest a change to one scene's text */
  var uid = 0;
  [].forEach.call(document.querySelectorAll('.vp-suggest'), function (a) {
    a.setAttribute('role', 'button'); a.setAttribute('aria-expanded', 'false');
    var form = null;
    a.addEventListener('click', function (ev) { ev.preventDefault(); toggle(); });
    a.addEventListener('keydown', function (ev) { if (ev.key === ' ') { ev.preventDefault(); toggle(); } });
    function toggle() {
      if (form) { form.remove(); form = null; a.setAttribute('aria-expanded', 'false'); a.focus(); return; }
      var scene = a.closest('.vp-scene'), narr = scene.querySelector('.vp-narr'), oldT = narr.textContent, id = 'vps' + (++uid);
      var ta = el('textarea', { id: id + 't', maxlength: String(D.max), dir: 'auto' }); ta.value = oldT;
      var box = el('div', { 'class': 'vp-diff vp-empty', id: id + 'd', 'aria-live': 'polite', text: W.sg_none });
      var why = el('input', { type: 'text', id: id + 'w', maxlength: '200', autocomplete: 'off', dir: 'auto' });
      var hp = el('input', { type: 'text', name: 'website', tabindex: '-1', autocomplete: 'off' });
      var remember = el('input', { type: 'checkbox' });
      var send = el('button', { type: 'button', 'class': 'vp-btn vp-primary', text: W.sg_send, disabled: '' });
      var close = el('button', { type: 'button', 'class': 'vp-linkbtn', text: W.sg_cancel });
      var msg = el('p', { 'class': 'vp-fmsg', role: 'status' });
      var note = el('p', { 'class': 'vp-fnote', role: 'status', text: W.sg_checking });
      form = el('div', { 'class': 'vp-form', role: 'group', 'aria-label': W.sg_label.replace('{n}', a.getAttribute('data-nn')) }, [
        el('label', { 'for': id + 't', text: W.sg_label.replace('{n}', a.getAttribute('data-nn')) }), ta,
        el('label', { 'for': id + 'd', text: W.sg_diff }), box,
        el('label', { 'for': id + 'w', text: W.sg_why }), why,
        el('div', { 'class': 'vp-hp', 'aria-hidden': 'true' }, [hp]),
        el('label', {}, [remember, D.lang === 'fa' ? ' مرا روی این دستگاه به خاطر بسپار' : ' Remember me on this device']),
        el('div', { 'class': 'vp-formrow' }, [send, close, msg]), note]);
      a.parentNode.insertAdjacentElement('afterend', form);
      a.setAttribute('aria-expanded', 'true');
      var open = false, changed = false;
      function ready() { send.disabled = !(open && changed); }
      ta.addEventListener('input', function () { changed = drawDiff(box, oldT, ta.value); msg.textContent = ''; ready(); });
      close.addEventListener('click', toggle);
      probe(function (s) {
        open = s.open; note.textContent = open ? W.sg_open : W.sg_closed; if (!open) note.className = 'vp-fnote vp-closed'; ready();
      });
      send.addEventListener('click', function () {
        var newT = ta.value.trim().replace(/\s+/g, ' ');
        if (!changed || !newT) { msg.textContent = W.sg_same; return; }
        send.disabled = true; msg.textContent = '';
        fetch('/say', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({
          project: 'open', part: D.part, kind: D.kind, field: narr.getAttribute('data-field'), base: D.base, old: oldT, 'new': newT,
          text: why.value.trim(), pen: pen(), website: hp.value }) })
          .then(function (r) { return r.json().catch(function () { return {}; }).then(function (j) { return [r.status, j]; }); })
          .then(function (x) {
            if (x[0] === 200 && x[1].ok) {
              try { if (remember.checked && x[1].pen) {
                localStorage.setItem(PEN + '.consent', '1');
                localStorage.setItem(PEN, x[1].pen);
              } } catch (e) { /* no storage: the name lasts for this message only */ }
              var keep = el('div', { 'class': 'vp-diff' }); drawDiff(keep, oldT, newT);
              var done = el('div', { 'class': 'vp-sent', role: 'status', tabindex: '-1' }, [el('span', { text: W.sg_sent.replace('{name}', x[1].pseudonym || '') + ' ' }), el('bdi', { dir: 'ltr', text: x[1].receipt || '' }), ' ', el('a', { href: '/' + D.lang + '/contribute/status/', text: W.sg_mine })]);
              form.replaceWith(done); done.insertAdjacentElement('afterend', keep); form = null;
              a.setAttribute('aria-expanded', 'false'); a.setAttribute('aria-disabled', 'true'); a.style.display = 'none'; done.focus();
            } else { send.disabled = false; msg.textContent = x[1].error || W.sg_fail; }
          }).catch(function () { send.disabled = false; msg.textContent = W.sg_fail; });
      });
      ta.focus();
    }
  });
})();
