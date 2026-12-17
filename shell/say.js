/* The one message box, everywhere (docs/CORE-EXPERIENCE.md section 3, T4): a text field, an optional name, three choices,
   Send. No account, no e-mail program, no cookies. It posts to /say (say/server.py). If /say does not answer, the box
   says "Writing to the author opens soon." instead of a form.
   window.OSOSsay.form({project, part, label, para, paraValue}) -> element. */
(function () {
  'use strict';
  var n = 0, FA = document.documentElement.lang === 'fa';
  /* Farsi words of the box: AI draft (claude-sonnet-5-5), not reviewed by a native speaker. */
  var W = FA ? { checking: 'در حال بررسی…', off: 'نوشتن برای نویسنده به‌زودی باز می‌شود.', thisis: 'این یک', remark: 'نکته است', wrong: 'اشتباه است', build: 'می‌خواهم روی این بنا کنم',
    para: 'شمارهٔ بند (اختیاری)', parap: 'برای نمونه 5.12', msgl: 'پیام شما', msgp: 'می‌خواهید نویسنده چه چیزی بداند؟', namel: 'نام شما (اختیاری؛ اگر پیام تأیید شود همراه آن نشان داده می‌شود)', namep: 'برای ناشناس ماندن خالی بگذارید',
    send: 'فرستادن', few: 'لطفاً چند کلمه بنویسید.', note: 'یک انسان هر پیام را می‌خواند. تا وقتی نویسنده تأیید نکرده خصوصی است؛ بعد زیر همین بخش نشان داده می‌شود. حساب کاربری، نشانی ایمیل یا چیزی دربارهٔ دستگاه شما نگه داشته نمی‌شود.',
    got: 'دریافت شد در ', got2: '. یک انسان آن را می‌خواند. پس از تأیید اینجا نشان داده می‌شود.', fail: 'فرستاده نشد. لطفاً دوباره تلاش کنید.' } : null;
  function X(k, d) { return W && W[k] != null ? W[k] : d; }
  var ON = null, waiting = [];
  function probe(cb) {   /* one answer for the whole page: is the message service open? */
    if (ON !== null) return cb(ON);
    waiting.push(cb);
    if (waiting.length > 1) return;
    fetch('/say', { cache: 'no-store' }).then(function (r) { if (!r.ok) throw 0; return r.json(); })
      .then(function (j) { if (!j || j.ok !== true) throw 0; ON = true; })
      .catch(function () { ON = false; })
      .then(function () { var w = waiting; waiting = []; w.forEach(function (f) { f(ON); }); });
  }
  /* J9: an invited reviewer (her link was opened in the writing space, which keeps the token in this browser) is known here: no name field, she writes as her made-up name. */
  var INV = null, invWait = [];
  function token() { try { return sessionStorage.getItem('osos.chipin') || localStorage.getItem('osos-editor-i') || ''; } catch (e) { return ''; } }
  function invite(cb) {
    if (INV !== null) return cb(INV.inv ? INV : { inv: null });
    var tok = token(); if (!tok) { INV = { inv: null }; return cb(INV); }
    invWait.push(cb); if (invWait.length > 1) return;
    fetch('/say?invite=' + encodeURIComponent(tok), { cache: 'no-store' }).then(function (r) { if (!r.ok) throw 0; return r.json(); })
      .then(function (j) { INV = { inv: j && j.invite && j.invite.pseudonym ? j.invite : null, tok: tok }; })
      .catch(function () { INV = { inv: null }; })
      .then(function () { var w = invWait; invWait = []; w.forEach(function (f) { f(INV); }); });
  }
  function el(tag, attrs, kids) {
    var e = document.createElement(tag);
    for (var k in (attrs || {})) { if (k === 'text') e.textContent = attrs[k]; else if (k === 'class') e.className = attrs[k]; else e.setAttribute(k, attrs[k]); }
    (kids || []).forEach(function (c) { if (c) e.appendChild(typeof c === 'string' ? document.createTextNode(c) : c); });
    return e;
  }
  var KINDS = [['remark', X('remark', 'A remark')], ['wrong', X('wrong', 'Something is wrong')], ['build', X('build', 'I want to build on this')]];
  function form(o) {
    var uid = 'say' + (++n), box = el('div', { 'class': 'sayform' }), radios = [], kind0 = o.kind || 'remark';
    box.setKind = function (k) { kind0 = k; radios.forEach(function (r) { if (r.value === k) { r.checked = true; r.dispatchEvent(new Event('change')); } }); };
    box.appendChild(el('p', { 'class': 'ainote', text: X('checking', 'Checking…') }));
    probe(function (on) { invite(function (iv) {
      box.textContent = '';
      if (on) fill(iv.inv ? iv : null);
      else if (iv.inv || token()) box.appendChild(el('p', { 'class': 'sayoff', role: 'status' }, ['Writing from this page is not open yet. To tell the author something now, use ', el('a', { href: '/edit/', text: 'Discussion in the writing space' }), '.']));
      else box.appendChild(el('p', { 'class': 'sayoff', role: 'status', text: X('off', 'Writing to the author opens soon.') }));
    }); });
    function fill(iv) {
      var kind = kind0, fs = el('fieldset', { 'class': 'saykinds' }, [el('legend', { text: X('thisis', 'This is') })]);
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
        pn = el('input', { type: 'text', id: uid + 'p', 'class': 'saytext', placeholder: X('parap', 'for example 5.12'), autocomplete: 'off', maxlength: '12' });
        if (o.paraValue) pn.value = o.paraValue;
        box.appendChild(el('label', { 'for': uid + 'p', text: X('para', 'Paragraph number (optional)') })); box.appendChild(pn);
      }
      var ta = el('textarea', { id: uid + 't', rows: '4', maxlength: '2000', 'class': 'saytext', placeholder: X('msgp', 'What do you want the author to know?') });
      box.appendChild(el('label', { 'for': uid + 't', text: X('msgl', 'Your message') })); box.appendChild(ta);
      var nm = el('input', { type: 'text', id: uid + 'n', 'class': 'saytext', maxlength: '60', autocomplete: 'off', placeholder: X('namep', 'Leave empty to stay anonymous') });
      if (iv) box.appendChild(el('p', { 'class': 'saywho' }, ['You write as ', el('b', { text: iv.inv.pseudonym }), '. The author answers in the writing space (the Discussion of the chapter), not here. For private remarks, write in the writing space.']));
      else { box.appendChild(el('label', { 'for': uid + 'n', text: X('namel', 'Your name (optional; shown with your message if it is approved)') })); box.appendChild(nm); }
      var hp = el('input', { type: 'text', name: 'website', tabindex: '-1', autocomplete: 'off', 'aria-hidden': 'true' });
      box.appendChild(el('div', { 'class': 'sayhp', 'aria-hidden': 'true' }, [hp]));
      var msg = el('p', { 'class': 'saymsg', role: 'status' }), go = el('button', { type: 'button', 'class': 'saygo', text: X('send', 'Send') });
      box.appendChild(el('div', { 'class': 'sayrow' }, [go, msg]));
      if (iv) box.appendChild(el('p', { 'class': 'ainote' }, ['This box is not the private writing space. A message sent here is read by a person, and once the author approves it, it can show under this part for everyone. What you write in the ', el('a', { href: '/edit/', text: 'writing space' }), ' is not public.']));
      else box.appendChild(el('p', { 'class': 'ainote', text: X('note', 'A person reads every message. It is private until the author approves it; then it shows under this part. No account, no e-mail address, nothing about your device is kept.') }));
      go.onclick = function () {
        var text = ta.value.trim(); msg.textContent = '';
        if (text.length < 2) { msg.textContent = X('few', 'Please write a few words.'); ta.focus(); return; }
        if (pn && pn.value.trim()) text = 'Paragraph ' + pn.value.trim() + ': ' + text;
        go.disabled = true;
        fetch('/say', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ project: o.project, part: o.part, kind: kind, text: text, name: iv ? '' : nm.value.trim(), invite: iv ? iv.tok : undefined, website: hp.value }) })
          .then(function (r) { return r.json().catch(function () { return {}; }).then(function (j) { return [r.status, j]; }); })
          .then(function (a) {
            if (a[0] === 200 && a[1].ok) {
              box.textContent = '';
              box.appendChild(el('p', { 'class': 'sayok', role: 'status', tabindex: '-1', text: W ? W.got + a[1].time + W.got2 : 'Received at ' + a[1].time + '. A person will read it. It shows here once approved.' }));
              box.querySelector('.sayok').focus();
            } else { go.disabled = false; msg.textContent = a[1].error || X('fail', 'It was not sent. Please try again.'); }
          }).catch(function () { go.disabled = false; msg.textContent = X('fail', 'It was not sent. Please try again.'); });
      };
      if (!o.nofocus) ta.focus();   /* a form built on page load must not take focus or scroll */
    }
    return box;
  }
  window.OSOSsay = { form: form, probe: probe, off: function () { return X('off', 'Writing to the author opens soon.'); }, fail: function () { return X('fail', 'It was not sent. Please try again.'); } };
})();
