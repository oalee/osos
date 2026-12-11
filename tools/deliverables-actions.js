/* Test & approve on the PREVIEW only (127.0.0.1 / localhost). On the live site this script returns at once:
   the public sees the deliverables read-only. Buttons need the localhost write endpoint of the dashboard server
   (/api/project_deliverables, /api/deliverable) and a verifier role answered by that server. Built by tools/deliverables.py. */
(function () {
  var h = location.hostname;
  if (h !== '127.0.0.1' && h !== 'localhost') return;
  var m = location.pathname.match(/\/projects\/([^\/]+)\//);
  if (!m) return;
  var LOCAL = location.protocol + '//' + h + ':8090';   /* the dashboard on the same machine as the preview */
  var slug = m[1], API = (function () { try { return localStorage.getItem('osos.delivApi') || LOCAL; } catch (e) { return LOCAL; } })();
  function el(t, c, x) { var e = document.createElement(t); if (c) e.className = c; if (x) e.textContent = x; return e; }
  function post(path, body) {
    return fetch(API + path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })
      .then(function (r) { return r.json().then(function (j) { if (!r.ok) throw new Error(j.error || r.status); return j; }); });
  }
  function style() {
    var s = el('style'); s.textContent =
      '.deliv-actions{position:sticky;bottom:0;margin:.8rem -1rem -.8rem;padding:.6rem 1rem;border-top:1px solid var(--line);background:var(--panel);border-radius:0 0 10px 10px;display:flex;flex-wrap:wrap;gap:.5rem;align-items:center}' +
      '.deliv-actions button{font:inherit;min-height:44px;padding:0 1.1rem;border:1px solid var(--accent);border-radius:8px;background:transparent;color:var(--accent);cursor:pointer}' +
      '.deliv-actions button.go{font-weight:600;background:var(--accent);color:var(--panel)}.deliv-actions textarea{width:100%;min-height:4.5rem;font:inherit;color:inherit;background:transparent;border:1px solid var(--line);border-radius:6px;padding:.4rem}' +
      '.deliv-actions .msg{flex:1 1 100%;font-weight:600}.deliv .deliv-preview{font-size:.85rem;color:var(--muted);margin:.2rem 0}';
    document.head.appendChild(style.done = s);
  }
  fetch(API + '/api/project_deliverables?project=' + encodeURIComponent(slug))
    .then(function (r) { return r.json(); })
    .then(function (d) {
      if (!d || !d.can_verify) return;
      style();
      var dc = document.querySelector('.deliv .dcount'); if (dc) { var np = el('p', 'deliv-preview', 'Only you see the Approve buttons.'); dc.parentNode.insertBefore(np, dc.nextSibling); }
      var by = {}; (d.items || []).forEach(function (i) { by[i.id] = i; });
      document.querySelectorAll('.deliv-block').forEach(function (b) {
        var t = b.getAttribute('data-id'), it = by[t];
        if (!it) return;
        var slot = b.querySelector('.dtestslot');
        if (slot && it.open && /^https?:/.test(it.open)) {
          var tl = el('a', 'dtry', b.getAttribute('data-test-label') || 'Test it'); tl.href = it.open; slot.className = 'dtestslot'; slot.textContent = ''; slot.appendChild(tl);
        }
        var box = el('div', 'deliv-actions'), msg = el('div', 'msg');
        function chip(txt) { var c = b.querySelector('.dhead .dchip'); if (c) c.textContent = txt; }
        function done(txt, undo, chipTxt) {
          box.innerHTML = ''; if (chipTxt) chip(chipTxt); msg = el('div', 'msg', txt); box.appendChild(msg);
          if (undo) { var u = el('button', '', 'Undo'); u.onclick = function () { run('/api/deliverable/undo', {}, 'Undone. Reload the page to see the buttons again.', false, 'Ready to test'); }; box.appendChild(u); }
        }
        function run(path, extra, ok, undo, chipTxt) {
          var body = Object.assign({ project: slug, id: it.id }, extra);
          post(path, body).then(function () { done(ok, undo, chipTxt); }).catch(function (e) { msg.textContent = 'Not saved: ' + e.message; });
        }
        if (it.status === 'ready') {
          var a = el('button', 'go', 'Approve'), s = el('button', '', 'Request changes'), note = el('textarea'), send = el('button', 'go', 'Send back');
          note.placeholder = 'What must change (required)'; note.hidden = send.hidden = true;
          a.onclick = function () { run('/api/deliverable', { verdict: 'approve' }, 'Approved', true, 'Approved'); };
          s.onclick = function () { note.hidden = send.hidden = false; note.focus(); };
          send.onclick = function () { if (!note.value.trim()) { msg.textContent = 'A note is required.'; return; } run('/api/deliverable', { verdict: 'sendback', note: note.value }, 'Changes requested', true, 'Changes requested'); };
          [a, s, note, send].forEach(function (x) { box.appendChild(x); });
        } else if (it.can_undo) {
          var u = el('button', '', 'Undo ' + (it.status === 'approved' ? 'approval' : 'request for changes'));
          u.onclick = function () { run('/api/deliverable/undo', {}, 'Undone. Reload the page to see the buttons again.', false, 'Ready to test'); };
          box.appendChild(u);
        } else return;
        box.appendChild(msg);
        b.appendChild(box);
      });
    }).catch(function () { /* endpoint not running: read-only */ });
})();
