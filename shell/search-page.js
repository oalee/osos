{
const {address, hit, search} = window.ososSearch
if (location.protocol === 'file:') {
  const style = document.createElement('link')
  style.rel = 'stylesheet'
  style.href = '../../assets/osos-topbar.css'
  const bar = document.createElement('script')
  bar.src = '../../assets/osos-topbar.js'
  document.head.append(style,bar)
}

const get = selector => document.querySelector('main.items '+selector)
const input = get('#all-query'), list = get('#all-results'), tabs = get('.item-tabs')
const pager = get('.item-pages'), status = get('#search-total'), start = get('#search-start')
const chooser = document.createElement('select')
chooser.id = 'search-kind'
chooser.hidden = true
chooser.addEventListener('change', () => {
  const url = new URL(chooser.value, location.href)
  history.pushState(null, '', location.protocol === 'file:' ? '#'+url.search.slice(1) : url.href)
  render()
})
tabs.before(chooser)
let generation = 0, timer, chooserQuery, focusRequest
input.hidden = false

function link(parent, text, href, current) {
  const a = document.createElement('a')
  a.href = href
  a.textContent = text
  if (current) a.setAttribute('aria-current','page')
  parent.append(a)
}

function render() {
  clearTimeout(timer)
  const request = ++generation
  const p = new URLSearchParams(location.hash.startsWith('#q=') ? location.hash.slice(1) : location.search)
  const q = (p.get('q') || '').slice(0,120)
  input.value = q
  tabs.replaceChildren()
  if (chooserQuery !== q) chooser.hidden = true
  list.replaceChildren()
  pager.replaceChildren()
  status.textContent = input.dataset.hint
  list.removeAttribute('aria-busy')
  if (start) start.hidden = !!q.trim()
  if (!q.trim()) return
  list.setAttribute('aria-busy','true')
  timer = setTimeout(async () => {
    try {
      const {labels,groups,words,total,rows} = await search(q)
      if (request !== generation) return
      const selected = groups.find(g => g.kind === p.get('kind'))
      const kind = selected?.kind || ''
      const count = selected ? selected.ids.length : total
      const size = 25, pages = Math.ceil(count/size)
      const page = Math.max(1,Math.min(pages,Math.floor(+p.get('page')) || 1))
      const start = (page-1)*size
      const ids = []
      let skip = start
      for (const group of selected ? [selected] : groups) {
        ids.push(...group.ids.slice(skip,skip+size-ids.length))
        skip = Math.max(0,skip-group.ids.length)
        if (ids.length === size) break
      }
      const entries = await rows(ids)
      if (request !== generation) return
      tabs.setAttribute('aria-label',labels.filter)
      pager.setAttribute('aria-label',labels.paging)
      if (count) link(tabs,labels.all+' ('+total+')',address(q),!kind)
      for (const group of groups) {
        link(tabs,labels[group.kind]+' ('+group.ids.length+')',address(q,group.kind),group === selected)
      }
      chooser.setAttribute('aria-label',labels.filter)
      chooser.replaceChildren(...Array.from(tabs.querySelectorAll('a'), a => {
        const option = document.createElement('option')
        option.value = a.href
        option.textContent = a.textContent
        option.selected = a.hasAttribute('aria-current')
        return option
      }))
      chooserQuery = q
      chooser.hidden = !count
      status.textContent = count ? (start+1)+'–'+(start+ids.length)+' '+labels.of+' '+count : labels.empty
      if (selected) status.textContent += ' · '+labels.all+' ('+total+')'
      let previous, results
      for (const row of entries) {
        if (row.kind !== previous) {
          const heading = document.createElement('h2')
          const group = groups.find(g => g.kind === row.kind)
          heading.textContent = labels[row.kind]+' ('+group.ids.length+')'
          results = document.createElement('ul')
          results.className = 'item-list'
          list.append(heading,results)
          previous = row.kind
        }
        const li = document.createElement('li')
        li.append(hit(row,words))
        results.append(li)
      }
      if (pages > 1) {
        const add = (n,text) => link(pager,text,address(q,kind,n),page === n)
        if (page > 1) add(page-1,labels.previous)
        for (const n of new Set([1,page-1,page,page+1,pages])) {
          if (n > 0 && n <= pages) add(n,String(n))
        }
        if (page < pages) add(page+1,labels.next)
      }
      if (focusRequest === request && document.activeElement === input) list.querySelector('a')?.focus()
    } catch {
      if (request === generation) {
        chooser.hidden = true
        status.textContent = input.dataset.error
      }
    } finally {
      if (request === generation) list.removeAttribute('aria-busy')
    }
  },100)
}

input.addEventListener('input', () => {
  if (location.protocol === 'file:') history.replaceState(null,'','#'+new URLSearchParams({q:input.value}))
  else history.replaceState(null,'',address(input.value))
  render()
})
input.addEventListener('blur', () => { focusRequest = undefined })
input.addEventListener('keydown', e => {
  if (e.key === 'Escape') focusRequest = undefined
  if (!e.isComposing && (e.key === 'ArrowDown' || e.key === 'Enter')) {
    e.preventDefault()
    // The debounce and the index reads can both outlast a quick Enter.
    if (list.hasAttribute('aria-busy')) focusRequest = generation
    else (input.value.trim() ? list : start)?.querySelector('a')?.focus()
  }
})
list.addEventListener('keydown', e => {
  if (e.key === 'Escape') input.focus()
  if (e.key !== 'ArrowUp' && e.key !== 'ArrowDown') return
  e.preventDefault()
  const links = Array.from(list.querySelectorAll('a'))
  const next = links.indexOf(document.activeElement)+(e.key === 'ArrowDown' ? 1 : -1)
  if (next < 0) input.focus()
  else links[next]?.focus()
})
window.addEventListener('hashchange',render)
window.addEventListener('popstate',render)
render()
}
