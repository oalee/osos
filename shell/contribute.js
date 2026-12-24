(() => {
  const page = document.querySelector('.contribute');
  // Keep the numbered text readable without JavaScript. Link the first step
  // to the catalogue and keep the open paper's own action directly below it.
  const entry = page.querySelector('#participation')
  const intro = entry?.firstChild
  if (intro?.nodeType === Node.TEXT_NODE) {
    const lines = intro.data.trim().split(/(?:^|\s)\d+\. /)
    if (lines.length === 5) {
      const list = document.createElement('ol')
      const membership = lines.shift()
      for (const [i, line] of lines.entries()) {
        const item = document.createElement('li')
        if (i === 0) {
          const link = document.createElement('a')
          link.href = '/en/papers/'
          link.textContent = line
          item.append(link)
        } else item.textContent = line
        list.append(item)
      }
      entry.before(list)
      intro.data = membership
    }
  }
  const params = new URLSearchParams(location.search);
  const growth = page.querySelector('#growth');
  function reveal() {
    const target = document.getElementById(location.hash.slice(1));
    if (target && growth.contains(target)) {
      growth.open = true;
      target.scrollIntoView();
    }
  }
  if (growth) {
    reveal();
    window.addEventListener('hashchange', reveal);
    let target = params.get('on') || '';
    if (target.startsWith(location.origin + '/')) target = target.slice(location.origin.length);
    const place = /^\/(en|fa)\/(?:[a-z0-9][a-z0-9-]*\/)*(?:#p-[a-z0-9-]+)?$/.test(target) &&
      !/wlf/i.test(target) ? target + (target.includes('#') ? '' : /^#p-[a-z0-9-]+$/.test(location.hash) ? location.hash : '') : '';
    if (place) {
      const context = page.querySelector('#context');
      context.hidden = false;
      context.querySelector('a').href = place;
    }
    const action = params.get('do');
    let selected;
    for (const row of page.querySelectorAll('[data-action]')) {
      const link = row.querySelector('a');
      if (place && link.pathname === '/say' && place.startsWith('/' + new URL(link.href).searchParams.get('lang') + '/')) {
        const url = new URL(link.href);
        url.searchParams.set('on', place);
        link.href = url.href;
      }
      if (place && row.dataset.state === 'off' && !link.hasAttribute('data-example')) link.href = place;
      if (!selected && row.dataset.action === action) selected = row;
    }
    for (const tile of page.querySelectorAll('[data-tile]')) {
      const dialog = document.getElementById('sheet-' + tile.dataset.tile);
      if (!dialog.showModal) continue;
      tile.setAttribute('aria-haspopup', 'dialog');
      dialog.querySelector('button').onclick = () => dialog.close();
      if (place && dialog.querySelector('[data-example]')) {
        const back = page.querySelector('#context a').cloneNode(true);
        dialog.querySelector('h2').after(back);
      }
      dialog.onclose = () => (growth.contains(tile) && !growth.open ? growth.querySelector("summary") : tile).focus();
      tile.onclick = event => {
        if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || event.button) return;
        event.preventDefault();
        dialog.showModal();
      };
    }
    if (selected) {
      const link = selected.querySelector('a');
      if (link.pathname === '/say') location.replace(link.href);
      else {
        const dialog = selected.closest('dialog');
        if (dialog.showModal) {
          // A closed note can still lead to an edit of the same passage.
          // The build supplies the eligible paper and the account destination.
          const copy = dialog.querySelector('[data-copy-start]');
          const [paper, anchor] = place.split('#');
          const passage = copy && selected.dataset.state === 'off' && paper === copy.pathname
            && /^p-[a-z0-9-]+-[1-9]\d*$/.test(anchor)
            && ['wording', 'error', 'source', 'check'].includes(action);
          if (passage) {
            const url = new URL(copy.dataset.copyStart, location.origin);
            url.searchParams.set('next', url.searchParams.get('next') + '#' + anchor);
            copy.href = url.href;
            copy.textContent = copy.dataset.passage;
          }
          dialog.showModal();
          (passage ? copy : link).focus();
        }
      }
    }
  }
  const mobile = matchMedia('(max-width:760px)');
  function layout() {
    for (const list of page.querySelectorAll('.steps')) {
      const first = list.querySelector('[data-state=open], [data-state=invite]');
      for (const card of list.querySelectorAll('details')) card.open = !mobile.matches || card === first;
    }
  }
  layout();
  mobile.addEventListener('change', layout);
  const slug = new URLSearchParams(location.search).get('paper');
  const paper = Array.from(page.querySelectorAll('article[data-paper]')).find(p => p.dataset.paper === slug);
  if (paper) {
    if (growth && growth.contains(paper)) growth.open = true;
    paper.classList.add('selected');
    if (paper.querySelector('.steps')) page.querySelector('[data-join]').dataset.paper = slug;
    if (!location.hash || location.hash === '#paper') {
      window.addEventListener('load', () => requestAnimationFrame(() => paper.scrollIntoView()));
    }
  }
  // JOIN-01 can mount renderJoin here once its tracks and moderation are approved.
  const join = page.querySelector('[data-join]');
  if (!join) return;
  join.addEventListener('join-error', ({detail}) => {
    if (!detail) return;
    const errors = page.querySelector('#join-errors').content;
    const message = Array.from(errors.children).find(e => e.dataset.error === detail.code);
    const status = page.querySelector('[role=status]');
    status.textContent = (message || errors.querySelector('[data-error=down]')).textContent;
    for (const field of join.querySelectorAll('[aria-describedby="join-message"]')) field.removeAttribute('aria-describedby');
    if (detail.field && join.contains(detail.field)) {
      status.id = 'join-message';
      detail.field.after(status);
      detail.field.setAttribute('aria-describedby', status.id);
      detail.field.focus();
    } else join.after(status);
  });
})();
