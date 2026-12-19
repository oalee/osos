// Only the inbox is bilingual. The saved paper and submitted wording stay in English.
const words = {
  title: ['For you', 'برای شما'], waiting: ['Waiting for you', 'منتظر شما'], yours: ['Yours', 'کارهای شما'],
  empty: ['Nothing is waiting for you.', 'چیزی منتظر شما نیست.'],
  none: ['Nothing here yet.', 'هنوز چیزی اینجا نیست.'],
  close: ['Close', 'بستن'], retry: ['Retry', 'تلاش دوباره'], refresh: ['Refresh', 'تازه‌سازی'],
  sentOnly: ['Waiting for the author', 'منتظر نویسنده'], sent: ['Sent for review', 'برای بررسی فرستاده شد'],
  draft: ['Saved, not sent', 'ذخیره شده، فرستاده نشده'], unread: ['New', 'تازه'],
  change: ['Proposed change', 'تغییر پیشنهادی'], suggestion: ['Suggestion', 'پیشنهاد'],
  paragraph: ['Paragraph comment', 'نظر روی بند'], comment: ['Comment', 'نظر'],
  discussion: ['Discussion', 'گفت‌وگو'], reply: ['Reply', 'پاسخ'], join: ['Join requests', 'درخواست‌های عضویت'],
  note: ['Private note', 'یادداشت خصوصی'], ai: ['An AI helped write this', 'هوش مصنوعی در نوشتن این متن کمک کرد'],
  report: ['Reader report', 'گزارش خواننده'], reports: ['Reader reports', 'گزارش‌های خوانندگان'],
  reviews: ['Changes and comments', 'تغییرها و نظرها'], paragraphs: ['Paragraph comments', 'نظرهای روی بندها'],
  outcomes: ['Decisions and replies', 'تصمیم‌ها و پاسخ‌ها'], copies: ['Your copies', 'رونوشت‌های شما'],
  people: ['People', 'افراد'], failed: ['could not be loaded.', 'بارگذاری نشد.'],
  accepted: ['Accepted', 'پذیرفته شد'], rejected: ['Not accepted', 'پذیرفته نشد'],
  declined: ['Not accepted', 'پذیرفته نشد'], resolved: ['Resolved', 'بسته شد'], open: ['Open', 'باز'],
  partial: ['Accepted in part', 'بخشی پذیرفته شد'], para: ['Paragraph', 'بند'],
  count: ['Paragraphs', 'بندها'], review: ['Review in editor', 'بررسی در ویرایشگر'],
  back: ['Back to the list', 'بازگشت به فهرست'], today: ['Today', 'امروز'],
  before: ['Before', 'پیش از تغییر'], after: ['After', 'پس از تغییر'],
};

