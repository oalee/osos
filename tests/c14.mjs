// Exercise the shipped dialog against the public JSON generated in test_c14.py.
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { runInNewContext } from 'node:vm'

class Element {
  constructor(tag) {
    this.tag = tag
    this.children = []
    this.dataset = {}
  }
  append(...items) { this.children.push(...items) }
  after(button) { this.button = button }
  setAttribute(name, value) { this[name] = value }
  showModal() { this.open = true }
  close() { this.open = false }
  replaceChildren(...items) { this.children = items }
  get text() { return this.textContent + this.children.map(c => c.text ?? c).join('') }
}

const script = readFileSync('shell/paper-history.js', 'utf8')
const url = '/en/papers/sample/history.json'
async function open(data, id, key) {
  const paragraph = new Element('p')
  paragraph.id = id
  paragraph.dataset.historyKey = key
  const body = new Element('body')
  const requests = []
  runInNewContext(script, {
    document: {
      currentScript: {dataset: {history: url}}, documentElement: {lang: 'en'}, body,
      createElement: tag => new Element(tag), querySelectorAll: () => [paragraph]
    },
    URL, location: {href: 'https://fixture.invalid/en/papers/sample/'},
    fetch: async path => {
      requests.push(path)
      return {ok: true, json: async () => data}
    }
  })
  assert.equal(requests.length, 0)
  const [dialog] = body.children
  const [close, , entries] = dialog.children
  await paragraph.button.onclick()
  assert.ok(dialog.open)
  close.onclick()
  assert.ok(!dialog.open)
  await paragraph.button.onclick()
  assert.deepEqual(requests, [url])
  return entries.children
}

const [move, tie, myst] = JSON.parse(readFileSync(0, 'utf8'))
const versions = await open(move, 'p-intro-4')
assert.equal(versions.length, 3)
assert.match(versions[1].text, /MovedThe blue stone lies here\./)
assert.match(versions[1].children.find(c => c.tag === 'details').text, /red.*blue/)
assert.equal(versions[1].children.at(-1).href.pathname, '/en/papers/sample/changes/2/')
assert.match(versions[2].text, /The red stone lies here\./)
const stopped = await open(tie, 'p-intro-2')
assert.equal(stopped.length, 2)
assert.match(stopped[0].text, /Later/)
assert.doesNotMatch(stopped[0].text, /Earlier|Uncertain|red|blue/)
assert.match(stopped[1].text, /trail stops here.*more than one match/)
const empty = await open(myst, '', 'paragraph-1')
assert.equal(empty.length, 1)
assert.match(empty[0].text, /trail stops here/)
