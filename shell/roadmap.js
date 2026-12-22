/* Enhance the static rows in place. The URL is the source of view state. */
(function () {
  'use strict';
  const root = document.querySelector('.rp');
  if (!root || !window.URLSearchParams) return;
  const one = selector => root.querySelector(selector);
  const all = selector => Array.from(root.querySelectorAll(selector));
  const tabs = all('[role=tab]');
  const fields = all('th[data-sort]');
  const zooms = all('button[data-zoom]');
  const drawer = one('#drawer');
  const canvas = one('.rp-canvas');
  const scroll = canvas.parentNode;
  const lanes = one('.rp-lanes');
  const bars = new Map(all('.rp-lanes a').map(bar => [bar.dataset.key, bar]));
  const rows = all('tbody tr');
  const columns = all('[data-column]');
  const now = one('.rp-now');
  const dayMs = 86400000;
  const first = Date.parse(canvas.dataset.first);
  const date = new Date();
  const day = (Date.UTC(date.getFullYear(), date.getMonth(), date.getDate()) - first) / dayMs;
  all('.rp-now').forEach(marker => {
    marker.hidden = day < 0 || day >= Number(canvas.dataset.days);
    if (day > canvas.dataset.days * .9) marker.setAttribute('data-end', '');
    else marker.removeAttribute('data-end');
    marker.style.left = 100 * day / canvas.dataset.days + '%';
  });
  const quarters = all('.rp-axis .rp-quarter');
  all('#jump button').forEach((button, i) => {
    button.onclick = () => { scroll.scrollLeft = quarters[i].offsetLeft; };
  });
  one('#today').hidden = now.hidden;
  one('#today').textContent = 'Today · ' + date.toLocaleDateString('en-GB');
  one('#today').onclick = () => {
    scroll.scrollLeft = now.offsetLeft - (scroll.clientWidth - now.parentNode.offsetLeft) / 2;
  };

  // Share the leftmost visible day, independent of pixel density and screen size.
  let scrollTimer;
  scroll.addEventListener('scroll', () => {
    clearTimeout(scrollTimer);
    scrollTimer = setTimeout(() => {
      if (!now.parentNode.offsetWidth || drawer.open) return;
      const offset = Math.round(scroll.scrollLeft * canvas.dataset.days / now.parentNode.offsetWidth);
      const params = new URLSearchParams(location.search);
      if (offset > 0) params.set('from', new Date(first + offset * dayMs).toISOString().slice(0, 10));
      else params.delete('from');
      const query = params.toString() ? '?' + params : '';
      if (query !== location.search) history.replaceState(null, '', location.pathname + query + location.hash);
    }, 120);
  });

  function element(tag, text) {
    const node = document.createElement(tag);
    node.textContent = text;
    return node;
  }

  function update(changes) {
    const params = new URLSearchParams(location.search);
    Object.keys(changes).forEach(key => {
      if (changes[key]) params.set(key, changes[key]);
      else params.delete(key);
    });
    history.pushState(null, '', location.pathname + (params.toString() ? '?' + params : '') + '#plan');
    render();
  }

  function groupRows(items, field) {
    const groups = new Map();
    items.forEach(item => {
      const label = item[field] || '';
      if (!groups.has(label)) groups.set(label, []);
      groups.get(label).push(item);
    });
    return groups;
  }

  function drawTimeline(items, group) {
    lanes.textContent = '';
    groupRows(items, group).forEach((list, label) => {
      const section = element('section', '');
      if (label) {
        const heading = element('h3', label + ' ');
        heading.appendChild(element('small', list.length));
        section.appendChild(heading);
      }
      list.forEach(item => section.appendChild(item.bar));
      lanes.appendChild(section);
    });
  }

  function drawTable(items, group, sort, descending) {
    const table = one('table');
    const index = fields.findIndex(th => th.dataset.sort === sort);
    fields.forEach((th, i) => {
      if (index === i) th.setAttribute('aria-sort', descending ? 'descending' : 'ascending');
      else th.removeAttribute('aria-sort');
    });
    Array.from(table.tBodies).forEach(body => table.removeChild(body));
    if (index !== -1) {
      const value = item => {
        const cell = item.row.cells[index];
        return cell.getAttribute('data-date') || (cell.querySelector('a') || cell).textContent;
      };
      items.sort((a, b) => value(a).localeCompare(value(b), 'en') * (descending ? -1 : 1));
    }
    groupRows(items, group).forEach((list, label) => {
      const body = table.createTBody();
      if (label) {
        const heading = element('th', label + ' · ' + list.length);
        heading.scope = 'rowgroup';
        heading.colSpan = fields.length;
        body.insertRow().appendChild(heading);
      }
      list.forEach(item => body.appendChild(item.row));
    });
  }

  function drawBoard(items, group) {
    columns.forEach(column => {
      const list = items.filter(item => item.row.dataset.state === column.dataset.column);
      const body = column.querySelector('div');
      body.textContent = '';
      column.querySelector('h3').textContent = column.dataset.name + ' · ' + list.length;
      groupRows(list, group).forEach((members, label) => {
        if (label && group !== 'state') body.appendChild(element('h4', label));
        members.forEach(item => {
          const card = item.bar.cloneNode(true);
          card.removeChild(card.lastElementChild);
          card.appendChild(element('small', item.theme + ' · ' + item.owner));
          body.appendChild(card);
        });
      });
      if (!list.length) body.appendChild(element('p', 'No items'));
    });
  }

  const items = rows.map(row => ({
    row, bar: bars.get(row.dataset.key), theme: row.cells[1].textContent,
    state: row.cells[2].textContent, owner: row.cells[5].textContent
  }));

  function render() {
    const params = new URLSearchParams(location.search);
    const view = params.get('view') || (location.hash === '#table' ? 'table' : 'timeline');
    const active = tabs.find(tab => tab.getAttribute('aria-controls') === view) || tabs[0];
    tabs.forEach(tab => {
      const panel = one('#' + tab.getAttribute('aria-controls'));
      panel.hidden = tab !== active;
      panel.setAttribute('role', 'tabpanel');
      panel.setAttribute('aria-labelledby', tab.id);
      panel.tabIndex = 0;
      tab.tabIndex = panel.hidden ? -1 : 0;
      tab.setAttribute('aria-selected', String(!panel.hidden));
    });
    all('.rp-tools select').forEach(select => {
      const fallback = select.id === 'group' && active !== tabs[0] ? 'none' : '';
      select.value = params.get(select.id) || fallback;
      if (select.selectedIndex < 0) select.selectedIndex = 0;
    });
    const theme = one('#theme').value;
    const state = one('#state').value;
    const group = one('#group').value;
    const matches = items.filter(item => (!theme || theme === item.row.dataset.theme) &&
                                         (!state || state === item.row.dataset.state));
    one('#clear').hidden = !theme && !state;
    one('#count').textContent = matches.length ? matches.length + ' of ' + items.length + ' items'
      : 'No matching items. Clear filters to see the whole plan.';
    all('#later li').forEach(li => { li.hidden = !!theme && li.dataset.theme !== theme; });
    const zoom = zooms.find(button => button.dataset.zoom === params.get('zoom')) || zooms[2];
    canvas.dataset.zoom = zoom.dataset.zoom;
    one('#jump').hidden = zoom.dataset.zoom === 'year';
    zooms.forEach(button => button.setAttribute('aria-pressed', String(button === zoom)));
    drawTimeline(matches, group);
    const offset = (Date.parse(params.get('from')) - first) / dayMs;
    scroll.scrollLeft = offset >= 0 && offset < canvas.dataset.days
      ? offset / canvas.dataset.days * now.parentNode.offsetWidth : 0;
    drawBoard(matches, group);
    drawTable(matches, group, params.get('sort'), params.get('dir') === 'desc');
  }

  columns.forEach(column => { column.dataset.name = column.querySelector('h3').textContent; });
  tabs.forEach((tab, i) => {
    tab.onclick = () => update({view: tab.getAttribute('aria-controls')});
    tab.onkeydown = event => {
      const keys = {ArrowLeft: (i + 2) % 3, ArrowRight: (i + 1) % 3, Home: 0, End: 2};
      const next = tabs[keys[event.key]];
      if (next) {
        event.preventDefault();
        next.focus();
        next.click();
      }
    };
  });
  fields.forEach(th => {
    const button = element('button', th.textContent);
    button.onclick = () => update({sort: th.dataset.sort,
      dir: th.getAttribute('aria-sort') === 'ascending' ? 'desc' : 'asc'});
    th.textContent = '';
    th.appendChild(button);
  });
  all('.rp-tools select').forEach(select => {
    select.onchange = () => update({[select.id]: select.value});
  });
  one('#clear').onclick = () => {
    one('#theme').focus();
    update({theme: '', state: ''});
  };
  zooms.forEach(button => {
    button.onclick = () => update({zoom: button.dataset.zoom});
  });

  // Preserve native fragment links and :target details in browsers without dialog.
  let opener;
  function showItem() {
    if (!drawer.showModal) return;
    const source = document.getElementById(location.hash.slice(1));
    if (!source || !source.classList.contains('rp-detail')) {
      if (drawer.open) {
        drawer.close();
        (opener && root.contains(opener) ? opener : one('[aria-selected=true]')).focus();
        opener = null;
      }
      return;
    }
    const body = drawer.querySelector('div');
    body.textContent = '';
    const copy = source.cloneNode(true);
    copy.removeAttribute('id');
    copy.querySelector('h2').id = 'item-title';
    body.appendChild(copy);
    if (!drawer.open) drawer.showModal();
    drawer.scrollTop = 0;
    const heading = one('#item-title');
    heading.tabIndex = -1;
    heading.focus({preventScroll: true});
  }
  function close() {
    history.replaceState(null, '', location.pathname + location.search + '#plan');
    showItem();
  }
  drawer.oncancel = event => { event.preventDefault(); close(); };
  one('#close').onclick = close;
  root.addEventListener('click', event => {
    const link = event.target.closest('a[href^="#item="]');
    if (!link || !drawer.showModal || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    if (!drawer.open) opener = link;
    history.pushState(null, '', link.hash);
    showItem();
  });
  window.addEventListener('popstate', () => { render(); showItem(); });
  window.addEventListener('hashchange', showItem);
  render();
  if (drawer.showModal) one('#item-details').hidden = true;
  all('.rp-static').forEach(node => { node.hidden = true; });
  one('.rp-tools').hidden = false;
  one('.rp-zoom').hidden = false;
  if ((location.search && !location.hash) || location.hash.indexOf('#item=') === 0)
    one('#plan').scrollIntoView();
  showItem();
})();
