// Controls shared by the private paper list, proposal form, review and history.
export function paperTasks({ el, api, words: w, toast, openChange, openItem }) {
  const button = (text, onclick) => el('button', { type: 'button', class: 'btn small', onclick }, text);
  const list = (paper, suggest) => api('api/paper-work?list=1&paper=' + encodeURIComponent(paper) +
    (suggest ? '&suggest=1' : ''));
  const label = t => [w[t.kind], t.author, t.text.slice(0, 100)].join(' · ');
  function picker(rows) {
    return el('select', { 'aria-label': w.fixes },
      el('option', { value: '' }, w.noLink),
      ...rows.filter(t => t.state === 'open').map(t => el('option', { value: t.item, dir: 'auto' }, label(t))));
  }
  async function sendPicker(paper, proposal, edits) {
    const { threads, paragraphs } = await list(paper, edits);
    const rows = threads.filter(t => t.item);
    const linked = proposal && rows.find(t => t.changes?.some(c => c.id === proposal));
    if (linked) return { field: el('p', {}, w.fixes + ' · ' + label(linked)) };
    if (!edits) {
      const select = picker(rows);
      return { field: el('label', {}, w.fixes, select), get value() { return select.value; } };
    }

    // A copy may be behind the paper. Neither position nor a short quote identifies an edit.
    const unique = new Map(), changed = new Set(edits.map(e => e.before).filter(Boolean));
    for (const { plain, anchor } of paragraphs) {
      if (changed.has(plain)) unique.set(plain, unique.has(plain) ? null : anchor);
    }
    const anchors = new Set([...unique.values()].filter(Boolean));
    const choices = rows.filter(t => t.state === 'open').map(t => {
      const suggested = ['error', 'question'].includes(t.kind) && anchors.has(t.anchor) &&
        (t.inline || t.match === 'exact');
      const radio = el('input', { type: 'radio', name: 'fixes', value: t.item });
      const caption = [w[t.kind], t.author, t.text].join(' · ');
      const row = el('label', { class: 'chk' }, radio, el('bdi', {}, caption));
      return { suggested, radio, row, search: (caption + ' ' + (t.quote || '')).toLowerCase() };
    });
    if (!choices.length) return null;
    choices.sort((a, b) => Number(b.suggested) - Number(a.suggested));
    const none = el('input', { type: 'radio', name: 'fixes', value: '', checked: true });
    const notice = el('p', { class: 'hint', role: 'status' });
    const search = el('input', { type: 'text', autocomplete: 'off', oninput: filter,
      onkeydown: e => { if (e.key === 'Enter') e.preventDefault(); } });
    function filter() {
      const query = search.value.trim().toLowerCase();
      let matches = 0;
      for (const choice of choices) {
        const match = choice.search.includes(query);
        choice.row.hidden = !match && !choice.radio.checked;
        if (match) matches++;
      }
      notice.textContent = matches ? '' : 'No open items match your search.';
    }
    const results = el('div', { class: 'fix-options' });
    for (const choice of choices) {
      if (choice.suggested) {
        choice.row.append(el('small', {}, 'On a changed paragraph'));
      }
      results.append(choice.row);
    }
    const field = el('fieldset', { class: 'fix-picker', onchange: filter },
      el('legend', {}, w.fixes + ' (optional)'),
      el('label', { class: 'chk' }, none, w.noLink),
      el('label', {}, 'Search open items on this paper', search), notice, results);
    return { field, get value() { return choices.find(c => c.radio.checked)?.radio.value; } };
  }

  function decorate({ card, panel, result, t, id, load, notice, paper, language }) {
    if (!t.item) return;
    async function update(url, data) {
      card.inert = true;
      try {
        await api(url, { id, item: t.item, ...data });
        await load();
      } catch (e) { notice.textContent = e.message; notice.scrollIntoView(); }
      finally { card.inert = false; }
    }
    if ('assignee' in t) {
      const assign = person => update('api/assignment', { person });
      const summary = card.querySelector('summary');
      summary.append(el('small', {}, t.assignee ? w.onIt.replace('{who}', t.assignee) : w.nobody));
      if (t.state === 'open') {
        if (result.people) {
          const select = el('select', { 'aria-label': w.assign },
            el('option', { value: '' }, w.nobody),
            ...result.people.map(p => el('option', { value: p.handle, dir: 'auto' }, p.name)));
          select.value = t.assigned_handle || '';
          card.append(select, button(w.assign, () => assign(select.value || null)));
        } else if (t.assigned_to_me) card.append(button(w.clear, () => assign(null)));
        else if (!t.assignee) card.append(button(w.volunteer, () => assign('me')));
      }
    }
    for (const change of t.changes || []) {
      if (language === 'en' && change.number) {
        card.append(el('a', { href: '/edit/en/papers/' + paper + '/changes/' + change.number + '/' },
          'Proposal ' + change.number));
      }
      card.append(button(w.change + ' · ' + change.text, () => { panel.close(); openChange(id, change.id); }));
      if (change.can_close) card.append(button(w.closeFixed, () =>
        update('api/proposal-link', { action: 'close', proposal: change.id })));
    }
  }

  // Fetch once per review, never once per card.
  async function reviewLinks(box, changes, id, paper, owner, handle) {
    try {
      const cards = box.querySelectorAll('[data-change]');
      const rows = (await list(paper)).threads.filter(t => t.item);
      const byId = new Map(changes.map(c => [c.id, c]));
      const targets = new Map(rows.flatMap(t => (t.changes || []).map(c => [c.id, t])));
      for (const card of cards) {
        if (!card.isConnected) continue;
        const c = byId.get(card.dataset.change);
        if (!c) continue;
        const linked = targets.get(c.id);
        const summary = card.querySelector('.chsum');
        if (linked) {
          summary.after(button(w.fixes + ' · ' + label(linked), () => openItem(linked)));
        } else if (!c.fixes && c.status === 'open' && (owner || c.uid === handle) && rows.some(t => t.state === 'open')) {
          const select = picker(rows);
          const link = button(w.link, async () => {
            if (!select.value) return select.focus();
            link.disabled = true;
            try {
              await api('api/proposal-link', { id, proposal: c.id, item: select.value, action: 'link' });
              const target = rows.find(t => t.item === select.value);
              select.remove();
              link.replaceWith(button(w.fixes + ' · ' + label(target), () => openItem(target)));
            } catch (e) { toast(e.message, 'err'); link.disabled = false; }
          });
          summary.after(select, link);
        }
      }
    } catch (e) { toast(e.message, 'err'); }
  }

  function restore(id, rev, plainChanges, dirty) {
    const box = el('div', {});
    const notice = el('p', { role: 'status' });
    const preview = button(w.compareParagraphs, async () => {
      if (dirty()) { notice.textContent = w.saveEdits; return; }
      preview.disabled = true;
      try {
        const result = await api('api/paragraph-restore?' + new URLSearchParams({ id, rev }));
        notice.textContent = result.paragraphs.length ? w.chooseRestore : w.noRestore;
        for (const row of result.paragraphs) {
          const send = button(w.restoreOne, async () => {
            if (dirty()) { notice.textContent = w.saveEdits; return; }
            send.disabled = true;
            try {
              await api('api/paragraph-restore', { id, rev, version: result.version, n: row.n });
              send.textContent = w.restoreSent;
              toast(w.paperUnchanged, 'ok');
            } catch (e) { send.disabled = false; toast(e.message, 'err'); }
          });
          box.append(plainChanges({ changes: [row] }), send);
        }
      } catch (e) { notice.textContent = e.message; preview.disabled = false; }
    });
    box.append(preview, notice);
    return box;
  }
  return { decorate, sendPicker, reviewLinks, restore };
}
