// English static search. Keep this module and all index reads off the page-load path.
// A classic script can also run from a downloaded static release.
{
const local = location.protocol === 'file:'
const cache = new Map()
const tokens = text => text.toLowerCase().normalize('NFKD').replace(/\p{M}/gu, '')
  .match(/[\p{L}\p{N}]+/gu) || []

async function get(name) {
  if (!cache.has(name)) {
    const request = new Promise((resolve,reject) => {
      if (!/^(?:index|r?[0-9]+)$/.test(name)) throw Error('Invalid search shard')
      const script = document.createElement('script')
      script.src = (local ? 'data/' : '/en/search/data/') + name + '.js'
      script.onload = script.onerror = () => {
        script.remove()
        if (script.payload === undefined) reject(Error('Missing search shard'))
        else resolve(script.payload)
      }
      document.head.append(script)
    }).catch(error => { cache.delete(name); throw error })
    if (cache.size >= 48) cache.delete(cache.keys().next().value)
    cache.set(name, request)
  }
  return cache.get(name)
}

// Walk only the dictionary pages overlapping this word or final-word prefix.
async function lookup(index, word, prefix, visit) {
  async function walk(id, depth) {
    const entries = await get(id)
    for (let i = 0; i < entries.length; i++) {
      const [key, value] = entries[i]
      if (key > word && !(prefix && key.startsWith(word))) break
      if (depth) {
        if (entries[i+1] && entries[i+1][0] <= word) continue
        await walk(value, depth-1)
      } else if (key === word || (prefix && key.startsWith(word))) {
        const data = atob(typeof value === 'string' ? value : (await Promise.all(value.map(get))).join(''))
        let address = 0, delta = 0, scale = 1
        for (let j = 0; j < data.length; j++) {
          const byte = data.charCodeAt(j)
          delta += (byte & 127) * scale
          if (byte & 128) { scale *= 128; continue }
          address += Math.floor(delta / 2)
          visit(address, delta & 1)
          delta = 0
          scale = 1
        }
      }
    }
  }
  await walk(index.root, index.depth)
}

async function search(query) {
  const index = await get('index')
  const {kinds, labels, capacity, slots} = index
  const words = tokens(query.slice(0,120))
  const groups = []
  let total = 0
  if (words.length) {
    // At most one entry per destination, even if several completions match.
    // Addresses encode the display block, slot and kind. Never fetch rows
    // just to intersect terms, count groups or jump to the last page.
    const seen = new Uint8Array(capacity)
    const scores = new Uint8Array(capacity)
    const matches = new Uint32Array(capacity)
    let length = 0
    for (let i = 0; i < words.length; i++) {
      const word = words[i]
      await lookup(index, word, i === words.length-1 && word.length >= 3, (address, title) => {
        const pos = Math.floor(address/kinds.length)
        if (seen[pos] === i) {
          seen[pos]++
          if (!i) matches[length++] = address
          if (scores[pos] === i) scores[pos] += title
        } else if (seen[pos] === i+1 && title && scores[pos] === i) {
          // A title completion can follow a body-only one.
          scores[pos]++
        }
      })
      if (!length) break
    }
    await lookup(index, '=' + words.join(' '), false, address => {
      scores[Math.floor(address/kinds.length)] = words.length + 1
    })
    const buckets = kinds.map(() => [[], [], []])
    for (const address of matches.subarray(0,length)) {
      const pos = Math.floor(address/kinds.length)
      if (seen[pos] !== words.length) continue
      const rank = scores[pos] > words.length ? 0 : scores[pos] === words.length ? 1 : 2
      buckets[address % kinds.length][rank].push(pos)
      total++
    }
    buckets.forEach((levels, i) => {
      const rank = levels.findIndex(bucket => bucket.length)
      if (rank !== -1) groups.push({kind:kinds[i], rank, ids:levels[0].concat(levels[1], levels[2])})
    })
    groups.sort((a,b) => a.rank-b.rank)
  }
  async function rows(ids) {
    return Promise.all(ids.map(async pos => {
      const block = await get('r' + Math.floor(pos/slots))
      const row = block[pos % slots]
      if (!Array.isArray(row.text)) return row
      return {...row, text:(await Promise.all(row.text.map(get))).join('')}
    }))
  }
  return {groups, labels, total, words, rows}
}

function address(query, kind='', page=1) {
  const params = new URLSearchParams({q:query})
  if (kind) params.set('kind',kind)
  if (page > 1) params.set('page',page)
  return (local ? 'index.html?' : '/en/search/?') + params
}

function node(tag, value='', cls='') {
  const item = document.createElement(tag)
  item.className = cls
  item.textContent = value
  return item
}

// Match on folded words but highlight the original text. Neither query nor
// published text passes through HTML parsing.
function highlight(target, text, words, limit=Infinity) {
  const hits = []
  for (const match of text.matchAll(/[\p{L}\p{N}][\p{L}\p{N}\p{M}]*/gu)) {
    const term = tokens(match[0])[0]
    if (words.some((word,i) => term === word ||
        (i === words.length-1 && word.length >= 3 && term?.startsWith(word)))) {
      hits.push([match.index, match.index + match[0].length])
      if (match.index > hits[0][0]+limit) break
    }
  }
  let start = Math.max(0,(hits[0]?.[0] || 0)-Math.floor(limit/3))
  if (start) {
    const space = text.indexOf(' ',start)
    if (space !== -1 && space < hits[0][0]) start = space+1
  }
  const end = start+limit
  let at = start
  if (start) target.append('…')
  for (const [left,right] of hits) {
    if (left >= end) break
    target.append(text.slice(at,left), node('mark',text.slice(left,right)))
    at = right
  }
  target.append(text.slice(at,end))
  if (text.length > end) target.append('…')
  return hits.length
}

function hit(row, words, preview=false) {
  const link = node('a')
  link.href = local ? '../..' + row.url.replace(/\/(?=#|$)/, '/index.html') : row.url
  const title = node('bdi')
  const snippet = node('span','','ob-s')
  snippet.dir = 'auto'
  const matched = highlight(title,row.title,words)
  if (!highlight(snippet,row.text,words,preview ? 110 : 220) && !matched && row.aliases) {
    snippet.replaceChildren()
    highlight(snippet,row.aliases,words,110)
  }
  const heading = node('span','','ob-t')
  heading.append(title)
  link.append(heading,snippet)
  if (row.label) link.append(node('span',row.label,'ob-w'))
  return link
}

async function preview(query) {
  const {groups, total, labels, words, rows} = await search(query)
  const list = document.createDocumentFragment()
  if (!total) {
    list.append(node('li',labels.empty,'ob-head'))
    return list
  }
  const more = node('a',labels.more+' ('+total+')','ob-all')
  more.href = address(query)
  const first = node('li')
  first.append(more)
  list.append(first)
  let count = 0
  const shown = groups.slice(0,6)
  const size = Math.min(3, Math.floor(12/shown.length))
  const entries = await rows(shown.flatMap(g => g.ids.slice(0,size)))
  for (const group of shown) {
    list.append(node('li',labels[group.kind]+' ('+group.ids.length+')','ob-head'))
    for (let i=0; i<Math.min(size,group.ids.length); i++) {
      const li = node('li')
      const a = hit(entries[count++],words,true)
      if (count === 1) a.className = 'ob-first'
      li.append(a)
      list.append(li)
    }
  }
  return list
}

window.ososSearch = {address, hit, preview, search}
}
