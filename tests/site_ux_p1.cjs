// Exercise the shipped phone link, About sheet and paragraph return path offline.
const assert = require('node:assert/strict')
const fs = require('node:fs')
const vm = require('node:vm')
const script = fs.readFileSync('shell/topbar.js', 'utf8')
const width = 375
const css = fs.readFileSync('shell/topbar.css', 'utf8')
assert.ok([...css.matchAll(/@media\s*\(max-width:\s*(\d+)px\)\s*\{([^@]*)/g)]
  .some(m => width <= +m[1] && m[2].includes('.ob-dock{display:flex') &&
    m[2].includes('.ob-dock > .ob-contribute{flex:none')))
function el(tag, attrs, children = []) {
  return {...attrs, tag, children, cloneNode() { return el(tag, attrs) },
    showModal() { this.open = true }, setAttribute(k,v) { this[k] = v }}
}
for (const NAV of JSON.parse(fs.readFileSync(0, 'utf8'))) {
  const about = el('a', {href:'/en/about/', textContent:'About'})
  const dock = {querySelector: () => about, appendChild(node) { this.link = node }}
  const bar = {appendChild(node) { this.sheet = node }}
  const HTMLDialogElement = {prototype:{showModal(){}}}
  const scope = {NAV, el, dock, bar, EXFA:false, ROOT:'/en', doorNav:{after(){}},
    HTMLDialogElement, window:{HTMLDialogElement}, location:{pathname:'/en/papers/open-science-civic-tech/'}}
  vm.runInNewContext(script.slice(script.indexOf('  var contribute, sheetContribute'),
    script.indexOf('  mark();', script.indexOf('  var contribute, sheetContribute'))), scope)
  if (NAV.pinContribute) {
    assert.equal(dock.link.href, '/en/contribute/')
    assert.equal(about.onclick, undefined)
  } else {
    about.onclick({preventDefault(){}})
    assert.ok(bar.sheet.open)
    assert.equal(bar.sheet.children[0].href, '/en/contribute/')
  }
}

// Deep linking from a closed paragraph action must preserve *both* destinations.
const place = '/en/papers/open-science-civic-tech/#p-lay-summary-1'
const example = {href:'/en/what-is-open-science/#references', hasAttribute:n => n === 'data-example', focus(){}}
const back = {cloneNode(){return {...this}}}
const heading = {after(a){this.back = a}}
const dialog = {
  querySelector(q) {return {'h2':heading, '[data-example]':example, 'button':{}}[q]},
  showModal(){this.open=true}
}
const row = {dataset:{action:'source',state:'off'},querySelector:()=>example,closest:()=>dialog}
const tile = {dataset:{tile:'fix'},setAttribute(){},focus(){this.focused=true}}
const page = {
  querySelector(q){return {'#growth':{},'#context':{querySelector:()=>back},'#context a':back}[q]},
  querySelectorAll(q){return {'[data-action]':[row],'[data-tile]':[tile]}[q] || []}
}
vm.runInNewContext(fs.readFileSync('shell/contribute.js','utf8'), {
  document:{querySelector:()=>page,getElementById:id=>id==='sheet-fix'?dialog:null},
  window:{addEventListener(){}}, URLSearchParams, matchMedia:()=>({addEventListener(){}}),
  location:{search:'?do=source&on='+encodeURIComponent(place),hash:'',origin:'https://fixture.invalid'}
})
assert.ok(dialog.open)
assert.equal(heading.back.href,place)
assert.equal(example.href,'/en/what-is-open-science/#references')
dialog.onclose()
assert.ok(tile.focused)
