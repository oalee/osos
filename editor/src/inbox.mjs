import {decisionForm, spec} from './decision.mjs';
// Only the inbox is bilingual. Submitted text keeps its original language.
const words = {
  oldest: ['Oldest first'], largest: ['Largest group first'], select: ['Select'],
  reviewSelected: ['Review selected'], sharedReason: ['Everyone in this selection will get the same reason.'],
  combine: ['Combine'], keepItem: ['Problem or idea to keep'],
  overdue: ['Overdue'], groups: ['Review groups'], assignTo: ['Profile address or area of work'],
  verifiedAccept: ['I confirmed the wording and credit directly with the contributor. Accept this proposal'],
  findingImage: ['Private screenshot or sketch'],
  findingDecision: ['Name the task or the release that fixes this problem.'],
  testAccount: ['Test account'],
  copyLooks: ['Public copies awaiting a first look'],
  askChanges: [spec.choices.return], shortcut: ['R opens Ask for changes'],
  delivery: ['Decisions will appear on the site on'],
  aiOnly: ['AI-assisted only'], allGroups: ['All groups'],
  title: ['For you', 'برای شما'], waiting: ['Waiting for you', 'منتظر شما'], yours: ['Yours', 'کارهای شما'],
  caughtUp: ['Nothing waiting for review'], checkLater: ['New proposals will appear here. You can close the inbox.'],
  sequential: ['Read proposals one at a time'], following: ['Following'], item: ['Item updated'],
  paper: ['Paper updated'],
  answerReviews: ['Answer review points'], assessResults: ['Check reports from people who repeated the work'],
  decideWording: ['Decide which wording to accept'], resolveComment: ['Reply or resolve'],
  firstDecision: ['Review access requests'],
  empty: ['Nothing is waiting for you.', 'چیزی منتظر شما نیست.'],
  none: ['Nothing here yet.', 'هنوز چیزی اینجا نیست.'],
  close: ['Close', 'بستن'], retry: ['Retry', 'تلاش دوباره'], refresh: ['Refresh', 'تازه‌سازی'],
  sentOnly: ['Waiting for the author', 'منتظر نویسنده'], sent: [spec.status.open, 'برای بررسی فرستاده شد'],
  held: [spec.status.held, 'در انتظار نگاه نخست'], returned: [spec.status.returned, 'به شما برگردانده شد'],
  firstLook: ['A moderator checks it before review.', 'یک ناظر نخست آن را می‌بیند.'],
  readChanges: ['Read what to change', 'ببینید چه باید تغییر کند'], decision: ['See the decision', 'دیدن تصمیم'],
  proposal: ['Proposal', 'پیشنهاد'], copy: ['Your copy', 'نسخهٔ شما'], behind: ['Your copy is behind', 'نسخهٔ شما عقب است'],
  update: ['Update my copy', 'نسخه‌ام را به‌روز کن'], pending: [spec.status.open, 'فرستاده شد؛ در انتظار'],
  draft: ['Saved, not sent', 'ذخیره شده، فرستاده نشده'], unread: ['New', 'تازه'],
  change: ['Proposed change', 'تغییر پیشنهادی'], suggestion: ['Suggestion', 'پیشنهاد'],
  paragraph: ['Paragraph comment', 'نظر روی بند'], comment: ['Comment', 'نظر'],
  asked: ['Give a second opinion'],
  mention: ['Mentioned you', 'از شما نام برد'],
  discussion: ['Discussion', 'گفت‌وگو'], reply: ['Reply', 'پاسخ'], join: ['Join requests', 'درخواست‌های عضویت'],
  note: ['Private note', 'یادداشت خصوصی'], ai: ['An AI helped write this', 'هوش مصنوعی در نوشتن این متن کمک کرد'],
  report: ['Reader report', 'گزارش خواننده'], reports: ['Reader reports', 'گزارش‌های خوانندگان'],
  reviews: ['Changes and comments', 'تغییرها و نظرها'], paragraphs: ['Paragraph comments', 'نظرهای روی بندها'],
  outcomes: ['Decisions and replies', 'تصمیم‌ها و پاسخ‌ها'], copies: ['Your copies', 'نسخه‌های شما'],
  queue: ['Notes', 'یادداشت‌ها'], people: ['People', 'افراد'], failed: ['could not be loaded.', 'بارگذاری نشد.'],
  accepted: [spec.status.accepted, 'پذیرفته شد'], rejected: [spec.status.declined, 'پذیرفته نشد'],
  declined: [spec.status.declined, 'پذیرفته نشد'], resolved: ['Resolved', 'بسته شد'], open: ['Open', 'باز'],
  partial: [spec.status.partial, 'بخشی از آن پذیرفته شد'], para: ['Paragraph', 'بند'],
  count: ['Paragraphs', 'بندها'], review: ['Review in editor', 'بررسی در ویرایشگر'],
  back: ['Back to the list', 'بازگشت به فهرست'], today: ['Today', 'امروز'],
  before: ['Before', 'پیش از تغییر'], after: ['After', 'پس از تغییر'],
};

