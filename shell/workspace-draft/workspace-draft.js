/* The paper workspace MOCK: tabs, "see it as", the change flow and the two forms. Nothing is stored or sent anywhere.
   AI draft (claude-fable-5-2), not reviewed by a person. */
(function () {
  'use strict';
  var root = document.querySelector('.wsd'); if (!root) return;
  var $ = function (s, el) { return (el || root).querySelector(s); };
  var $$ = function (s, el) { return Array.prototype.slice.call((el || root).querySelectorAll(s)); };
  var FLOW = ['editor', 'copy', 'send', 'sent'];
  var toastTimer;

  function toast(msg) {
    var t = $('#wsd-toast'); t.textContent = msg; t.hidden = false;
    clearTimeout(toastTimer); toastTimer = setTimeout(function () { t.hidden = true; }, 5200);
  }
  function show(panel) {                         // a tab of the paper, or a step of the flow
    var flow = FLOW.indexOf(panel) >= 0;
    root.dataset.view = flow ? panel : 'home';
    $$('.wsd-panel').forEach(function (p) { p.hidden = p.dataset.panel !== panel; });
    $$('.wsd-tabs [role=tab]').forEach(function (b) { b.setAttribute('aria-selected', String(b.dataset.tab === panel)); });
    if (flow) window.scrollTo(0, 0);
  }
  function go(where) { show(where === 'home' ? 'read' : where); }

  root.addEventListener('click', function (e) {
    var t = e.target.closest('[data-tab],[data-go],[data-tabto],[data-noop],[data-report],[data-st],[data-d],[data-all]');
    if (!t || !root.contains(t)) return;
    if (t.dataset.tab) return show(t.dataset.tab);
    if (t.dataset.go) { e.preventDefault(); return go(t.dataset.go); }
    if (t.dataset.tabto) {
      var href = t.getAttribute('href') || '';
      show(t.dataset.tabto);
      if (href.length > 1) { e.preventDefault(); var el = document.getElementById(href.slice(1)); if (el) el.scrollIntoView({ block: 'center' }); }
      else { e.preventDefault(); $('.wsd-tabs').scrollIntoView(); }
      return;
    }
    if (t.dataset.noop !== undefined && t.dataset.noop) { e.preventDefault(); return toast('In this mock: ' + t.dataset.noop); }
    if (t.dataset.report !== undefined) return openReport(t.dataset.report);
    if (t.dataset.st) return triage(t);
    if (t.dataset.d) return decide(t.closest('.wsd-diff'), t.dataset.d);
    if (t.dataset.all) { $$('.wsd-diff', t.closest('.wsd-cr')).forEach(function (d) { decide(d, t.dataset.all, true); }); toast('All of it is now in the paper. Quiet Heron is named beside both paragraphs.'); }
  });

  $('#wsd-as').addEventListener('change', function () { root.dataset.as = this.value; });
  $('#wsd-rtl').addEventListener('click', function () {
    var on = document.documentElement.dir !== 'rtl';
    document.documentElement.dir = on ? 'rtl' : 'ltr'; this.setAttribute('aria-pressed', String(on));
  });
  $('#wsd-try').addEventListener('click', function () { $('#wsd-as').value = 'guest'; root.dataset.as = 'guest'; toast('You are now a guest in the practice room.'); });

  /* ---- the author decides, paragraph by paragraph ---- */
  function decide(diff, how, quiet) {
    var why = '';
    if (how === 'declined') { why = window.prompt('Why not? (the person who proposed it reads this)', '') || ''; if (!why.trim()) return toast('A change is declined with a reason.'); }
    diff.dataset.state = how;
    $('.wsd-decide', diff).hidden = true;
    var d = $('.wsd-decided', diff); d.hidden = false;
    d.textContent = how === 'accepted' ? 'Accepted by the author. Now in the paper, credited to the person who proposed it.' : 'Declined by the author: ' + why.trim();
    var left = $$('.wsd-diff', diff.closest('.wsd-cr')).filter(function (x) { return !x.dataset.state; }).length;
    if (!left) { var st = $('header .wsd-st', diff.closest('.wsd-cr')); st.textContent = 'Decided'; st.className = 'wsd-st st-fixed'; var a = $('.wsd-all', diff.closest('.wsd-cr')); if (a) a.hidden = true; }
    if (!quiet && how === 'accepted') toast('Accepted. The rest stays open.');
  }
  function triage(btn) {
    var li = btn.closest('li'), st = $('.wsd-st', li), k = btn.dataset.st, why = '';
    if (k === 'not') { why = window.prompt('Why is it not an error? (shown with the report)', '') || ''; if (!why.trim()) return toast('"Not an error" needs a reason.'); }
    st.textContent = { confirmed: 'Confirmed', not: 'Not an error', dup: 'Same as another' }[k];
    st.className = 'wsd-st ' + (k === 'confirmed' ? 'st-confirmed' : '');
    if (why) { var s = document.createElement('small'); s.textContent = ' · the author: "' + why.trim() + '"'; $('small', li).appendChild(s); }
    btn.parentNode.hidden = true;
  }

  /* ---- report an error ---- */
  var dlg = $('#wsd-report');
  function openReport(where) {
    $('#wsd-r-where').value = where || ''; $('#wsd-r-what').value = ''; $('#wsd-r-how').value = '';
    var sel = String(window.getSelection ? window.getSelection() : '').trim();
    $('#wsd-r-quote').value = sel.length < 300 ? sel : '';
    $('#wsd-r-err').hidden = true; $('#wsd-r-what').removeAttribute('aria-invalid');
    if (dlg.showModal) dlg.showModal(); else dlg.setAttribute('open', '');
    $('#wsd-r-what').focus();
  }
  $('#wsd-r-cancel').addEventListener('click', function () { dlg.close(); });
  $('#wsd-report-form').addEventListener('submit', function (e) {
    var what = $('#wsd-r-what');
    if (!what.value.trim()) { e.preventDefault(); $('#wsd-r-err').hidden = false; what.setAttribute('aria-invalid', 'true'); what.focus(); return; }
    var where = $('#wsd-r-where').value, quote = $('#wsd-r-quote').value.trim(), reader = root.dataset.as === 'reader';
    var li = document.createElement('li');
    var st = document.createElement('span'); st.className = 'wsd-st st-new'; st.textContent = reader ? 'Waiting to be read' : 'New';
    var div = document.createElement('div'), b = document.createElement('b'), p = document.createElement('p'), sm = document.createElement('small');
    b.textContent = (quote ? '"' + quote + '" ' : '') + (where || 'The whole paper');
    p.textContent = what.value.trim();
    sm.textContent = (reader ? 'You (a made-up name is given when it is shown)' : root.dataset.as === 'author' ? 'Amber Lynx' : 'Solar Wren') + ' · just now';
    div.appendChild(b); div.appendChild(p); div.appendChild(sm); li.appendChild(st); li.appendChild(div);
    $('#wsd-issues').insertBefore(li, $('#wsd-issues').firstChild);
    $('#wsd-n-issues').textContent = $$('#wsd-issues li').length;
    show('issues');
    toast(reader ? 'Thank you. A person reads it before it is shown to others.' : 'Sent. The author sees it beside that paragraph.');
  });

  /* ---- propose a change: your copy, then the form ---- */
  function changed() { return $$('.wsd-ed').filter(function (p) { return p.textContent.trim() !== p.dataset.orig; }); }
  root.addEventListener('input', function (e) {
    if (!e.target.classList || !e.target.classList.contains('wsd-ed')) return;
    var p = e.target; if (p.textContent.trim() !== p.dataset.orig) p.dataset.changed = ''; else delete p.dataset.changed;
    var n = changed().length; $('#wsd-changed').textContent = n ? n + (n === 1 ? ' paragraph changed. Saved in your copy.' : ' paragraphs changed. Saved in your copy.') : '';
  });
  function words(s) { return s.trim().split(/\s+/); }
  function diffNode(a, b) {                       // old and new sentence as one line with <del> and <ins>: common start and end kept
    var x = words(a), y = words(b), i = 0, j = 0;
    while (i < x.length && i < y.length && x[i] === y[i]) i++;
    while (j < x.length - i && j < y.length - i && x[x.length - 1 - j] === y[y.length - 1 - j]) j++;
    var p = document.createElement('p'), add = function (tag, arr) { if (!arr.length) return; var n = tag ? document.createElement(tag) : document.createTextNode(''); n.textContent = arr.join(' '); p.appendChild(n); p.appendChild(document.createTextNode(' ')); };
    add('', x.slice(0, i)); add('del', x.slice(i, x.length - j)); add('ins', y.slice(i, y.length - j)); add('', x.slice(x.length - j));
    return p;
  }
  $('#wsd-tosend').addEventListener('click', function () {
    var ch = changed();
    if (!ch.length) { toast('Nothing is changed yet. Change a sentence in your copy first.'); $('.wsd-ed').focus(); return; }
    var ul = $('#wsd-chg'); ul.textContent = '';
    ch.forEach(function (p) { var li = document.createElement('li'), w = document.createElement('p'); w.className = 'wsd-where'; w.textContent = p.dataset.p; li.appendChild(w); li.appendChild(diffNode(p.dataset.orig, p.textContent)); ul.appendChild(li); });
    if (!$$('.wsd-claim').length) addClaim();
    show('send'); $('#wsd-sum').focus();
  });

  var claimNo = 0;
  function addClaim() {
    var n = ++claimNo, d = document.createElement('div'); d.className = 'wsd-claim';
    d.innerHTML = '<div class="wsd-claim-top"><b>Claim</b><button type="button" class="wsd-rm">Remove</button></div>' +
      '<label for="wsd-c' + n + '">What do you say is true?</label><input type="text" id="wsd-c' + n + '" class="wsd-c-text" dir="auto" autocomplete="off" maxlength="200">' +
      '<p class="wsd-err wsd-c-err" hidden>Write the claim in one sentence, or remove it.</p>' +
      '<div class="wsd-evpick" role="radiogroup" aria-label="What shows it">' +
      '<label class="wsd-check"><input type="radio" name="wsd-ev' + n + '" value="source" checked> A source or a link</label>' +
      '<label class="wsd-check"><input type="radio" name="wsd-ev' + n + '" value="result"> A result in this paper</label>' +
      '<label class="wsd-check"><input type="radio" name="wsd-ev' + n + '" value="none"> It still needs evidence</label></div>' +
      '<label for="wsd-e' + n + '" class="wsd-e-label">Which source?</label><input type="text" id="wsd-e' + n + '" class="wsd-e-text" dir="auto" autocomplete="off">' +
      '<p class="wsd-err wsd-e-err" hidden>Name what shows it, or choose "It still needs evidence".</p>';
    $('#wsd-claims').appendChild(d);
  }
  $('#wsd-addclaim').addEventListener('click', function () { addClaim(); var c = $$('.wsd-c-text'); c[c.length - 1].focus(); });
  $('#wsd-claims').addEventListener('click', function (e) { if (e.target.classList.contains('wsd-rm')) e.target.closest('.wsd-claim').remove(); });
  $('#wsd-claims').addEventListener('change', function (e) {
    if (e.target.type !== 'radio') return;
    var c = e.target.closest('.wsd-claim');
    $('.wsd-e-label', c).textContent = { source: 'Which source?', result: 'Which result, table or figure?', none: 'What would show it? (optional)' }[e.target.value];
  });
  $('#wsd-noclaim').addEventListener('change', function () { $('#wsd-claims').hidden = this.checked; $('#wsd-addclaim').hidden = this.checked; });

  $('#wsd-form').addEventListener('submit', function (e) {
    e.preventDefault();
    var bad = null, sum = $('#wsd-sum'), none = $('#wsd-noclaim').checked, claims = [];
    var flag = function (input, err, on) { err.hidden = !on; if (on) { input.setAttribute('aria-invalid', 'true'); bad = bad || input; } else input.removeAttribute('aria-invalid'); };
    flag(sum, $('#wsd-sum-err'), !sum.value.trim());
    if (!none) $$('.wsd-claim').forEach(function (c) {
      var t = $('.wsd-c-text', c), ev = $('input[type=radio]:checked', c).value, x = $('.wsd-e-text', c);
      flag(t, $('.wsd-c-err', c), !t.value.trim());
      flag(x, $('.wsd-e-err', c), ev !== 'none' && !x.value.trim());
      claims.push({ text: t.value.trim(), ev: ev, how: x.value.trim() });
    });
    if (bad) { bad.focus(); return; }
    var aff = $$('input[name=aff]:checked').map(function (i) { return i.value; });
    var cr = document.createElement('article'); cr.className = 'wsd-cr';
    var h = document.createElement('header');
    h.innerHTML = '<span class="wsd-st st-new">Waiting for the author</span><h2></h2><p class="wsd-by"></p>';
    $('h2', h).textContent = sum.value.trim();
    var n = $$('#wsd-chg li').length;
    $('.wsd-by', h).textContent = 'Solar Wren · just now · ' + n + (n === 1 ? ' paragraph changed · ' : ' paragraphs changed · ') + (none ? 'only wording' : claims.length + (claims.length === 1 ? ' claim' : ' claims')) + ($('#wsd-ai').checked ? ' · written with AI' : '');
    cr.appendChild(h);
    var h3 = document.createElement('h3'); h3.textContent = 'What changed'; cr.appendChild(h3);
    $$('#wsd-chg li').forEach(function (li) { var d = document.createElement('div'); d.className = 'wsd-diff'; d.innerHTML = li.innerHTML; cr.appendChild(d); });
    if (!none && claims.length) {
      var c3 = document.createElement('h3'); c3.textContent = 'The claims it makes'; cr.appendChild(c3);
      var ul = document.createElement('ul'); ul.className = 'wsd-claims';
      claims.forEach(function (c) {
        var li = document.createElement('li'), s = document.createElement('span'), d = document.createElement('div'), b = document.createElement('b'), p = document.createElement('p');
        s.className = 'wsd-ev ' + (c.ev === 'none' ? 'ev-no' : 'ev-yes'); s.textContent = c.ev === 'none' ? 'Needs evidence' : 'Has evidence';
        b.textContent = c.text; p.textContent = c.ev === 'none' ? (c.how ? 'What would show it: ' + c.how : 'Nothing is given yet.') : 'Evidence: ' + c.how;
        d.appendChild(b); d.appendChild(p); li.appendChild(s); li.appendChild(d); ul.appendChild(li);
      });
      cr.appendChild(ul);
    }
    var a = document.createElement('p'); a.className = 'wsd-affects'; a.textContent = 'It affects: ' + (aff.length ? aff.join(' · ') : 'not said') + '.'; cr.appendChild(a);
    $('#wsd-cr-new').appendChild(cr);
    $('#wsd-n-changes').textContent = $$('.wsd-cr').length;
    show('sent'); $('#wsd-sent-h').focus();
  });
  root.addEventListener('input', function (e) {    // an error line goes as soon as the field is filled
    var f = e.target; if (!f.getAttribute || f.getAttribute('aria-invalid') !== 'true' || !f.value.trim()) return;
    f.removeAttribute('aria-invalid'); var n = f.nextElementSibling; if (n && n.classList.contains('wsd-err')) n.hidden = true;
  });
  $('#wsd-see').addEventListener('click', function () { show('changes'); var all = $$('.wsd-cr'); all[all.length - 1].scrollIntoView({ block: 'start' }); });
})();
