// Buttons already support Space. Give the same shortcut to in-page paper tabs.
document.addEventListener('keydown', event => {
  if (event.key === ' ' && event.target.matches('.pw-tabs[data-repo] a[href]') && event.target.hash) {
    event.preventDefault()
    if (!event.repeat) event.target.click()
  }
})

// Keep the DOM, keyboard order and visible recommendations in sync.
for (const hub of document.querySelectorAll('.rp-hub')) {
  const chooser = hub.querySelector('select')
  const twin = hub.querySelector('[hreflang]')
  const list = hub.querySelector('.rp-more ul')
  const questions = document.getElementById('research-questions')
  if (questions?.tagName === 'DETAILS') {
    if (location.hash === '#research-questions') questions.open = true
    for (const link of hub.querySelectorAll('a[href="#research-questions"]')) {
      link.addEventListener('click', () => { questions.open = true })
    }
  }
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

const emptyActivity = {
  results: ['No results yet. This page will show what studies found when they tested the claims in this paper.',
    'هنوز نتیجه‌ای منتشر نشده است. یافته‌های پژوهش‌هایی که ادعاهای مقاله را می‌آزمایند اینجا می‌آید.'],
  discussion: ['No public discussion yet. Readers’ comments and replies will appear here.',
    'هنوز گفت‌وگوی عمومی شکل نگرفته است. نظرهای خوانندگان و پاسخ‌ها اینجا می‌آید.']
}

function emptyButton(nav, tab, key, fa, invited) {
  const button = document.createElement('button')
  button.type = 'button'
  button.dataset.tab = key
  button.textContent = tab.textContent
  const panel = document.createElement('div')
  panel.className = 'rp-empty'
  panel.id = 'paper-' + key
  panel.tabIndex = -1
  panel.hidden = true
  const link = document.createElement('a')
  link.href = (fa ? '/fa/contribute/' : '/en/contribute/') + '?' +
    new URLSearchParams({do: key, on: location.pathname})
  link.textContent = fa ? 'چگونه مشارکت کنیم' : 'How to take part'
  panel.append(emptyActivity[key][fa ? 1 : 0])
  const access = document.createElement('span')
  access.className = 'rp-invitation'
  if (invited) access.append(fa
    ? ' مشارکت در نوشتن فعلاً با دعوت است. از کسی که مقاله را به شما معرفی کرده دعوت‌نامه بخواهید. '
    : ' Anyone can sign up for free. Sign in to make a private copy of an open paper and send a proposal. Co-writing requires an invitation. ')
  else access.append(fa
    ? ' ویرایش گروهی این مقاله فعال نیست. برای مشارکت در دیگر کارهای BrandNameFa دعوت‌نامه لازم است. '
    : ' This paper is open for reading only. Sign up for free to help with other projects here. ')
  panel.append(access, link)
  button.setAttribute('aria-controls', panel.id)
  button.setAttribute('aria-expanded', 'false')
  button.onclick = () => {
    const open = panel.hidden
    for (const other of nav.querySelectorAll('button[aria-controls]')) {
      document.getElementById(other.getAttribute('aria-controls')).hidden = true
      other.setAttribute('aria-expanded', 'false')
    }
    panel.hidden = !open
    button.setAttribute('aria-expanded', String(open))
    if (open) {
      panel.focus({preventScroll: true})
      panel.scrollIntoView({block: 'start'})
    }
  }
  nav.after(panel)
  tab.replaceWith(button)
  return button
}

async function showActivity(nav) {
  // A read-only hub has no workspace feed or writing links.
  const data = nav.dataset.slug ? await paperFeed(nav.dataset.slug, 'activity') : {
    counts: Object.fromEntries(Object.keys(emptyActivity).map(key => [key, {total: 0}]))
  }
  if (!data) return
  const fa = nav.matches(':lang(fa)')
  for (const tab of nav.querySelectorAll('[data-tab]')) {
    const key = tab.dataset.tab
    if (tab.dataset.reviewed) continue
    const total = data.counts?.[key]?.total
    // The static Questions link also works on read-only hubs without an activity feed.
    if (key === 'questions' && !total) continue
    const url = key === 'questions' ? null : data.tab_urls?.[key]
    if (key !== 'read' && key !== 'versions' && (total !== 0 || key === 'results') && localLink(url)) {
      tab.href = fa && key === 'results' ? url.replace(/^\/en\//, '/fa/') : url
      tab.removeAttribute('aria-disabled')
    }
    if (key === 'errors' || key === 'changes') {
      const counter = tab.querySelector('small')
      if (total > 0 && counter) counter.textContent = total.toLocaleString(fa ? 'fa' : 'en')
      continue
    }
    if (!Number.isSafeInteger(total) || total < 0) continue
    const showNumber = total > 0 || (key === 'results' && localLink(url))
    const badge = document.createElement(showNumber ? 'bdi' : 'small')
    badge.textContent = showNumber ? total.toLocaleString(fa ? 'fa' : 'en') : (fa ? 'هنوز موردی نیست' : 'none yet')
    // Results stays a real link at zero; the other empty tabs become explaining buttons.
    const control = total === 0 && !showNumber && emptyActivity[key] ? emptyButton(nav, tab, key, fa, data.propose_url) : tab
    control.append(' ', badge)
  }
  return data
}

async function showVersions(slug, slot, tab) {
  const data = await paperFeed(slug, 'versions')
  if (!data) return
  if (tab) {
    tab.href = (tab.matches(':lang(fa)') ? '/fa/' : '/en/') + 'papers/' + slug + '/versions/'
  }
  const pdf = data.latest?.pdf_url
  if (!localLink(pdf)) return
  const link = document.createElement('a')
  link.href = pdf
  link.textContent = slot.dataset.pdf
  slot.classList.remove('rp-later')
  slot.replaceChildren(link)
}

for (const nav of document.querySelectorAll('.rp-work')) {
  const activity = showActivity(nav)
  // The English manuscript and its numbered links come from one build. A
  // separately cached versions feed must never change that edition.
  const pdf = !nav.closest('.rp-paper') && nav.closest('.rp-hub').querySelector('span[data-pdf]')
  // A paper with no fixed version has no versions feed. When the activity
  // feed says so, do not ask for one (it would only answer 404).
  if (nav.dataset.slug && pdf) activity.then(data => {
    if (data?.counts?.versions?.total !== 0) showVersions(nav.dataset.slug, pdf,
      nav.querySelector('[data-tab="versions"]'))
  })
}
// Keep reader actions outside the text used to quote or match a paragraph.
for (const [index, note] of document.querySelectorAll('#reading[data-link] .rp-note').entries()) {
  const words = note.closest('#reading').dataset
  const link = document.createElement('a')
  link.href = '#' + note.previousElementSibling.id
  link.textContent = words.link
  link.setAttribute('aria-label', words.label.replace('{n}', index + 1))
  if (note.matches('.rp-note[data-feedback]')) note.querySelector('.rp-choices').prepend(link)
  else note.insertBefore(link, note.querySelector('.rp-options'))
}
for (const slot of document.querySelectorAll('li[data-pdf]')) {
  showVersions(slot.dataset.slug, slot)
}

for (const button of document.querySelectorAll('.pv-cite button')) {
  button.hidden = false
  button.onclick = async () => {
    const fa = button.matches(':lang(fa)')
    const status = button.nextElementSibling
    const text = button.previousElementSibling
    try {
      await navigator.clipboard.writeText(text.textContent)
      status.textContent = fa ? ' کپی شد' : ' Copied'
    } catch {
      const selection = window.getSelection()
      selection.selectAllChildren(text)
      status.textContent = fa ? ' متن انتخاب شد. آن را کپی کنید.' : ' Text selected. Use your device’s Copy command.'
    }
  }
}
