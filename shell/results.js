(() => {
  'use strict'
  // Rank first, then group without losing the order within a kind. Identity is
  // the public destination, never a translated or normalized title.
  function groupHits(hits, kinds) {
    const groups=new Map(), seen=new Set()
    for (const {row:{url}} of hits) {
      const kind=kinds.get(url)
      if (!kind || seen.has(url)) continue
      seen.add(url)
      if (!groups.has(kind)) groups.set(kind,[])
      groups.get(kind).push(url)
    }
    return groups
  }
  function paginate(groups,kind,n) {
    const urls=groups.get(kind) || [...groups.values()].flat()
    const pages=Math.ceil(urls.length/50)
    const page=Math.max(1,Math.min(pages,Math.floor(+n)||1))
    const start=(page-1)*50
    return {page,pages,start,total:urls.length,urls:urls.slice(start,start+50)}
  }
  if (typeof module!=='undefined') { module.exports={groupHits,paginate}; return }

  const search=window.ososResults
  if (!search) return
  const get=selector=>document.querySelector('main.items '+selector)
  const input=get('#all-query'), results=get('#all-results')
  const tabs=get('.item-tabs'), pager=get('.item-pages'), start=get('#search-start')
  const fa=document.documentElement.lang==='fa'
  const num=n=>n.toLocaleString(fa?'fa':'en',{useGrouping:false})
  const labels=new Map([['',fa?'همه':'All']]), kinds=new Map(), rows=new Map()
  for (const section of results.children) {
    const kind=section.dataset.kind
    labels.set(kind,section.querySelector('h2').textContent)
    for (const row of section.querySelectorAll('.item-row')) {
      const url=row.querySelector('a').getAttribute('href')
      rows.set(url,row)
      kinds.set(url,kind)
    }
  }
  function address(q,kind='',page=1) {
    const p=new URLSearchParams({q})
    if (kind) p.set('kind',kind)
    if (page>1) p.set('page',page)
    return '#'+p
  }
  function link(text,href,current) {
    const a=document.createElement('a')
    a.textContent=text
    a.href=href
    if (current) a.setAttribute('aria-current','page')
    return a
  }
  search.loadIndex().then(index=>{
    if (!index) return // Keep the static directory.
    let previous, groups
    function render() {
      const p=new URLSearchParams(location.hash.startsWith('#q=') ? location.hash.slice(1) : location.search)
      const q=p.get('q')||''
      input.value=q
      tabs.replaceChildren()
      pager.replaceChildren()
      if (start) start.hidden=!!q.trim()
      if (!q.trim()) {
        results.replaceChildren()
        get('#search-total').textContent=input.dataset.hint
        return
      }
      if (q!==previous) {
        groups=groupHits(search.matches(index,q),kinds)
        previous=q
      }
      const kind=groups.has(p.get('kind'))?p.get('kind'):''
      const view=paginate(groups,kind,p.get('page'))
      for (const [key,label] of labels) {
        if (key && !groups.has(key)) continue
        const count=key?groups.get(key).length:[...groups.values()].reduce((n,g)=>n+g.length,0)
        tabs.append(link(label+' '+num(count),address(q,key),key===kind))
      }
      get('#search-total').textContent=view.total ?
        num(view.start+1)+'–'+num(view.start+view.urls.length)+(fa?' از ':' of ')+num(view.total) :
        (fa?'نتیجه‌ای پیدا نشد':'No results found')
      const list=document.createElement('ol')
      list.className='item-list'
      list.start=view.start+1
      list.append(...view.urls.map(url=>rows.get(url)))
      results.replaceChildren(list)
      const {page,pages}=view
      if (pages<2) return
      const add=(n,t)=>pager.append(link(t,address(q,kind,n),n===page))
      if (page>1) add(page-1,fa?'قبلی':'Previous')
      let last=0
      for (const n of new Set([1,page-1,page,page+1,pages])) if (n>0 && n<=pages) {
        if (n>last+1) pager.append('…')
        add(n,num(n))
        last=n
      }
      if (page<pages) add(page+1,fa?'بعدی':'Next')
    }
    input.hidden=false
    input.oninput=()=>{
      history.replaceState(null,'',address(input.value))
      render()
    }
    window.addEventListener('hashchange',render)
    pager.onclick=e=>{
      if (e.target.closest('a') && !e.ctrlKey && !e.metaKey) input.focus()
    }
    if (!location.hash && !location.search && input.value) input.oninput()
    else render()
  })
})()
