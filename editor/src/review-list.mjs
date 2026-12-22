import { ui, lang } from './i18n.js';

// These are two stores. A paragraph reply goes to the saved paper, even
// from a copy. A marked suggestion belongs to this editor document only.
export function reviewRows(threads, discussion) {
  const rows = [];
  for (const t of threads) {
    if (t.status !== 'open' || !['comment', 'suggestion'].includes(t.kind)) continue;
    const suggestion = t.kind === 'suggestion';
    rows.push({ id: t.id, suggestion, author: t.author, quote: t.quote,
      before: t.old_plain ?? t.old, after: t.new_plain ?? t.new,
      message: suggestion ? t.suggestion_reason : t.messages[0]?.text,
      replies: Math.max(0, t.messages.length - (suggestion ? 0 : 1)), anchored: t.anchored });
  }
  for (const t of discussion?.threads || []) {
    if (t.inline || t.state !== 'open') continue;
    const paragraph = discussion.paragraphs.find(p => p.anchor === t.anchor);
    rows.push({ id: t.id, paper: true, author: t.author, message: t.text,
      quote: t.quote, replies: t.replies.length, anchored: !!paragraph, paragraph });
  }
  return rows;
}

// Keep both panes mounted so switching tabs never discards a draft or changes
// the paragraph to which a reply belongs.
export function reviewPanel(el, { suggestions, rule, close }) {
  const title = ui('Review');
  const panel = el('dialog', { id: 'sheet', class: 'review-list paper-panel',
    'aria-label': title, 'aria-describedby': 'review-rule', lang, dir: lang === 'fa' ? 'rtl' : 'ltr' });
  const button = el('button', { id: 'sheet-close', class: 'btn', onclick: close }, ui('Close'));
  const tabs = el('div', { role: 'tablist', 'aria-label': title });
  const panes = [el('section', { id: 'threads' }), el('section', { id: 'suggestions' })];
  const controls = [ui('Threads'), ui('Suggestions')].map((label, index) => {
    const pane = panes[index], id = pane.id + '-tab';
    pane.setAttribute('role', 'tabpanel');
    pane.setAttribute('aria-labelledby', id);
    pane.tabIndex = 0;
    return el('button', { id, role: 'tab', 'aria-controls': pane.id,
      onclick: () => activate(index) }, label);
  });
  function activate(index) {
    controls.forEach((tab, i) => {
      tab.setAttribute('aria-selected', String(i === index));
      tab.tabIndex = i === index ? 0 : -1;
      panes[i].hidden = i !== index;
    });
  }
  tabs.append(...controls);
  tabs.addEventListener('keydown', event => {
    const index = controls.indexOf(event.target);
    if (index < 0) return;
    const next = { Home: 0, End: 1, ArrowLeft: 1 - index, ArrowRight: 1 - index }[event.key];
    if (next === undefined) return;
    event.preventDefault();
    activate(next);
    controls[next].focus();
  });
  activate(suggestions ? 1 : 0);
  panel.append(el('header', {}, el('h2', {}, title), button),
    el('p', { id: 'review-rule' }, rule), tabs, ...panes);
  panel.addEventListener('cancel', event => { event.preventDefault(); close(); });
  return { panel, threads: panes[0], suggestions: panes[1] };
}

export function paperThreads(el, host, { load, open, jump, owners }) {
  const button = (label, run) => el('button', { class: 'btn small', onclick: run }, label);
  const status = el('div', { role: 'status' });
  const body = el('div');
  host.replaceChildren(status, body);
  for (const [heading, names] of Object.entries(owners || {})) {
    host.append(el('p', {}, el('bdi', {}, heading), ' · ', ui('Section owner'), ' · ', el('bdi', {}, names.join(', '))));
  }
  if (!load) return;
  async function show() {
    status.textContent = ui('Loading');
    try {
      const rows = reviewRows([], await load());
      status.textContent = '';
      body.append(button(ui('Start a paragraph thread'), () => open()));
      for (const row of rows) {
        body.append(el('article', {}, el('bdi', {}, row.author),
          el('blockquote', { dir: 'auto' }, row.quote), el('p', { dir: 'auto' }, row.message),
          row.replies ? el('small', {}, ui('Replies'), ' · ', row.replies) : null,
          el('div', { class: 'row' }, row.anchored ? button(ui('Jump to text'), () => jump(row)) : ui('Lost its place'),
            button(ui('Open thread'), () => open(row.id)))));
      }
    } catch {
      status.replaceChildren(ui('Comments could not load.'), ' ', button(ui('Try again'), show));
    }
  }
  show();
}
