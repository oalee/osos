(() => {
  'use strict'
  const fa=document.documentElement.lang==='fa'
  const form=document.querySelector('.items .finder')
  // Bookmarks stay on the device, including for a signed-in reader. Never put
  // account details, a private query or a list of follows into cacheable HTML.
  const key='osos.item.shortcuts'
  const save=document.querySelector('[data-save-area],[data-save-item]')
  const saved=document.querySelector('.items .saved')
  const valid=url=>/^\/(en|fa)\/(ideas|problems|questions)\/([a-z0-9-]+\/)+$/.test(url)
  function bookmarks() {
    try {
      const pairs=JSON.parse(localStorage.getItem(key)||'[]')
      return pairs.filter(([url,text])=>valid(url)&&typeof text==='string').slice(0,40)
    } catch { return [] }
  }
  function display() {
    const pairs=bookmarks()
    if (save) {
      const url=save.dataset.saveArea||save.dataset.saveItem
      const on=pairs.some(([href])=>href===url)
      save.hidden=false
      save.setAttribute('aria-pressed',String(on))
      save.textContent=on?(fa?'حذف از ذخیره‌ها':'Remove bookmark'):save.dataset.saveArea?
        (fa?'ذخیرهٔ حوزه':'Save area'):(fa?'ذخیره در این مرورگر':'Save in this browser')
      save.onclick=()=>{
        const next=on?pairs.filter(([href])=>href!==url):[[url,save.dataset.label],...pairs]
        try {
          localStorage.setItem(key,JSON.stringify(next.slice(0,40)))
          display()
        } catch { save.textContent=fa?'ذخیره‌سازی در دسترس نیست':'Storage unavailable' }
      }
    }
    if (saved) {
      saved.querySelectorAll('a').forEach(a=>a.remove())
      for (const [url,text] of pairs) {
        if (url.split('/')[2]!==location.pathname.split('/')[2]) continue
        const a=document.createElement('a')
        a.href=url
        a.dir='auto'
        a.textContent=text
        saved.append(a)
      }
      saved.hidden=!saved.querySelector('a')
    }
  }
  if (save||saved) {
    display()
    window.addEventListener('pageshow',display)
  }
  if (!form) return
  // Keep the five areas one tap away while leaving the first title on a phone.
  const directory=document.querySelector('.guide .directory')
  if (directory && !directory.closest('.compact') && !save && !directory.querySelector('summary')) {
    const group=directory.parentElement
    const heading=group.querySelector('h2')
    const disclosure=document.createElement('details')
    const caption=document.createElement('summary')
    caption.textContent=heading.textContent
    disclosure.className='area-disclosure'
    disclosure.append(caption)
    const phone=matchMedia('(max-width:760px)')
    const layout=()=>{
      if (phone.matches) {
        heading.hidden=true
        group.append(disclosure)
        disclosure.append(directory)
      } else {
        heading.hidden=false
        group.append(directory)
        disclosure.remove()
      }
    }
    phone.addEventListener('change',layout)
    layout()
  }
  const input=form.elements.q
  const box=form.querySelector('#item-hints')
  let index=-1, timer, request, revision=0
  function select(n) {
    index=n
    const option=box.children[n]
    for (const a of box.children) a.setAttribute('aria-selected',String(a===option))
    input.removeAttribute('aria-activedescendant')
    if (option) {
      input.setAttribute('aria-activedescendant',option.id)
      option.scrollIntoView({block:'nearest'})
    }
  }
  function close() {
    clearTimeout(timer)
    request?.abort()
    revision++
    box.hidden=true
    input.setAttribute('aria-expanded','false')
    select(-1)
  }
  function show(results) {
    box.replaceChildren()
    for (const {url,title,category} of results) {
      const a=document.createElement('a')
      a.href=url
      a.setAttribute('role','option')
      a.id='hint-'+box.childElementCount
      a.tabIndex=-1
      const text=document.createElement('bdi')
      text.textContent=title
      const type=document.createElement('small')
      type.textContent=category
      a.append(text,type)
      box.append(a)
    }
    box.hidden=!box.childElementCount
    input.setAttribute('aria-expanded',String(!box.hidden))
  }
  input.addEventListener('input',()=>{
    close()
    const current=revision
    const q=input.value.trim()
    if (q.length<2) return
    timer=setTimeout(async ()=>{
      try {
        request=new AbortController()
        const options=form.hasAttribute('data-service')?
          await fetch(form.action+'?suggest='+encodeURIComponent(q),{signal:request.signal,credentials:'omit'})
            .then(r=>r.json()):await form.suggest(q)
        if (current===revision) show(options)
      } catch { /* The list and ordinary submit still work. */ }
    },160)
  })
  input.addEventListener('keydown',e=>{
    if (box.hidden || e.isComposing) return
    const count=box.childElementCount
    if (e.key==='Escape') close()
    else if (e.key==='ArrowDown') select((index+1)%count)
    else if (e.key==='ArrowUp') select(index<=0?count-1:index-1)
    else if (e.key==='Enter'&&index>=0) box.children[index].click()
    else return
    e.preventDefault()
  })
  box.addEventListener('pointerdown',e=>{ if (e.target.closest('a')) e.preventDefault() })
  form.addEventListener('submit',close)
  form.addEventListener('focusout',e=>{ if (!form.contains(e.relatedTarget)) close() })
  document.addEventListener('pointerdown',e=>{ if (!form.contains(e.target)) close() })
})()
