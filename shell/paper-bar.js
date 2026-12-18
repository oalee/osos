// The paper bar (workspace slice 2, builder A): "Edit" and "Propose a change" beside the reading page, and "Report an error" on each paragraph.
// It adds to <div id="paper-bar" data-paper="<slug>"> and to the paragraphs <p id="p-<section>-<n>"> of the reading page; it restyles nothing of the page.
// Who may write is decided by the editor (/edit/api/me, with the visitor's own sign-in); this file only shows the way in.
// Plain words, English and Farsi. Reading works without this script and without the activity file.
(function () {
  var bar = document.getElementById('paper-bar');
  if (!bar || bar.getAttribute('data-bar') === 'done') return;
  var slug = bar.getAttribute('data-paper'), fa = (document.documentElement.lang || 'en') === 'fa';
  var W = fa ? { edit: 'ویرایش', propose: 'پیشنهاد تغییر', report: 'گزارش خطا', note: 'نوشتن فعلاً فقط با دعوت ممکن است.', how: 'چطور مشارکت کنیم', label: 'نوشتن روی این مقاله', reportTitle: 'گزارش خطا در این بند' }
    : { edit: 'Edit', propose: 'Propose a change', report: 'Report an error', note: 'Writing is by invitation for now.', how: 'How to take part', label: 'Write on this paper', reportTitle: 'Report an error in this paragraph' };
  var get = function (u, cred) { var c = window.AbortController ? new AbortController() : null; if (c) setTimeout(function () { c.abort(); }, 4000); return fetch(u, cred ? { credentials: 'same-origin', headers: { Accept: 'application/json' }, signal: c && c.signal } : { signal: c && c.signal }).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }); };
  get('/api/papers/' + encodeURIComponent(slug) + '/activity.json').then(function (a) {
    if (!a || !a.propose_url) return;   // a paper where nobody writes from here (the WLF study is one): nothing is added
    bar.setAttribute('data-bar', 'done');
    var box = document.createElement('div'); box.className = 'pb-actions'; box.setAttribute('role', 'group'); box.setAttribute('aria-label', W.label);
    bar.appendChild(box);
    return get('/edit/api/me', true).then(function (me) { return me; }, function () { return null; }).then(function (me) {
      var label = (a.propose_url.match(/#([^&]*)/) || [])[1]; label = label ? decodeURIComponent(label).split('/')[0] : '';
      var invited = !!(me && me.role && !me.guest && me.roots && (me.roots.indexOf('*') >= 0 || me.roots.indexOf(label) >= 0));
      if (!invited) {
        var n = document.createElement('p'); n.className = 'pb-note';
        n.appendChild(document.createTextNode(W.note + ' '));
        var l = document.createElement('a'); l.href = '/' + (fa ? 'fa' : 'en') + '/contribute/'; l.textContent = W.how; n.appendChild(l);
        box.appendChild(n); return;
      }
      var link = function (text, href, cls) { var x = document.createElement('a'); x.className = 'pb-btn ' + cls; x.href = href; x.textContent = text; box.appendChild(x); };
      link(W.edit, a.propose_url.replace(/&go=[a-z]+/, '') + (me.role === 'author' ? '' : '&go=edit'), 'pb-edit');
      if (me.role !== 'author') link(W.propose, a.propose_url, 'pb-propose');
      // "Report an error" on each paragraph of the reading page: the editor opens its Raise box on that paragraph (found by its first words)
      var base = (a.report_url || '').replace(/&raise=[a-z]+/, '');
      if (!base) return;
      document.querySelectorAll('#reading p[id^="p-"]').forEach(function (p) {
        var words = (p.textContent || '').replace(/\s+/g, ' ').trim().split(' ').slice(0, 12).join(' ');
        if (words.length < 12) return;
        var r = document.createElement('a'); r.className = 'pb-report'; r.textContent = W.report; r.title = W.reportTitle;
        r.href = base + '&q=' + encodeURIComponent(words) + '&raise=error';
        r.setAttribute('aria-label', W.reportTitle + ': ' + words.split(' ').slice(0, 5).join(' '));
        p.appendChild(document.createTextNode(' ')); p.appendChild(r);
      });
    });
  }).catch(function () { /* reading works without it */ });
})();
