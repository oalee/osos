import assert from 'node:assert/strict'
import fs from 'node:fs'
import vm from 'node:vm'

const files = JSON.parse(fs.readFileSync(0,'utf8'))
const reads = new Set()
const head = {append(script) {
  const name = script.src.split('/').pop()
  assert.equal(script.src,(location.protocol==='file:'?'data/':'/en/search/data/')+name)
  assert.ok(files[name],name)
  reads.add(name)
  vm.runInNewContext(files[name], {document:{currentScript:script}})
  script.onload()
}}
globalThis.window = {}
globalThis.document = {head,createElement:()=>({remove(){}})}
globalThis.location = new URL('https://fixture.invalid/en/search/?q=orchard+apple')
const source = name => fs.readFileSync(new URL('../shell/'+name,import.meta.url),'utf8')
vm.runInThisContext(source('search.js'))
const engine = window.ososSearch
assert.equal(reads.size,0)

if (process.argv[2] !== 'ui') {
  const million = process.argv[2] === 'million'
  const n = million ? 1000000 : 5000
  if (million) {
    const rare = await engine.search('rare')
    assert.equal(rare.total,1)
    assert.ok(reads.size < 8)
  }
  const hit = await engine.search('shared')
  assert.equal(hit.total,n)
  assert.equal(hit.groups.length,1)
  assert.equal([...reads].filter(n => n.startsWith('r')).length,0)
  const ids = hit.groups[0].ids
  const rows = await hit.rows([ids[0],ids.at(-1)])
  assert.deepEqual(rows.map(r => r.url),['/en/ideas/0/', '/en/ideas/'+(n-1)+'/'])
  if (!million) {
    const matches = await engine.search('orchard 123')
    assert.equal(matches.total,11)
    assert.equal((await matches.rows(matches.groups[0].ids.slice(0,1)))[0].title,'Orchard 123')
  }
  process.exit(0)
}

class Element {
  constructor(tag) { this.tag=tag; this.children=[]; this.events={} }
  remove() {}
  before(node) { this.previous = node }
  hasAttribute(key) { return Object.hasOwn(this,key) }
  append(...args) { this.children.push(...args) }
  appendChild(item) { this.append(item) }
  replaceChildren(...args) { this.children=args }
  setAttribute(k,v) { this[k]=v }
  removeAttribute(k) { delete this[k] }
  addEventListener(name,fn) { this.events[name]=fn }
  focus() { document.activeElement=this }
  querySelectorAll(tag) {
    return this.children.flatMap(e => typeof e==='string' ? [] :
      [...(e.tag===tag ? [e] : []),...e.querySelectorAll(tag)])
  }
  querySelector(tag) { return this.querySelectorAll(tag)[0] }
}
const fields = Object.fromEntries(['#all-query','#search-start','#all-results','.item-tabs','.item-pages','#search-total']
  .map(k => [k,new Element(k)]))
globalThis.document = {head,createElement:tag=>new Element(tag),createDocumentFragment:()=>new Element(),
  querySelector:s=>fields[s.split(' ').at(-1)]}
