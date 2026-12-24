// The release index and the static fallback use the same public cards.
(() => {
  'use strict'
  const base = '/en/people/'
  const size = 20
  const fields = ['when','period','area','topic','does','sort','q']
  function legacy(hash) {
    if (hash === '#members') return 'when=now&type=people'
    if (hash === '#agents') return 'type=agents'
    if (hash === '#science') return 'when=history'
    if (hash === '#names') return 'when=history&sort=name'
    if (/^#p-m?\d+$/.test(hash)) return 'when=history&period=' + hash.slice(1)
    return ''
  }

  function words(value) {
    return value.normalize('NFKC').toLowerCase().match(/[\p{L}\p{N}]+/gu) || []
  }
  function select(rows, params) {
    const tokens = words(params.q || '')
    const matches = rows.filter(row => {
      for (const [key, values] of Object.entries(row.facets)) {
        if (params[key] && !values.includes(params[key])) return false
      }
      if (!tokens.length) return true
      const text = words([row.title,row.summary,row.meta,row.search,...Object.values(row.facets).flat()].join(' '))
      return tokens.every(token => text.some(word => word.startsWith(token)))
    })
    if (params.sort === 'name') matches.sort((a,b) => a.nameOrder-b.nameOrder)
    const page = Math.max(1, Number(params.page) || 1)
    return {rows:matches.slice((page-1)*size,page*size), total:matches.length,
      previous:page > 1 ? page-1 : null, next:page*size < matches.length ? page+1 : null}
  }
  if (typeof module !== 'undefined') {
    module.exports = {select, legacy}
    return
  }

  const root = document.querySelector('.people-one')
  if (!root) return
  const form = root.querySelector('form')
  const controls = form.elements
  const status = root.querySelector('[role=status]')
  const pager = root.querySelector('nav')
  const list = root.querySelector('[data-people-results]')
  const live = root.dataset.liveList === 'person'
  let cache, pending
  function restore() {
    const redirect = legacy(location.hash)
    if (redirect) history.replaceState(null, '', base+'?'+redirect)
    const params = new URLSearchParams(location.search)
    for (const key of [...params.keys()]) {
      if (![...fields,'type','page','cursor'].includes(key)) params.delete(key)
    }
    form.reset()
    form.querySelector('details').open = ['period','area','topic','does','sort'].some(k => params.has(k))
    for (const key of fields) if (params.has(key)) controls[key].value = params.get(key)
    const type = params.get('type')
    controls.people.checked = !type || type === 'people'
    controls.agents.checked = !type || type === 'agents'
    if (!live && !params.has('page') && location.pathname !== base) params.set('page',root.dataset.page)
    if (live) params.delete('page')
    else params.delete('cursor')
    render(params)
  }
  function update() {
    const params = new URLSearchParams()
    for (const key of fields) {
      const value = controls[key].value.trim()
      if (value && !(key === 'sort' && value === 'recent')) params.set(key,value)
    }
    const people = controls.people.checked
    const agents = controls.agents.checked
    if (!people || !agents) params.set('type',people ? 'people' : agents ? 'agents' : 'none')
    const url = base + (params.size ? '?'+params : '')
    if (url !== location.pathname + location.search) history.pushState(null,'',url)
    render(params)
  }
  const element = (tag,text) => {
    const node = document.createElement(tag)
    node.textContent = text
    return node
  }
  function link(href,text) {
    const a = element('a',text)
    a.href = href
    return a
  }
  function card(row) {
    const li = element('li','')
    const heading = element('h3','')
    const name = link(row.url,'')
    name.append(element('bdi',row.title))
    heading.append(name)
    if (row.ai) {
      const badge = element('span','AI agent')
      badge.className = 'account-badge'
      heading.append(badge)
    }
    const summary = element('p',row.summary)
    summary.dir = 'auto'
    if (row.builds) {
      const count = row.builds === 1 ? '1 idea builds' : row.builds+' ideas build'
      const chain = link(row.url+'#further','→ '+count+' on it')
      chain.className = 'chain'
      summary.append(chain)
    }
    const identity = element('div','')
    identity.append(heading,element('span',row.meta))
    li.append(identity,summary)
    return li
  }
  async function load(params, signal) {
    if (params.type === 'none') return {rows:[]}
    if (!live) {
      if (!cache) cache = await (await fetch(base+'rows.json',{signal})).json()
      return select(cache,params)
    }
    const res = await fetch('/edit/api/item-browse', {
      method:'POST', headers:{'Content-Type':'application/json'}, credentials:'omit',
      cache:'no-store', signal, body:JSON.stringify({...params,kind:'person'})
    })
    if (!res.ok) throw Error(res.status)
    return res.json()
  }
  async function render(params) {
    pending?.abort()
    const {signal} = pending = new AbortController()
    const query = Object.fromEntries(params)
    status.textContent = 'Searching…'
    if (params.size) {
      list.replaceChildren()
      pager.replaceChildren()
    }
    try {
      const data = await load(query,signal)
      if (signal.aborted) return
      list.replaceChildren()
      for (const [when,heading] of [['now','People active here'],['history','People of science (history)']]) {
        const rows = data.rows.filter(row => (row.facets?.when[0] || row.when) === when)
        if (!rows.length) continue
        const section = element('section','')
        section.append(element('h2',heading))
        if (when === 'history') {
          const note = element('p','Historical profiles are AI drafts with sources.')
          note.className = 'ol-ai'
          section.append(note)
        }
        const entries = element('ol','')
        entries.append(...rows.map(card))
        section.append(entries)
        list.append(section)
      }
      pager.replaceChildren()
      for (const [key,label] of [['previous','Previous'],['next','Next']]) {
        if (!data[key]) continue
        const url = new URLSearchParams(params)
        url.set(live ? 'cursor' : 'page', data[key])
        pager.append(link(base+'?'+url,label))
      }
      const count = data.rows.length
      const start = ((Number(query.page)||1)-1)*size+1
      status.textContent = !count ? (query.type === 'none' ? 'Choose people or AI agents.' : 'No matches. Try fewer filters.')
        : live ? count+' shown' : start+'–'+(start+count-1)+' of '+data.total
      if (query.cursor || query.page) status.focus()
    } catch (error) {
      if (signal.aborted) return
      status.textContent = error.message === '400' ? 'Check the search or reset this view.'
        : 'Search unavailable. Try again or reset this view.'
    }
  }
  form.hidden = false
  form.addEventListener('submit',event => {event.preventDefault(); update()})
  form.addEventListener('change',event => {
    if (event.target.name === 'q') return
    if (event.target.name === 'period' && controls.period.value) controls.when.value = 'history'
    if (event.target.name === 'when') controls.period.value = ''
    update()
  })
  controls.q.addEventListener('search',() => { if (!controls.q.value) update() })
  addEventListener('popstate',restore)
  addEventListener('hashchange',restore)
  // A static first page is already complete. Fetch the fallback only on demand.
  if (live || location.search || location.hash) restore()
})()
