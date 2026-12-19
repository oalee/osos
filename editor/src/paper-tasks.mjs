// Controls shared by the private paper list, proposal form, review and history.
export function paperTasks({ el, api, words: w, toast, openChange, openItem }) {
  const button = (text, onclick) => el('button', { type: 'button', class: 'btn small', onclick }, text);
  const items = async paper => (await api('api/paper-work?list=1&paper=' + encodeURIComponent(paper)))
    .threads.filter(t => t.item);
  const label = t => [w[t.kind], t.author, t.text.slice(0, 100)].join(' · ');
  function picker(rows) {
    return el('select', { 'aria-label': w.fixes },
      el('option', { value: '' }, w.noLink),
      ...rows.filter(t => t.state === 'open').map(t => el('option', { value: t.item, dir: 'auto' }, label(t))));
  }
  async function sendPicker(paper, proposal) {
    const rows = await items(paper);
    const linked = rows.find(t => t.changes?.some(c => c.id === proposal));
    if (linked) return el('p', {}, w.fixes + ' · ' + label(linked));
    return el('label', {}, w.fixes, picker(rows));
  }

  function decorate({ card, panel, result, t, id, load, notice }) {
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
      card.append(button(w.change + ' · ' + change.text, () => { panel.close(); openChange(id, change.id); }));
      if (change.can_close) card.append(button(w.closeFixed, () =>
        update('api/proposal-link', { action: 'close', proposal: change.id })));
    }
  }

  // Fetch once per review, never once per card.
  async function reviewLinks(box, changes, id, paper, owner, handle) {
    try {
      const cards = box.querySelectorAll('[data-change]');
      const rows = await items(paper);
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
