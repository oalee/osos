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
let copy
const dialog = {
  querySelector(q) {return {'h2':heading, '[data-example]':example, 'button':{}, '[data-copy-start]':copy}[q]},
  showModal(){this.open=true}
}
const row = {dataset:{action:'source',state:'off'},querySelector:()=>example,closest:()=>dialog}
const tile = {dataset:{tile:'fix'},setAttribute(){},focus(){this.focused=true}}
const page = {
  querySelector(q){return {'#growth':{contains:()=>false},'#context':{querySelector:()=>back},'#context a':back}[q]},
  querySelectorAll(q){return {'[data-action]':[row],'[data-tile]':[tile]}[q] || []}
}
function visit(target) {
  vm.runInNewContext(fs.readFileSync('shell/contribute.js','utf8'), {
    document:{querySelector:()=>page,getElementById:id=>id==='sheet-fix'?dialog:null},
    window:{addEventListener(){}}, URL, URLSearchParams, matchMedia:()=>({addEventListener(){}}),
    location:{search:'?do='+row.dataset.action+'&on='+encodeURIComponent(target),hash:'',origin:'https://fixture.invalid'}
  })
}
visit(place)
assert.ok(dialog.open)
assert.equal(heading.back.href,place)
assert.equal(example.href,'/en/what-is-open-science/#references')
dialog.onclose()
assert.ok(tile.focused)

const pathname = place.split('#')[0]
const next = '/edit/?do=copy&paper=open-science-civic-tech&lang=en'
const copyStart = '/account/?' + new URLSearchParams({lang:'en', next})
for (const action of ['source','error','wording','check','fault']) {
  row.dataset.action = action
  for (const target of [place, pathname, pathname+'#p-3-0', '/en/other/#p-3-1', '/en/wlf-paper/#p-3-1',
    'https://other.invalid'+place, place+'&next=elsewhere']) {
    copy = {pathname, href:pathname+'#paper-bar', dataset:{copyStart, passage:'Edit this paragraph'},
      focus(){this.focused=true}}
    visit(target)
    if (target === place && action !== 'fault') {
      assert.equal(copy.textContent, copy.dataset.passage)
      assert.ok(copy.focused)
      const url = new URL(copy.href)
      assert.equal(url.origin + url.pathname, 'https://fixture.invalid/account/')
      assert.deepEqual(url.searchParams.getAll('next'), [next+'#p-lay-summary-1'])
      assert.equal(heading.back.href, place)
    } else {
      assert.equal(copy.href, pathname+'#paper-bar')
      assert.ok(!copy.focused)
    }
  }
}
row.dataset = {action:'error', state:'open'}
visit(place)
assert.equal(copy.href, pathname+'#paper-bar')
assert.ok(!copy.focused)