export function forYou({ api, el, wordParts, navigate, name, fa, count, review }) {
  const w = key => words[key][fa ? 1 : 0] ?? words[key][0];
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
  const waitingCount = () => (data.total ?? data.waiting.length) +
    Object.values(data.paper_reports || {}).reduce((a, b) => a + b, 0) + firstLooks();
  let page = 'waiting', sentOnly = false, data;
  const firstLooks = () => (data.first_looks || []).reduce((n, item) => n + item.count, 0);
  function failed(key, retry) {
    return el('p', { role: 'alert' }, w(key) + ' ' + w('failed') + ' ', button(w('retry'), retry));
  }
  async function load(show, first = false) {
    try {
      data = await api('api/inbox');
    } catch {
      data = { waiting: [], yours: [], errors: ['title'] };
    }
    const n = data.errors.length ? null : waitingCount();
    count(n);
    trigger.textContent = w('title') + (n ? ' (' + n + ')' : '');
    if (show || (first && (n || data.undo?.length || data.errors.length || data.yours.some(x => x.read === false)))) {
      if (!panel.open && n === 0 && !data.undo?.length &&
          (first || data.yours.some(row => ['accepted','partial','declined','rejected','returned'].includes(row.state)))) {
        page = 'yours';
        sentOnly = false;
      }
      render();
      if (!panel.open) panel.showModal();
    }
    return panel.open;
  }
  // The working view is English. Reader and reviewer tabs retain their locale.
  let lane, largest = false, generation = 0;
  function work() {
    const version = ++generation;
    const rows = data.waiting;
    const fits = (row, key) => key === 'Past promise' ? row.late : row.lane === key;
    const counts = key => rows.reduce((n, r) =>
      n + (key === 'Past promise' ? r.late : r.lane === key ? r.size : 0), 0);
    if (!lane || !counts(lane)) lane = data.lanes.find(counts) || data.lanes[0];
    const lanes = el('div', { class: 'fy-lanes', role: 'group', 'aria-label': w('groups') });
    const list = el('div', { class: 'fy-list' });
    const pane = el('section', { class: 'fy-detail', tabindex: '-1', 'aria-label': 'Review' });
    const footer = el('footer', {}, w('delivery') + ' ' + data.next_day + ' ' + data.next + ' UTC.');
    const oldest = rows.reduce((day, row) => !day || row.day < day ? row.day : day, '');
    const area = el('div', { class: 'fy-work', lang: 'en', dir: 'ltr' },
      line((data.errors.length ? 'Count unavailable' : waitingCount() + ' waiting') + ' · ' + data.late + ' past the ' + data.days + '-day promise' +
        (oldest ? ' · oldest ' + oldest : '')),
      el('div', { class: 'fy-columns' }, lanes, list, pane), footer);
    for (const [key, title] of [['reviews', w('answerReviews')], ['results', w('assessResults')]]) {
      const n = data.paper_reports?.[key];
      if (n) area.prepend(el('a', { href: '/account/#' + key }, title + ' · ' + n));
    }
    body.append(area);
    const refresh = () => load(true);
    function problem(host) {
      host.append(el('p', { role: 'alert' }, 'Check the reason and refresh to review the current group. ',
        button('Refresh', refresh)));
    }
    async function send(host, payload) {
      for (const b of host.querySelectorAll('button')) b.disabled = true;
      try {
        await api('api/inbox/decide', payload);
        await refresh();
      } catch {
        for (const b of host.querySelectorAll('button')) b.disabled = false;
        problem(host);
      }
    }
    if (data.pauses) {
      const kind = el('select', { 'aria-label': 'Kind of contribution' },
        ...Object.keys(data.pauses).map(key => el('option', { value: key }, key)));
      const until = el('input', { type: 'date', 'aria-label': 'First day open again' });
      const choose = () => { until.value = data.pauses[kind.value]; };
      kind.onchange = choose;
      choose();
      const controls = el('details', {}, el('summary', {}, 'Pause kinds'),
        kind, el('label', {}, ' Paused until ', until),
        button('Pause', () => {
          if (until.value) return send(controls, { pause: kind.value, until: until.value });
          else until.focus();
        }),
        button('Resume', () => send(controls, { pause: kind.value, until: '' })),
        button('Refresh counts', () => send(controls, { meter: 'refresh' })),
        line('Forms change immediately. The public page updates at the next build.'));
      area.prepend(controls);
    }
    for (const job of data.undo) {
      footer.append(el('div', {}, el('bdi', {}, job.label), ' · ' + job.action + ' ×' + job.size + ' · ' + job.day + ' ',
        button('Undo', () => send(footer, { undo: job.operation }))));
    }
    for (const key of data.lanes) {
      const b = button((key === 'Past promise' ? w('overdue') : key) + ' ' + counts(key), () => {
        if (lane === key) return;
        lane = key;
        clearSelection();
        draw();
      });
      b.dataset.lane = key;
      lanes.append(b);
    }
    let selection, current, actionButtons = {};
    let aiOnly = false;
    const chosen = new Map();
    const batchButton = button(w('reviewSelected'), reviewSelection);
    function clearSelection() {
      chosen.clear();
      batchButton.textContent = w('reviewSelected');
    }
    if (data.journeys) {
      footer.append(batchButton, line('j/k move · x select · a accept · r return · d decline · m assign · u undo'));
      if (data.digest?.length) {
        const digest = el('details', {}, el('summary', {}, 'Daily decisions and follow-ups'));
        for (const item of data.digest) {
          const row = line([item.day, item.scope, item.kind, item.action].filter(Boolean).join(' · '));
          if (item.reopen) row.append(button('Reopen', () => send(row, {reopen:item.ticket})));
          if (item.claimed) {
            const text = el('input', {maxlength:'300', placeholder:'Follow-up request'});
            row.append(text, button('Ask contributor', () => send(row, {ask:item.ticket, text:text.value})));
          }
          digest.append(row);
        }
        area.append(digest);
      }
    } else {
      footer.append(line(w('shortcut')));
    }
    area.onkeydown = event => {
      if (event.ctrlKey || event.altKey || event.metaKey || event.target.matches('input, textarea, select')) return;
      const buttons = Array.from(list.querySelectorAll('.for-you-row'));
      const key = event.key;
      if (['j','k'].includes(key) && buttons.length) {
        const i = buttons.indexOf(selection);
        buttons[Math.max(0, Math.min(buttons.length - 1, i + (key === 'j' ? 1 : -1)))].click();
        selection.scrollIntoView({block:'nearest'});
      } else if (key === 'x' && current?.batch?.length) toggle(current);
      else if (key === 'u' && data.undo.length) send(footer, {undo:data.undo[0].operation});
      else actionButtons[({a:'accept', r:'return', d:'decline', m:'assign'})[key]]?.click();
    };
    function toggle(row) {
      revision++;
      if (!current) {
        pane.replaceChildren();
        actionButtons = {};
      }
      if (chosen.has(row.group)) chosen.delete(row.group);
      else chosen.set(row.group, row);
      batchButton.textContent = w('reviewSelected') + ' (' + chosen.size + ')';
      const tick = list.querySelector('[data-group="' + row.group + '"]');
      if (tick) tick.checked = chosen.has(row.group);
    }
    let revision = 0;
    async function reviewSelection() {
      const request = ++revision;
      const selected = [...chosen.values()];
      if (!selected.length) return;
      current = selection = null;
      actionButtons = {};
      const batch = [];
      const items = [];
      let actions = selected[0].batch;
      let recommend = false;
      pane.replaceChildren(line('Loading…'));
      try {
        for (const row of selected) {
          const detail = await api('api/inbox?group=' + row.group);
          batch.push({group:row.group, opened:detail.opened});
          items.push(...detail.items);
          recommend ||= detail.recommend;
          actions = actions.filter(x => row.batch.includes(x) && detail.actions.includes(x));
        }
      } catch { problem(pane); return; }
      if (request !== revision || selection || version !== generation) return;
      if (items.length > 50) actions = actions.filter(x => !['decline','return'].includes(x));
      show({kind:'Selected',size:items.length}, {items, actions, recommend, batch, source:'note',
        reasons:data.reasons});
    }
    function draw(focus) {
      revision++;
      current = selection = null;
      actionButtons = {};
      for (const b of lanes.children) b.setAttribute('aria-pressed', b.dataset.lane === lane);
      const shown = rows.filter(r => fits(r, lane) && (!aiOnly || r.ai));
      // Preserve the server's priority for name removal requests.
      if (largest) shown.sort((a, b) => b.size - a.size);
      const sort = button(w(largest ? 'largest' : 'oldest'), () => {
        largest = !largest;
        draw('sort');
      });
      list.replaceChildren(el('div', { class: 'fy-sort' }, shown.length + ' groups', sort));
      if (rows.some(row => row.ai)) {
        const filter = button(w(aiOnly ? 'allGroups' : 'aiOnly'), () => {
          aiOnly = !aiOnly;
          clearSelection();
          draw('filter');
        });
        list.children[0].append(filter);
        if (focus === 'filter') filter.focus();
      }
      pane.replaceChildren(line(shown.length ? 'Open a group to review it.' : 'Nothing waiting here.'));
      if (!waitingCount() && !data.errors.length) pane.replaceChildren(line('Nothing is waiting.' +
        (data.last ? ' Last answer ' + data.last + '.' : '')));
      const decision = {change:'decideWording', suggestion:'decideWording', comment:'resolveComment',
        paragraph:'resolveComment', join:'firstDecision', appeal:'asked'};
      for (const row of shown) {
        const b = button([row.test && (fa ? 'آزمایشی' : w('testAccount')), decision[row.kind] ? w(decision[row.kind]) : row.kind, '×' + row.size, row.ai && 'AI-assisted ' + row.ai]
          .filter(Boolean).join(' · '), () => reviewGroup(row, b));
        b.className = 'for-you-row';
        b.append(el('span', { dir: 'auto' }, row.title),
          el('small', {}, el('bdi', {}, row.target), row.day, row.late ? w('overdue') : ''));
        if (data.journeys && row.batch.length) {
          const tick = el('input', {type:'checkbox', 'aria-label':[w('select'), row.kind, row.title, row.day].join(' '), 'data-group':row.group, checked:chosen.has(row.group), onchange:() => toggle(row)});
          list.append(el('label', {}, tick, ' Select ' + row.kind));
        }
        list.append(b);
      }
      list.scrollTop = 0;
      if (focus === 'sort') sort.focus();
    }
    function fields(block, item) {
      const pair = wordParts && [['before','after'], ['old_plain','new_plain'], ['old','new']]
        .find(keys => keys.every(k => typeof item[k] === 'string'));
      if (pair) {
        const parts = wordParts(item[pair[0]], item[pair[1]]);
        block.append(el('p', {dir:'auto'}, ...parts.map(p =>
          p.removed || p.added ? el(p.removed ? 'del' : 'ins', {}, p.value) : p.value)));
      }
      for (const [k,v] of Object.entries(item)) {
        if (k === 'key' || v == null || v === '' || pair?.includes(k)) continue;
        if (pair?.[0] === 'old_plain' && ['old','new'].includes(k)) continue;
        block.append(field(k, v));
      }
    }
    function field(key, value) {
      if (key === 'screenshot_png') {
        return el('details', {}, el('summary', {}, w('findingImage')),
          el('img', {src: 'data:image/png;base64,' + value, alt: w('findingImage'),
            loading: 'lazy', style: 'max-width:100%;height:auto'}));
      }
      if (Array.isArray(value)) {
        const parts = document.createDocumentFragment();
        for (const part of value) {
          const block = el('div', { class: 'fy-part' });
          fields(block, part);
          parts.append(block);
        }
        return parts;
      }
      if (value && typeof value === 'object') {
        return el('div', {}, ...Object.entries(value).map(([k,v]) => field(k, v)));
      }
      if (['source', 'source_url'].includes(key) && /^https?:\/\/[^\s]+$/i.test(value)) {
        return el('p', {}, el('a', { href: value, dir: 'ltr', target: '_blank', rel: 'noopener noreferrer' }, value));
      }
      const tag = ['old', 'before', 'old_plain'].includes(key) ? 'del' :
        ['new', 'after', 'new_plain'].includes(key) ? 'ins' : 'span';
      return el('p', {}, el('strong', {}, key === 'ai_model' ? 'AI assistance' : key.replaceAll('_', ' ')),
        ' ', el(tag, { dir: 'auto' }, String(value)));
    }
    async function reviewGroup(row, entry) {
      selection?.setAttribute('aria-pressed', false);
      selection = entry;
      current = row;
      actionButtons = {};
      entry.setAttribute('aria-pressed', true);
      pane.replaceChildren(line('Loading…'));
      let detail;
      try { detail = await api('api/inbox?group=' + row.group); }
      catch { if (entry === selection) { pane.replaceChildren(); problem(pane); } return; }
      if (version !== generation || entry !== selection || !pane.isConnected) return;
      if (data.admin && row.batch?.length) detail.actions.push('assign');
      show(row, detail);
    }
    function show(row, detail) {
      actionButtons = {};
      pane.replaceChildren(el('h3', {}, row.kind + ' ×' + row.size));
      for (const [i, item] of detail.items.entries()) {
        if (row.size > 1) pane.append(el('h4', {}, (i + 1) + ' of ' + row.size));
        fields(pane, item);
      }
      if (detail.link?.number) pane.append(button(w('proposal') + ' ' + detail.link.number, () => go(detail.link)));
      if (detail.link && detail.link.kind !== 'code') pane.append(button('Open in editor', () => go({ ...detail.link, number: null })));
      const controls = el('div', { class: 'fy-controls' });
      const form = el('div');
      pane.append(controls, form);
      if (detail.recommend) pane.append(line('Recommendation only. An author must decide.'));
      const labels = { merge:w('combine'), publish:'Publish', removed:'Removed', kept:'Kept', assign:'Assign',
        remove:'Confirm name removal', opinion:'Give second opinion', answer:'Answer', already:'Already answered',
        verified_accept: w('verifiedAccept'),
        accept: detail.source === 'report' ? 'Accept, fix later' : spec.choices.accept,
        question: 'Ask a question', decline: detail.source === 'support' ? 'Decline' : spec.status.declined, return: detail.source === 'editor' ? w('askChanges') : 'Return', invite: 'Invite', resolve: 'Resolve' };
      const paper = detail.source === 'editor' && row.kind === 'change' && !detail.recommend &&
        detail.actions.some(op => Object.hasOwn(spec.choices, op));
      if (paper) {
        const choices = decisionForm(el, text => text, {
          accept:detail.actions.includes('accept'), request:detail.actions.includes('return'),
          decline:detail.actions.includes('decline'),
          submit:(action, note) => send(pane, {group:row.group, opened:detail.opened, action, reason:'', note})
        });
        for (const op of detail.actions.filter(op => Object.hasOwn(spec.choices, op))) actionButtons[op] = {click() {
          choices.querySelector('select').value = op;
          choices.querySelector('textarea').focus();
        }};
        form.append(choices);
      }
      for (const action of detail.actions) {
        if (paper && Object.hasOwn(spec.choices, action)) continue;
        actionButtons[action] = button(labels[action] + '…', () => {
          form.replaceChildren();
          const suggested = detail.items[0]?.recommended?.find(r => r.action === action);
          const coded = action === 'decline' && ['open', 'note'].includes(detail.source);
          const required = !coded && (detail.source === 'support' || ['decline', 'return'].includes(action) || detail.source === 'report' || ['code', 'fault'].includes(row.kind));
          const reason = el('select', {}, el('option', { value: '' }, 'Choose a reason'),
            ...detail.reasons.map(x => el('option', {value:x}, x.replaceAll('-', ' '))));
          if (coded && row.size > 1) form.append(line(w('sharedReason')));
          if (coded) form.append(el('label', {}, 'Reason (required)', reason));
          const note = el('textarea', { maxlength: '300', rows: '3', dir: 'auto' });
          const label = detail.source === 'support' ? 'Private reply on the receipt (required)' : ({merge:w('keepItem'), remove:'Changed page links, separated by spaces',
            opinion:'Second opinion', answer:'Answer for every asker', already:'Link to the answer',
            assign:w('assignTo')})[action] || (action === 'decline' && !coded ? 'Reason (required)' :
            action === 'accept' && row.kind === 'code' ? 'Reason (required)' :
            action === 'accept' && row.kind === 'fault' ? w('findingDecision') :
            action === 'accept' && detail.source === 'report' ? 'Public summary (required). Use your own words.' :
            action === 'return' ? 'What to change (required)' : 'A sentence for the sender (optional)');
          if (action !== 'resolve') form.append(el('label', {}, label, note));
          const confirm = button((detail.recommend ? 'Recommend · ' : 'Confirm · ') + labels[action] + ' ×' + row.size, () =>
            send(pane, { ...(detail.batch ? {batch: detail.batch} : {group:row.group, opened:detail.opened}), action, reason: reason.value, note: note.value }));
          const preview = line('');
          if (action === 'decline') form.append(preview);
          const validate = () => {
            const needsText = required || data.journeys && (reason.value === 'already-said' ||
              ['answer','already','merge','assign','remove','opinion'].includes(action));
            confirm.disabled = (coded && !reason.value) || (needsText && !note.value.trim());
            preview.textContent = data.journeys && reason.value === 'already-said' && !note.value.trim() ?
              'Include the page link in your reply.' : [spec.status.declined, reason.value.replaceAll('-', ' '), note.value.trim()]
              .filter(Boolean).join(' · ');
          };
          if (suggested && !detail.batch && row.size === 1) {
            reason.value = suggested.reason;
            note.value = suggested.note;
          }
          reason.onchange = note.oninput = validate;
          validate();
          form.append(confirm, button('Cancel', () => form.replaceChildren()));
          (coded ? reason : action === 'resolve' ? confirm : note).focus();
        });
        if (action === 'return') actionButtons[action].setAttribute('aria-keyshortcuts', 'R');
        controls.append(actionButtons[action]);
      }
      pane.scrollTop = 0;
      pane.focus();
    }
    draw();
  }
  function render() {
    tabs.replaceChildren();
    const keys = ['waiting', 'yours'];
    if (data.following) keys.push('following');
    if (!keys.includes(page)) page = 'waiting';
    for (const key of keys) {
      const tab = button(w(key) + (data.errors.length ? '' : ' (' + (key === 'waiting' ? waitingCount() : data[key].length) + ')'),
        () => { page = key; render(); });
      tab.setAttribute('aria-pressed', page === key);
      tabs.append(tab);
    }
    body.replaceChildren(...data.errors.map(k => failed(k, () => load(true))));
    if (page === 'waiting') {
      for (const slug of data.edition_papers || []) {
        const path = '/edit/en/papers/' + slug + '/release/';
        body.append(el('p', {lang:'en', dir:'ltr'}, el('a', {href:path},
          'Review the next edition · ' + slug.replaceAll('-', ' '))));
      }
      for (const item of data.first_looks || []) {
        const path = '/edit/' + (fa ? 'fa' : 'en') + '/papers/' + item.slug + '/copies/look/';
        body.append(el('p', {}, el('a', {href:path}, w('copyLooks') + ' (' + item.count + ')')));
      }
    }
    if (page === 'waiting' && data.review_order?.length && review) {
      const start = button(w('sequential') + ' (' + data.review_order.length + ')', () => {
        const host = el('section', {lang:'en', dir:'ltr', class:'fy-review'});
        body.replaceChildren(host);
        return review(data.review_order, host, async () => {
          await load(true);
          (body.querySelector('.fy-start, button') || tabs.querySelector('button'))?.focus();
        });
      });
      start.className = 'btn primary fy-start';
      body.append(start);
    }
    if (page === 'waiting' && data.review_available && !data.review_order?.length &&
        !waitingCount() && !data.errors.length && !data.undo?.length && !data.digest?.length && !data.pauses) {
      body.append(el('div', {class:'rq-empty'}, el('h3', {}, w('caughtUp')), line(w('checkLater'))));
      return;
    }
    if (page === 'waiting' && data.lanes) {
      panel.scrollTop = 0;
      return work();
    }
    let rows = data[page];
    if (page === 'yours') {
      const check = el('input', { type: 'checkbox', checked: sentOnly, onchange: () => { sentOnly = check.checked; render(); } });
      body.append(el('label', {}, check, ' ', w('sentOnly')));
      if (sentOnly) rows = rows.filter(r => r.state === 'sent');
    }
    if (!rows.length && !data.errors.length && !(page === 'waiting' && (firstLooks() || data.review_order?.length))) body.append(line(w(page === 'waiting' ? 'empty' : 'none')));
    for (const row of rows) {
      if (page === 'following') {
        const entry = button(w(row.kind) + ' · ' + (fa && row.title_fa || row.title), async () => {
          entry.disabled = true;
          try {
            await api('api/follow', {action:'seen', url:row.url, revision:row.revision});
            location.assign(fa && row.fa ? row.url.replace('/en/', '/fa/') : row.url);
          } catch { body.replaceChildren(failed('following', () => load(true))); }
        });
        entry.className = 'for-you-row';
        body.append(entry);
        continue;
      }
      const age = Math.max(0, Math.floor((Date.now() / 1000 - row.at) / 86400));
      const when = age ? new Intl.RelativeTimeFormat(fa ? 'fa' : 'en').format(-age, 'day') : w('today');
      const title = [row.test && (fa ? 'آزمایشی' : w('testAccount')), row.read === false && w('unread'), row.number ? w('proposal') + ' ' + row.number.toLocaleString(fa ? 'fa' : 'en', { useGrouping: false }) : w(row.kind),
        row.number && row.state === 'sent' ? w('pending') : row.state && w(row.state), row.para && w('para') + ' ' + row.para].filter(Boolean).join(' · ');
      const entry = row.kind === 'note' ? el('article', {}, title) : button(title, () => open(row, entry));
      entry.className = 'for-you-row';
      const titleOfWork = fa && row.paper === 'Farsi plain texts' ? 'متن‌های سادهٔ فارسی' : row.paper;
      const meta = [row.actor, titleOfWork, when, row.count && w('count') + ' ' + (row.paragraph_count ?? row.count)].filter(Boolean);
      entry.append(el('small', {}, ...meta.map(x => el('bdi', {}, x))));
      if (row.ai_model) entry.append(el('span', {}, w('ai') + ' · ', el('bdi', {}, row.ai_model)));
      if (row.summary) entry.append(el('span', { dir: 'auto' }, row.summary));
      if (row.number) {
        if (row.state === 'held') entry.append(line(w('firstLook')));
        if (row.accepted != null) entry.append(line(w('accepted') + ' · ' + row.accepted + '/' + row.count));
        if (row.reason) entry.append(line(row.reason));
        if (row.event) entry.append(line(w(row.state === 'returned' ? 'readChanges' : 'decision')));
      }
      if (row.state === 'behind') {
        entry.append(line(fa ? `متن اصلی به نگارش ${row.version} رسید. نسخهٔ شما ${row.behind} نگارش عقب است.` :
          `The paper moved to version ${row.version}. Your copy is ${row.behind} version${row.behind === 1 ? '' : 's'} behind.`), line(w('update')));
      }
      body.append(entry);
    }
    panel.scrollTop = 0;
  }
  function go(row) {
    panel.close();
    navigate(row);
  }
  async function open(row, entry) {
    if (row.number && !row.event) return go(row);
    if (!row.event && !(row.kind === 'change' && page === 'waiting' && !row.state)) return go(row);
    entry.disabled = true;
    try {
      const detail = row.event ? await api('api/inbox/read', { event: row.event }) :
        await api('api/inbox?' + new URLSearchParams({ id: row.fid, proposal: row.tid }));
      if (row.event) {
        for (const item of [...data.waiting, ...data.yours]) if (item.event === row.event) item.read = true;
        if (row.number || row.state === 'reply' || row.state === 'mention') return go(row);
      }
      const back = button(w('back'), () => { render(); body.querySelector('button')?.focus(); });
      body.replaceChildren(back, el('h3', {}, w(row.kind)), line(row.paper));
      if (row.event) {
        body.append(line([row.test && w('testAccount'), row.actor, w(row.state), row.para && w('para') + ' ' + row.para].filter(Boolean).join(' · ')));
        if (detail.reason) body.append(line(detail.reason));
        if (detail.partial) body.append(line(w('partial') + ' · ' + detail.partial));
      } else {
        body.append(line(detail.summary));
        for (const p of detail.paragraphs) {
          body.append(el('h4', {}, w('para') + ' ' + p.n + ' · ' + w(p.state === 'open' ? 'pending' : p.state)),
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
