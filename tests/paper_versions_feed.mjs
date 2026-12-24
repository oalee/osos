// A paper with no fixed version has no versions feed. Do not request it (it answered 404 on /en/osos-paper/).
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import vm from 'node:vm'

const script = readFileSync('shell/papers.js', 'utf8')
const tick = () => new Promise(resolve => setImmediate(resolve))

class Element {
  children = []
  dataset = {}
  classList = {remove() {}}
  constructor(tag, attrs = {}) { Object.assign(this, {tag}, attrs) }
  replaceChildren(...items) { this.children = items }
  matches() { return false }
}

async function run(activity) {
  const asked = []
  const slot = new Element('span', {dataset: {pdf: 'PDF'}})
  const hub = new Element('section', {querySelector: s => s === 'span[data-pdf]' ? slot : null})
  const nav = new Element('nav', {
    dataset: {slug: 'osos'},
    closest: s => s === '.rp-hub' ? hub : null,
    querySelector: () => null,
    querySelectorAll: () => []
  })
  const document = {addEventListener() {}, createElement: tag => new Element(tag),
    querySelectorAll: s => s === '.rp-work' ? [nav] : [], getElementById: () => null}
  async function fetch(path) {
    asked.push(path)
    if (path.endsWith('/activity.json')) {
      if (activity === null) return {ok: false}
      return {ok: true, json: async () => ({schema_version: 1, slug: 'osos', counts: {versions: {total: activity}}})}
    }
    if (path.endsWith('/versions.json')) {
      return {ok: true, json: async () => ({schema_version: 1, slug: 'osos', latest: {pdf_url: '/papers/osos/v1.pdf'}})}
    }
    throw Error('unexpected ' + path)
  }
  vm.runInContext(script, vm.createContext({document, window: {}, location: {href: 'https://x.invalid/', search: '', hash: ''},
    fetch, URLSearchParams, URL}))
  for (let i = 0; i < 5; i++) await tick()
  return {asked, slot}
}

const none = await run(0)
assert.deepEqual(none.asked, ['/api/papers/osos/activity.json'])
assert.deepEqual(none.slot.children, [])

const two = await run(2)
assert.deepEqual(two.asked, ['/api/papers/osos/activity.json', '/api/papers/osos/versions.json'])
assert.equal(two.slot.children[0].href, '/papers/osos/v1.pdf')

// Without an activity answer, keep the old behaviour: the versions feed may still exist.
const unknown = await run(null)
assert.ok(unknown.asked.includes('/api/papers/osos/versions.json'))
console.log('paper versions feed: ok')
