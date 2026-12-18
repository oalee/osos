(() => {
  const page = document.querySelector('.contribute');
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
    paper.classList.add('selected');
    if (paper.querySelector('.steps')) page.querySelector('[data-join]').dataset.paper = slug;
    if (!location.hash || location.hash === '#paper') {
      window.addEventListener('load', () => requestAnimationFrame(() => paper.scrollIntoView()));
    }
  }
  // JOIN-01 can mount renderJoin here once its tracks and moderation are approved.
  const join = page.querySelector('[data-join]');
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
