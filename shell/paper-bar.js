// The paper bar (workspace slice 2, builder A): "Edit" and "Propose a change" beside the reading page, and "Report an error" on each paragraph.
// It adds to <div id="paper-bar" data-paper="<slug>"> and to the paragraphs <p id="p-<section>-<n>"> of the reading page; it restyles nothing of the page.
// Who may write is decided by the editor (/edit/api/me, with the visitor's own sign-in); this file only shows the way in.
// Plain words, English and Farsi. Reading works without this script and without the activity file.
(function () {
  var bar = document.getElementById('paper-bar');
  if (!bar || bar.getAttribute('data-bar') === 'done') return;
  var slug = bar.getAttribute('data-paper'), fa = (document.documentElement.lang || 'en') === 'fa';
  var W = fa ? { edit: 'ویرایش', propose: 'پیشنهاد تغییر', report: 'گزارش خطا', note: 'نوشتن فعلاً فقط با دعوت ممکن است.', label: 'نوشتن روی این مقاله', reportTitle: 'گزارش خطا در این بند' }
    : { edit: 'Edit', propose: 'Propose a change', report: 'Report an error', note: 'Writing is by invitation for now.', label: 'Write on this paper', reportTitle: 'Report an error in this paragraph' };
  if (fa) return; // Persian contributions go to the plain-text track.
  var get = function (u, cred) { var c = window.AbortController ? new AbortController() : null; if (c) setTimeout(function () { c.abort(); }, 4000); return fetch(u, cred ? { credentials: 'same-origin', headers: { Accept: 'application/json' }, signal: c && c.signal } : { signal: c && c.signal }).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }); };
  const endpoint = '/edit/api/reader-reports';
  function reporting(activity, errors, testAccount) {
    const persian = fa || new URLSearchParams(location.search).get('report') === 'fa';
    const tr = (en, ir) => persian ? ir : en;
    const node = (tag, text) => {
      const item = document.createElement(tag);
      item.textContent = text || '';
      return item;
    };
    const tab = document.querySelector('[data-tab="errors"]');
    const paper = '/en/papers/' + slug + '/' + (persian ? '?report=fa' : '');
    if (tab && errors.length) {
      tab.dataset.reviewed = 'yes';
      tab.removeAttribute('aria-disabled');
      tab.href = '#paper-errors';
      tab.textContent = (fa ? 'خطاها' : 'Errors') + ' (' + errors.length + ')';
    }
    const panel = node('details');
    panel.id = 'paper-errors';
    panel.dir = persian ? 'rtl' : 'ltr';
    panel.lang = persian ? 'fa' : 'en';
    panel.append(node('summary', tr('Reviewed errors', 'خطاهای بررسی‌شده')));
    if (!errors.length) panel.append(node('p', tr('No errors have been published yet.', 'هنوز خطایی منتشر نشده است.')));
    for (const error of errors) {
      const row = node('p', error.summary);
      row.dir = 'auto';
      if (error.pen) row.append(' · ', node('bdi', error.pen));
      const link = node('a', tr('Paragraph · reported on version ', 'بند مقاله · گزارش برای نسخهٔ ') + error.version);
      link.href = paper + '#' + error.anchor;
      row.append(' ', link);
      panel.append(row);
    }
    if (tab && errors.length) tab.addEventListener('click', () => { panel.open = true; });
    if (location.hash === '#paper-errors') panel.open = true;
    const guide = node('p', tr('To report an error, use the button beside a paragraph.', 'برای گزارش خطا، دکمهٔ کنار بند مورد نظر را بزنید.'));
    if (fa) {
      const go = node('a', 'متن انگلیسی با فرم فارسی');
      go.href = paper + '#reading';
      guide.append(' ', go);
    }
    guide.dir = panel.dir;
    guide.lang = panel.lang;
    bar.append(guide, panel);

    function report(anchor) {
      const dialog = node('dialog');
      dialog.className = 'pb-dialog';
      dialog.dir = panel.dir;
      dialog.lang = panel.lang;
      const title = tr('Report an error', 'گزارش خطا');
      dialog.setAttribute('aria-label', title);
      const form = node('form');
      form.autocomplete = 'off';
      // AI draft, not reviewed by a person.
      form.append(node('h2', title), node('p', tr(
        'No email or account is needed, and your report stays private for human review. Only a reviewed summary and any public pen name you choose can appear here.',
        'نیازی به ایمیل یا حساب کاربری نیست و گزارش شما برای بررسی انسانی محرمانه می‌ماند. فقط خلاصهٔ بررسی‌شده و نام مستعاری که برای انتشار انتخاب می‌کنید ممکن است اینجا نمایش داده شود.')));
      function field(label, max, required) {
        const wrap = node('label', label);
        const input = node(required ? 'textarea' : 'input');
        input.dir = 'auto';
        input.required = required;
        input.maxLength = max;
        wrap.append(input);
        form.append(wrap);
        return input;
      }
      const problem = field(tr('What is wrong?', 'چه چیزی اشتباه است؟'), 1500, true);
      const evidence = field(tr('Source title or page (optional, no links)', 'عنوان منبع یا صفحه (اختیاری، بدون پیوند)'), 1500, false);
      const pen = field(tr('Public pen name (optional, letters and spaces)', 'نام مستعار عمومی (اختیاری، حروف و فاصله)'), 48, false);
      const status = node('p');
      status.setAttribute('role', 'status');
      const send = node('button', tr('Send privately', 'ارسال محرمانه'));
      const close = node('button', tr('Close', 'بستن'));
      close.onclick = () => dialog.close();
      dialog.onclose = () => dialog.remove();
      form.append(send);
      dialog.append(form, status, close);
      form.onsubmit = async event => {
        event.preventDefault();
        send.disabled = true;
        try {
          const response = await fetch(endpoint, { method: 'POST', credentials: testAccount ? "same-origin" : "omit",
            headers: { 'Content-Type': 'application/json', 'X-OSOS-Editor': '1' },
            body: JSON.stringify({ slug, anchor, version: activity.version.number, lang: panel.lang,
              problem: problem.value, evidence: evidence.value, pen: pen.value }) });
          if (response.status === 429) {
            status.textContent = tr('Please try again later.', 'لطفاً بعداً دوباره تلاش کنید.');
            return;
          }
          if (!response.ok) throw new Error();
          const result = await response.json();
          form.remove();
          status.replaceChildren(tr('Sent for review. Keep this private receipt. Appeals are not open yet. ',
            'برای بررسی ارسال شد. این رسید محرمانه را نگه دارید. هنوز امکان اعتراض وجود ندارد. '), node('bdi', result.receipt));
          const check = node('a', tr('Check a receipt', 'پیگیری با کد رسید'));
          check.href = '/' + panel.lang + '/contribute/status/';
          status.append(' ', check);
        } catch {
          status.textContent = tr('Could not send. Check for links, personal details or a duplicate report.',
            'ارسال نشد. پیوند، اطلاعات شخصی یا گزارش تکراری را بررسی کنید.');
        } finally { send.disabled = false; }
      };
      document.body.append(dialog);
      dialog.showModal();
    }
    document.querySelectorAll('#reading p[id^="p-"]').forEach(p => {
      const button = node('button', tr('Report an error', 'گزارش خطا'));
      button.className = 'pb-report';
      button.onclick = () => report(p.id);
      p.append(' ', button);
    });
  }
  const copy = /*WRITER_WORDS*/null;
  function suggestions(allowed) {
    if (!copy || bar.dataset.suggestions || /wlf/i.test(slug)) return;
    bar.dataset.suggestions = 'done';
    const lang = fa ? 'fa' : 'en', words = copy[lang];
    document.querySelectorAll('#reading p[id^="p-"]').forEach(p => {
      const quote = p.textContent.trim();
      const group = document.createElement('span');
      group.className = 'pb-suggest';
      const toggle = document.createElement('button');
      toggle.type = 'button';
      toggle.textContent = '⋯';
      toggle.setAttribute('aria-label', words.menu);
      toggle.setAttribute('aria-expanded', 'false');
      toggle.onclick = () => toggle.setAttribute('aria-expanded', toggle.getAttribute('aria-expanded') !== 'true');
      const action = document.createElement('a');
      action.textContent = allowed ? words.suggest : words.suggest + ' · ' + words.join;
      action.href = allowed ? '/edit/#' + new URLSearchParams({ suggest: slug, anchor: p.id, quote, lang })
        : bar.querySelector('.rp-contribute')?.getAttribute('href') || '/' + lang + '/contribute/';
      group.append(toggle, action);
      p.append(group);
    });
  }
  get('/api/papers/' + encodeURIComponent(slug) + '/activity.json').then(function (a) {
    if (!a || !a.propose_url || /wlf/i.test(slug)) return suggestions(false);
    bar.setAttribute('data-bar', 'done');
    var box = document.createElement('div'); box.className = 'pb-actions'; box.setAttribute('role', 'group'); box.setAttribute('aria-label', W.label);
    bar.appendChild(box);
    const reports = slug === 'open-science-civic-tech' && Number.isInteger(a.version?.number)
      ? get(endpoint).catch(() => null) : null;
    return Promise.all([get('/edit/api/me', true).catch(() => null), reports]).then(function ([me, feed]) {
      suggestions(me?.proposals?.kind === 'paper' && me.proposals.slug === slug);
      if (feed) {
        reporting(a, feed.errors, me?.test_account);
        W.note = fa ? 'ویرایش مقاله به دعوت نیاز دارد، اما گزارش خطا برای همه آزاد است.' :
          'Editing requires an invitation. Anyone can report an error.';
      }
      var label = (a.propose_url.match(/#([^&]*)/) || [])[1]; label = label ? decodeURIComponent(label).split('/')[0] : '';
      var invited = !!(me && me.role && !me.guest && me.roots && (me.roots.indexOf('*') >= 0 || me.roots.indexOf(label) >= 0));
      if (!invited) {
        var n = document.createElement('p'); n.className = 'pb-note';
        n.textContent = W.note;
        box.appendChild(n); return;
      }
      if (me.comment_papers?.length) {
        get('/edit/api/comments?paper=' + encodeURIComponent(slug), true).then(({ counts }) => {
          document.querySelectorAll('#reading p[id^="p-"]').forEach(p => {
            const count = counts[p.id] || 0;
            const badge = document.createElement('span');
            badge.textContent = fa ? ' · گفت‌وگوهای باز ' + count : ' · ' + count + (count === 1 ? ' open thread' : ' open threads');
            p.appendChild(badge);
          });
        }).catch(() => { /* Keep the paper readable without a session. */ });
      }
      var link = function (text, href, cls) { var x = document.createElement('a'); x.className = 'pb-btn ' + cls; x.href = href; x.textContent = text; box.appendChild(x); };
      link(W.edit, a.propose_url.replace(/&go=[a-z]+/, '') + (me.role === 'author' ? '' : '&go=edit'), 'pb-edit');
      if (me.inbox_available) {
        get('/edit/api/inbox?count=1', true).catch(() => ({})).then(({ waiting }) => {
          link('For you' + (waiting ? ' (' + waiting + ')' : ''), '/edit/inbox/', 'pb-inbox');
        });
      }
      var count = me.pending_reviews?.[slug];
      if (count > 0) link(fa ? count + ' مورد در انتظار بررسی' : 'Pending reviews (' + count + ')', a.propose_url.replace(/&go=[a-z]+/, ''), 'pb-reviews');
      if (me.role !== 'author') link(W.propose, a.propose_url, 'pb-propose');
      if (feed) return;
      // "Report an error" on each paragraph of the reading page: the editor opens its Raise box on that paragraph (found by its first words)
      var base = (a.report_url || '').replace(/&raise=[a-z]+/, '');
      if (!base) return;
      document.querySelectorAll('#reading p[id^="p-"]').forEach(function (p) {
        var prose = p.cloneNode(true);
        prose.querySelector('.pb-suggest')?.remove();
        var words = prose.textContent.replace(/\s+/g, ' ').trim().split(' ').slice(0, 12).join(' ');
        if (words.length < 12) return;
        var r = document.createElement('a'); r.className = 'pb-report'; r.textContent = W.report; r.title = W.reportTitle;
        r.href = base + '&q=' + encodeURIComponent(words) + '&raise=error';
        r.setAttribute('aria-label', W.reportTitle + ': ' + words.split(' ').slice(0, 5).join(' '));
        p.appendChild(document.createTextNode(' ')); p.appendChild(r);
      });
    });
  }).catch(function () { suggestions(false); });
})();
