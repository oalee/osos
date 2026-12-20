const assert = require('node:assert/strict')
const fs = require('node:fs')
const vm = require('node:vm')
const rows = JSON.parse(fs.readFileSync(0, 'utf8'))
function element() {
  return {classList:{toggle(){}, contains(){return false}}, querySelectorAll(){return []},
    getAttribute(key){return this[key]}, addEventListener(key, fn){this[key]=fn}}
}
const ids = {}
for (const id of ['main','pj-q','pj-groups','pj-body','pj-found','pj-found-list','pj-empty']) ids[id]=element()
Object.assign(ids.main, {'data-lang':'en','data-needs':'check','data-group':'kind'})
const window = element()
const document = Object.assign(element(), {getElementById:id=>ids[id]})
const history = {replaceState(state){this.state=state}}
const fetch = async () => ({json:async()=>({rows})})
vm.runInNewContext(fs.readFileSync('shell/projects.js','utf8'), {
  window,document,history,location:{search:'',pathname:'/en/projects/view/kind-check/'},URLSearchParams,fetch,clearTimeout,setTimeout:f=>f()
})
const field = ids['pj-q']
field.value='propaganda'
field.input()
setImmediate(()=>{
  assert.equal(ids['pj-groups'].hidden,true)
  assert.ok(!ids['pj-body'].hidden)
  const result = ids['pj-found-list'].innerHTML
  assert.ok(result.includes('/en/projects/wlf-propaganda/'))
  assert.ok(result.includes('Paper under revision'))
  assert.ok(!result.includes('explaining-propaganda'))
  field.value=''
  field.input()
  assert.equal(ids['pj-groups'].hidden,false)
})
