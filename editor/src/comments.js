// A copy's discussion always belongs to the saved paper, never to the copy.
export function sharedPaper(state) {
  return state.copy?.label && state.id?.startsWith(state.copy.label + '/')
    ? (state.copy.of || state.me.proposals?.of) + state.id.slice(state.copy.label.length) : state.id;
}

export function commentPaper(state) {
  const id = sharedPaper(state);
  return state.me.comment_papers?.includes(id) ? id : null;
}

const clean = s => s.replace(/\s+/g, ' ').trim();

export function selection(view, editor, source) {
  if (view === 'rich') {
    const { $from, $to, from, to } = editor.state.selection;
    if (!$from.sameParent($to) || !$from.parent.isTextblock) return null;
    return { paragraph: clean($from.parent.textContent), quote: clean(editor.state.doc.textBetween(from, to, ' ')) };
  }
  const { from, to } = source.selection(), text = source.get();
  const start = text.lastIndexOf('\n\n', from);
  const end = text.indexOf('\n\n', from);
  if (end >= 0 && end < to) return null;
  return { paragraph: clean(text.slice(start < 0 ? 0 : start + 2, end < 0 ? undefined : end)),
    quote: clean(text.slice(from, to)) };
}

export function target(rows, cursor) {
  if (!cursor?.paragraph) return null;
  const matches = rows.filter(p => [p.text, p.plain].includes(cursor.paragraph));
  if (matches.length === 1) return matches[0];
  if (!cursor.quote) return null;
  const quoted = rows.filter(p => (p.plain || p.text).includes(cursor.quote));
  return quoted.length === 1 ? quoted[0] : null;
}

export function filtered(threads, kind, filter) {
  return threads.filter(t => t.kind === kind && (filter === 'mine' ? t.mine || t.assigned_to_me :
    filter === 'lost' ? !t.anchor : filter === 'resolved' ? t.state !== 'open' : t.state === 'open'));
}

export function mentionPicker(el, field, people, language, translate = text => text) {
  if (!people?.length) return null;
  const fa = language === 'fa';
  const label = fa ? 'نام بردن از یک نفر' : 'Mention someone';
  const select = el('select', { 'aria-label': label, class: 'mention-picker' },
    el('option', { value: '' }, '@ ' + label),
    ...people.map(({ name, draft, test_account }) => el('option', {
      value: '@' + (draft ? 'draft' : '') + '[' + name + ']', dir: 'auto'
    }, draft ? translate('AI agent') + ' · ' + name + (fa ? ' · درخواست پیش‌نویس' : ' · Request a draft') : (test_account ? translate('Test account') + ' · ' : '') + name)));
  select.addEventListener('click', e => e.stopPropagation());
  select.addEventListener('change', () => {
    if (!select.value) return;
    const space = /\S$/.test(field.value.slice(0, field.selectionStart)) ? ' ' : '';
    field.setRangeText(space + select.value + ' ', field.selectionStart, field.selectionEnd, 'end');
    field.dispatchEvent(new Event('input', { bubbles: true }));
    select.value = '';
    field.focus();
  });
  return select;
}

