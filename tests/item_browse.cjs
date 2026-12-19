// Exercise the real enhancement without a browser profile or network.
const assert=require('node:assert/strict')
const vm=require('node:vm')
const fs=require('node:fs')
const code=fs.readFileSync(__dirname+'/../shell/item-browse.js','utf8')
const pause=ms=>new Promise(resolve=>setTimeout(resolve,ms))
class Element {
  children=[]
  listeners={}
  attributes={}
  dataset={}
  append(...els){ this.children.push(...els) }
  replaceChildren(...els){ this.children=els }
  get childElementCount(){ return this.children.length }
  addEventListener(name,fn){ this.listeners[name]=fn }
  setAttribute(name,value){ this.attributes[name]=value }
  removeAttribute(name){ delete this.attributes[name] }
  scrollIntoView(){}
  click(){ this.clicked=true }
  querySelectorAll(){ return this.children }
  querySelector(){ return this.children[0] }
}
async function run(lang,service) {
  const box=new Element(), input=new Element(), form=new Element(), area=new Element()
  const elements={'.items .finder':form,'[data-save-area],[data-save-item]':area}
  const keys=new Map()
  area.dataset={saveArea:'/'+lang+'/ideas/browse/area/science/',label:'Open science'}
  const document={documentElement:{lang},querySelector:k=>elements[k],createElement:()=>new Element(),
    addEventListener(){}}
  form.elements={q:input}
  form.action='/'+lang+'/ideas/'
  form.querySelector=()=>box
  form.hasAttribute=()=>service
  form.suggest=async text=>['one','two'].map(title=>({title,category:text,url:form.action+title+'/'}))
  vm.runInNewContext(code,{document,window:{addEventListener(){}},AbortController,clearTimeout,setTimeout,
    localStorage:{getItem:key=>keys.get(key),setItem:(k,v)=>keys.set(k,v)},
    fetch:async (url,options)=>{
      assert.equal(options.credentials,'omit')
      assert.equal(decodeURIComponent(url),form.action+'?suggest='+input.value)
      return {json:()=>form.suggest(input.value)}
    }})
  area.onclick()
  assert.equal(area.attributes['aria-pressed'],'true')
  area.onclick()
  assert.equal(area.attributes['aria-pressed'],'false')
  input.value=lang==='fa'?'آموزش':'learn'
  input.listeners.input()
  await pause(190)
  assert.equal(box.childElementCount,2)
  assert.equal(input.attributes['aria-expanded'],'true')
  const press=key=>input.listeners.keydown({key,preventDefault(){}})
  press('ArrowUp')
  assert.equal(input.attributes['aria-activedescendant'],'hint-1')
  press('ArrowDown')
  assert.equal(input.attributes['aria-activedescendant'],'hint-0')
  press('Enter')
  assert.ok(box.children[0].clicked)
  press('Escape')
  assert.ok(box.hidden)
  assert.equal(input.attributes['aria-expanded'],'false')
  input.listeners.input()
  input.value=''
  input.listeners.input()
  await pause(185)
  assert.ok(box.hidden)
}
Promise.all([run('en',false),run('fa',false),run('en',true),run('fa',true)]).catch(e=>{
  console.error(e);process.exitCode=1
})
