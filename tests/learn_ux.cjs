// Run the shipped Learn handlers with generated page data, without a network or a DOM dependency.
const assert = require('node:assert/strict')
const fs = require('node:fs')
const vm = require('node:vm')
const data = JSON.parse(fs.readFileSync(0,'utf8'))
const script = fs.readFileSync('shell/learn.js','utf8')

function fixture(slug, path, storage = new Map()) {
  const page = data[slug]
  let focused
  function node(tag, attrs = {}) {
    return Object.assign({
      tag, events:{}, children:[], hidden:false, text:'',
      set textContent(value) { this.text = value; this.children = [] },
      get textContent() { return this.text + this.children.map(c => c.textContent).join('') },
      get nextSibling() { const kids = this.parentNode.children; return kids[kids.indexOf(this)+1] },
      get firstChild() { return this.children[0] },
      appendChild(child) { this.insertBefore(child) },
      insertBefore(child, before) {
        this.children.splice(before ? this.children.indexOf(before) : this.children.length, 0, child)
        child.parentNode = this
      },
      setAttribute(k,v) { this[k] = v }, getAttribute(k) { return this[k] },
      addEventListener(k,fn) { this.events[k] = fn },
      focus() { focused = this },
      querySelectorAll(sel) {
        const match = c => sel.split(',').some(t => t === c.tag || t === '#'+c.id ||
          t === '[rel='+c.rel+']' || (t.startsWith('.') && (c.className || c.class || '').split(' ').includes(t.slice(1))))
        const all = this.children.flatMap(c => [c,...c.querySelectorAll('*')])
        return sel === '*' ? all : all.filter(match)
      },
      querySelector(sel) { return this.querySelectorAll(sel)[0] }
    }, attrs)
  }
  const doc = node('document', {createElement:node, createTextNode:text=>node('text',{text}),
    documentElement:{lang:'en'}, getElementById(id){ return this.querySelector('#'+id) }})
  const add = (parent, tag, attrs) => { const child = node(tag, attrs); parent.appendChild(child); return child }
  const window = node('window', {OSOS_LEARN:page})
  const history = {state:{other:42},replaceState(state){this.state=state}}
  const location = {search:path ? '?path='+path : '',hash:''}
  const localStorage = {getItem:k=>storage.get(k), setItem:(k,v)=>storage.set(k,v)}
  const run = () => vm.runInNewContext(script, {window,document:doc,history,location,localStorage,URLSearchParams})
  return {doc,add,run,history,window,focused:()=>focused}
}