export function openComments(id, author, api, el, options) {
  const { words: w, cursor, list, paper, dirty, go, language } = options;
  const heading = list ? w.lists : w.discussion;
  const panel = options.panel || el('dialog', { class: 'paper-panel', 'aria-label': heading,
    lang: language, dir: language === 'fa' ? 'rtl' : 'ltr' });
  const button = (label, onclick) => el('button', { class: 'btn', onclick }, label);
  const field = label => el('textarea', { 'aria-label': label, placeholder: label, rows: 3, dir: 'auto', maxlength: 2000 });
  const notice = el('p', { role: 'alert' }), body = el('div');
  if (options.host) {
    options.host.replaceChildren(notice, body);
  } else {
    panel.append(button(w.close, () => panel.close()), el('h2', {}, heading), notice, body);
    panel.onclose = () => panel.remove();
    document.body.append(panel);
    panel.showModal();
  }
  const unsaved = dirty();
  let tab = options.tab || 'error', filter = options.filter || 'filterOpen', current, quote = cursor?.quote || '';

  async function load(data, inline = false) {
    if (body.inert || (data && (unsaved || dirty()) && !confirm(w.confirm))) return;
    body.inert = true;
    notice.textContent = w.loading;
    try {
      let held = false;
      if (data) {
        if (inline) await api('api/thread', { id, action: data.action, tid: data.thread, text: data.text });
        else held = (await api('api/comments', { id, ...data }))?.held;
        quote = '';
      }
      const result = list ? await api('api/paper-work?list=1&paper=' + encodeURIComponent(paper))
        : await api('api/comments?discussion=1&id=' + encodeURIComponent(id));
      if (list && options.paragraphs && !result.combined) {
        const saved = await api('api/comments?id=' + encodeURIComponent(id));
        result.threads.push(...saved.threads);
      }
      notice.textContent = '';
      if (list && options.fixes && !options.selected) {
        // Resolve only within the freshly authorized list, including resolved items.
        const matches = result.threads.filter(t => t.changes?.some(c => c.number === options.fixes));
        if (matches.length !== 1) {
          notice.textContent = w.unavailable;
          return;
        }
        const [item] = matches;
        options.selected = item.id;
        tab = item.kind;
        filter = item.state === 'open' ? 'filterOpen' : 'resolved';
      }
      render(result);
      if (held) notice.textContent = (language === 'fa' ? 'در صندوق خصوصی نویسنده است.' : options.translate('Waiting for a first look by a moderator. Your comment is still private.'));
    } catch (error) {
      notice.textContent = error.status === 429 ? error.message : w.failed;
      notice.append(' ', button(w.retry, () => load()));
    } finally { body.inert = false; }
  }

  function render(result) {
    let { paragraphs, threads } = result;
    body.replaceChildren();
    if (list) {
      function group(keys, active, select) {
        const group = el('div', { class: 'paper-filters' });
        for (const k of keys) {
          const b = button(w[k], () => { select(k); render(result); });
          b.setAttribute('aria-pressed', String(k === active));
          group.append(b);
        }
        body.append(group);
      }
      group(['error', 'question', 'claim', 'idea', 'change'], tab, k => { tab = k; });
      group(['filterOpen', 'resolved', 'mine', 'lost'], filter, k => { filter = k; });
      threads = filtered(threads, tab, filter);
      if (!threads.length) body.append(el('p', {}, w.none));
    } else {
      if (!options.host) body.append(el('p', {}, w.shared));
      if (!current && options.selected) {
        const match = threads.find(t => t.id === options.selected);
        current = match?.anchor && paragraphs.find(p => p.anchor === match.anchor)?.id;
      }
      const row = current ? paragraphs.find(p => p.id === current) : target(paragraphs, cursor);
      const select = el('select', { 'aria-label': w.paragraph, dir: 'auto' },
        el('option', { value: '' }, w.choose),
        ...paragraphs.map((p, i) => el('option', { value: p.id }, (i + 1) + '. ' + p.text.slice(0, 68))));
      select.value = row?.id || '';
      select.onchange = () => { current = select.value; quote = ''; render(result); };
      body.append(select);
      if (row) {
        current = row.id;
        const kind = el('select', { 'aria-label': w.type },
          ...['comment', 'question', 'error', 'claim', 'idea'].map(k => el('option', { value: k }, w[k])));
        const message = field(w.start);
        body.append(el('blockquote', { dir: 'auto' }, quote || row.text), kind, message,
          button(w.post, () => load({ action: 'create', paragraph: row.id, quote: quote || row.text,
            kind: kind.value, text: message.value })));
        threads = threads.filter(t => t.anchor === row.anchor);
      } else {
        notice.textContent = w.choose;
        threads = threads.filter(t => !t.anchor);
      }
    }
    for (const t of threads) {
      const i = paragraphs.findIndex(p => p.anchor === t.anchor);
      const place = i < 0 ? w.lost : w.paragraph + ' ' + (i + 1) + (t.match === 'fuzzy' ? ' · ' + w.approx : '');
      const open = t.state === 'open';
      const state = open ? w.filterOpen : t.state === 'accepted' ? w.accepted : t.state === 'rejected' ? w.declined : w.resolved;
      const card = el('details', { open: options.selected === t.id },
        el('summary', {}, el('strong', { dir: 'auto' }, (open ? '○ ' : '● ') + t.text),
          el('small', {}, w[t.kind] + ' · ' + state + ' · ', el('bdi', {}, t.test_account ? w.test + ' · ' + t.author : t.author),
            ' · ', el('bdi', {}, t.time.slice(0, 10)), ' · ', w.reply + ' ' + t.replies.length)));
      if (i < 0) card.append(el('p', {}, place));
      else card.append(button(place, () => { if (options.close) options.close(); else panel.close(); go(paragraphs[i]); }));
      card.append(el('blockquote', { dir: 'auto' }, t.quote));
      const report = post => {
        if (post.report && language === 'en') {
          card.append(el('a', { href: post.report }, options.translate?.('Report this') || 'Report this'));
        }
      };
      report(t);
      for (const post of t.replies) {
        card.append(el('p', {}, el('bdi', {}, post.test_account ? w.test + ' · ' + post.author : post.author), ' · ', post.time), el('p', { dir: 'auto' }, post.text));
        report(post);
      }
      if (open) {
        const reply = field(w.reply);
        const picker = !t.member && mentionPicker(el, reply, result.mentions, language, options.translate);
        if (picker) card.append(picker);
        card.append(reply, button(w.reply, () => load({ action: 'reply', thread: t.id, text: reply.value }, t.inline)));
      }
      if (!t.inline && (author || (!t.member && open && t.mine))) card.append(button(open ? w.resolve : w.reopen,
        () => load({ action: open ? 'resolve' : 'reopen', thread: t.id })));
      if (list) options.decorate?.({ card, panel, result, t, id, load, notice, paper, language });
      body.append(el('article', {}, card));
      if (options.selected === t.id) card.scrollIntoView({ block: "start" });
    }
  }
  load();
  return panel;
}
