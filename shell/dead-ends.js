// The release contains only accepted records. Revocable public decisions stay live.
(() => {
  const root = document.querySelector('#dead-ends');
  const counters = document.querySelectorAll('[data-count-project]');
  const lang = document.documentElement.lang;
  const number = n => n.toLocaleString(lang);
  const live = async () => {
    const response = await fetch('/account/dead-ends/?public=' + lang,
      {credentials: 'omit', cache: 'no-store'});
    if (!response.ok) return [];
    return (await response.json()).records;
  };
  if (!root) {
    if (counters.length) live().then(records => counters.forEach(el => {
      const n = records.filter(r => r.project === el.dataset.countProject).length;
      el.textContent = number(Number(el.textContent.replace(/[۰-۹]/g, c => '۰۱۲۳۴۵۶۷۸۹'.indexOf(c))) + n);
    })).catch(() => {});
    return;
  }
  const form = root.querySelector('form');
  const {q, project} = form.elements;
  const entries = root.querySelector('#entries');
  const output = root.querySelector('output');
  const pager = root.querySelector('.pager');
  const prev = pager.querySelector('#prev'), next = pager.querySelector('#next');
  const propose = root.querySelector('#propose');
  const normalize = s => s.normalize('NFKC').toLowerCase().replace(/ك/g,'ک').replace(/ي/g,'ی')
    .replace(/[\s\u200c]+/g,' ').trim();
  const size = 5;
  let page = 1;
  function show() {
    const words = normalize(q.value).split(' ');
    const rows = [...entries.children];
    const found = rows.filter(el => (!project.value || project.value === el.dataset.project)
      && words.every(w => normalize(el.textContent).includes(w)));
    const n = found.length;
    page = Math.max(1, Math.min(page, Math.ceil(n / size)));
    const start = (page - 1) * size;
    const visible = new Set(found.slice(start, start + size));
    rows.forEach(el => { el.hidden = !visible.has(el); });
    output.textContent = n ? number(start + 1) + '–' + number(start + visible.size) +
      (lang === 'fa' ? ' از ' : ' of ') + number(n) : number(0);
    root.querySelector('#none').hidden = n > 0;
    pager.hidden = n <= size;
    prev.disabled = page === 1;
    next.disabled = start + size >= n;
    if (propose) {
      propose.hidden = !project.value;
      root.querySelector('#hint').hidden = !!project.value;
      propose.href = '/account/dead-ends/?project=' + project.value + (lang === 'fa' ? '&lang=fa' : '');
    }
    const url = new URL(location.href);
    url.search = '';
    if (project.value) url.searchParams.set('project', project.value);
    if (q.value) url.searchParams.set('q', q.value);
    if (page > 1) url.searchParams.set('page', page);
    history.replaceState(null, '', url);
  }
  function move(delta) {
    page += delta;
    show();
    output.tabIndex = -1;
    output.focus();
    output.scrollIntoView({block:'center'});
  }
  prev.onclick = () => move(-1);
  next.onclick = () => move(1);
  form.onsubmit = e => e.preventDefault();
  form.oninput = () => { page = 1; show(); };
  form.onreset = () => { page = 1; setTimeout(show); };
  const initial = new URLSearchParams(location.search);
  q.value = initial.get('q') || '';
  project.value = initial.get('project') || '';
  if (!project.value) project.value = '';
  page = parseInt(initial.get('page'), 10) || 1;
  form.hidden = false;
  show();
  if (root.dataset.live === '1') live().then(records => {
    for (const row of records) {
      if (![...project.options].some(o => o.value === row.project)) continue;
      const doc = new DOMParser().parseFromString(row.html, 'text/html');
      const el = doc.querySelector('article');
      const after = [...entries.children].find(r => r.dataset.date < el.dataset.date);
      entries.insertBefore(el, after || null);
    }
    show();
  }).catch(() => {});
})();
