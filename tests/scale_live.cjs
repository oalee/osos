const assert = require('node:assert/strict')
const fs = require('node:fs')
const vm = require('node:vm')
const fixture = JSON.parse(fs.readFileSync(0,'utf8'))
const rehearsal = process.argv.includes('--rehearse')
const copy = JSON.stringify(rehearsal ? fixture.words : fixture)
const source = fs.readFileSync('shell/scale-live.js','utf8')

class Element {
  constructor(tag) { this.tag=tag; this.value=''; this.children=[]; this.dataset={}; this.isConnected=true }
  append(...nodes) { this.children.push(...nodes) }
  after(n) { this.afterNode=n }
  setAttribute(k,v) { this[k]=v }
  closest() { return null }
  replaceChildren(...nodes) { this.children=nodes }
  addEventListener(name, fn) { this[name]=fn }
  focus() { this.focused=true }
}

const tick = () => new Promise(resolve=>setImmediate(resolve))
async function check(kind) {
  const panel = new Element(), old = new Element(), form = new Element(), doc = new Element()
  const status = new Element(), list = new Element(), pager = new Element()
  const calls = []
  const summary = new Element()
  form.querySelector = selector => { assert.equal(selector,'summary'); return summary }
  const fields = Object.fromEntries(['q','topic','sort','state','needs','lang'].map(k=>[k,new Element()]))
  form.elements={...fields,namedItem:key=>fields[key]}
  panel.dataset.liveList=kind
  panel.querySelector=k=>({'form':form,'[role=status]':status,'ol':list,'ol + nav':pager}[k] || new Element())
  doc.querySelector=k=>k==='[data-live-list]' ? panel : old
  doc.createElement=tag=>new Element(tag)
  doc.getElementById=()=>null
  doc.currentScript={dataset:{liveWords:copy}}
  const pathname='/en/'+kind+'s/'
  const location={pathname, search:'?q=book+club&topic=Reading&sort=help&cursor=start',assign:x=>location.url=x}
  if (rehearsal) location.search='?'+new URLSearchParams(fixture.params)
  const requests=[]
  const row={title:'Books <i>',url:pathname+'books/',summary:'A & B',state:'active',topics:['Science'],needs:true}
  function fetch(url, opts) {
    assert.equal(url,'/edit/api/item-browse')
    assert.equal(opts.credentials,'omit')
    assert.equal(opts.method,'POST')
    calls.push(JSON.parse(opts.body))
    return new Promise(resolve=>requests.push(data=>resolve({ok:true,json:()=>data})))
  }
  vm.runInNewContext(source,{document:doc,location,URLSearchParams,fetch,AbortController,
    setTimeout:fn=>setTimeout(fn,0), clearTimeout,
    FormData:class {constructor(){return [['q','new search'],['topic','']]}}})
  if (rehearsal) {
    assert.deepEqual(calls,[{kind,...fixture.params}])
    requests.shift()(fixture.result)
    await tick()
    assert.equal(list.children.length,fixture.result.rows.length)
    process.stdout.write(JSON.stringify({list:list.children,pager:pager.children,status:status.textContent}))
    return
  }
  assert.equal(summary.textContent,'Filter (1)')
  fields.state.value='open'
  fields.needs.value='no'
  fields.lang.value='en'
  form.input()
  assert.equal(summary.textContent,'Filter (4)')
  fields.topic.value='   '
  fields.state.value=fields.needs.value=fields.lang.value=''
  form.input()
  assert.equal(summary.textContent,'Filter (0)')
  assert.deepEqual(calls[0],{kind,q:'book club',topic:'Reading',sort:'help',cursor:'start'})
  requests.shift()({rows:[row],next:'later',previous:'earlier'})
  await tick()
  assert.equal(old.hidden,true)
  assert.equal(status.focused,true)
  assert.equal(list.children[0].children[0].children[0].textContent,row.title)
  assert.equal(pager.children[1].href,pathname+'?q=book+club&topic=Reading&sort=help&cursor=later')
  assert.equal(pager.children[0].href,pathname+'?q=book+club&topic=Reading&sort=help&cursor=earlier')
  form.submit({preventDefault(){}})
  assert.equal(location.url,pathname+'?q=new+search')
  if (kind==='project') return
  const input = new Element()
  input.dataset.similar=kind
  for (const value of ['book','books']) {
    input.value=value
    doc.input({target:input})
    await new Promise(resolve=>setTimeout(resolve,10))
  }
  assert.deepEqual(calls.at(-1),{kind,suggest:'books'})
  requests.pop()({rows:[row]})
  await tick()
  requests.pop()({rows:[]})
  await tick()
  assert.equal(input.afterNode.children[1].href,row.url)
  assert.equal(input.afterNode.role,'status')
  input.value=''
  doc.input({target:input})
  assert.equal(input.afterNode.children.length,0)
}
Promise.all((rehearsal ? [fixture.kind] : ['idea','problem','question','project']).map(check)).catch(error=>{console.error(error);process.exitCode=1})
