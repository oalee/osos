import { ui, lang } from './i18n.js';
import { createLive, wsUrl } from './live.js';
import { createSource } from './source.js';

// Keep draft typing out of the manuscript's save, review and publication controls.
export function writingPage(rooms, api, el) {
  const page = el('main', { class: 'writing-page' },
    el('a', { href: '/account/?lang=' + lang }, ui('Account')),
    el('h1', {}, ui('Write together')),
    el('p', {}, ui('This private section draft is separate from the paper.')));
  document.getElementById('app').style.display = 'none';
  document.body.append(page);
  if (rooms.some(room => room.role === 'author')) {
    page.append(el('a', { href: '?lang=' + lang }, ui('Back to writing')));
  }
  if (!rooms.length) return page.append(ui('No section invitations are active.'));
  page.append(el('p', { class: 'hint' }, ui('Choose a section to write with the other people invited to it. Your edits save automatically.')));
  const selected = new URLSearchParams(location.hash.slice(1)).get('section');
  let target;
  for (const room of rooms) {
    const error = el('div', { role: 'status', class: 'room-error' });
    const button = el('button', { class: 'btn', onclick: async () => {
      error.textContent = '';
      button.disabled = true;
      try {
        const info = await api('api/collab/auth?id=' + encodeURIComponent(room.id));
        openRoom(room, info, el);
      } catch {
        error.textContent = ui('This draft could not open. Choose the section again to retry.');
      } finally { button.disabled = false; }
    } }, el('bdi', {}, room.paper), ' · ', el('bdi', {}, room.title),
      el('span', { class: 'room-role' }, room.role === 'author' ? ui('Owner') : ui('Co-writer')));
    page.append(el('p', {}, button), error);
    if (selected && room.id.split('/').pop() === selected) target = button;
  }
  if (target) target.click();
  else if (selected) page.append(ui('This draft is unavailable.'));
}

function openRoom(room, info, el) {
  const status = el('p', { role: 'status', class: 'room-status' }, ui('Connecting…'));
  const people = el('div', { class: 'room-people' });
  const paper = el('div', { lang: 'en', dir: 'ltr' });
  const panel = el('dialog', { class: 'writing-room', 'aria-label': room.title },
    el('div', { class: 'room-head' },
      el('div', {}, el('bdi', {}, room.paper), ' · ', ui('Private draft'),
        el('h2', { dir: 'auto' }, room.title)),
      el('button', { class: 'btn', onclick: () => { if (canClose()) panel.close(); } }, ui('Close'))),
    el('p', {}, ui('Typing edits this section for everyone here. The paper stays unchanged.')),
    el('p', { class: 'hint' }, ui('Suggestions, comments and version history belong to the paper.')),
    people, status, paper);
  document.body.append(panel);
  panel.showModal();
  let source, awareness;
  function showPeople(connected = true) {
    const peers = [];
    for (const [id, state] of connected ? awareness.getStates() : []) {
      if (id !== live.ydoc.clientID && typeof state.user?.name === 'string') {
        peers.push(el('bdi', {}, state.user.name));
      }
    }
    people.replaceChildren(el('strong', {}, room.role === 'author' ? ui('Owner') : ui('Co-writer')),
      ' · ', el('bdi', {}, info.name), ui(' (you)'));
    if (peers.length) people.append(' · ', ui('Also here'), ' ', ...peers.flatMap((name, i) => i ? [', ', name] : [name]));
  }
  function report(message, warning = false) {
    status.textContent = message;
    status.classList.toggle('unsaved', warning);
  }
  showPeople(false);
  const live = createLive({
    id: room.id, url: wsUrl(room.id, info.port), user: info,
    onState(state) {
      if (state === 'synced' || state === 'reset') {
        source ||= createSource(paper, {});
        if (awareness !== live.awareness) {
          awareness?.off('change', showPeople);
          awareness = live.awareness;
          awareness.on('change', showPeople);
          source.bind(live);
          source.view.contentDOM.setAttribute('aria-label', room.title);
        }
        showPeople();
        report(live.pending ? ui('Saving…') : ui('Live · Autosave on'));
      } else {
        showPeople(false);
        report(ui('Disconnected. Keep this page open while reconnecting.'), true);
      }
    },
    onSave(state) {
      if (state === 'retry') report(ui('Save unconfirmed. Keep this tab open. Retrying…'), true);
      else report(state === 'saved' ? ui('Draft saved') : ui('Saving…'));
    }
  });
  const canClose = () => !live.pending || confirm(ui('Your last edits are not saved. Close and risk losing them?'));
  function guard(event) {
    if (live.pending) { event.preventDefault(); event.returnValue = ''; }
  }
  window.addEventListener('beforeunload', guard);
  panel.addEventListener('keydown', event => {
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 's') {
      event.preventDefault();
      event.stopPropagation();
      live.flush();
    }
  });
  panel.oncancel = event => { if (!canClose()) event.preventDefault(); };
  panel.onclose = () => {
    window.removeEventListener('beforeunload', guard);
    awareness?.off('change', showPeople);
    source?.view.destroy();
    live.destroy();
    panel.remove();
  };
}
