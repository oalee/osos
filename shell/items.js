(() => {
  'use strict'
  const fields = ['area','status','needs','project','topic','lang','checked','origin']
  const norm = s => s.normalize('NFKC').toLowerCase().replace(/[يى]/g,'ی').replace(/ك/g,'ک').replace(/آ/g,'ا')
    .replace(/[۰-۹٠-٩]/g,d=>String(d.charCodeAt(0)&15)).replace(/[ـ\u064b-\u065f\u0670]/g,'')
    .replace(/[^\p{L}\p{N}]+/gu,' ').trim()
  function match(text,q) {
    const words=q.split(' ')
    const last=words.pop()
    return (' '+text).includes(' '+last) && words.every(w=>(' '+text+' ').includes(' '+w+' '))
  }
  // The same folding as the site search, including both sets of Persian digits.
  const peopleNorm = s => s.normalize('NFKC').toLowerCase().replace(/ي|ى/g,'ی').replace(/ك/g,'ک')
    .replace(/[٠-٩۰-۹]/g,d=>String(d.charCodeAt(0)&15))
    .replace(/[\u0640\u064b-\u065f\u0670\u200c\u200d]/g,'').replace(/آ/g,'ا').trim().replace(/\s+/g,' ')
  const dateOrder = (a,b) => a < b ? -1 : a > b ? 1 : 0
  const helpRank = r => r.tabs.includes('help') ? Number(r.onlyCheck) : 2
  const sorts = {
    linked:(a,b)=>b.counts.linked-a.counts.linked,
    discussed:(a,b)=>b.counts.replies-a.counts.replies,
    help:(a,b)=>helpRank(a)-helpRank(b),
    new:(a,b)=>dateOrder(b.created||'',a.created||''),
    old:(a,b)=>dateOrder(a.created||'9999',b.created||'9999')
  }
  function prepare(rows, summaries, cfg) {
    if (cfg.scoped) {
      for (const r of rows) r.text=peopleNorm(r.search || r.title)
      return rows
    }
    for (const r of rows) {
      const [en,fa] = summaries[r.id]
      r.summary = en
      r.summary_fa = fa
      r.names = norm([r.title,r.title_fa,...(r.aliases||[]).flat()].join(' '))
      const labels=Object.entries(cfg.names||{}).flatMap(([key,names])=>{
        const values=key==='person'?r.people:key==='area'?[r.area]:r[key]
        return values.flatMap(v=>names[v]||[])
      })
      r.text = r.names+' '+norm([en,fa,...labels].join(' '))
      r.facets = {area:[r.area],status:[r.status],needs:r.needs,project:r.project,topic:r.topic,
                  lang:r.languages,checked:[r.review],origin:[r.origin]}
      const open = r.state==='open' || r.state==='active'
      r.tabs = [open?'open':'closed']
      if (r.kind==='question' && r.counts.answers) r.tabs.push('answered')
      if (open && r.needs.length) r.tabs.push('help')
      if (open && r.created>=cfg.cutoff && r.created<=cfg.today) r.tabs.push('new')
      if (open && r.updated>=cfg.cutoff && r.updated<=cfg.today) r.tabs.push('active')
      r.onlyCheck = r.needs.length===1 && r.needs[0]==='check'
    }
    return rows
  }
  function select(rows,p,cfg={}) {
    const keys=cfg.scoped?Object.keys(cfg.choices):fields
    const q = (cfg.scoped?peopleNorm:norm)(p.get('q')||'')
    const tab = p.get('tab')||cfg.defaultTab||'open'
    const person = !cfg.scoped && p.get('person')
    const sort = p.get('sort')
    const counts = cfg.scoped ? Object.fromEntries(Object.keys(cfg.tabs).map(k=>[k,0]))
      : {open:0,answered:0,help:0,new:0,active:0,closed:0,following:0}
    const facets = Object.fromEntries(keys.map(k=>[k,new Map()]))
    const selected = keys.filter(k=>p.has(k)).map(k=>[k,new Set(p.getAll(k))])
    const pin = !q && !person && !selected.length && tab==='open' && !sort
    const matches = []
    for (const r of rows) {
      if ((q && !match(r.text,q)) || (person && !r.people.includes(person))) continue
      let missed = ''
      for (const [k,set] of selected) {
        if (!r.facets[k].some(v=>set.has(v))) {
          if (missed) { missed='many'; break }
          missed=k
        }
      }
      if (!missed) for (const k of r.tabs) counts[k]++
      if (missed==='many' || !r.tabs.includes(tab)) continue
      if (!missed) matches.push(r)
      for (const k of missed?[missed]:keys) {
        const c = facets[k]
        for (const v of r.facets[k]) c.set(v,(c.get(v)||0)+1)
      }
    }
    if (cfg.scoped && sort==='name') matches.sort((a,b)=>a.nameOrder-b.nameOrder)
    else if ((!cfg.scoped || Object.hasOwn(cfg.sort,sort)) && Object.hasOwn(sorts,sort)) matches.sort(sorts[sort])
    if (tab==='help' && (!sort || sort==='active')) matches.sort(sorts.help)
    if (pin) matches.sort((a,b)=>b.pinned-a.pinned)
    return {matches,facets,counts,pin}
  }
  function nearest(rows,title) {
    const q = norm(title)
    if (!q) return []
    const words = q.split(' ')
    const joined=q.replaceAll(' ','')
    const score = r => Math.max(...[r.title,r.title_fa||''].map(t=>{
      t=norm(t)
      const compact=t.replaceAll(' ','')
      return compact===joined ? Infinity : (compact.includes(joined)?words.length:0)+words.filter(w=>t.includes(w)).length
    }))
    return rows.map(r=>[score(r),r]).filter(([s])=>s).sort(([a],[b])=>b-a).slice(0,5).map(([,r])=>r)
  }
  function closestLabel(names,text) {
    // One edit (including the first letter) should still offer a way in.
    const q=norm(text)
    let best,score=Infinity
    for (const labels of Object.values(names)) for (const pair of Object.values(labels)) {
      for (const title of pair) {
        const word=norm(title)
        if (Math.abs(q.length-word.length)>=score) continue
        let prev=Array.from({length:q.length+1},(_,i)=>i)
        for (const c of word) {
          const next=[prev[0]+1]
          for (let i=0;i<q.length;i++) next.push(Math.min(next[i]+1,prev[i+1]+1,prev[i]+Number(q[i]!==c)))
          prev=next
        }
        if (prev[q.length]<score) {
          score=prev[q.length]
          best=title
        }
      }
    }
    return best
  }
  function markFollowing(rows,saved) {
    for (const r of rows) {
      r.tabs=r.tabs.filter(t=>t!=='following')
      if (saved.has(r.url)) r.tabs.push('following')
      r.unread=saved.has(r.url) && saved.get(r.url)!==r.version
    }
  }
  function staticSlice(search, params, scoped) {
    return !search && [...params.keys()].every(k=>k==='page' || (scoped && k==='tab'))
  }
  if (typeof module!=='undefined') { module.exports={staticSlice,select,prepare,nearest,markFollowing,closestLabel}; return }

  if (document.querySelector('[data-live-list]:not([hidden])')) return
  const $ = sel=>document.querySelector(sel)
  const fa = document.documentElement.lang==='fa'
  const num = new Intl.NumberFormat(fa?'fa':'en').format
  const local = (r,k)=>fa && r[k+'_fa'] || r[k]
  const href = r=>fa && r.languages.includes('fa') ? r.url.replace(/^\/en\//,'/fa/') : r.url
  const json = url=>fetch(url).then(res=>{ if (!res.ok) throw Error(res.status); return res.json() })
  function el(tag,cls='',text='') {
    const node=document.createElement(tag)
    node.className=cls
    node.textContent=text
    return node
  }
  function link(url,text) {
    const a=el('a','',text)
    a.href=url
    return a
  }
  const copy=$('.copy')
  if (copy && navigator.clipboard) {
    copy.hidden=false
    copy.onclick=async ()=>{
      const url=$('.item-back') ? location.origin+location.pathname : location.href
      try {
        await navigator.clipboard.writeText(url)
        copy.textContent=fa?'کپی شد':'Copied'
      } catch { window.prompt(copy.textContent,url) }
    }
  }
  const prefix='osos.follow.'
  // The member pilot accepts errors on one paper, not the current item.
  const paperReport=$('.actions a[href="/en/papers/open-science-civic-tech/#reading"]')
  if (!fa && paperReport?.textContent.trim()==='Report an error')
    paperReport.textContent='Report an error in the Open science paper'
  function following() {
    try {
      return new Map(Object.keys(localStorage).filter(k=>k.startsWith(prefix))
        .map(k=>[k.slice(prefix.length),localStorage.getItem(k)]))
    } catch { return new Map() }
  }
  const follow=$('[data-follow]')
  if (follow) {
    const key=prefix+follow.dataset.follow
    const update=on=>{
      try {
        if (on) localStorage.setItem(key,follow.dataset.version)
        else if (localStorage.getItem(key)!==null) localStorage.removeItem(key)
        follow.textContent=on ? (fa?'توقف دنبال کردن':'Stop following in this browser') : (fa?'در همین مرورگر':'Follow in this browser')
        const note=follow.parentElement.querySelector('.follow-note')
        if (note && !fa) {
          note.textContent=on ? 'Following in this browser only. ' : 'Anyone using this browser can see what you follow.'
          const category=follow.dataset.follow.split('/')[2]
          if (on && ['problems','ideas','questions'].includes(category))
            note.append(link('/en/'+category+'/browse/all/?tab=following','See what you follow here'))
        }
        follow.setAttribute('aria-pressed',String(on))
        follow.onclick=()=>update(!on)
      } catch {
        follow.disabled=true
        follow.textContent=fa?'ذخیره‌سازی در دسترس نیست':'Browser storage unavailable'
      }
    }
    follow.hidden=false
    update(following().has(follow.dataset.follow))
  }
  const back=$('.item-back a')
  if (back) {
    const wide=matchMedia('(min-width:761px)')
    const fold=()=>{
      for (const part of document.querySelectorAll('.items .part')) {
        part.open=wide.matches || part===document.querySelector('.item-parts .part')
      }
    }
    wide.addEventListener('change',fold)
    fold()
    const from=new URLSearchParams(location.search).get('from')
    if (from && /^\/(en|fa)\/(ideas|questions|problems)\/(?:[a-z0-9-]+\/)*(?:\?[^#]*)?(?:#row-\d+)?$/.test(from)) {
      back.href=from
      if (back.dataset.return) back.textContent=back.dataset.return
    }
    return
  }
  let p, rows, cfg, loading
  const scoped=!!$('[data-base]')?.hasAttribute('data-scoped')
  const tr=k=>cfg.words[k]
  const relative=new Intl.RelativeTimeFormat(fa?'fa':'en',{numeric:'auto'})
  const day=Math.floor(Date.now()/86400000)
  const raise=$('#raise-title')
  if (raise?.dataset.similar) return
  if (raise) {
    const kind=raise.dataset.kind
    p=new URLSearchParams()
    raise.oninput=async ()=>{
      const endpoint='/api/items/'+kind
      loading ||= Promise.all([json(endpoint+'.json'),json(endpoint+'-summaries.json'),
        json((fa?'/fa/':'/en/')+kind+'s/labels.json')]).then(([data,summaries,labels])=>{
          cfg=labels
          return prepare(data,summaries,cfg)
        })
      try {
        const matches=nearest(await loading,raise.value)
        $('#matches').hidden=!matches.length
        $('#matches ol').replaceChildren(...matches.map(r=>drawRow(r,false)))
      } catch {
        loading=null
        $('#matches').hidden=true
      }
    }
    return
  }
  const reader=$('form[data-reader]')
  const root=$('[data-base]') || reader
  if (!root) return
  const base=reader?reader.action:root.dataset.base
  const list=$('.item-list')
  const form=$('.item-filter')
  const finder=$('.items .finder')
  const options=$('#options')
  const sheet=$('.items dialog')
  const kind=base.split('/')[2].slice(0,-1)
  function decorate() {
    if (scoped) return
    list.querySelectorAll('time').forEach(t=>{
      t.textContent=relative.format(Math.floor(Date.parse(t.dateTime)/86400000)-day,'day')
    })
    list.querySelectorAll('.item-row').forEach((li,i)=>{
      li.id='row-'+i
      const a=li.querySelector('a')
      const url=new URL(a.href)
      // Do not disclose a local subscription in an item request.
      if (p.get('tab')!=='following') url.searchParams.set('from',location.pathname+location.search+'#'+li.id)
      a.href=url
    })
    const target=document.getElementById(location.hash.slice(1)||history.state?.itemRow||'')
    if (target) target.scrollIntoView({block:'center'})
  }
  list.addEventListener('click',event=>{
    const row=event.target.closest('.item-row')
    if (row && event.target.closest('a')) history.replaceState({...history.state,itemRow:row.id},'')
  })
  const params=()=>new URLSearchParams(location.search||(location.pathname===base?'':root.dataset.query))
  const address=q=>base+(q.size?'?'+q:'')
  function changed(key,value) {
    const q=new URLSearchParams(p)
    q.delete('page')
    q.delete('cursor')
    if (!value || key==='tab' && value===(cfg.defaultTab||'open') || scoped && key==='sort' && value==='active') q.delete(key)
    else q.set(key,value)
    return q
  }
  function drawRow(r,pin) {
    const row=el('li','item-row')
    if (scoped) {
      const avatar=el('span','initial '+r.icon,r.initial)
      avatar.setAttribute('aria-hidden','true')
      const body=el('div')
      const h=el('h2')
      const a=link(r.url,'')
      a.append(el('bdi','',r.title))
      if (r.badge) a.append(' ',el('span','account-badge',r.badge))
      h.append(a)
      body.append(h)
      if (r.summary) {
        const summary=el('p','item-summary pmabout',r.summary)
        summary.dir='auto'
        summary.lang=r.language
        body.append(summary)
      }
      const meta=el('div','item-meta',r.meta)
      if (r.count) meta.append(el('span','mobile',' · '+r.count))
      body.append(meta)
      row.append(avatar,body,el('div','item-counts',r.count||''))
      return row
    }
    const mark=el('span','item-mark '+r.state)
    mark.setAttribute('role','img')
    mark.setAttribute('aria-label',cfg.states[r.state])
    const body=el('div')
    if (r.unread) body.append(el('small','',fa?'از آخرین بازدید تغییر کرده':'Changed since your last visit'))
    if (pin && r.pinned) body.append(el('small','',tr('Pinned by the steward')))
    const h=el('h2')
    const a=link(href(r),local(r,'title'))
    a.dir='auto'
    if (fa && !r.languages.includes('fa')) {
      if (!r.title_fa || r.title_fa===r.title) {
        const english=el('bdi','',r.title)
        english.lang='en'
        a.replaceChildren(tr('(in English)')+' ',english)
      } else a.append(' '+tr('(in English)'))
    }
    h.append(a)
    const summary=el('p','item-summary',local(r,'summary'))
    summary.dir='auto'
    if (fa && r.summary && (!r.summary_fa || r.summary_fa===r.summary)) {
      const english=el('bdi','',r.summary)
      english.lang='en'
      summary.replaceChildren(tr('(in English)')+' ',english)
    }
    const meta=el('div','item-meta')
    const labels=cfg.choices
    if (r.counts.replies) meta.append(tr('Replies')+' '+num(r.counts.replies)+' · ')
    body.append(h,summary)
    if (!fa && r.kind==='question') {
      body.append(el('p','answer-state',cfg.answers[r.counts.answers?r.review:'none']))
    }
    if (!fa && r.kind==='problem' && r.tabs.includes('help')) {
      const needs=el('ul','row-needs')
      for (const gap of r.needs) {
        const li=el('li')
        const {need,access}=cfg.requests[gap]
        li.append(el('strong','',need),' · '+access)
        needs.append(li)
      }
      body.append(needs)
    } else if (r.tabs.includes('help')) {
      const [first,second]=r.needs
      const need=el('strong','',first==='check' && !fa ? tr('needsReview') : tr('Needs')+' '+labels.needs[first].toLowerCase())
      if (second) need.append(el('span','extra-need',(fa?'، ':', ')+labels.needs[second].toLowerCase()))
      meta.append(need,' · ')
    }
    meta.append(el('span','row-area',labels.area[r.area]))
    if (r.updated) {
      const time=el('time')
      time.dateTime=r.updated
      time.textContent=relative.format(Math.floor(Date.parse(r.updated)/86400000)-day,'day')
      meta.append(' · ',el('span','changed',tr('Changed')+' '),time)
    }
    body.append(meta)
    row.append(mark,body)
    return row
  }
  function bindFilters() {
    form.classList.add('enhanced')
    for (const search of options.querySelectorAll('[data-find]')) {
      const menu=search.parentNode
      let timer,revision=0
      const labels=menu.querySelectorAll('label')
      // Keep every choice in the ordinary form for no-script readers.
      // Enhanced menus start with a small sample plus the current selection.
      if (['topic','project'].includes(search.dataset.find) && labels.length>8) {
        const sample=()=>{
          labels.forEach((label,i)=>{ label.hidden=i>=8 && !label.querySelector('input').checked })
        }
        sample()
        search.addEventListener('focus',()=>{ if (!search.value) sample() })
      }
      search.oninput=()=>{
        const q=norm(search.value)
        for (const label of menu.querySelectorAll('label')) {
          label.hidden=!norm(label.querySelector('bdi').textContent).includes(q)
        }
        const current=++revision
        clearTimeout(timer)
        if (!reader || !q || !['topic','project'].includes(search.dataset.find)) return
        timer=setTimeout(async ()=>{
          const params=new URLSearchParams(p)
          params.delete('cursor')
          params.set('lookup',search.dataset.find)
          params.set('term',search.value)
          try {
            const found=await json(address(params))
            if (current!==revision) return
            for (const [v,[title,n]] of Object.entries(found)) {
              if ([...menu.querySelectorAll('input[type=checkbox]')].some(i=>i.value===v)) continue
              const input=el('input')
              input.type='checkbox'
              input.name=search.dataset.find
              input.value=v
              const label=el('label')
              label.append(input,el('bdi','',title),el('span','',' ('+num(n)+')'))
              menu.append(label)
            }
          } catch { /* Keep the local options. */ }
        },180)
      }
    }
    // Desktop menus float above the next field. Close them on keyboard exit too.
    const closeOutside=e=>{
      if (!sheet.open) for (const d of options.querySelectorAll('details[open]')) if (!d.contains(e.target)) d.open=false
    }
    document.addEventListener('focusin',closeOutside)
    options.addEventListener('keydown',e=>{
      const menu=e.target.closest('details[open]')
      if (e.key!=='Escape' || !menu || sheet.open) return
      e.preventDefault()
      menu.open=false
      menu.querySelector('summary').focus()
    })
    sheet.onclose=()=>form.insertBefore(options,$('.item-map'))
    document.addEventListener('click',closeOutside)
  }
  function categories(q) {
    const results=[]
    for (const [key,labels] of Object.entries(cfg.names)) {
      const hit=Object.entries(labels).find(([,texts])=>texts.some(t=>match(norm(t),q)))
      if (!hit) continue
      const value=hit[0]
      const title=key==='person'?cfg.people[value]:cfg.choices[key][value]
      const category=tr(key==='person'?'People':key)
      const params=new URLSearchParams({[key]:value})
      const {counts}=select(rows,params)
      if (!counts.open) params.set('tab','closed')
      const route=key==='person'?address(params):base+'browse/'+key+'/'+value+'/'+(counts.open?'':'closed/')
      results.push({title,category,url:route,count:counts.open+counts.closed})
    }
    return results
  }
  function searchLinks(status,total) {
    const text=p.get('q')||''
    const q=norm(text)
    if (!q) return
    const hits=categories(q)
    for (const {title,category,url,count} of hits) {
      status.append(' ',link(url,category+' · '+title+' ('+num(count)+' '+cfg.kind.toLowerCase()+')'))
    }
    if (!total) {
      if (!hits.length) {
        const suggestion=closestLabel(cfg.names,text) || nearest(rows,text)[0]?.title
        if (suggestion) status.append(' ',link(address(new URLSearchParams({q:suggestion})),suggestion))
      }
      status.append(' ',link('/'+(fa?'fa':'en')+'/search/#q='+encodeURIComponent(text),tr('Search the site')))
    }
  }
  function controls() {
    if (!form) return enableFinder()
    if (scoped) {
      const more=el('details','more')
      more.append(el('summary','',tr('More filters')))
      const advanced=el('div','menu')
      more.append(advanced)
      for (const [key,choices] of Object.entries(cfg.choices)) {
        const group=el('details')
        const menu=el('div','menu')
        group.append(el('summary','',tr(key)),menu)
        if (Object.keys(choices).length>8) {
          const input=el('input')
          input.type='search'
          input.placeholder=tr(key)
          input.setAttribute('aria-label',tr(key))
          input.oninput=()=>{
            for (const label of menu.querySelectorAll('label')) label.hidden=!norm(label.textContent).includes(norm(input.value))
          }
          menu.append(input)
        }
        for (const [value,name] of Object.entries(choices)) {
          const input=el('input')
          input.type='checkbox'
          input.name=key
          input.value=value
          const label=el('label')
          label.append(input,name,el('span'))
          menu.append(label)
        }
        ;(scoped || ['area','status','needs','origin'].includes(key)?options:advanced).append(group)
      }
      if (advanced.childElementCount) options.append(more)
      const sort=el('select')
      sort.setAttribute('aria-label',tr('Sort'))
      sort.name='sort'
      for (const [v,text] of Object.entries(cfg.sort)) sort.add(new Option(tr('Sort')+' · '+text,v))
      options.append(sort)
      bindFilters()
    } else bindFilters()
    options.onchange=async ({target:t})=>{
      if (!t.name) return
      if (!rows) {
        try { await (loading ||= load()) }
        catch { $('.browse').hidden=false; return }
      }
      const q=changed(t.name,t.value)
      if (t.type==='checkbox') {
        q.delete(t.name)
        for (const input of options.querySelectorAll(':checked')) {
          if (input.name===t.name) q.append(t.name,input.value)
        }
      }
      if (sheet.open) {
        p=q
        updateCounts(select(rows,q,cfg))
      } else navigate(q)
    }
    $('#filter').onclick=()=>{
      if (!rows) (loading ||= load()).catch(()=>{ $('.browse').hidden=false })
      sheet.prepend(options)
      sheet.showModal()
    }
    $('#apply').onclick=()=>{ sheet.close(); navigate(p) }
    sheet.oncancel=()=>{ p=params(); if (rows) render() }
    form.onsubmit=e=>e.preventDefault()
    form.hidden=false
    if ($('.item-map')) $('.item-map').hidden=false
    enableFinder()
  }
  function enableFinder() {
    if (finder) finder.hidden=false
    if (finder) finder.suggest=async text=>{
      await (loading ||= load())
      const q=norm(text)
      if (!q) return []
      const results=categories(q)
      const titles=rows.filter(r=>match(r.names,q))
      const exact=r=>[r.title,r.title_fa].some(t=>t&&norm(t)===q)
      for (const r of titles.sort((a,b)=>exact(b)-exact(a)).slice(0,5)) {
        const suffix=fa&&!r.languages.includes('fa')?' '+tr('(in English)'):''
        results.push({url:href(r),title:local(r,'title')+suffix,category:cfg.choices.area[r.area]})
      }
      return results
    }
    if (finder) finder.onsubmit=e=>{
      e.preventDefault()
      navigate(changed('q',finder.elements.q.value))
      $('.item-total span').focus()
    }
    if (finder && $('.browse')) $('.browse').hidden=true
  }
  function updateCounts({matches,facets}) {
    if (!form) return
    for (const input of options.querySelectorAll('input[type=checkbox]')) {
      input.checked=p.getAll(input.name).includes(input.value)
      input.parentNode.lastChild.textContent=' ('+num(facets[input.name].get(input.value)||0)+')'
    }
    $('#apply').textContent=tr('Show results')+' ('+num(matches.length)+')'
    options.querySelector('select').value=p.get('sort')||'active'
  }
  function chips() {
    const box=$('#chips')
    if (!box) return
    box.replaceChildren()
    for (const [k,v] of p) {
      if (scoped ? !Object.hasOwn(cfg.choices,k) && k!=='q' : !fields.includes(k) && !['q','person'].includes(k)) continue
      const btn=el('button','',(cfg.choices[k]?.[v]||(k==='person'?cfg.people?.[v]:null)||v)+' ×')
      btn.onclick=()=>{
        const q=new URLSearchParams(p)
        q.delete(k,v)
        q.delete('page')
        navigate(q)
      }
      box.append(btn)
    }
    if (box.childElementCount) {
      const clear=link(address(changedTab()),tr('Clear filters'))
      clear.dataset.clear=''
      box.append(clear)
    }
  }
  function changedTab() {
    return new URLSearchParams(p.has('tab')?{tab:p.get('tab')}:{})
  }
  function render() {
    if (scoped) {
      const guide=$('.guide')
      if (guide) guide.hidden=p.toString()!==root.dataset.query
    } else {
      const guide=$('.item-explore')
      const original=new URLSearchParams(root.dataset.query)
      const area=p.getAll('area').length===1?p.get('area'):''
      const topic=p.getAll('topic').length===1?p.get('topic'):''
      const sameArea=area && original.get('area')===area
      const sameTopic=!area && topic && original.get('topic')===topic
      if (guide) guide.hidden=area?!sameArea:!sameTopic && p.size>0
      const topics=$('.quick-topics')
      if (topics) topics.hidden=p.size>0
      const example=$('.idea-example')
      if (example) example.hidden=p.size>0
      if (guide && sameArea && guide.querySelector('.start')) guide.querySelector('.start').hidden=!!topic || p.has('q')
      $('.context-topics')?.remove()
      if (topic && !sameArea && !sameTopic) {
        const counts=new Map()
        for (const r of rows) if (!area || r.area===area) {
          for (const v of r.topic) counts.set(v,(counts.get(v)||0)+1)
        }
        const siblings=el('nav','context-topics subgroups')
        siblings.append(tr('topic'))
        const path=base+'browse/'+(area?'area/'+area+'/':'')+'topic/'
        for (const [v,n] of [...counts].sort((a,b)=>b[1]-a[1]).slice(0,4)) {
          siblings.append(link(path+v+'/',cfg.choices.topic[v]+' ('+num(n)+')'))
        }
        finder.after(siblings)
      }
      const header=$('.place')
      const name=cfg.choices.topic?.[topic] || cfg.choices.area?.[area]
      header.querySelector('.crumbs')?.remove()
      header.querySelector('h1').textContent=name||cfg.kind
      if (header.querySelector('.ol-lead')) header.querySelector('.ol-lead').hidden=!!name
      if (name) {
        const trail=el('nav','crumbs')
        trail.append(link(base,cfg.kind),' › ')
        if (topic && cfg.choices.area?.[area]) trail.append(link(base+'browse/area/'+area+'/',cfg.choices.area[area]),' › ')
        header.prepend(trail)
      }
    }
    markFollowing(rows,following())
    const result=select(rows,p,cfg)
    const {matches,counts,pin}=result
    const tab=p.get('tab')||cfg.defaultTab||'open'
    const feed=$('.tab-feed')
    if (feed) feed.hidden=tab==='following' || !Object.hasOwn(cfg.tabs,tab)
    if (feed && !feed.hidden) {
      feed.href=(fa?'/fa/':'/en/')+'feeds/items/'+kind+'s/'+tab+'.atom'
      feed.textContent=(fa?'با خوراک':'By feed')+' · '+cfg.tabs[tab]
    }
    updateCounts(result)
    chips()
    const qbox=scoped?$('[name=q]'):finder?.elements.q
    if (qbox && qbox.value!==(p.get('q')||'')) qbox.value=p.get('q')||''
    $('.selection')?.remove()
    for (const a of root.querySelectorAll('[data-tab]')) {
      const key=a.dataset.tab
      a.hidden=!counts[key] || (['active','new','help'].includes(key) && counts[key]===counts.open)
      a.href=address(changed('tab',key))
      if (key===tab) a.setAttribute('aria-current','page')
      else a.removeAttribute('aria-current')
      const count=a.querySelector('span')
      if (count) count.textContent=num(counts[key])
    }
    const total=matches.length
    const pages=Math.ceil(total/50)
    const page=Math.max(1,Math.min(pages,Math.floor(+p.get('page'))||1))
    const start=(page-1)*50
    const status=$('.item-total span')
    status.textContent=tr('{a} to {b} of {n}').replace('{a}',num(start+1)).replace('{b}',num(Math.min(start+50,total))).replace('{n}',num(total))
    if (!scoped && total && !start) {
      if (p.get('sort')==='discussed' && !matches[0].counts.replies) status.append(' '+tr('noReplies'))
      if (p.get('sort')==='help' && helpRank(matches[0])===2) status.append(' '+tr('noNeeds'))
    }
    if (!total) {
      const filtered=(scoped?Object.keys(cfg.choices):fields).some(k=>p.has(k))||p.has('q')||p.has('person')
      status.textContent=filtered?tr('Nothing matches these filters.'):cfg.empty[tab]
      for (const key of (scoped?Object.keys(cfg.tabs):['open','closed'])) if (counts[key]) {
        status.append(' ',link(address(changed('tab',key)),tr('{n} matches in {tab}').replace('{n}',num(counts[key])).replace('{tab}',cfg.tabs[key])))
      }
      if (filtered) status.append(' ',link(address(changedTab()),tr('Clear filters')))
      if (!scoped) status.append(' ',link(base,tr('See all')))
    }
    searchLinks(status,total)
    const slice=matches.slice(start,start+50)
    list.start=start+1
    list.replaceChildren(...slice.map(r=>drawRow(r,pin)))
    if (scoped) {
      for (const part of root.querySelectorAll('[data-overview]')) part.hidden=tab!=='overview'
    } else drawMap(slice,status,total)
    drawPager(pages,page)
    decorate()
  }
  function drawMap(slice,status,total) {
    const map=p.has('map')
    if (!$('.item-map')) return
    $('.item-map').href=address(changed('map',map?'':'1'))
    $('.item-map').textContent=tr(map?'List':'Map')
    $('.item-map').setAttribute('aria-label',tr(map?'List':'Map of this selection'))
    list.classList.toggle('map',map)
    if (map && total) {
      status.textContent=tr('{a} of {n} shown').replace('{a}',num(slice.length)).replace('{n}',num(total))
      status.append(' ',link('/explore/#/map',tr('Explorer')))
      // Draw the same page as a tree. Branches are areas, leaves retain item links.
      const branches=new Map()
      for (const [i,r] of slice.entries()) {
        if (!branches.has(r.area)) branches.set(r.area,[])
        branches.get(r.area).push(list.children[i])
      }
      list.replaceChildren()
      for (const [area,leaves] of branches) {
        const branch=el('li','branch')
        const children=el('ol')
        children.append(...leaves)
        branch.append(el('h3','',cfg.choices.area[area]+' · '+num(leaves.length)),children)
        list.append(branch)
      }
    }
  }
  function drawPager(pages,page) {
    const nav=$('#paging')
    const jump=$('.item-jump')
    jump?.replaceChildren()
    nav.replaceChildren()
    if (pages>1) {
      const pager=el('nav','item-pages')
      pager.setAttribute('aria-label',tr('Previous')+' · '+tr('Next'))
      const add=(n,text)=>{
        const a=link(address(changed('page',n===1?'':n)),text)
        if (n===page) a.setAttribute('aria-current','page')
        pager.append(a)
      }
      if (page>1) {
        add(page-1,tr('Previous'))
        jump?.append(pager.lastChild.cloneNode(true))
      }
      let last=0
      for (const n of new Set([1,page-1,page,page+1,pages])) if (n>0 && n<=pages) {
        if (n>last+1) pager.append('…')
        add(n,num(n))
        last=n
      }
      if (page<pages) {
        add(page+1,tr('Next'))
        jump?.append(pager.lastChild.cloneNode(true))
      }
      nav.append(pager)
    }
  }
  async function load() {
    if (scoped) {
      rows=prepare(await json(base+'rows.json'),null,cfg)
      return
    }
    const endpoint='/api/items/'+kind
    const [data,summaries]=await Promise.all([json(endpoint+'.json'),json(endpoint+'-summaries.json')])
    rows=prepare(data,summaries,cfg)
  }
  function navigate(query,replace=false) {
    p=query
    history[replace?'replaceState':'pushState'](null,'',address(p))
    refresh()
  }
  function refresh() {
    loading ||= load()
    loading.then(render).catch(()=>{
      $('.item-total span').replaceChildren(link(cfg.browse||base+'browse/',tr('Try browsing without search.')))
    })
  }
  if (reader) {
    p=new URLSearchParams(location.search)
    // Browse paths also carry filters. The form holds the canonical selection.
    const paramsFromForm=()=>{
      const q=new URLSearchParams(new FormData(form))
      if (q.get('sort')==='active' && !p.has('sort')) q.delete('sort')
      return q
    }
    p=paramsFromForm()
    bindFilters()
    decorate()
    let revision=0
    const apply=$('#apply')
    const show=apply.textContent
    apply.textContent=show+' ('+num(+reader.dataset.reader)+')'
    $('#filter').onclick=()=>{
      sheet.prepend(options)
      sheet.showModal()
    }
    options.onchange=async e=>{
      if (!e.target.name) return
      const q=paramsFromForm()
      if (!sheet.open) { location.assign(address(q)); return }
      const current=++revision
      q.set('count','1')
      apply.textContent=show
      try {
        const count=await json(address(q))
        if (revision===current) apply.textContent+=' ('+num(count)+')'
      } catch { /* Applying the GET form still works. */ }
    }
    sheet.oncancel=()=>{ revision++; form.reset(); apply.textContent=show+' ('+num(+reader.dataset.reader)+')' }
    apply.onclick=()=>location.assign(address(paramsFromForm()))
    return
  }
  p=params()
  // Plain paging already has an ordered HTML slice. Keep interactive queries
  // on the full index so filters and search still cover every page.
  decorate()
  json(base+'labels.json').then(data=>{
    cfg=data
    if (scoped) {
      const current=p.get('tab')||cfg.defaultTab
      cfg.counts=cfg.facets[current]||{}
      cfg.total=cfg.totals[current]||0
    } else {
      cfg.tabs.following=fa?'دنبال‌شده‌ها':'Following'
      cfg.empty.following=fa?'هنوز چیزی را دنبال نمی‌کنید.':'You are not following anything here yet.'
    }
    function sync() {
      if (scoped) return
      const keys=[...following().keys()].filter(url=>url.startsWith('/en/'+kind+'s/'))
      let tab=$('[data-tab=following]')
      if (keys.length || p.get('tab')==='following') {
        if (!tab) {
          tab=link(address(changed('tab','following')),cfg.tabs.following+' ')
          tab.dataset.tab='following'
          tab.append(el('span'))
          $('.item-tabs').append(tab)
        }
        tab.lastChild.textContent=num(keys.length)
      } else tab?.remove()
      if (rows || p.get('tab')==='following') refresh()
    }
    sync()
    window.addEventListener('pageshow',e=>{ if (e.persisted) sync() })
    window.addEventListener('storage',sync)
    controls()
    const box=scoped?$('[name=q]'):finder?.elements.q
    if (scoped && box) box.oninput=e=>navigate(changed('q',e.target.value),p.has('q'))
    if (box) {
      updateCounts({matches:{length:cfg.total},facets:Object.fromEntries((scoped?Object.keys(cfg.choices):fields).map(k=>[k,new Map(Object.entries(cfg.counts[k]||{}))]))})
    }
    root.addEventListener('click',e=>{
      const a=e.target.closest('a')
      if (!a || e.button || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return
      // A plain visit to a scoped tab or page needs only its static slice.
      if (scoped && !location.search && !a.search && !rows) return
      if (!rows && !a.search && staticSlice(location.search,p,scoped) && a.closest('.item-pages,.item-jump')) return
      if (a.dataset.clear!==undefined) {
        e.preventDefault()
        navigate(changedTab())
        $('.item-total span').focus()
      } else if (a.dataset.tab) {
        e.preventDefault()
        navigate(changed('tab',a.dataset.tab))
      } else if (a.closest('.item-pages,.item-jump')) {
        e.preventDefault()
        navigate(a.pathname===base?new URLSearchParams(a.search):changed('page',a.pathname.match(/\/page\/(\d+)/)?.[1]))
        $('.item-total span').focus()
      } else if (a.matches('.item-map')) {
        e.preventDefault()
        navigate(changed('map',p.has('map')?'':'1'))
      }
    })
    window.addEventListener('popstate',()=>{ p=params(); sync(); refresh() })
    if (!staticSlice(location.search,p,scoped)) refresh()
    root.dataset.ready='true'
  })
})()
