// Reviewed summaries are public. The editor list requires a fresh grant on each reveal.
(() => {
  const reports = document.getElementById('pw-reports');
  const button = document.querySelector('[data-paper-issues]');
  const personal = document.getElementById('pw-personal');

  async function get(url, credentials) {
    const response = await fetch(url, { credentials, cache: 'no-store', redirect: 'error' });
    if (!response.ok) throw new Error();
    return response.json();
  }

  function node(tag, value) {
    const el = document.createElement(tag);
    el.dir = 'auto';
    el.textContent = value;
    return el;
  }

  if (reports) {
    const paper = reports.dataset.paper.split('/').filter(Boolean).pop();
    get('/api/me?paper=' + encodeURIComponent(paper), 'same-origin').then(async account => {
      if (account.features?.reader_reports !== true) {
        (reports.closest('.pw-report-section') || reports).hidden = true;
        return;
      }
      const {errors} = await get('/edit/api/reader-reports', 'omit');
      const list = document.createElement('ul');
      for (const error of errors) {
        if (error.state === 'resolved' || typeof error.summary !== 'string') continue;
        const row = node('li', error.summary);
        if (/^p-[a-z0-9-]+-[1-9]\d*$/.test(error.anchor) && Number.isSafeInteger(error.version)) {
          const link = node('a', 'Paragraph · reported on version ' + error.version);
          link.href = reports.dataset.paper + '#' + error.anchor;
          row.append(link);
        }
        list.append(row);
      }
      reports.append(list.children.length ? list : node('p', 'No open reports published yet.'));
    }).catch(() => reports.append(node('p', 'Reader reports are unavailable.')));
  }

  if (!button) return;
  const slug = button.dataset.paperIssues;
  const label = button.textContent;
  let generation = 0;
  function clear() {
    generation++;
    personal.replaceChildren();
    button.textContent = label;
    button.setAttribute('aria-expanded', 'false');
  }
  clear();
  button.hidden = false;
  window.addEventListener('pagehide', clear);
  document.addEventListener('visibilitychange', () => { if (document.hidden) clear(); });
  button.addEventListener('click', async () => {
    if (button.getAttribute('aria-expanded') === 'true') return clear();
    const current = ++generation;
    button.textContent = 'Hide private list';
    button.setAttribute('aria-expanded', 'true');
    personal.textContent = 'Checking access…';
    try {
      const data = await get('/edit/api/paper-work?issues=1&paper=' + encodeURIComponent(slug), 'same-origin');
      if (current !== generation) return;
      const list = document.createElement('ul');
      const labels = { error: 'Error', question: 'Question', claim: 'Claim', idea: 'Idea' };
      for (const item of data.issues) {
        const row = node('li', item.text);
        row.prepend(node('small', labels[item.kind]));
        list.append(row);
      }
      const edit = node('a', 'Open the editor');
      edit.href = '/edit/#paper=' + encodeURIComponent(slug);
      personal.replaceChildren(list.children.length ? list : node('p', 'No open editor issues.'), edit);
    } catch {
      if (current === generation) personal.textContent = 'List unavailable. Check your sign-in and paper access.';
    }
  });
})();
