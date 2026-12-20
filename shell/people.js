/* Enhance the public timeline in place. Its links and complete chronology work without JS. */
(function () {
  'use strict'
  const science = document.getElementById('science')
  const search = science.querySelector('.psearch input')
  const status = science.querySelector('.prange')
  const pager = science.querySelector('.item-pages')
  const chips = Array.from(science.querySelectorAll('.pchips a'))
  const number = new Intl.NumberFormat(document.documentElement.lang).format
  const size = 20
  const fold = text => text.normalize('NFKC').toLowerCase().replace(/\s+/g, ' ').trim()
  const rows = []
  let heading, gap, start = 0

  for (const node of Array.from(science.querySelector('.plist').children)) {
    if (node.classList.contains('pperiod')) heading = node
    else if (node.classList.contains('pgap')) gap = node
    else {
      const parts = Array.from(node.querySelectorAll('summary span, p'), part => part.textContent)
      rows.push({node, heading, gap, text: fold(parts.join(' '))})
      gap = null
    }
  }

  function show() {
    const terms = fold(search.value).split(' ')
    const current = chips.find(a => a.hash === location.hash) || chips[0]
    for (const chip of chips) {
      if (chip === current) chip.setAttribute('aria-current', 'true')
      else chip.removeAttribute('aria-current')
    }
    const matches = rows.filter(row =>
      (current === chips[0] || '#' + row.heading.id === current.hash) &&
      terms.every(term => row.text.includes(term)))
    for (const row of rows) {
      row.node.hidden = row.heading.hidden = true
      if (row.gap) row.gap.hidden = true
    }
    const end = Math.min(start + size, matches.length)
    for (let i = start; i < end; i++) {
      const row = matches[i]
      row.node.hidden = row.heading.hidden = false
      if (row.gap && i > start && !search.value) row.gap.hidden = false
    }
    status.textContent = matches.length ? status.dataset.range
      .replace('{a}', number(start + 1)).replace('{b}', number(end)).replace('{n}', number(matches.length))
      : status.dataset.empty
    pager.hidden = matches.length <= size
    pager.firstElementChild.disabled = start === 0
    pager.lastElementChild.disabled = end === matches.length
  }

  function jump() {
    const targetSection = document.getElementById(location.hash.slice(1))
    const section = science.contains(targetSection) ? '#science' : '#members'
    for (const link of document.querySelectorAll('.people-sections a')) {
      if (link.hash === section) link.setAttribute('aria-current', 'location')
      else link.removeAttribute('aria-current')
    }
    start = 0
    show()
    const target = document.getElementById(location.hash.slice(1))
    if (target && target.classList.contains('pperiod')) {
      (target.hidden ? status : target).scrollIntoView()
    }
  }

  pager.onclick = event => {
    if (event.target.tagName !== 'BUTTON') return
    start += event.target === pager.firstElementChild ? -size : size
    show()
    status.focus()
    status.scrollIntoView()
  }
  search.oninput = () => { start = 0; show() }
  window.addEventListener('hashchange', jump)
  jump()
  science.querySelector('.psearch').hidden = false
  chips[0].parentNode.hidden = false
})()
