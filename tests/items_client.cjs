// Run with Node and the output of the offline 5000-row build.
const assert = require('node:assert/strict')
const fs = require('node:fs')
const vm = require('node:vm')
const root = process.argv[2]
const data = JSON.parse(fs.readFileSync(root+'/api/items.json'))
const script = fs.readFileSync(root+'/en/_app/items.js','utf8')
function element() {
  return {
    children: [],
    append(...nodes) { this.children.push(...nodes) },
    replaceChildren(...nodes) { this.children = nodes },
    set href(url) { this.url = new URL(url,'https://fixture.invalid/').href },
    get href() { return this.url }
  }
}

async function check(lang) {
  const html = fs.readFileSync(root+'/'+lang+'/ideas/index.html','utf8')
  const labels = html.match(/id="item-labels">(.*?)<\/script>/)[1]
  const selects = [...html.matchAll(/<select name="(.*?)">(.*?)<\/select>/g)].map(([,name,body])=>({
    name, value:name==='sort'?'recent':'',
    options:[...body.matchAll(/<option value="(.*?)">(.*?)<\/option>/g)].map(([,value,text])=>({value,text}))
  }))
  const elements = [...selects,{name:'q',value:''}]
  for (const el of elements) elements[el.name]=el
  const form = {elements, hidden:true,querySelectorAll:()=>selects,addEventListener(k,fn){this[k]=fn}}
  const list = element()
  list.querySelectorAll = () => list.children.map(li=>li.children[0].children[0])
  const nav = element()
  const selectors = {'.item-list':list,'.item-filter':form,'.item-pages':nav,'.item-total':element()}
  const document = {documentElement:{lang},querySelector:k=>selectors[k],createElement:element,
    getElementById:()=>({textContent:labels})}
  let location = new URL('https://fixture.invalid/'+lang+'/ideas/?sort=linked&page=2')
  const context = {location,document,URL,URLSearchParams,fetch:async()=>({json:async()=>data}),
    history:{replaceState(a,b,path){location.href=new URL(path,location).href}},
    FormData:class {constructor(f){return f.elements.map(e=>[e.name,e.value])}}}
  vm.runInNewContext(script,context)
  await new Promise(resolve=>setImmediate(resolve))
  assert.equal(form.hidden,false)
  assert.equal(list.start,51)
  assert.equal(list.children.length,50)
  assert.equal(nav.children.length,2)
  assert.equal(data.find(r=>list.querySelectorAll()[0].href.includes(r.url.slice(3))).counts.linked,28)
  elements.q.value='Learning together 4998'
  elements.status.value='open'
  form.input({preventDefault(){}})
  assert.equal(list.start,1)
  assert.equal(list.children.length,1)
  assert.match(location.search,/status=open/)
  assert.match(location.search,/q=Learning\+together\+4998/)
  const back=element()
  selectors['.item-back a']=back
  vm.runInNewContext(script,{...context,location:new URL(list.querySelectorAll()[0].href)})
  assert.equal(back.href,location.href)
  elements.q.value='missing'
  form.input({preventDefault(){}})
  assert.equal(list.children.length,0)
  assert.equal(nav.children.length,0)
}
Promise.all(['en','fa'].map(check)).catch(e=>{console.error(e);process.exitCode=1})
