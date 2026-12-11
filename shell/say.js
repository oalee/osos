/* The one message box, everywhere (docs/CORE-EXPERIENCE.md section 3, T4): a text field, an optional name, three choices,
   Send. No account, no e-mail program, no cookies. It posts to /say (say/server.py). If /say does not answer, the box
   says "Writing to the author opens soon." instead of a form.
   window.OSOSsay.form({project, part, label, para, paraValue}) -> element. */
(function () {
  'use strict';
  var n = 0;
  function el(tag, attrs, kids) {
    var e = document.createElement(tag);
    for (var k in (attrs || {})) { if (k === 'text') e.textContent = attrs[k]; else if (k === 'class') e.className = attrs[k]; else e.setAttribute(k, attrs[k]); }
    (kids || []).forEach(function (c) { if (c) e.appendChild(typeof c === 'string' ? document.createTextNode(c) : c); });
    return e;
  }
  var KINDS = [['remark', 'A remark'], ['wrong', 'Something is wrong'], ['build', 'I want to build on this']];
  function form(o) {
    var uid = 'say' + (++n), box = el('div', { 'class': 'sayform' }), radios = [], kind0 = o.kind || 'remark';
    box.setKind = function (k) { kind0 = k; radios.forEach(function (r) { if (r.value === k) { r.checked = true; r.dispatchEvent(new Event('change')); } }); };
    box.appendChild(el('p', { 'class': 'ainote', text: 'Checking…' }));
    fetch('/say', { cache: 'no-store' }).then(function (r) { if (!r.ok) throw 0; return r.json(); }).then(function (j) { if (!j || j.ok !== true) throw 0; box.textContent = ''; fill(); })
      .catch(function () { box.textContent = ''; box.appendChild(el('p', { 'class': 'sayoff', role: 'status', text: 'Writing to the author opens soon.' })); });
    function fill() {
      var kind = kind0, fs = el('fieldset', { 'class': 'saykinds' }, [el('legend', { text: 'This is' })]);
      KINDS.forEach(function (k, i) {
        var r = el('input', { type: 'radio', name: uid + 'k', value: k[0], id: uid + 'k' + i });
        if (k[0] === kind) r.checked = true;
        r.onchange = function () { kind = k[0]; };
        radios.push(r);
        fs.appendChild(el('label', { 'class': 'saykind', 'for': uid + 'k' + i }, [r, el('span', { text: k[1] })]));
      });
      box.appendChild(fs);
      var pn = null;
      if (o.para) {
        pn = el('input', { type: 'text', id: uid + 'p', 'class': 'saytext', placeholder: 'for example 5.12', autocomplete: 'off', maxlength: '12' });
        if (o.paraValue) pn.value = o.paraValue;
        box.appendChild(el('label', { 'for': uid + 'p', text: 'Paragraph number (optional)' })); box.appendChild(pn);
      }
      var ta = el('textarea', { id: uid + 't', rows: '4', maxlength: '2000', 'class': 'saytext', placeholder: 'What do you want the author to know?' });
      box.appendChild(el('label', { 'for': uid + 't', text: 'Your message' })); box.appendChild(ta);
      var nm = el('input', { type: 'text', id: uid + 'n', 'class': 'saytext', maxlength: '60', autocomplete: 'off', placeholder: 'Leave empty to stay anonymous' });
      box.appendChild(el('label', { 'for': uid + 'n', text: 'Your name (optional; shown with your message if it is approved)' })); box.appendChild(nm);
      var hp = el('input', { type: 'text', name: 'website', tabindex: '-1', autocomplete: 'off', 'aria-hidden': 'true' });
      box.appendChild(el('div', { 'class': 'sayhp', 'aria-hidden': 'true' }, [hp]));
      var msg = el('p', { 'class': 'saymsg', role: 'status' }), go = el('button', { type: 'button', 'class': 'saygo', text: 'Send' });
      box.appendChild(el('div', { 'class': 'sayrow' }, [go, msg]));
      box.appendChild(el('p', { 'class': 'ainote', text: 'A person reads every message. It is private until the author approves it; then it shows under this part. No account, no e-mail address, nothing about your device is kept.' }));
      go.onclick = function () {
        var text = ta.value.trim(); msg.textContent = '';
        if (text.length < 2) { msg.textContent = 'Please write a few words.'; ta.focus(); return; }
        if (pn && pn.value.trim()) text = 'Paragraph ' + pn.value.trim() + ': ' + text;
        go.disabled = true;
        fetch('/say', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ project: o.project, part: o.part, kind: kind, text: text, name: nm.value.trim(), website: hp.value }) })
          .then(function (r) { return r.json().catch(function () { return {}; }).then(function (j) { return [r.status, j]; }); })
          .then(function (a) {
            if (a[0] === 200 && a[1].ok) {
              box.textContent = '';
              box.appendChild(el('p', { 'class': 'sayok', role: 'status', tabindex: '-1', text: 'Received at ' + a[1].time + '. A person will read it. It shows here once approved.' }));
              box.querySelector('.sayok').focus();
            } else { go.disabled = false; msg.textContent = a[1].error || 'It was not sent. Please try again.'; }
          }).catch(function () { go.disabled = false; msg.textContent = 'It was not sent. Please try again.'; });
      };
      ta.focus();
    }
    return box;
  }
  window.OSOSsay = { form: form };
})();