for (const slug of ['learn','wiki']) {
  const {doc,add,run,history,window,focused} = fixture(slug)
  const form = add(doc,'form')
  const box = add(form,'input',{id:'lq',form})
  const clear = add(form,'button',{id:'lclear'})
  const status = add(form,'span',{id:'lcount'})
  const list = add(doc,'ul',{id:'lhits'})
  const body = slug === 'learn' && add(doc,'div',{id:'lbody'})
  run()
  const find = value => { box.value = value; box.events.input(); return list.querySelectorAll('a') }
  let links = find('PÉER-review')
  assert.match(links[0].href,/^\/en\/wiki-peer-review\//)
  if (body) {
    assert.match(links[0].textContent,/Lesson 5 of 7/)
    assert.equal(links[0].href,'/en/wiki-peer-review/?path=what-open-science-is')
    assert.ok(body.hidden)
  } else assert.equal(links[0].href,'/en/wiki-peer-review/')
  assert.equal(history.state.other,42)
  box.value = ''
  window.events.pageshow()
  assert.equal(box.value, 'PÉER-review')
  links = list.querySelectorAll('a')
  form.events.submit({preventDefault(){}})
  assert.equal(focused(),links[0])
  list.events.keydown({target:links[0],key:'ArrowDown',preventDefault(){}})
  assert.equal(focused(),links[1])
  list.events.keydown({key:'Escape',preventDefault(){}})
  assert.equal(focused(),box)
  assert.ok(list.hidden && clear.hidden)
  if (body) assert.ok(!body.hidden)
  links = find('<img>&?')
  assert.match(status.textContent,/No match/)
  assert.equal(links.length,1)
  assert.equal(links[0].href,'/en/search/#q=%3Cimg%3E%26%3F')
  assert.equal(list.querySelector('img'),undefined)
  links = find('science')
  assert.equal(links.length,9)
  list.querySelector('button').onclick()
  assert.equal(focused(),list.querySelectorAll('a')[8])
  if (body) {
    assert.equal(find('Einstein')[0].href,'/en/people/einstein/')
    assert.ok(find('vision of ' + process.env.TEST_BRAND).some(a=>a.href==='/en/video/osos-pilot-layman/'))
    assert.ok(find('propaganda').some(a=>a.textContent.endsWith('Subject')))
    assert.ok(find('propaganda').some(a=>a.textContent.endsWith('Course')))
  }
}

const store = new Map()
const study = 'propaganda-study-wlf'
for (const [slug,course,step,go] of [
  ['what-is-science','how-science-works',1,'/en/what-is-open-science/?path=how-science-works'],
  ['case/wlf-propaganda',study,3,'/en/video/wlf-propaganda/?path='+study],
  ['video/wlf-propaganda',study,4,'/en/learn/'+study+'/'],
  ['video/wlf-propaganda','how-propaganda-works',7,'/en/learn/how-propaganda-works/'],
  ['video/wlf-propaganda','unknown',0,null]
]) {
  const {doc,add,run} = fixture(slug,course,store)
  const isCase = slug.startsWith('case/')
  const main = add(doc, isCase ? 'case' : 'main',{id:isCase?'case':'main'})
  if (isCase) {
    const query = doc.querySelector.bind(doc)
    doc.querySelector = s => s === '[role="main"]' ? main : query(s)
  }
  add(main,'nav',{class:'ljoins'})
  const watch = slug.startsWith('video/') && add(main,'div',{class:'vp-watch'})
  if (!watch) add(main,'article')
  run()
  const move = doc.querySelector('.lmove')
  if (!step) { assert.equal(move,undefined); continue }
  assert.ok(doc.querySelector('.ljoins').hidden)
  assert.ok(doc.querySelector('.lstep').textContent.startsWith('Lesson '+step+' of '))
  if (watch) assert.equal(move.parentNode,watch)
  if (isCase) assert.equal(move.parentNode,doc)
  const action = move.querySelector('.lprimary')
  assert.equal(action.href,go)
  action.events.click()
}
assert.deepEqual(JSON.parse(store.get('osos.learn.done')),['what-is-science','case/wlf-propaganda','video-wlf-propaganda'])

const {doc,add,run,window} = fixture('learn',null,store)
window.OSOS_LEARN = {...data.learn,mode:'path'}
const rows = ['what-is-science','open','source'].map(key=>{
  const li = add(doc,'li',{'data-key':key,classList:{toggle(){}}})
  add(li,'a',{href:'/'+key})
  add(li,'span',{class:'ltick'})
  return li
})
const query = doc.querySelectorAll.bind(doc)
doc.querySelectorAll = s=>s === '.ladder li' ? rows : query(s)
const primary = add(doc,'a',{class:'lbegin'})
const progress = add(doc,'span',{id:'lprogress'})
run()
assert.equal(primary.href,'/open')
assert.match(progress.textContent,/1 of 3/)
store.set('osos.learn.done','["what-is-science","open","source"]')
window.events.pageshow()
assert.equal(primary.href,'/what-is-science')
assert.match(progress.textContent,/All lessons/)
store.set('osos.learn.done','{}')
window.events.pageshow()
assert.ok(rows.every(li=>li.querySelector('.ltick').hidden))

// Switching editions and restoring the preferred reading should retain ?path.
const article = fs.readFileSync('reader/src/components/Article.astro','utf8')
const clearOverride = article.match(/function clearReadingOverride\(\) \{[^}]+\}/)[0]
const state = {lesson:'peer'}
const location = {href:'https://example.invalid/en/wiki-open-science/?reading=standard&path=course&length=short#reading'}
const history = {state, replaceState(saved,_,url) {
  assert.equal(saved,state)
  assert.equal(url,'/en/wiki-open-science/?path=course#reading')
  this.called = true
}}
vm.runInNewContext(clearOverride+';clearReadingOverride()', {URL,location,history})
assert.ok(history.called)
