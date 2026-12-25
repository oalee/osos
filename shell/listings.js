// Enhance the public cards in place. Older saved views still belong to their full finders.
(() => {
  const main = document.querySelector('main.listings')
  const form = main.querySelector('form')
  const {kind, q, state, group} = form.elements
  const overview = main.querySelector('[data-overview]')
  const results = main.querySelector('[data-results]')
  const pager = main.querySelector('.list-pages')
  const status = main.querySelector('[role=status]')
  const finder = main.querySelector('[data-finder]')
  const advanced = finder.getAttribute('href')
  const lang = document.documentElement.lang
  const fa = lang === 'fa'
  const number = new Intl.NumberFormat(lang).format
  const limit = 12
  const cards = [...main.querySelectorAll('article[data-kind]')]
  const narrower = main.querySelector('template')
  if (narrower) cards.push(...narrower.content.querySelectorAll('article'))
  const ideas = main.querySelector('[data-ideas]')
  if (ideas) ideas.remove()
  if (!kind) overview.remove()
  const normalize = s => s.normalize('NFKC').toLowerCase().replace(/ي/g,'ی').replace(/ك/g,'ک')
    .replace(/[\u200c\s]+/g,' ').trim()
  const text = new Map(cards.map(c => [c, normalize([c.dataset.keywords || '',
    ...Array.from(c.querySelectorAll('h2,h3,p'), part => part.textContent)].join(' '))]))
  const node = (tag, label, cls) => {
    const n = document.createElement(tag)
    n.textContent = label
    if (cls) n.className = cls
    return n
  }

  function setStates(value) {
    const scope = kind?.value
    state.length = 1
    const available = new Set(cards.filter(c => !scope || c.dataset.kind === scope).map(c => c.dataset.state))
    for (const label of available) state.add(new Option(label,label))
    if (available.has(value)) state.value = value
  }

  function render(page = 1) {
    const scope = kind ? kind.value : 'project'
    group.parentNode.hidden = scope !== 'idea'
    const grouped = scope === 'idea' && group.checked
    finder.href = scope === 'idea' ? '/' + lang + '/ideas/browse/all/' : advanced
    const terms = normalize(q.value).split(' ')
    const home = kind && !scope && !q.value && !state.value
    overview.hidden = !home
    results.hidden = !!home
    results.replaceChildren()
    pager.replaceChildren()
    status.textContent = ''
    if (home) return
    // parts of a study are listed inside it; they show on their own only when searched for
    const matches = cards.filter(c => (!scope || c.dataset.kind === scope)
      && (c.dataset.part === undefined || q.value.trim())
      && (!state.value || c.dataset.state === state.value)
      && terms.every(term => text.get(c).includes(term)))
    if (!matches.length) {
      status.textContent = fa ? 'موردی پیدا نشد. فیلتر‌ها را کم کنید.' : 'No matches. Try fewer filters.'
      return
    }
    const entries = []
    if (grouped) {
      const byProblem = new Map()
      for (const card of matches) {
        const links = [...card.querySelectorAll('.related a')]
        for (const link of links.length ? links : [null]) {
          const key = link?.href || ''
          if (!byProblem.has(key)) byProblem.set(key, [])
          byProblem.get(key).push({card, link})
        }
      }
      for (const rows of byProblem.values()) entries.push(...rows)
    } else {
      for (const card of matches) entries.push({card})
    }
    const total = entries.length
    const pages = Math.ceil(total / limit)
    if (!Number.isInteger(page) || page < 1 || page > pages) page = 1
    const start = (page - 1) * limit
    const end = Math.min(start + limit, total)
    // One idea may address several problems. Only the flat view counts ideas.
    const of = fa ? ' از ' : ' of '
    status.textContent = grouped
      ? (fa ? 'صفحهٔ ' : 'Page ') + number(page) + of + number(pages)
      : number(start + 1) + '–' + number(end) + of + number(total)
    if (kind && !grouped) {
      results.append(node('h2', scope ? kind.selectedOptions[0].text : fa ? 'نتایج جست‌وجو' : 'Search results'))
    }
    let grid, previous
    for (const {card, link} of entries.slice(start, end)) {
      if (!grid || previous !== link?.href) {
        if (grouped) {
          const heading = node('h2', link ? '' : fa ? 'بدون مسئلهٔ مشخص' : 'Other ideas')
          if (link) heading.append(link.cloneNode(true))
          results.append(heading)
        }
        grid = node('div', '', 'listing-grid')
        results.append(grid)
        previous = link?.href
      }
      const copy = card.cloneNode(true)
      if (grouped) copy.querySelector('.related')?.remove()
      grid.append(copy)
    }
    for (const [target,label] of [[page-1,fa ? 'قبلی' : 'Previous'],[page+1,fa ? 'بعدی' : 'Next']]) {
      if (target < 1 || target > pages) continue
      const button = node('button',label)
      button.onclick = () => {
        update(target, true)
        status.focus()
        status.scrollIntoView({block:'start'})
      }
      pager.append(button)
    }
  }

  function update(page, push) {
    const params = new URLSearchParams()
    if (kind?.value) params.set('kind',kind.value)
    if (q.value) params.set('q',q.value)
    if (state.value) params.set('state',state.value)
    if (kind?.value === 'idea' && group.checked) params.set('group','problem')
    if (page > 1) params.set('page',page)
    history[push ? 'pushState' : 'replaceState'](null, '', location.pathname + (params.size ? '?' + params : ''))
    render(page)
  }

  function restore() {
    const params = new URLSearchParams(location.search)
    const states = new Set(cards.map(c => c.dataset.state))
    const legacy = [...params.keys()].some(k => !['q','kind','state','group','page'].includes(k))
      || (params.has('kind') && (!kind || !['problem','idea'].includes(params.get('kind'))))
      || (params.has('group') && (params.get('kind') !== 'idea' || params.get('group') !== 'problem'))
      || (params.has('state') && !states.has(params.get('state')))
      || (location.hash && !document.getElementById(location.hash.slice(1)))
    if (legacy) {
      location.replace(advanced + location.search + location.hash)
      return
    }
    q.value = params.get('q') || ''
    if (kind) kind.value = params.get('kind') || ''
    setStates(params.get('state'))
    group.checked = params.get('group') === 'problem'
    render(Number(params.get('page')))
  }

  form.hidden = false
  q.addEventListener('input', () => update(1,false))
  form.addEventListener('submit', event => {event.preventDefault(); update(1,false)})
  form.addEventListener('change', event => {
    if (event.target === kind) setStates(state.value)
    if (event.target !== q) update(1,true)
  })
  addEventListener('popstate',restore)
  addEventListener('hashchange',restore)
  restore()
})()
