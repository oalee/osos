// Exercise the shipped handlers without a service, session, or network.
const assert = require('node:assert/strict')
const fs = require('node:fs')
const vm = require('node:vm')
const input = JSON.parse(fs.readFileSync(0, 'utf8'))
const source = path => fs.readFileSync(path, 'utf8')
const settle = () => new Promise(resolve => setImmediate(resolve))

function fixture() {
  const ids = {}
  function element(tag) {
    return {
      tag, value: '', style: {}, dataset: {}, children: [], events: {},
      classList: {toggle() {}, contains() { return false }},
      setAttribute(k,v) { this[k] = v }, getAttribute(k) { return this[k] },
      addEventListener(k,f) { this.events[k] = f },
      appendChild(x) { this.children.push(x) }, insertBefore(x) { this.children.unshift(x) },
      querySelectorAll() { return [] }, querySelector(tag) { return this.children.find(x => x.tag === tag) },
      click() { this.events.click({preventDefault() {}}) },
      focus() { document.activeElement = this }, scrollIntoView() { this.visible = true }
    }
  }
  const document = Object.assign(element(), {
    cookie: '', documentElement: {dir:'ltr', lang:'en'}, body: element(),
    getElementById: id => ids[id] || null, createElement: element, createTextNode: String
  })
  const window = element()
  const history = {state: {other:1}, replaceState(s) { this.state = s }}
  const location = {search:'', hash:'', pathname:'/versions/'}
  const env = {document, window, history, location, URLSearchParams, clearTimeout, setTimeout:f=>f()}
  function add(...names) { for (const id of names) ids[id] = element() }
  return {ids, add, element, env, run: s => vm.runInNewContext(s,env)}
}

async function searches() {
  for (const lesson of [true,false]) {
    const {ids, add, env, run} = fixture()
    add('main','pj-body','pj-q','pj-found','pj-found-list','pj-empty','lq','lhits','lbody')
    env.window.OSOS_LEARN = {mode:'home', words:{in_path_0:'First'}, steps:[
      {title:'Peer review', url:'/lesson/', path:'science', n:1}
    ]}
    env.fetch = async () => ({json:()=>({rows:[input.project]})})
    run(source(lesson ? 'shell/learn.js' : 'shell/projects.js'))
    const q = lesson ? ids.lq : ids['pj-q']
    const search = lesson ? 'peer' : 'project 1'
    q.value = search
    q.events.input()
    await settle()
    assert.equal(env.history.state.other, 1)
    q.value = ''
    ids['pj-found-list'].innerHTML = ''
    ids.lhits.children = []
    env.window.events.pageshow()
    await settle()
    assert.equal(q.value, search)
    if (lesson) assert.equal(ids.lhits.children[0].children[0].href,'/lesson/?path=science')
    else assert.ok(ids['pj-found-list'].innerHTML.includes('href="'+input.project.u+'"'))
    q.value = ''
    q.events.input()
    assert.equal((lesson ? ids.lbody : ids['pj-body']).hidden,false)
  }
}

function keys(f, names, targets, compare) {
  const tabs = names.map((name,i) => {
    const t = f.element()
    t.dataset[compare?'v':'tab'] = name
    t['aria-controls'] = targets[i]
    return t
  })
  f.add(...targets)
  f.env.document.querySelectorAll = () => tabs
  f.run(compare ? input.compare : input.history)
  let index = 0
  for (const [key,next] of [['ArrowRight',1],['Home',0],['ArrowLeft',tabs.length-1],['End',tabs.length-1]]) {
    tabs[index].events.keydown({key,preventDefault(){}})
    assert.equal(f.env.document.activeElement,tabs[next])
    assert.deepEqual(tabs.filter(t=>t.tabIndex===0),[tabs[next]])
    assert.equal(tabs[next]['aria-selected'],'true')
    index = next
  }
  f.env.location.hash = compare ? '#pane-b' : '#p-site'
  f.env.window.events.hashchange()
  assert.equal(f.env.document.activeElement,f.ids[compare?'pane-b':'p-site'])
  if (compare) assert.equal(f.ids['cmp-main'].dataset.view,'b')
  else assert.equal(f.ids['tab-list'].hidden,false)
}

async function versions() {
  const list = fixture()
  list.add('p-site')
  keys(list,['list','history'],['tab-list','tab-history'],false)
  const data = {words:input.words,pages:[{key:'projects',title:{en:'Projects'},addresses:{en:['/en/projects/']},
    items:['one','two'].map(id=>({id,title:{en:id},tags:[],urls:{en:'/v/projects/'+id+'/en/projects/'}}))}]}
  const f = fixture()
  f.env.fetch = async () => ({json:()=>data})
  f.env.location.search = '?page=projects&a=one&b=two'
  f.add('cmp-main','sel-page','sel-a','sel-b','meta-a','meta-b','swap','sync')
  keys(f,['a','b','diff'],['pane-a','pane-b','cmp-diff'],true)
  await settle()
  f.env.window.matchMedia = () => ({matches:false})
  const frames = ['a','b'].map((key,i)=>{
    const frame = f.ids['pane-'+key].querySelector('iframe')
    assert.equal(frame.src,data.pages[0].items[i].urls.en)
    frame.contentDocument = {documentElement:{scrollHeight:1200,clientHeight:200},
      head:f.element(),createElement:f.element,body:{children:[{innerText:key}]}}
    frame.contentWindow = Object.assign(f.element(),{pageYOffset:0,scrollTo(x,y){this.pageYOffset=y}})
    frame.events.load()
    return frame.contentWindow
  })
  const [a,b] = frames
  a.scrollTo(0,420); a.events.scroll()
  assert.equal(b.pageYOffset,0)
  b.scrollTo(0,200); b.events.scroll()
  assert.equal(a.pageYOffset,420)
  f.ids.sync.checked = true
  f.ids.sync.onchange()
  a.events.scroll()
  assert.equal(b.pageYOffset,420)
  const saved = fixture()
  saved.env.fetch = f.env.fetch
  saved.env.location.pathname = f.ids['meta-a'].children.find(x=>x.querySelector('a')).querySelector('a').href
  saved.env.MutationObserver = class {observe() {}}
  saved.run(source('tools/osos-version-bar.js'))
  await settle()
  const back = saved.env.document.body.children[0].querySelector('a')
  assert.equal(back.textContent,'Back to today’s site')
  assert.equal(back.href,'/en/projects/')
}

searches().then(versions).catch(e=>{console.error(e);process.exitCode=1})
