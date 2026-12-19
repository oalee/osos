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
  if (!rooms.length) return page.append(ui('No section invitations are active.'));
  const selected = new URLSearchParams(location.hash.slice(1)).get('section');
  let target;
  for (const room of rooms) {
    const button = el('button', { class: 'btn', onclick: async () => {
      button.disabled = true;
      try {
        const info = await api('api/collab/auth?id=' + encodeURIComponent(room.id));
        openRoom(room, info, el);
      } catch {
        button.replaceChildren(ui('This draft is unavailable.'));
      } finally { button.disabled = false; }
    } }, el('bdi', {}, room.paper), ' · ', el('bdi', {}, room.title));
    page.append(el('p', {}, button));
    if (selected && room.id.split('/').pop() === selected) target = button;
  }
  if (target) target.click();
  else if (selected) page.append(ui('This draft is unavailable.'));
}

function openRoom(room, info, el) {
  const status = el('p', { role: 'status' }, ui('Connecting…'));
  const paper = el('div', { lang: 'en', dir: 'ltr' });
  const panel = el('dialog', { class: 'writing-room', 'aria-label': room.title },
    el('h2', { dir: 'auto' }, room.title),
    el('p', {}, el('bdi', {}, room.paper), ' · ', ui('This private section draft is separate from the paper.')),
    status, paper,
    el('button', { class: 'btn', onclick: () => { if (canClose()) panel.close(); } }, ui('Close')));
  document.body.append(panel);
  panel.showModal();
  let source;
  const live = createLive({
    id: room.id, url: wsUrl(room.id, info.port), user: info,
    onState(state) {
      if (state === 'synced' || state === 'reset') {
        source ||= createSource(paper, {});
        if (state === 'reset' || !source.live) source.bind(live);
        source.focus();
        status.textContent = ui('Live');
      } else {
        status.textContent = ui('Disconnected. Keep this page open while reconnecting.');
      }
    },
    onMessage(message) {
      if (message.type === 'saved') status.textContent = ui('Draft saved');
    }
  });
  const canClose = () => !source || live.synced || confirm(ui('Close anyway? Offline edits may be lost.'));
  panel.oncancel = event => { if (!canClose()) event.preventDefault(); };
  panel.onclose = () => {
    source?.view.destroy();
    live.destroy();
    panel.remove();
  };
}
