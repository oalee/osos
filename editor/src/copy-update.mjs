// Only the copy owner sees this dialog. Manuscripts always enter as text nodes.
export function updateNotice(el, w, state, start, undo) {
  const notice = el('div', { class: 'copy-update-notice' });
  const update = state.update;
  if (update?.unmatched) notice.append(w.unmatched);
  else if (update) notice.append(
    w.behind.replace('{n}', update.changed).replace('{b}', update.both), ' ',
    el('button', { type: 'button', class: 'btn small', onclick: start }, w.updateCopy));
  if (state.undoUpdate) notice.append(el('button', { type: 'button', class: 'btn small',
    onclick: () => undo(state.undoUpdate) }, w.undoUpdate));
  return notice;
}

export function updateDialog(el, w, plan, finish, errorMessage, copyName) {
  const dialog = el('dialog', { class: 'modal copy-update', 'aria-labelledby': 'update-title' });
  const choices = Array(plan.both.length).fill(null);
  const number = n => w.paragraph + ' ' + n;
  const paragraph = text => el('p', { dir: 'auto' }, text ?? w.removed);
  const list = (title, items) => el('details', {},
    el('summary', {}, title.replace('{n}', items.length)),
    ...items.map(row => el('section', {}, el('strong', {}, number(row.n)),
      paragraph(row.after ?? row.before), row.after == null ? w.removed : null)));
  const left = el('span', { role: 'status' });
  const error = el('div', { role: 'alert', tabindex: '-1' });
  const cancel = el('button', { type: 'button', class: 'btn', onclick: () => dialog.close() }, w.close);
  const go = el('button', { type: 'button', class: 'btn primary' }, w.finishUpdate);
  let busy = false;
  function refresh() {
    const n = choices.filter(c => !c || (typeof c === 'object' && !c.text.trim())).length;
    go.disabled = busy || n > 0;
    left.textContent = n ? w.choicesLeft.replace('{n}', n) : '';
  }
  dialog.append(el('h3', { id: 'update-title' }, w.updateCopy, ' · ', el('bdi', {}, copyName)),
    el('small', {}, w.software, ' ', el('bdi', { dir: 'ltr' }, 'sync fork · merge upstream')),
    el('p', {}, w.copyOnly), list(w.paperChanges, plan.paper), list(w.keptChanges, plan.mine));
  plan.both.forEach((row, i) => {
    const card = (title, text) => el('div', {}, el('strong', {}, title), paragraph(text));
    const input = el('textarea', { hidden: true, rows: 5, dir: 'auto', 'aria-label': w.combine });
    input.value = [row.mine, row.paper].filter(Boolean).join('\n');
    const buttons = [w.keepMine, w.takePaper, w.combine].map((label, index) =>
      el('button', { type: 'button', class: 'btn', 'aria-pressed': 'false', onclick: () => {
        buttons.forEach((button, j) => button.setAttribute('aria-pressed', String(index === j)));
        input.hidden = index !== 2;
        choices[i] = ['mine', 'paper', { text: input.value }][index];
        if (!input.hidden) input.focus();
        refresh();
      } }, label));
    input.addEventListener('input', () => { choices[i] = { text: input.value }; refresh(); });
    dialog.append(el('fieldset', {},
      el('legend', {}, number(row.n) + ' · ' + w.bothChanged),
      el('div', { class: 'update-cards' },
        card(w.paperNow.replace('{n}', plan.version), row.paper), card(w.yours, row.mine)),
      el('div', { class: 'row wrap' }, buttons), input));
  });
  const fields = el('fieldset', { class: 'update-actions' }, left, cancel, go);
  dialog.append(error, fields);
  dialog.addEventListener('cancel', e => { if (busy) e.preventDefault(); });
  dialog.addEventListener('close', () => dialog.remove());
  go.addEventListener('click', async () => {
    busy = true;
    dialog.querySelectorAll('fieldset').forEach(field => { field.disabled = true; });
    error.textContent = '';
    try {
      await finish(choices);
      dialog.close();
    } catch (e) {
      busy = false;
      dialog.querySelectorAll('fieldset').forEach(field => { field.disabled = false; });
      error.textContent = errorMessage(e);
      error.focus();
      refresh();
    }
  });
  refresh();
  return dialog;
}
