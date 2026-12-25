// Exercise the production fragment and Back handlers with a small offline DOM.
const assert=require('node:assert/strict')
const fs=require('node:fs')
const vm=require('node:vm')
const source=fs.readFileSync(__dirname+'/../shell/results.js','utf8')
function element() {
  return {
    children:[],dataset:{},
    setAttribute(k,v) { this[k]=v },
    replaceChildren(...items) { this.children=items },
    append(...items) { this.children.push(...items) }
  }
}
async function run(lang) {
  const elements=Object.fromEntries(['#all-query','#search-start','#all-results','.item-tabs','.item-pages','#search-total']
    .map(selector=>[selector,element()]))
  const results=elements['#all-results']
  const rows=[]
  for (const kind of ['ideas','questions']) {
    const group=Array.from({length:105},(_,i)=>{
      const url='/'+lang+'/'+kind+'/'+i+'/'
      rows.push({row:{url}})
      return {url, querySelector:()=>({getAttribute:()=>url})}
    })
    results.append({dataset:{kind},querySelector:()=>({textContent:kind}),querySelectorAll:()=>group})
  }
  const document={
    documentElement:{lang}, createElement:element,
    querySelector:selector=>elements[selector.split(' ').pop()]
  }
  const location=new URL('https://fixture.invalid/'+lang+'/search/#q=example')
  const history={replaceState(_,title,hash){location.hash=hash}}
  const events={}
  const window={addEventListener:(name,fn)=>events[name]=fn,
    ososResults:{loadIndex:async()=>rows,matches:items=>items}}
  vm.runInNewContext(source,{document,window,history,location,URLSearchParams})
  await new Promise(resolve=>setImmediate(resolve))
  const go=hash=>{ location.hash=hash; events.hashchange() }
  const next=()=>elements['.item-pages'].children.at(-1).href
  const input=elements['#all-query']
  input.value='كي می شود & #?'
  input.oninput()
  go(elements['.item-tabs'].children[2].href)
  go(next())
  const back=location.hash
  go(next())
  assert.equal(results.children[0].children.length,5)
  go(back)
  assert.equal(results.children[0].children.length,50)
  assert.equal(results.children[0].children[0].url,'/'+lang+'/questions/50/')
  assert.equal(input.value,'كي می شود & #?')
  assert.equal(elements['#search-start'].hidden,true)
  input.value='  '
  input.oninput()
  assert.equal(elements['#search-start'].hidden,false)
  assert.equal(results.children.length,0)
  assert.equal(elements['.item-tabs'].children.length,0)
  assert.equal(elements['.item-pages'].children.length,0)
  assert.equal(location.search,'')
  assert.equal(location.href.split('#')[0],'https://fixture.invalid/'+lang+'/search/')
}
Promise.all(['en','fa'].map(run)).catch(e=>{console.error(e);process.exitCode=1})

const itemSource=fs.readFileSync(__dirname+'/../shell/items.js','utf8')
async function itemActions(lang) {
  const follow=element()
  follow.dataset={follow:'/en/ideas/sun/',version:'now'}
  follow.parentElement={querySelector:()=>null}
  const nodes={'[data-follow]':follow}
  const document={
    documentElement:{lang},createElement:element,querySelector:key=>nodes[key]
  }
  const store={}
  const localStorage=new Proxy(store,{
    get:(obj,key)=>({
      setItem:(k,v)=>{obj[k]=v},removeItem:k=>{delete obj[k]},getItem:k=>obj[k]??null
    }[key]||obj[key])
  })
  const context={document,localStorage,URLSearchParams}
  vm.runInNewContext(itemSource,context)
  follow.onclick()
  assert.deepEqual(store,{'osos.follow./en/ideas/sun/':'now'})
  follow.onclick()
  assert.deepEqual(store,{})
  delete nodes['[data-follow]']
  const root=process.argv[2]
  for (const kind of ['question','idea','problem']) {
    const input=nodes['#raise-title']={dataset:{kind},value:lang==='fa'?'يادگيري گروهي ۳':'Learning together 3'}
    nodes['#matches']={hidden:true}
    const list=nodes['#matches ol']=element()
    context.fetch=async url=>({ok:true,json:async()=>JSON.parse(fs.readFileSync(root+url,'utf8'))})
    vm.runInNewContext(itemSource,context)
    await input.oninput()
    assert.equal(nodes['#matches'].hidden,false)
    assert.equal(list.children.length,5)
    assert.equal(list.children[0].children[1].children[0].children[0].href,'/'+lang+'/'+kind+'s/'+kind+'-3/')
  }
}
Promise.all(['en','fa'].map(itemActions)).catch(e=>{console.error(e);process.exitCode=1})
