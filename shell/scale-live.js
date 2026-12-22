// Only loaded on a release with a browsing index. Ordinary links and forms
// handle reloads, Back and opening a result page in a new tab.
(() => {
  'use strict'
  const copy = JSON.parse(document.currentScript.dataset.liveWords)
  const root = document.querySelector('[data-live-list]')
  const field = document.getElementById('raise-title')
  const node = (tag, text) => {
    const n = document.createElement(tag)
    if (text) n.textContent = text
    return n
  }
  const link = (href, title) => {
    const a = node('a', title)
    a.href = href
    a.dir = 'auto'
    return a
  }
  async function search(params, signal) {
    const response = await fetch('/edit/api/item-browse', {
      method:'POST', headers:{'Content-Type':'application/json'},
      body:JSON.stringify(params), credentials:'omit', cache:'no-store', signal
    })
    if (!response.ok) throw Error(response.status)
    return response.json()
  }

  // Never send a draft in a URL. Ignore unrelated fields and stale responses.
  const checks = new WeakMap()
  if (field) field.dataset.similar = field.dataset.kind
  document.addEventListener('input', event => {
    const input = event.target
    const kind = input.dataset.similar || (input.matches('form[data-question] textarea') && 'question')
    if (!['idea','question','problem'].includes(kind)) return
    let check = checks.get(input)
    if (!check) {
      const box = node('div')
      box.setAttribute('role','status')
      box.className = 'similar-items'
      const anchor = input.closest('label') || input
      anchor.after(box)
      check = {box}
      checks.set(input, check)
    }
    const {box} = check
    clearTimeout(check.timer)
    check.request?.abort()
    box.replaceChildren()
    const value = input.value.trim()
    if (value.length < 3) return
    check.timer = setTimeout(async () => {
      const controller = check.request = new AbortController()
      if (!input.isConnected || value !== input.value.trim()) return
      try {
        const {rows} = await search({kind, suggest:[...value].slice(0,160).join('')}, controller.signal)
        if (controller.signal.aborted || value !== input.value.trim()) return
        box.append(node('strong', rows.length ? copy.similar : copy.none))
        for (const row of rows) {
          const a = link(row.url, row.title)
          a.setAttribute('aria-label', row.title + ' · ' + copy.blank)
          a.target = '_blank'
          a.rel = 'noopener noreferrer'
          box.append(a)
        }
      } catch {
        if (!controller.signal.aborted) box.textContent = copy.unavailable
      }
    }, 350)
  })

  if (!root) return
  const params = new URLSearchParams(location.search)
  const form = root.querySelector('form')
  const fields = form.elements
  const part = fields.part
  for (const [name,value] of params) {
    if (name === 'cursor') continue
    const control = form.elements.namedItem(name)
    if (!control || params.getAll(name).length > 1) return
    // A deep link can name a branch outside the initial twenty options.
    if (name === 'part' && value && ![...part.options].some(o => o.value === value)) {
      part.add(new Option(copy.loading, value))
    }
    control.value = value
    if (control.value !== value) return
  }
  const summary = form.querySelector('summary')
  function countFilters() {
    const names = part ? ['topic','needs','lang'] : ['topic','state','needs','lang']
    const active = names.filter(name => fields[name].value.trim())
    summary.textContent = copy.filter.replace('{n}', active.length)
  }
  countFilters()
  form.addEventListener('input', countFilters)
  const kind = fields.kind?.value || root.dataset.liveList
  if (part) {
    root.querySelector('[data-branches]').hidden = !!location.search
    root.querySelector('h1').textContent = fields.kind.selectedOptions[0].text
    const find = form.querySelector('[data-find-part]')
    let timer
    function refresh() {
      clearTimeout(timer)
      const prefix = find.value
      const selected = fields.kind.value
      timer = setTimeout(async () => {
        try {
          const data = await search({kind:selected, parts:prefix})
          if (find.value !== prefix || fields.kind.value !== selected) return
          const keep = part.value && part.selectedOptions[0]
          const choices = data.parts.filter(b => b.url !== part.value)
          part.replaceChildren(new Option(copy.any, ''), ...(keep ? [keep] : []),
            ...choices.map(b => new Option(b.title + ' (' + b.count + ')', b.url)))
          if (keep) part.value = keep.value
        } catch { /* The initial choices and the selected branch remain usable. */ }
      }, 250)
    }
    find.addEventListener('input', refresh)
    part.addEventListener('change', () => { fields.linked.value = fields.via.value = '' })
    fields.kind.addEventListener('change', () => {
      fields.linked.value = fields.via.value = ''
      find.value = ''
      refresh()
    })
  }
  const original = document.querySelector('[data-original]')
  const status = root.querySelector('[role=status]')
  const list = root.querySelector('ol')
  const pager = root.querySelector('ol + nav')
  const path = location.pathname
  const topics = root.querySelector('datalist')
  let pending
  form.elements.topic.addEventListener('input', event => {
    clearTimeout(pending)
    const input = event.target
    const prefix = input.value
    pending = setTimeout(async () => {
      try {
        const data = await search({kind:fields.kind?.value || kind, topics:prefix})
        if (input.value === prefix) topics.replaceChildren(...data.topics.map(t => new Option(t,t)))
      } catch { /* The free text field still works. */ }
    }, 250)
  })
  function page(cursor) {
    const next = new URLSearchParams(params)
    next.set('cursor', cursor)
    return path + '?' + next
  }
  function draw(row) {
    const li = node('li')
    const heading = node('h2')
    heading.append(link(row.url, row.title))
    li.append(heading)
    if (row.summary) {
      const p = node('p', row.summary)
      p.dir = 'auto'
      li.append(p)
    }
    const meta = [copy['state_'+row.state]]
    if (part && row.level) meta.push(fields.level.querySelector('option[value="' + row.level + '"]').text)
    if (row.area) meta.push(row.area)
    if (row.needs) meta.push(copy.needs)
    if (row.reviewed) meta.push(copy.checked)
    const newest = (params.get('sort') || 'new') === 'new'
    const day = newest ? row.created : row.updated
    if (day) meta.push((newest ? copy.created : copy.updated) + ' ' + day)
    li.append(node('small', meta.join(' · ')))
    for (const topic of row.topics.slice(0,3)) {
      const changed = new URLSearchParams(params)
      changed.delete('cursor')
      changed.set('topic', topic)
      li.append(' ', link(path+'?'+changed, topic))
    }
    return li
  }
  root.hidden = false
  original.hidden = true
  root.querySelector('[data-order]').hidden = params.get('sort') !== 'active'
  form.addEventListener('submit', event => {
    event.preventDefault()
    const q = new URLSearchParams()
    for (const [key,value] of new FormData(form)) if (value.trim()) q.set(key,value.trim())
    const selected = q.get('kind')
    const target = selected ? '/en/' + (selected === 'paper' ? 'project' : selected) + 's/' : path
    location.assign(target + '?' + q)
  })
  status.textContent = copy.loading
  search({...Object.fromEntries(params), kind}).then(data => {
    list.replaceChildren(...data.rows.map(draw))
    if (data.previous) pager.append(link(page(data.previous),copy.previous))
    if (data.next) pager.append(link(page(data.next),copy.next))
    status.textContent = data.rows.length ? copy.shown.replace('{n}',data.rows.length) : copy.empty
    if (data.title) {
      if (part.value && part.value === params.get('part')) part.selectedOptions[0].text = data.title
      const label = params.has('linked') ? 'Linked from ' : 'Part of '
      const total = data.total == null ? '' : ' (' + data.total + ')'
      status.textContent = label + data.title + total + ' · ' + status.textContent
    }
    if (location.search) status.focus()
  }).catch(error => {
    status.textContent = error.message === '400' ? copy.invalid : copy.unavailable
    original.hidden = false
  })
})()
