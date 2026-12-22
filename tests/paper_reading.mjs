// Run both enhancements against the same paragraph. No service or browser required.
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import vm from 'node:vm'

const read = file => readFileSync(file, 'utf8')
const words = JSON.parse(read('editor/writer.yml'))
const scripts = [
  read('shell/paper-history.js'),
  read('shell/paper-bar.js').replace('/*WRITER_WORDS*/null', JSON.stringify(words)),
  read('shell/papers.js')
]
const slug = 'open-science-civic-tech'
const place = '/en/papers/' + slug + '/'
const tick = () => new Promise(resolve => setImmediate(resolve))

class Element {
  children = []
  dataset = {}
  constructor(tag, attrs = {}) { Object.assign(this, {tag}, attrs) }
  append(...items) { this.children.push(...items) }
  prepend(item) { this.children.unshift(item) }
  appendChild(item) { this.append(item) }
  insertBefore(item, ref) { this.children.splice(this.children.indexOf(ref), 0, item) }
  replaceChildren(...items) { this.children = items }
  setAttribute(name, val) { this[name] = val }
  getAttribute(name) { return this[name] }
  querySelector() { return null }
  showModal() { this.open = true }
  close() { this.open = false }
}

for (const mode of ['anonymous', 'failed', 'reviewer', 'owner']) {
  const body = new Element('body')
  const bar = new Element('div', {'data-paper':slug})
  const status = new Element('small', {dataset:{granted:'Open to you'}, textContent:'Off for now'})
  const options = new Element('details', {querySelector:s => s === '[data-granted]' ? status : null})
  const menu = new Element('div', {parentElement:options})
  const passage = new Element('p', {textContent:'One public paragraph with several words.', id:'p-test-1'})
  const note = new Element('div', {
    previousElementSibling:passage,
    closest:s=>s==='#reading'?{dataset:{link:'Link', label:'Link to paragraph {n}'}}:null,
    matches:s => s === '.rp-note',
    querySelector:s => s === '.rp-choices' ? menu : s === '.rp-options' ? options : null
  })
  note.append(options)
  passage.nextElementSibling = note
  const document = {body, currentScript:{dataset:{history:place+'history.json'}},
    documentElement:{lang:'en'}, createElement:tag=>new Element(tag), addEventListener(){},
    getElementById:id=>id==='paper-bar'?bar:null, querySelector:()=>null,
    querySelectorAll:s=>s.startsWith('#reading p[')?[passage]:s.includes('[data-link]')?[note]:[]}
  const me = mode === 'reviewer' ? {account:'reader',proposals:{kind:'paper',slug}} :
    mode === 'owner' ? {paper_owner:true,features:{}} : null
  let lookups = 0
  async function fetch(path) {
    if (path === place+'history.json') {
      lookups++
      return {ok:true, json:async()=>({paragraphs:{'p-test-1':[[0,0]]},
        events:[{day:'2026-03-02', people:[], proposals:[], ai:true,
          summary:'First draft', edits:[['added', [['ins',passage.textContent]]]]}]})}
    }
    if (mode === 'failed') throw Error('offline')
    if (path.includes('/activity.json')) return {ok:true,json:async()=>({propose_url:'/edit/#Paper'})}
    return {ok:!!me,json:async()=>me}
  }
  const context = vm.createContext({document,window:{},location:{href:'https://paper.invalid'+place},
    fetch,URLSearchParams,URL})
  for (const i of mode === 'owner' ? [2,1,0] : [0,1,2]) {
    vm.runInContext(scripts[i],context)
    await tick()
  }
  assert.equal(lookups,0)
  assert.deepEqual(passage.children,[])
  assert.deepEqual(note.children.map(n=>n.tag),['button','a','details'])
  assert.equal(note.children[1].href,'#p-test-1')
  assert.equal(note.children[0]['aria-label'],'History of paragraph 1')
  const dialog = body.children[0]
  for (let i=0;i<2;i++) {
    await note.children[0].onclick()
    assert.ok(dialog.open)
    assert.equal(dialog.children[2].children[0].children.at(-1).href.pathname,place+'changes/1/')
    dialog.children[0].onclick()
    assert.equal(dialog.open,false)
  }
  assert.equal(lookups,1)
  if (me) {
    assert.equal(status.textContent,'Open to you')
    assert.equal(menu.children.length,1)
    const target = new URLSearchParams(menu.children[0].href.split('#')[1])
    assert.equal(target.get('anchor'),passage.id)
    if (mode === 'reviewer') assert.equal(target.get('quote'),passage.textContent)
    else assert.equal(target.get('paper'),slug)
  } else {
    assert.equal(status.textContent,'Off for now')
    assert.deepEqual(menu.children,[])
  }
}
