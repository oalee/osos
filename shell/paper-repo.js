// Public corrections are separate from the account's own proposal count.
(() => {
  const tabs = document.querySelector('.pw-tabs[data-repo]')
  if (!tabs) return
  const {repo: slug, feed, edition, review, issues, accepted} = tabs.dataset
  const study = slug === 'wlf-propaganda'
  if (!/^[a-z0-9-]+$/.test(slug) || (!study && /wlf|propaganda/i.test(slug))) return
  const fa = document.documentElement.lang === 'fa'
  const lang = fa ? 'fa' : 'en'
  const tr = (en, ir) => fa ? ir : en
  const num = n => n.toLocaleString(lang)
  const paper = '/en/papers/' + slug + '/'
  const active = tabs.querySelector('[aria-current]')
  // Keep the active item visible without moving the page to the navigation bar.
  if (active && tabs.scrollWidth > tabs.clientWidth) {
    const rect = active.getBoundingClientRect(), box = tabs.getBoundingClientRect()
    if (rect.left < box.left || rect.right > box.right)
      tabs.scrollLeft += rect.left + rect.width / 2 - box.left - box.width / 2
  }
  const node = (tag, text) => {
    const item = document.createElement(tag)
    if (text) item.textContent = text
    return item
  }
  const get = async url => {
    const response = await fetch(url, {cache:'no-store', credentials:'same-origin', headers:{Accept:'application/json'}})
    if (!response.ok) throw Error('Unavailable')
    return response.json()
  }
  if (review || feed === 'summaries') {
    tabs.account = get('/api/me?paper=' + encodeURIComponent(slug)).catch(() => null)
  }
  if (review) {
    const list = '/edit' + paper + 'changes/'
    tabs.account.then(async account => {
      if (!account?.signed_in && !account?.features?.public_copies) return
      const {open} = await get(list + '?count=1')
      if (!Number.isSafeInteger(open) || open < 0) return
      tabs.querySelector('[data-tab=proposals] bdi').textContent = num(Number(accepted) + open)
      const area = document.getElementById('repo-review')
      if (!area) return
      const link = node('a', tr('Open ' + open + ' · Review proposals', 'باز ' + num(open) + ' · بررسی پیشنهادها'))
      link.href = list
      area.append(link)
    }).catch(() => {}) // The public list remains available without the editor.
  }
  const area = document.getElementById('repo-issues')
  const people = document.getElementById('repo-credits')
  const issueURL = tabs.querySelector('[data-tab=issues]').href
  const kinds = {error:tr('Error','خطا'), question:tr('Question','پرسش'),
    source:tr('Missing source','منبع ندارد'), unclear:tr('Unclear','نامفهوم')}
  const state = closed => closed ? tr('Closed','بسته') : tr('Open','باز')
  async function corrections() {
    if (feed !== 'fixes' && feed !== 'summaries') return []
    if (feed === 'summaries' && (await tabs.account)?.features?.reader_reports !== true) return []
    const fixed = feed === 'fixes'
    if (fixed) tabs.fixes = get('/edit/api/error-fixes' + (study ? '?paper=wlf-propaganda' : ''))
    const result = await (fixed ? tabs.fixes : get('/edit/api/reader-reports'))
    if (fixed && result.version !== Number(edition)) return []
    // Pick only the approved summary or cleared answer and opt-in byline.
    return (fixed ? result.fixes : result.errors).map(row => ({
      url:row.url, closed:fixed || row.state === 'resolved', anchor:row.anchor,
      summary:fixed ? row.answer : row.summary, pen:fixed ? row.credit : row.pen,
      version:fixed ? row.reported : row.version, corrected:fixed ? row.version : null
    })).filter(r => /^p-[a-z0-9-]+-\d+$/.test(r.anchor) && r.summary && Number.isSafeInteger(r.version))
  }
  async function display() {
    const items = await corrections().catch(() => [])
    tabs.querySelector('[data-tab=issues] bdi').textContent = num(Number(issues) + items.length)
    if (people) {
      const byName = new Map()
      for (const item of items) {
        if (!item.pen) continue
        if (!byName.has(item.pen)) byName.set(item.pen, new Set())
        byName.get(item.pen).add(item.version)
      }
      for (const [pen, versions] of byName) {
        const credit = node('p')
        credit.append(node('bdi', pen), tr(' · Reported an error in version ', ' · گزارش خطا در نسخهٔ '),
          [...versions].map(num).join(', '))
        people.append(credit)
      }
    }
    if (!area) return
    const entries = []
    if (Number(issues)) {
      for (const item of await get(issueURL + 'index.json')) {
        // Only the static builder's escaped markup, never service responses.
        const template = node('template')
        template.innerHTML = item.html
        entries.push({kind:item.kind, closed:item.closed, card:template.content.firstElementChild})
      }
    }
    if (items.length) {
      const response = await fetch(study ? '/en/wlf-paper/' : paper)
      if (!response.ok) return
      const reader = new DOMParser().parseFromString(await response.text(), 'text/html')
      for (const item of items) {
        const route = study ? item.url : paper
        let doc = reader
        if (study && route !== '/en/wlf-paper/') {
          if (!/^\/en\/wlf-paper-[1-8]-[a-z-]+\/$/.test(route)) continue
          doc = new DOMParser().parseFromString(await (await fetch(route)).text(), 'text/html')
        }
        const passage = doc.getElementById(item.anchor)
        if (!passage || passage.tagName !== 'P') continue
        const card = node('article')
        card.className = 'repo-entry'
        const link = node('a', tr('Current paragraph · reported on version ', 'بند کنونی · گزارش برای نسخهٔ ') + num(item.version))
        link.href = route + '#' + item.anchor
        const quote = node('blockquote', passage.textContent)
        quote.lang = 'en'
        quote.dir = 'ltr'
        const body = node('p', item.summary)
        body.dir = 'auto'
        card.append(node('strong', kinds.error + ' · ' + state(item.closed)), ' · ',
          node('bdi', item.pen || tr('A reader','یک خواننده')), ' · ', link, quote)
        if (item.corrected) card.append(tr('Author’s reply · Fixed in version ', 'پاسخ نویسنده · اصلاح در نسخهٔ ') + num(item.corrected))
        card.append(body)
        entries.push({kind:'error', closed:item.closed, card})
      }
    }
    if (entries.length) filter(entries)
  }
  function filter(entries) {
    const form = node('div')
    form.className = 'repo-filters'
    const results = node('div')
    results.setAttribute('aria-live', 'polite')
    const pager = node('div')
    pager.className = 'repo-pager'
    const buttons = []
    const search = node('input')
    search.type = 'search'
    search.placeholder = tr('Search issues', 'جست‌وجوی مسئله‌ها')
    search.setAttribute('aria-label', search.placeholder)
    const kind = node('select')
    kind.setAttribute('aria-label', tr('Kind','نوع'))
    kind.add(new Option(tr('All kinds','همهٔ انواع'), ''))
    for (const [key,label] of Object.entries(kinds)) kind.add(new Option(label,key))
    let closed = entries.every(e => e.closed)
    const size = 10
    function render(page = 0) {
      for (const button of buttons) button.setAttribute('aria-pressed', String(button.closed === closed))
      const q = search.value.trim().toLowerCase()
      const rows = entries.filter(e => e.closed === closed && (!kind.value || kind.value === e.kind) &&
        (!q || e.card.textContent.toLowerCase().includes(q)))
      results.replaceChildren(...rows.slice(page * size, (page + 1) * size).map(e => e.card))
      if (!rows.length) results.append(tr('No matching issues.', 'مسئله‌ای پیدا نشد.'))
      pager.replaceChildren()
      for (const [i,label] of [[page-1,tr('Previous','قبلی')],[page+1,tr('Next','بعدی')]]) {
        if (i < 0 || i * size >= rows.length) continue
        const button = node('button',label)
        button.onclick = () => { render(i); form.scrollIntoView({block:'start'}); search.focus({preventScroll:true}) }
        pager.append(button)
      }
    }
    for (const value of [false,true]) {
      const button = node('button', state(value) + ' ' + num(entries.filter(e => e.closed === value).length))
      button.closed = value
      button.onclick = () => { closed = value; render() }
      buttons.push(button)
    }
    search.oninput = kind.onchange = () => render()
    form.append(...buttons, kind, search)
    area.replaceChildren(node('p', tr('Errors and questions', 'خطاها و پرسش‌ها')), form, results, pager)
    render(Number(location.pathname.match(/\/page\/(\d+)\/$/)?.[1] || 1) - 1)
  }
  display().catch(() => {}) // A failed request leaves the static page intact.
})()
