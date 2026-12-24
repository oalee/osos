// The paper bar (workspace slice 2, builder A): "Edit" and "Make your copy" beside the reading page, and "Report an error" on each paragraph.
// It adds to <div id="paper-bar" data-paper="<slug>"> and to the paragraphs <p id="p-<section>-<n>"> of the reading page; it restyles nothing of the page.
// Who may write is decided by the editor (/edit/api/me, with the visitor's own sign-in); this file only shows the way in.
// Plain words, English and Farsi. Reading works without this script and without the activity file.
(function () {
  var bar = document.getElementById('paper-bar');
  if (!bar || bar.getAttribute('data-bar') === 'done') return;
  var slug = bar.getAttribute('data-paper'), fa = (document.documentElement.lang || 'en') === 'fa';
  var W = fa ? { edit: 'ویرایش', propose: 'نسخهٔ خودتان را بسازید', report: 'گزارش خطا', note: 'نوشتن فعلاً فقط با دعوت ممکن است.', label: 'نوشتن روی این مقاله', reportTitle: 'گزارش خطا در این بند' }
    : { copies: 'Copies of this paper', based: 'Papers based on this', by: 'by', version: 'version', startPaper: 'Start a new paper from this', saved: 'My copies and proposals', help: 'Spot a way to improve this paper? Join free, edit a private copy and send your changes to the author.', edit: 'Edit', propose: 'Make your copy', report: 'Report an error', note: 'Sign-up is free. Sign in to make a private copy of an open paper and send a proposal. Co-writing requires an invitation.', label: 'Write on this paper', reportTitle: 'Report an error in this paragraph' };
  if (fa && !document.getElementById("paper-lists")) return;
  var get = function (u, cred) { var c = window.AbortController ? new AbortController() : null; if (c) setTimeout(function () { c.abort(); }, 4000); return fetch(u, cred ? { credentials: 'same-origin', cache: 'no-store', headers: { Accept: 'application/json' }, signal: c && c.signal } : { signal: c && c.signal }).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }); };
  const endpoint = '/edit/api/reader-reports';
  function reporting(activity, errors, lists = false, buttons = true, testAccount = false) {
    const persian = fa || new URLSearchParams(location.search).get('report') === 'fa';
    const tr = (en, ir) => persian ? ir : en;
    const node = (tag, text) => {
      const item = document.createElement(tag);
      item.textContent = text || '';
      return item;
    };
    const tab = document.querySelector('[data-tab="errors"]');
    const paper = '/en/papers/' + slug + '/' + (persian ? '?report=fa' : '');
    if (!lists && tab && errors.length) {
      tab.dataset.reviewed = 'yes';
      tab.removeAttribute('aria-disabled');
      tab.href = '#paper-errors';
      tab.textContent = (fa ? 'خطاها' : 'Errors') + ' (' + errors.length + ')';
    }
    const panel = lists ? document.getElementById('paper-errors') : node('details');
    panel.id = 'paper-errors';
    panel.dir = persian ? 'rtl' : 'ltr';
    panel.lang = persian ? 'fa' : 'en';
    if (!lists) panel.append(node('summary', tr('Reviewed errors', 'خطاهای بررسی‌شده')));
    if (!lists && !errors.length) panel.append(node('p', tr('No errors have been published yet.', 'هنوز خطایی منتشر نشده است.')));
    if (lists && errors.length) panel.querySelector('p')?.remove();
    for (const error of errors) {
      const row = node(lists ? 'li' : 'p', error.summary);
      if (lists) {
        const closed = error.state === 'resolved';
        row.prepend(closed ? '● ' : '○ ');
        row.append(node('small', closed ? tr('Resolved', 'بسته‌شده') : tr('Open', 'باز')));
      }
      row.dir = 'auto';
      if (error.pen) row.append(' · ', node('bdi', error.pen));
      const link = node('a', tr('Paragraph · reported on version ', 'بند مقاله · گزارش برای نسخهٔ ') + error.version);
      link.href = paper + '#' + error.anchor;
      row.append(' ', link);
      (lists ? panel.querySelector('ul') : panel).append(row);
    }
    if (!lists && tab && errors.length) tab.addEventListener('click', () => { panel.open = true; });
    if (location.hash === '#paper-errors') panel.open = true;
    // The static paragraph links work without scripts and own the receipt flow.
    if (document.querySelector('.rp-note')) {
      if (!lists) bar.append(panel);
      return;
    }
    const guide = node('p', tr('To report an error, use the button beside a paragraph.', 'برای گزارش خطا، دکمهٔ کنار بند مورد نظر را بزنید.'));
    if (fa) {
      const go = node('a', 'متن انگلیسی با فرم فارسی');
      go.href = paper + '#reading';
      guide.append(' ', go);
    }
    guide.dir = panel.dir;
    guide.lang = panel.lang;
    if (!lists) bar.append(guide, panel);
    else if (!buttons) return;
    else if (fa) { panel.append(guide); return; }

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
        'No email or account needed. A person reads your report in private. Only a summary they check and the pen name you choose to share can appear here.',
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
          const check = node('a', tr('Check a receipt on this site · Paper report', 'پیگیری با کد رسید'));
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
  // Promote the existing links, keeping both sign-in destinations and the
  // private copy's fragment intact. No script or feed is needed to use More.
  const civic = !fa && slug === 'open-science-civic-tech';
  const feedback = civic ? document.querySelectorAll('#reading .rp-note[data-feedback]') : [];
  for (const note of feedback) {
    const report = note.querySelector('a[href^="/account/errors/?paragraph="]');
    const suggest = note.querySelector('a[data-copy]');
    if (!report) continue;
    const group = document.createElement('div');
    group.className = 'ds rp-feedback';
    group.setAttribute('role', 'group');
    group.setAttribute('aria-label', 'Paragraph ' + note.dataset.feedback);
    report.textContent = W.report;
    group.append(report);
    if (suggest) {
      suggest.textContent = 'Suggest wording';
      group.append(suggest);
      // The separate short note form can be closed while copies are open.
      note.querySelector('a[href^="/en/contribute/?do=wording"]')?.remove();
    }
    const options = note.querySelector('.rp-options');
    const more = options.querySelector('summary');
    more.textContent = '⋯';
    more.setAttribute('aria-label', 'More options for paragraph ' + note.dataset.feedback);
    note.insertBefore(group, options);
  }
  function signInHint() {
    for (const note of feedback) {
      const group = note.querySelector('.rp-feedback');
      if (!group) continue;
      const hint = document.createElement('span');
      hint.textContent = 'Sign in first';
      hint.id = 'signin-' + note.dataset.feedback;
      group.append(hint);
      for (const link of group.querySelectorAll('a')) link.setAttribute('aria-describedby', hint.id);
    }
  }
  // The English reader has a native disclosure and public routes already.
  // Leave older manuscripts and their editor integration alone.
  function choices(p) {
    return p.nextElementSibling?.querySelector('.rp-choices');
  }
  function granted(menu) {
    const status = menu.parentElement.querySelector('[data-granted]');
    if (status) status.textContent = status.dataset.granted;
  }
  async function paperWork(a, me, feed, box) {
    const lang = fa ? 'fa' : 'en', w = copy[lang];
    const query = '?paper=' + encodeURIComponent(slug);
    const jump = (extra = {}) => '/edit/#' + new URLSearchParams({ paper: slug, lang, ...extra });
    const link = (parent, label, href) => {
      const item = document.createElement('a');
      item.textContent = label;
      item.href = href;
      parent.append(item);
      return item;
    };
    for (const tab of document.querySelectorAll('[data-tab][data-reviewed]')) {
      const panel = document.getElementById('paper-' + tab.dataset.tab);
      if (!panel) continue;
      tab.addEventListener('click', () => { panel.open = true; });
      if (location.hash === '#' + panel.id) panel.open = true;
    }
    const waiting = document.getElementById('paper-waiting');
    if (waiting) get('/edit/api/paper-waiting' + query).then(data => {
      if (Number.isSafeInteger(data.waiting) && data.waiting >= 0)
        waiting.textContent = ' · ' + w.waiting + ' ' + data.waiting.toLocaleString(lang);
    }).catch(() => {}); // Never show zero for an unavailable count.
    const work = (me?.features?.issue_lists === true
      ? await get('/edit/api/paper-work' + query, true).catch(() => null) : null)
      || (me?.paper_owner ? {mode:'shared'} : null);
    const invited = work?.mode === 'shared' || work?.mode === 'copy';
    if (feed) reporting(a, feed.errors, true, !invited, me?.test_account);
    if (invited) {
      if (work.mode === 'shared' || !bar.querySelector('[data-copy]')) link(box, work.mode === 'shared' ? W.edit : W.propose, jump()).className = 'pb-btn pb-edit';
      if (me.inbox_available) link(box, fa ? 'برای شما' : 'For you', '/edit/inbox/?lang=' + lang);
      const count = me.pending_reviews?.[slug];
      if (count > 0) link(box, w.change + ' (' + count + ')', jump({ resume: 'changes' }));
      const r = work.resume;
      if (r) {
        const strip = document.createElement('div');
        strip.className = 'pb-resume';
        strip.textContent = r.saved ? w.saved : r.open ? w.waiting :
          w.outcome.replace('{a}', r.accepted).replace('{d}', r.declined);
        strip.append(' · ');
        if (r.saved) link(strip, r.saved === 1 ? w.sendOne : w.sendEdits.replace('{n}', r.saved), jump({ resume: 'send' }));
        else if (r.open) link(strip, w.backHere, jump({ resume: 'paragraph' }));
        else {
          link(strip, w.reason, jump({ resume: 'reason' }));
          strip.append(' · ');
          link(strip, w.version, a.tab_urls?.versions || '/en/papers/' + slug + '/#revisions');
        }
        box.append(strip);
      }
    } else if (!feed) box.append(W.note);
    if (fa || (feed && !invited) || (work?.mode === 'copy' && bar.querySelector('[data-copy]'))) return;
    for (const p of document.querySelectorAll('#reading p[id^="p-"]')) {
      const menu = choices(p);
      if (civic && !menu) continue;
      if (menu && !invited) continue;
      if (menu) granted(menu);
      const action = link(menu || p, !invited ? w.takePart : work.mode === 'shared' ? w.editHere : w.proposeHere,
        invited ? jump({ anchor: p.id }) : '/en/contribute/');
      action.className = 'pb-jump';
    }
  }
  function suggestions(allowed) {
    if (!copy || bar.dataset.suggestions || /wlf/i.test(slug)) return;
    bar.dataset.suggestions = 'done';
    const lang = fa ? 'fa' : 'en', words = copy[lang];
    document.querySelectorAll('#reading p[id^="p-"]').forEach(p => {
      const menu = choices(p);
      if (civic && (!menu || p.nextElementSibling.querySelector('.rp-feedback [data-copy]'))) return;
      if (menu && !allowed) return;
      const quote = p.textContent.trim();
      const action = document.createElement('a');
      if (allowed) {
        action.href = '/edit/#' + new URLSearchParams({ suggest: slug, anchor: p.id, quote, lang });
        action.textContent = words.suggest;
        if (menu) {
          action.className = 'pb-jump';
          menu.prepend(action);
          granted(menu);
          return;
        }
      } else {
        const wording = p.nextElementSibling?.querySelector('.rp-note a[href*="do=wording"]');
        action.textContent = wording?.textContent || words.suggest + ' · ' + words.join;
        action.href = wording?.href || '/' + lang + '/contribute/?' + new URLSearchParams({
          do: 'wording', on: '/' + lang + '/papers/' + slug + '/#' + p.id
        });
      }
      const group = document.createElement('span');
      group.className = 'pb-suggest';
      const toggle = document.createElement('button');
      toggle.type = 'button';
      toggle.textContent = '⋯';
      toggle.setAttribute('aria-label', words.menu);
      toggle.setAttribute('aria-expanded', 'false');
      toggle.onclick = () => toggle.setAttribute('aria-expanded', toggle.getAttribute('aria-expanded') !== 'true');
      group.append(toggle, action);
      p.append(group);
    });
  }
  get('/api/papers/' + encodeURIComponent(slug) + '/activity.json').then(function (a) {
    const pilot = civic && document.querySelector('.rp-note[data-fix]');
    if (pilot) {
      get('/edit/api/error-fixes').then(({version, fixes}) => {
        if (version !== a?.version?.number) return;
        const reviewed = [];
        for (const fix of fixes) {
          const links = document.getElementById('report-' + fix.anchor);
          if (!links?.dataset?.fix) continue;
          const answer = document.createElement('p');
          const credit = document.createElement('bdi');
          credit.textContent = fix.credit || links.dataset.reader;
          answer.append(links.dataset.fix + ' ' + fix.version + ' · ' + fix.answer + ' · ' + links.dataset.thanks + ' ', credit);
          links.append(answer);
          reviewed.push({state: 'resolved', anchor: fix.anchor, version: fix.reported,
            summary: links.dataset.fix + ' ' + fix.version + ' · ' + fix.answer,
            pen: links.dataset.thanks + ' ' + credit.textContent});
        }
        if (reviewed.length) reporting(a, reviewed, !!document.getElementById('paper-errors'), false);
      }).catch(() => {}); // The paper stays readable without the correction service.
    }
    if (!a || !a.propose_url || /wlf/i.test(slug)) return suggestions(false);
    bar.setAttribute('data-bar', 'done');
    var box = document.createElement('div'); box.className = 'pb-actions'; box.setAttribute('role', 'group'); box.setAttribute('aria-label', W.label);
    bar.appendChild(box);
    const reports = !pilot && slug === 'open-science-civic-tech' && Number.isInteger(a.version?.number)
      ? get(endpoint).catch(() => null) : null;
    const query = '?paper=' + encodeURIComponent(slug);
    return Promise.all([get('/edit/api/me' + query, true).catch(() => null), reports]).then(async function ([me, feed]) {
      const account = !me ? await get('/api/me' + query, true).catch(() => null) : null;
      const switches = me?.features || account?.features;
      if (!me && account?.signed_in === false) signInHint();
      if (!fa && (switches?.proposal_pages || (!me && (account?.may_copy || switches?.public_copies)))) {
        // Keep the editor list separate from the paper's static Changes history.
        const proposals = '/edit/en/papers/' + encodeURIComponent(slug) + '/changes/';
        get(proposals + '?count=1', true).then(({open}) => {
          if (!Number.isSafeInteger(open) || open < 0) return;
          const tab = document.createElement('a');
          tab.dataset.tab = 'proposals';
          tab.href = proposals;
          tab.textContent = 'Proposals ' + open;
          const read = document.querySelector('.rp-work [data-tab="read"]');
          if (read && !read.closest('.rp-about')) read.after(tab);
          else {
            tab.className = 'pb-btn';
            bar.prepend(tab);
          }
        }).catch(() => {}); // No list for this reader or paper.
      }
      const copies = '/edit/' + (fa ? 'fa' : 'en') + '/papers/' + slug + '/copies/';
      if (switches?.public_copies && (!me || me.paper_owner || me.proposals?.slug === slug)) {
        const tab = document.createElement('a');
        tab.className = 'pb-btn';
        tab.href = copies;
        tab.textContent = fa ? 'نسخه‌ها' : W.copies;
        bar.append(tab);
        if (!fa) get(copies + '?view=family', true).then(({count, papers, total}) => {
          tab.textContent = W.copies + ' (' + count + ')';
          if (!total) return;
          const family = document.createElement('details');
          const summary = document.createElement('summary');
          summary.textContent = W.based + ' (' + total + ')';
          family.append(summary);
          const list = document.createElement('ul');
          for (const paper of papers) {
            const item = document.createElement('li');
            const link = document.createElement('a');
            link.href = copies + 'paper/' + encodeURIComponent(paper.handle) + '/';
            link.textContent = paper.title;
            item.append(link, ' ' + W.by + ' ' + paper.by + ' · ' + W.version + ' ' + paper.version);
            list.append(item);
          }
          family.append(list);
          const all = document.createElement('a');
          all.href = copies + '?view=papers';
          all.textContent = W.based;
          family.append(all);
          bar.append(family);
        }).catch(() => {});
      }
      if (switches?.own_paper_from_this && me?.account && me.proposals?.slug === slug) {
        const own = document.createElement('a');
        own.className = 'pb-btn';
        own.href = copies + 'own/';
        own.textContent = fa ? 'مقالهٔ خودتان را از این آغاز کنید' : W.startPaper;
        bar.append(own);
      }
      if (!fa && me?.account && me.proposals?.slug === slug && me.proposals.copy) {
        const saved = document.createElement('a');
        saved.href = '/account/#copies';
        saved.className = 'pb-btn';
        saved.textContent = W.saved;
        box.append(saved);
      }
      let entry = bar.querySelector('[data-copy]');
      if (me?.paper_owner || (me?.account && me.proposals?.slug === slug))
        bar.dataset.memberAccess = 'yes';
      if (me?.paper_owner) {
        document.querySelectorAll('a[data-copy]').forEach(link => link.remove());
        return paperWork(a, me, feed, box);
      }
      // A static build can predate the runtime switch. Only the server grants a copy.
      const join = !me && account?.may_copy === true;
      if (entry && ((!me && account && !join) || me?.features?.open_copies === false)) {
        document.querySelectorAll('a[data-copy]').forEach(link => link.remove());
        entry = null;
      }
      if (!entry && (join || (me?.account && me.features?.open_copies && me.proposals?.slug === slug))) {
        entry = document.createElement('a');
        entry.dataset.copy = '';
        entry.textContent = W.propose;
        if (join) {
          const lang = fa ? 'fa' : 'en';
          const next = '/edit/?' + new URLSearchParams({do: 'copy', paper: slug, lang});
          entry.href = '/account/?' + new URLSearchParams({lang, next});
          entry.className = 'pb-btn pb-propose';
        }
        bar.prepend(entry);
      }
      function syncShortcut() {
        if (fa) return;
        const strip = document.querySelector?.('.read-strip');
        if (!strip) return;
        let shortcut = strip.querySelector('a.pb-propose');
        if (!shortcut) {
          shortcut = document.createElement('a');
          shortcut.className = 'pb-btn pb-propose';
          strip.append(shortcut);
        }
        shortcut.href = entry.href;
        shortcut.textContent = entry.textContent;
      }
      if (join) {
        bar.dataset.memberAccess = 'yes';
        if (W.help) {
          const hint = document.createElement('p');
          hint.className = 'pb-note';
          hint.textContent = W.help;
          box.append(hint);
        }
      }
      if (entry && (!me || (me.account && me.features?.open_copies))) {
        if (me?.proposals?.slug === slug) {
          entry.className = 'pb-btn pb-propose';
          if (me.proposals.copy) entry.textContent = fa ? 'رفتن به نسخهٔ من' : 'Go to my copy';
          for (const link of document.querySelectorAll('a[data-copy]')) {
            link.href = '/edit/#' + new URLSearchParams({
              fork: slug, lang: fa ? 'fa' : 'en', anchor: link.dataset.copy
            });
          }
          syncShortcut();
          if (!me.proposals.copy_only && me.features.issue_lists)
            return paperWork(a, me, feed, box);
          suggestions(true);
        } else if (!me) {
          syncShortcut();
        } else {
          document.querySelectorAll('a[data-copy]').forEach(link => link.remove());
        }
        if (feed) reporting(a, feed.errors, !!document.getElementById('paper-lists'), true, me?.test_account);
        return;
      }
      if (a.propose_url === '/edit/#paper=' + slug) return paperWork(a, me, feed, box);
      suggestions(me?.proposals?.kind === 'paper' && me.proposals.slug === slug);
      if (feed) {
        reporting(a, feed.errors, false, true, me?.test_account);
        if (!document.querySelector('.rp-note')) W.note = fa ? 'ویرایش مقاله به دعوت نیاز دارد، اما گزارش خطا برای همه آزاد است.' :
          'Co-writing requires an invitation. Anyone can report an error.';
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
            (choices(p) || p).appendChild(badge);
          });
        }).catch(() => { /* Keep the paper readable without a session. */ });
      }
      var link = function (text, href, cls) { var x = document.createElement('a'); x.className = 'pb-btn ' + cls; x.href = href + (href.includes('#') ? '&lang=' : '?lang=') + (fa ? 'fa' : 'en'); x.textContent = text; box.appendChild(x); };
      link(W.edit, a.propose_url.replace(/&go=[a-z]+/, '') + (me.role === 'author' ? '' : '&go=edit'), 'pb-edit');
      if (me.inbox_available) {
        get('/edit/api/inbox?count=1', true).catch(() => ({})).then(({ waiting }) => {
          link((fa ? 'برای شما' : 'For you') + (waiting ? ' (' + waiting + ')' : ''), '/edit/inbox/', 'pb-inbox');
        });
      }
      var count = me.pending_reviews?.[slug];
      if (count > 0) link(fa ? count + ' مورد در انتظار بررسی' : 'Waiting for review (' + count + ')', a.propose_url.replace(/&go=[a-z]+/, ''), 'pb-reviews');
      if (me.role !== 'author') link(W.propose, a.propose_url, 'pb-propose');
      if (feed || pilot) return;
      // "Report an error" on each paragraph of the reading page: the editor opens its Raise box on that paragraph (found by its first words)
      var base = (a.report_url || '').replace(/&raise=[a-z]+/, '');
      if (!base) return;
      document.querySelectorAll('#reading p[id^="p-"]').forEach(function (p) {
        var prose = p.cloneNode(true);
        prose.querySelector('.pb-suggest')?.remove();
        var words = prose.textContent.replace(/\s+/g, ' ').trim().split(' ').slice(0, 12).join(' ');
        if (words.length < 12) return;
        var r = document.createElement('a'); r.className = 'pb-report'; r.textContent = W.report; r.title = W.reportTitle;
        r.href = base + '&q=' + encodeURIComponent(words) + '&raise=error&lang=' + (fa ? 'fa' : 'en');
        r.setAttribute('aria-label', W.reportTitle + ': ' + words.split(' ').slice(0, 5).join(' '));
        const target = choices(p) || p;
        if (target !== p) granted(target);
        target.appendChild(document.createTextNode(' ')); target.appendChild(r);
      });
    });
  }).catch(function () { suggestions(false); });
})();
