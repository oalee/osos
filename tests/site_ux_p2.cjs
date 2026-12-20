// Run the public handlers against generated lists and the old and new Versions layouts.
const assert = require('node:assert/strict')
const fs = require('node:fs')
const vm = require('node:vm')
const data = JSON.parse(fs.readFileSync(0,'utf8'))
const text = path => fs.readFileSync(path,'utf8')
function part(source, start, end) {
  const a = source.indexOf(start), b = source.indexOf(end,a+1)
  assert.ok(a >= 0 && b > a, start)
  return source.slice(a,b)
}

class Element {
  constructor(tag='div') {
    this.tag=tag
    this.dataset={}
    this.children=[]
    this.events={}
    this.classList={add(){}}
  }
  set href(value) { this.address=this.tag==='a' ? new URL(value,location).href : value }
  get href() { return this.address }
  setAttribute(key,value) { this[key]=value }
  hasAttribute(key) { return key in this }
  appendChild(node) { this.children.push(node) }
  append(...nodes) { this.children.push(...nodes) }
  prepend(...nodes) { this.children.unshift(...nodes) }
  replaceChildren(...nodes) { this.children=nodes }
  addEventListener(type,fn) { this.events[type]=fn }
  get childElementCount() { return this.children.length }
  querySelectorAll(s) {
    return this.children.flatMap(n=>n instanceof Element ?
      [...(s===n.tag || s==='.'+n.className ? [n] : []),...n.querySelectorAll(s)] : [])
  }
  querySelector(s) { return this.querySelectorAll(s)[0] }
  remove() { this.className="" }
  focus() {}
}
const document = new Element()
document.createElement = tag=>new Element(tag)
document.getElementById = ()=>null
document.documentElement = {lang:'en'}
const window = new Element()
const location = new URL('https://fixture.invalid')
const context = {location,document,window,URL,URLSearchParams}
function navigation() {
  const source = text('shell/topbar.js')
  const themeLink = {href:'https://fixture.invalid/account/login/?next=%2Fen%2Fpapers%2F'}
  Object.assign(context,{NAV:data.nav, ROOT:'/en',versData:data,LANG:'en',
    accountLang:'',saved:'dark',account:{querySelectorAll:()=>[themeLink]}})
  vm.runInNewContext([
    part(source,'  function el(','  var root ='),
    part(source,'  var GROUPS','  function W('),
    part(source,'  var FAPAGES','  if (NAV.contribute) fgrid'),
    part(source,'  function versPage()', '  function drawVers()'),
    part(source,'  function applyAccountTheme()', '  function refreshAccount()'),
    part(text('tools/versions_compare.py'),'function urlOf(', 'function idOf(')
  ].join('\n'),context)
  context.applyAccountTheme()
  assert.ok(!themeLink.href.includes('theme='))
  window.OSOS_NAV=data.nav
  context.applyAccountTheme()
  assert.equal(themeLink.href,'/account/login/?next=%2Fen%2Fpapers%2F&theme=dark')
  for (const {key,addresses,items} of data.pages) {
    const route = '/en/'+key+'/'
    assert.ok(context.fgrid.querySelectorAll('a').some(a=>new URL(a.href).pathname===route))
    for (const path of addresses.en) {
      location.href = new URL(path,location)
      assert.equal(context.versPage().key,key)
    }
    for (const i of items) {
      location.href=new URL(context.urlOf(i),location)
      assert.equal(context.versPage().id,i.id)
      assert.equal(context.versPage().key,key)
    }
  }
}

async function items() {
  const {base,rows,cfg}=data
  const source=text('shell/items.js')
  const elements={}
  for (const selector of ['[data-base]','.item-list','.item-filter','#options','#filter',
      '.items dialog','#apply','#chips','.item-total span','.place','#paging']) elements[selector]=new Element()
  const root=elements['[data-base]'], list=elements['.item-list']
  root.dataset={base,query:''}
  elements['#options'].append(new Element('select'))
  elements['.place'].append(new Element('h1'))
  document.querySelector=s=>elements[s] || null
  const visits=[]
  const history={pushState(state,title,path) {
    visits.push(location.href)
    location.href=new URL(path,location)
  }}
  const summaries=Object.fromEntries(rows.map(r=>[r.id,[r.summary,'']]))
  const fetch=async path=>({ok:true,json:async()=>path.endsWith('labels.json') ? cfg :
    path.endsWith('summaries.json') ? summaries : rows})
  location.href=new URL(base+'?area=education',location)
  Object.assign(context,{history,fetch,localStorage:{},Intl})
  const settle=()=>new Promise(resolve=>setImmediate(resolve))
  vm.runInNewContext(source,context)
  await settle()
  const filtered=rows.filter(r=>r.area==='education' && r.state==='open')
  assert.equal(list.children.length,filtered.length)
  const first=new URL(list.querySelector('a').href,location)
  const from=base+'?area=education#row-0'
  assert.equal(first.searchParams.get('from'),from)
  const clear=elements['#chips'].querySelector('a')
  assert.equal(clear.textContent,'Clear filters')
  clear.closest=s=>s==='a'?clear:null
  root.events.click({target:clear,preventDefault(){}})
  await settle()
  assert.equal(location.search,'')
  assert.equal(list.children.length,rows.filter(r=>r.state==='open').length)
  location.href=visits.pop()
  window.events.popstate()
  await settle()
  assert.equal(list.children.length,filtered.length)
  assert.equal(String(list.querySelector('a').href),first.href)
  location.href=first.href
  const back=elements['.item-back a']=new Element('a')
  back.dataset.return='Back to results'
  context.matchMedia=()=>new Element()
  vm.runInNewContext(source,context)
  assert.equal(back.href,new URL(from,location).href)
  assert.equal(back.textContent,'Back to results')
}
if (process.argv[2]==='items') items().catch(error=>{console.error(error);process.exitCode=1})
else navigation()
