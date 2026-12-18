// Keep the DOM, keyboard order and visible recommendations in sync.
for (const hub of document.querySelectorAll('.rp-hub')) {
  const chooser = hub.querySelector('select')
  const twin = hub.querySelector('[hreflang]')
  const list = hub.querySelector('ul')
  const rows = Array.from(list.children)
  const requested = new URLSearchParams(location.search).get('level')
  if (['new', 'background', 'expert'].includes(requested)) chooser.value = requested
  function update() {
    const level = chooser.value
    const rank = row => row.dataset.levels.split(' ').includes(level) ? 0 : 1
    list.replaceChildren(...rows.slice().sort((a, b) => rank(a) - rank(b)))
    twin.search = '?level=' + level
  }
  chooser.addEventListener('change', update)
  update()
  chooser.parentElement.hidden = false
}