export function forYou({ api, el, navigate, name, fa, count }) {
  const w = key => words[key][fa ? 1 : 0];
  const button = (text, onclick) => el('button', { type: 'button', class: 'btn', onclick }, text);
  const line = text => el('p', { dir: 'auto' }, text);
  const panel = el('dialog', { class: 'for-you', 'aria-label': w('title'), dir: fa ? 'rtl' : 'ltr', lang: fa ? 'fa' : 'en' });
  const body = el('section', { 'aria-live': 'polite' });
  const trigger = button(w('title'), () => load(true));
  trigger.id = 'for-you-open';
  document.body.append(panel);
  const tabs = el('nav');
  panel.append(el('header', {}, el('h2', {}, w('title')), el('bdi', {}, name),
    button(w('refresh'), () => load(true)), button(w('close'), () => panel.close())), tabs, body);
  let page = 'waiting', sentOnly = false, data;
  function failed(key, retry) {
    return el('p', { role: 'alert' }, w(key) + ' ' + w('failed') + ' ', button(w('retry'), retry));
  }
  async function load(show, first = false) {
    try {
      data = await api('api/inbox');
    } catch {
      data = { waiting: [], yours: [], errors: ['title'] };
    }
    const n = data.errors.length ? null : data.waiting.length;
    count(n);
    trigger.textContent = w('title') + (n ? ' (' + n + ')' : '');
    if (show || (first && (n || data.errors.length || data.yours.some(x => x.read === false)))) {
      if (first && !n && !data.errors.length) page = 'yours';
      render();
      if (!panel.open) panel.showModal();
    }
    return panel.open;
  }
  function render() {
    tabs.replaceChildren();
    for (const key of ['waiting', 'yours']) {
      const tab = button(w(key) + (data.errors.length ? '' : ' (' + data[key].length + ')'),
        () => { page = key; render(); });
      tab.setAttribute('aria-pressed', page === key);
      tabs.append(tab);
    }
    body.replaceChildren(...data.errors.map(k => failed(k, () => load(true))));
    let rows = data[page];
    if (page === 'yours') {
      const check = el('input', { type: 'checkbox', checked: sentOnly, onchange: () => { sentOnly = check.checked; render(); } });
      body.append(el('label', {}, check, ' ', w('sentOnly')));
      if (sentOnly) rows = rows.filter(r => r.state === 'sent');
    }
    if (!rows.length && !data.errors.length) body.append(line(w(page === 'waiting' ? 'empty' : 'none')));
    for (const row of rows) {
      const age = Math.max(0, Math.floor((Date.now() / 1000 - row.at) / 86400));
      const when = age ? new Intl.RelativeTimeFormat(fa ? 'fa' : 'en').format(-age, 'day') : w('today');
      const title = [row.test && 'TEST', row.read === false && w('unread'), w(row.kind),
        row.state && w(row.state), row.para && w('para') + ' ' + row.para].filter(Boolean).join(' · ');
      const entry = row.kind === 'note' ? el('article', {}, title) : button(title, () => open(row, entry));
      entry.className = 'for-you-row';
      const meta = [row.actor, row.paper, when, row.count && w('count') + ' ' + row.count].filter(Boolean);
      entry.append(el('small', {}, ...meta.map(x => el('bdi', {}, x))));
      if (row.ai_model) entry.append(el('span', {}, w('ai') + ' · ', el('bdi', {}, row.ai_model)));
      if (row.summary) entry.append(el('span', { dir: 'auto' }, row.summary));
      body.append(entry);
    }
    panel.scrollTop = 0;
  }
  function go(row) {
    panel.close();
    navigate(row);
  }
  async function open(row, entry) {
    if (!row.event && !(row.kind === 'change' && page === 'waiting' && !row.state)) return go(row);
    entry.disabled = true;
    try {
      const detail = row.event ? await api('api/inbox/read', { event: row.event }) :
        await api('api/inbox?' + new URLSearchParams({ id: row.fid, proposal: row.tid }));
      if (row.event) {
        for (const item of [...data.waiting, ...data.yours]) if (item.event === row.event) item.read = true;
        if (row.state === 'reply') return go(row);
      }
      const back = button(w('back'), () => { render(); body.querySelector('button')?.focus(); });
      body.replaceChildren(back, el('h3', {}, w(row.kind)), line(row.paper));
      if (row.event) {
        body.append(line([row.actor, w(row.state), row.para && w('para') + ' ' + row.para].filter(Boolean).join(' · ')));
        if (detail.reason) body.append(line(detail.reason));
        if (detail.partial) body.append(line(w('partial') + ' · ' + detail.partial));
      } else {
        body.append(line(detail.summary));
        for (const p of detail.paragraphs) {
          body.append(el('h4', {}, w('para') + ' ' + p.n + ' · ' + w(p.state)),
            line(w('before')), line(p.before), line(w('after')), line(p.after));
          if (p.reason) body.append(line(p.reason));
        }
      }
      body.append(button(w('review'), () => go(row)));
      panel.scrollTop = 0;
      back.focus();
    } catch {
      body.replaceChildren(failed('title', () => load(true)));
    } finally { entry.disabled = false; }
  }
  return { trigger, load };
}