globalThis.location = new URL('https://fixture.invalid/en/search/?q=orchard+apple')
const visits=[]
globalThis.history = {pushState:(_,t,url)=>{visits.push(location.href);location.href=new URL(url,location)},replaceState:(_,t,url)=>location.href=new URL(url,location)}
globalThis.window = Object.assign(new Element(),{ososSearch:engine})
const input = fields['#all-query'], results = fields['#all-results']
input.dataset={hint:'hint',error:'error'}
const sleep = () => new Promise(resolve=>setTimeout(resolve,150))
vm.runInThisContext(source('search-page.js'))
await sleep()
assert.equal(fields['#search-total'].textContent,'1–10 of 10')
assert.equal(results.querySelectorAll('h2').length,9)
assert.ok(results.querySelectorAll('a').some(a=>a.href.endsWith('#p-method-1')))
assert.ok(results.querySelectorAll('mark').length>=10)
const chooser = fields['.item-tabs'].previous
assert.equal(chooser.hidden,false)
const pick = label => chooser.children.find(option=>option.textContent.startsWith(label))
assert.equal(pick('All').textContent,'All (10)')
assert.equal(pick('Papers').textContent,'Papers (1)')
chooser.value=pick('Papers').value
chooser.events.change()
await sleep()
assert.equal(pick('Papers').selected,true)
assert.equal(fields['#search-total'].textContent,'1–1 of 1 · All (10)')
assert.equal(results.querySelectorAll('a').length,1)
chooser.value=pick('All').value
chooser.events.change()
await sleep()
async function back() {
  location.href=visits.pop()
  window.events.popstate()
  await sleep()
}
await back()
assert.equal(pick('Papers').selected,true)
assert.equal(results.querySelector('a').href,'/en/papers/fruit/#p-method-1')
await back()
assert.equal(pick('All').selected,true)
assert.equal(results.querySelectorAll('a').length,10)
const key = (el,key)=>el.events.keydown({key,preventDefault(){}})
key(input,'ArrowDown')
const [first,second] = results.querySelectorAll('a')
assert.equal(document.activeElement,first)
key(results,'ArrowDown')
assert.equal(document.activeElement,second)
key(results,'ArrowUp')
assert.equal(document.activeElement,first)
key(results,'Escape')
assert.equal(document.activeElement,input)
input.value='orchard'
input.events.input()
key(input,'Enter')
input.value='pippin'
input.events.input()
await sleep()
assert.equal(document.activeElement,input,'a superseded search must not take focus')
assert.equal(results.querySelectorAll('a').length,1)
assert.equal(results.querySelector('mark').textContent,'pippin')
assert.equal(results.querySelectorAll('img').length,0)
assert.equal(location.search,'?q=pippin')
for (const action of ['Enter','ArrowDown']) {
  input.events.input()
  key(input,action)
  assert.equal(document.activeElement,input)
  await sleep()
  assert.equal(document.activeElement,results.querySelector('a'),'honour '+action+' during debounce')
  key(results,'Escape')
}
for (const cancel of ['blur','Escape']) {
  input.events.input()
  key(input,'Enter')
  if (cancel==='blur') input.events.blur()
  else key(input,cancel)
  await sleep()
  assert.equal(document.activeElement,input)
}
location.hash='#q=apple&kind=papers'
window.events.hashchange()
await sleep()
assert.equal(results.querySelectorAll('a').length,1)
assert.equal(results.querySelector('a').href,'/en/papers/fruit/#p-method-1')
const preview=await engine.preview('apple')
assert.equal(preview.querySelector('a').href,'/en/search/?q=apple')
assert.equal(preview.querySelectorAll('a')[1].href,'/en/wiki-late/')
assert.equal(preview.querySelectorAll('a')[1].className,'ob-first')
assert.equal((await engine.search('canary')).total,0)
assert.equal((await engine.search('árbór')).total,0)

// Keyboard and stale responses in the actual top-bar event handlers.
const top = source('topbar.js')
const q = new Element('input'), menu = new Element('ul')
const bar = {classList:{contains:()=>false,remove(){}}}
let assigned
const context = {input:q,results:menu,bar,ROOT:'/en',window,document,URLSearchParams,
  location:{protocol:'https:',assign:path=>assigned=path},setTimeout,clearTimeout}
document.addEventListener=()=>{}
menu.querySelector = s => menu.querySelectorAll('a').find(a => a.className===s.slice(1))
vm.runInNewContext(top.slice(top.indexOf('  /* ---------- search ---------- */'),top.lastIndexOf('})();')),context)
q.value='apple'
q.events.input()
key(q,'ArrowDown')
await sleep()
assert.equal(document.activeElement.href,'/en/wiki-late/')
key(menu,'Escape')
assert.equal(document.activeElement,q)
assert.equal(menu.hidden,true)
q.value='apple & pear'
key(q,'Enter')
assert.equal(assigned,'/en/search/?q=apple+%26+pear')
let stale
const original=engine.preview
engine.preview=()=>new Promise(resolve=>{stale=resolve})
q.events.input()
await sleep()
engine.preview=original
q.value='pippin'
q.events.input()
await sleep()
stale(new Element('late'))
await sleep()
assert.equal(menu.querySelectorAll('late').length,0)

// The downloaded search directory can read classic scripts without fetch.
location.href='file:///release/en/search/index.html'
vm.runInThisContext(source('search.js'))
const local = window.ososSearch
const page = await local.search('pippin')
assert.equal(page.total,1)
const [row] = await page.rows(page.groups[0].ids)
assert.equal(local.hit(row,page.words).href,'../../en/wiki-late/index.html')
assert.equal(local.address('apple'),'index.html?q=apple')
