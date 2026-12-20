// Exercise the shared bar and Versions handlers without a server or browser profile.
const assert = require('node:assert/strict')
const fs = require('node:fs')
const vm = require('node:vm')
const {nav, script, tabs} = JSON.parse(fs.readFileSync(0, 'utf8'))
const bar = fs.readFileSync('shell/topbar.js', 'utf8')
function link(door) {
  return {
    _m: door.match, pathname: door.target,
    setAttribute(k,v) { this[k] = v },
    removeAttribute(k) { delete this[k] },
    get current() { return this['aria-current'] }
  }
}
const topDoors = nav.doors.map(link), dockDoors = nav.doors.map(link)
const contribute = link(nav.contribute), sheetContribute = link(nav.contribute)
const location = {hash:''}
const scope = {topDoors, dockDoors, contribute, sheetContribute, location, pinned:false}
vm.runInNewContext(bar.slice(bar.indexOf('  function here('), bar.indexOf('  function doorLinks(')) +
  bar.slice(bar.indexOf('  function mark('), bar.indexOf("  window.addEventListener('hashchange', mark)")), scope)
for (const path of ['/en/contribute/', '/en/contribute/tasks/']) {
  location.pathname = path
  scope.mark()
  assert.equal(contribute.current, 'page')
  assert.equal(sheetContribute.current, 'page')
  assert.equal(topDoors.filter(x => x.current).length, 0)
  assert.equal(dockDoors.find(x => x.current).pathname, '/en/about/')
  assert.equal(dockDoors.find(x => x.current).current, 'location')
}
for (const door of nav.doors) {
  location.pathname = door.target
  scope.mark()
  assert.equal(contribute.current, undefined)
  assert.equal(sheetContribute.current, undefined)
  for (const links of [topDoors, dockDoors])
    assert.deepEqual(links.filter(x => x.current === 'page').map(x => x.pathname), [door.target])
}
// Whole site is a same-page link, including from the History tab.
{
  const panels = {'tab-list':{}, 'tab-history':{}}
  const document = {getElementById: id => panels[id], querySelectorAll: () => []}
  const window = {addEventListener(key, fn) { this[key] = fn }}
  location.hash = '#history'
  vm.runInNewContext(tabs, {document, location, window})
  assert.equal(panels['tab-list'].hidden, true)
  location.hash = '#p-site'
  window.hashchange()
  assert.equal(panels['tab-list'].hidden, false)
  assert.equal(panels['tab-history'].hidden, true)
  assert.equal(location.hash, '#p-site')
}
for (const count of [0, 5, 104]) {
  const rows = Array.from({length:104}, () => ({hidden:false}))
  const toggle = {hidden:true, dataset:{a:'All', b:'Stored'}, setAttribute(k,v) {this[k]=v},
    getAttribute(k) { return this[k] }, addEventListener(name,fn) { this[name]=fn }}
  const document = {
    cookie:'',
    getElementById: id => id === 'every' ? toggle : null,
    querySelectorAll: selector => ({'#sitelist .every':rows.slice(count), '#sitelist li':rows}[selector] || [])
  }
  vm.runInNewContext(script, {document})
  if (count !== 5) {
    assert.ok(toggle.hidden && rows.every(x => !x.hidden))
    continue
  }
  for (const open of [false,true,false]) {
    assert.equal(toggle.hidden, false)
    assert.equal(toggle['aria-expanded'], String(open))
    assert.equal(toggle.textContent, open ? 'Stored' : 'All')
    assert.equal(rows.filter(r => !r.hidden).length, open ? 104 : 5)
    toggle.click()
  }
}
