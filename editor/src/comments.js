// The same discussion opens from a reviewer's copy and from the saved paper.
export function commentPaper(state) {
  const id = state.copy?.label && state.id?.startsWith(state.copy.label + '/')
    ? state.me.proposals?.of + state.id.slice(state.copy.label.length) : state.id;
  return state.me.comment_papers?.includes(id) ? id : null;
}

export function openComments(id, author, api, el, selected) {
  const panel = el('dialog', { 'aria-label': 'Paragraph comments' });
  panel.style.cssText = 'margin:0 0 0 auto;width:min(100%,28rem);height:100dvh;max-height:100dvh;max-width:100%;box-sizing:border-box;border:0;padding:1.2rem;overflow-wrap:anywhere';
  const button = (label, onclick) => el('button', { class: 'btn', onclick }, label);
  const close = button('Close', () => panel.close());
  const notice = el('p', { role: 'alert' });
  const body = el('div');
  panel.append(close, el('h2', {}, 'Paragraph comments'), notice, body);
  panel.onclose = () => panel.remove();
  document.body.append(panel);
  panel.showModal();

  async function load(data) {
    if (body.inert) return;
    body.inert = true;
    notice.textContent = 'Loading…';
    try {
      const result = await api('api/comments' + (data ? '' : '?id=' + encodeURIComponent(id)), data && { id, ...data });
      notice.textContent = '';
      render(result);
    } catch (e) {
      notice.textContent = e.message;
      notice.append(' ', button('Reload saved discussion', () => load()));
    } finally { body.inert = false; }
  }

  function field(label) {
    const input = el('textarea', { 'aria-label': label, placeholder: label, rows: 3, dir: 'auto', maxlength: 4000 });
    input.style.width = '100%';
    return input;
  }

  function render({ paragraphs, threads }) {
    body.replaceChildren(el('p', {}, 'Shared with invited readers of the saved paper. Refresh by reopening this panel.'));
    const select = el('select', { 'aria-label': 'Paragraph' });
    select.style.maxWidth = '100%';
    paragraphs.forEach((p, i) => select.append(el('option', { value: p.id }, (i + 1) + '. ' + p.text.slice(0, 68))));
    const quote = field('Quote from the paragraph');
    const kind = el('select', { 'aria-label': 'Comment type' },
      ...['question', 'error', 'claim', 'idea'].map(k => el('option', {}, k)));
    const message = field('Start a thread');
    select.onchange = () => { quote.value = paragraphs[select.selectedIndex].text; };
    if (paragraphs.length) {
      select.onchange();
      body.append(select, el('p', {}, 'Keep the whole paragraph or shorten the quote.'), quote, kind, message,
        button('Comment', () => load({ action: 'create', paragraph: select.value, quote: quote.value.trim(), kind: kind.value, text: message.value })));
    }
    for (const t of threads) {
      const i = paragraphs.findIndex(p => p.anchor === t.anchor);
      const place = i < 0 ? 'Lost anchor' : 'Paragraph ' + (i + 1) + (t.match === 'fuzzy' ? ' · approximate match' : '');
      const card = el('article', {}, el('hr'), el('h3', {}, place + ' · ' + t.state),
        el('blockquote', { dir: 'auto' }, t.quote), el('strong', {}, t.kind));
      if (i >= 0) card.append(el('details', {}, el('summary', {}, 'Current paragraph'), el('p', { dir: 'auto' }, paragraphs[i].text)));
      for (const post of [t, ...t.replies]) {
        card.append(el('p', {}, el('bdi', {}, post.test_account ? 'TEST · ' + post.author : post.author), ' · ', post.time), el('p', { dir: 'auto' }, post.text));
      }
      const open = t.state === 'open';
      if (open) {
        const reply = field('Your reply');
        card.append(reply, button('Reply', () => load({ action: 'reply', thread: t.id, text: reply.value })));
      }
      if (author) card.append(button(open ? 'Resolve' : 'Reopen',
        () => load({ action: open ? 'resolve' : 'reopen', thread: t.id })));
      body.append(card);
      if (selected === t.id) card.scrollIntoView({ block: 'start' });
    }
  }
  load();
}
