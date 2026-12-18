(() => {
  const back = document.querySelector('.item-back a')
  const state = new URLSearchParams(location.search)
  if (back) {
    const from = state.get('from')
    if (from && /^\/(en|fa)\/(ideas|questions|problems)\/(?:[a-z0-9-]+\/)*(?:\?[^#]*)?$/.test(from)) {
      back.href = from
    }
    return
  }
  const list = document.querySelector('.item-list')
  if (!list) return
  function retain() {
    for (const link of list.querySelectorAll('a')) {
      const url = new URL(link.href)
      url.searchParams.set('from', location.pathname + location.search)
      link.href = url
    }
  }
  retain()
  const form = document.querySelector('.item-filter')
  if (!form) return
  const fields = {kind:'kind', status:'status', project:'projects', topic:'topics', language:'languages', reviewed:'review'}
  const selects = [...form.querySelectorAll('select')]
  const labels = JSON.parse(document.getElementById('item-labels').textContent)
  const names = new Map()
  for (const el of selects) {
    for (const op of el.options) {
      names.set(el.name + '/' + op.value, op.text.replace(/ \([0-9۰-۹]+\)$/, ''))
    }
  }
  const fa = document.documentElement.lang === 'fa'
  const number = n => fa ? n.toLocaleString("fa-IR",{useGrouping:false}) : String(n)
  const tr = (key, value) => names.get(key + '/' + value) || value
  const norm = s => s.toLowerCase().replace(/ي/g,'ی').replace(/ك/g,'ک').replace(/[\s\u200c]+/g,' ')
  const calendar = new Intl.DateTimeFormat('fa-IR-u-ca-persian',{year:'numeric',month:'2-digit',day:'2-digit',timeZone:'UTC'})
  const values = (row,k) => [].concat(row[fields[k]])
  const local = (r,k) => fa && r[k+'_fa'] || r[k]
  function node(tag, cls, text) {
    const el = document.createElement(tag)
    el.className = cls
    if (text) el.textContent = text
    return el
  }
  function entry(r) {
    const item = node('li','item-row')
    const h = node('h2','')
    const a = node('a','',local(r,'title'))
    const translated = fa && r.languages.includes('fa')
    a.href = translated ? r.url.replace(/^\/en\//,'/fa/') : r.url
    const summary = node('p','item-summary',local(r,'summary'))
    if (fa && !r.title_fa) { a.lang = 'en'; a.dir = 'ltr' }
    if (fa && !r.summary_fa) { summary.lang = 'en'; summary.dir = 'ltr' }
    h.append(a)
    const meta = node('div','item-meta')
    for (const k of ['kind','status','review']) {
      meta.append(node('span','item-'+k,tr(k==='review'?'reviewed':k,r[k])))
    }
    const counts = Object.entries(r.counts).map(([k,n])=>labels[k]+' '+number(n))
    const time = node('time','',labels.Updated+' '+(r.updated ? fa ? calendar.format(new Date(r.updated)) : r.updated : '—'))
    time.dateTime = r.updated || ''
    meta.append(node('span','item-project',r.projects.map(p=>tr('project',p)).join(' · ')),
      node('span','item-counts',counts.join(' · ')),time,node('span','',fa && !translated ? labels['Only in English'] : ''))
    item.append(h,summary,meta)
    return item
  }
  const root = location.pathname
  const sorts = {
    newest:(a,b)=>(b.created||'').localeCompare(a.created||''),
    linked:(a,b)=>b.counts.linked-a.counts.linked,
    help:(a,b)=>(a.review==='reviewed')-(b.review==='reviewed') ||
      (a.counts.answers>0)-(b.counts.answers>0) || a.counts.contributors-b.counts.contributors
  }
  let rows
  function url(page) {
    const params = new URLSearchParams()
    for (const [k,v] of new FormData(form)) if (v && !(k==='sort' && v==='recent')) params.set(k,v)
    if (page>1) params.set('page',page)
    return root+(params.size?'?'+params:'')
  }
  function render(page) {
    const q = norm(form.elements.q.value.trim())
    const counts = Object.fromEntries(Object.keys(fields).map(k=>[k,new Map()]))
    const selected = Object.keys(fields).filter(k=>form.elements[k].value)
    const matches = []
    for (const {r,text} of rows) {
      if (!text.includes(q)) continue
      const failed = selected.filter(k=>!values(r,k).includes(form.elements[k].value))
      if (!failed.length) matches.push(r)
      for (const k of failed.length===0 ? Object.keys(fields) : failed.length===1 ? failed : []) {
        const c = counts[k]
        for (const v of ['',...values(r,k)]) c.set(v,(c.get(v)||0)+1)
      }
    }
    for (const el of selects) if (counts[el.name]) {
      for (const op of el.options) op.text = tr(el.name,op.value)+' ('+number(counts[el.name].get(op.value)||0)+')'
    }
    const cmp = sorts[form.elements.sort.value]
    if (cmp) matches.sort(cmp)
    const pages = Math.ceil(matches.length/50)
    page = Math.max(1,Math.min(pages,Math.floor(page)||1))
    list.start = (page-1)*50+1
    list.replaceChildren(...matches.slice(list.start-1,page*50).map(entry))
    document.querySelector('.item-total').textContent = labels.Results+' '+number(matches.length)+' · '+labels.Page+' '+number(page)
    const nav = document.querySelector('.item-pages')
    nav.replaceChildren()
    for (const n of [page-1,page+1]) if (n>=1 && n<=pages) {
      const a = node('a','',n<page?labels.Previous:labels.Next)
      a.href = url(n)
      nav.append(a)
    }
    retain()
  }
  const endpoint = root.endsWith('/ideas/') ? '/api/items.json'
    : '/api/items/'+(root.endsWith('/questions/')?'question':'problem')+'.json'
  fetch(endpoint).then(res=>res.json()).then(data=>{
    rows = data.filter(r=>root.endsWith('/ideas/') ? ['idea','proposal','decision'].includes(r.kind)
      : root.endsWith('/'+r.kind+'s/')).map(r=>({r,text:norm([r.title,r.title_fa,r.summary,r.summary_fa,
        ...r.projects,...r.topics,...r.projects.map(p=>tr('project',p)),...r.topics.map(t=>tr('topic',t))].join(' '))}))
    for (const el of form.elements) if (el.name && state.has(el.name)) {
      el.value = state.get(el.name)
      if (el.selectedIndex===-1) el.selectedIndex=0
    }
    function update(event) {
      event.preventDefault()
      history.replaceState(null,'',url(1))
      render(1)
    }
    form.addEventListener('submit',update)
    form.addEventListener('input',update)
    render(state.get('page'))
    form.hidden = false
  }).catch(()=>{ form.hidden=true })
})()
