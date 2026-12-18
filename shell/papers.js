// Keep the DOM, keyboard order and visible recommendations in sync.
for (const hub of document.querySelectorAll('.rp-hub')) {
  const chooser = hub.querySelector('select')
  const twin = hub.querySelector('[hreflang]')
  const list = hub.querySelector('ul')
  const rows = Array.from(list.children)
  const requested = new URLSearchParams(location.search).get('level')
  if (['new', 'background', 'expert'].includes(requested)) chooser.value = requested
  function update() {
    const level = chooser.value
    const rank = row => row.dataset.levels.split(' ').includes(level) ? 0 : 1
    list.replaceChildren(...rows.slice().sort((a, b) => rank(a) - rank(b)))
    twin.search = '?level=' + level
  }
  chooser.addEventListener('change', update)
  update()
  chooser.parentElement.hidden = false
}

// Both feeds are optional. The invitation-only editor controls belong to paper-bar.
async function paperFeed(slug, name) {
  try {
    const response = await fetch('/api/papers/' + slug + '/' + name + '.json')
    if (!response.ok) return
    const data = await response.json()
    if (data.slug === slug && data.schema_version === 1) return data
  } catch {
    // Offline or still building. Keep the static reader.
  }
}

function localLink(url) {
  return typeof url === 'string' && /^\/(?!\/)/.test(url) && !url.includes('\\')
}

async function showActivity(nav) {
  const data = await paperFeed(nav.dataset.slug, 'activity')
  if (!data) return
  const fa = nav.matches(':lang(fa)')
  for (const tab of nav.querySelectorAll('[data-tab]')) {
    const key = tab.dataset.tab
    const total = data.counts?.[key]?.total
    const url = data.tab_urls?.[key]
    if (key !== 'read' && key !== 'versions' && (total !== 0 || key === 'results') && localLink(url)) {
      tab.href = fa && key === 'results' ? url.replace(/^\/en\//, '/fa/') : url
      tab.removeAttribute('aria-disabled')
    }
    if (!Number.isSafeInteger(total) || total < 0) continue
    const showNumber = total > 0 || (key === 'results' && localLink(url))
    const badge = document.createElement(showNumber ? 'bdi' : 'small')
    badge.textContent = showNumber ? total.toLocaleString(fa ? 'fa' : 'en') : (fa ? 'هنوز موردی نیست' : 'none yet')
    tab.append(' ', badge)
  }
}

async function showVersions(slug, slot, tab) {
  const data = await paperFeed(slug, 'versions')
  if (!data) return
  if (tab) {
    tab.href = '/en/papers/' + slug + '/versions/'
    if (tab.matches(':lang(fa)')) tab.firstChild.textContent += ' (به انگلیسی)'
  }
  const pdf = data.latest?.pdf_url
  if (!localLink(pdf)) return
  const link = document.createElement('a')
  link.href = pdf
  link.textContent = slot.dataset.pdf
  slot.classList.remove('rp-later')
  slot.replaceChildren(link)
}

for (const nav of document.querySelectorAll('.rp-work[data-slug]')) {
  showActivity(nav)
  showVersions(nav.dataset.slug, nav.closest('.rp-hub').querySelector('[data-pdf]'),
    nav.querySelector('[data-tab="versions"]'))
}
for (const slot of document.querySelectorAll('li[data-pdf]')) {
  showVersions(slot.dataset.slug, slot)
}
