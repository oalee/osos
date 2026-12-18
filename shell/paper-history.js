(() => {
  const url = document.currentScript.dataset.history
  const fa = document.documentElement.lang === 'fa'
  const tr = (en, persian) => fa ? persian : en
  const history = tr('History', 'تاریخچه')
  const proposal = tr('Accepted proposal', 'پیشنهاد پذیرفته‌شدهٔ')
  const kinds = {added: 'افزوده', changed: 'ویرایش', removed: 'حذف', split: 'تقسیم', merged: 'ادغام', moved: 'جابه‌جایی'}
  function element(tag, text = '') {
    const node = document.createElement(tag)
    node.textContent = text
    return node
  }
  const dialog = element('dialog')
  dialog.className = 'ph-diff'
  dialog.setAttribute('aria-labelledby', 'ph-title')
  const close = element('button', tr('Close', 'بستن'))
  close.onclick = () => dialog.close()
  const title = element('h2')
  title.id = 'ph-title'
  const body = element('div')
  body.setAttribute('aria-live', 'polite')
  dialog.append(close, title, body)
  document.body.append(dialog)

  function revision(event, index, edit) {
    const section = element('section')
    const people = [...event.people]
    if (event.ai) people.push(tr('AI', 'هوش مصنوعی'))
    if (!people.length) people.push(tr('Contributor', 'مشارکت‌کننده'))
    const labels = event.proposals.map(n => proposal + ' ' + n)
    const link = element('a', tr('View diff', 'مشاهدهٔ تفاوت‌ها'))
    link.href = new URL('changes/' + (index + 1) + '/', location.href)
    const summary = element('p', event.summary)
    summary.dir = 'auto'
    summary.lang = 'en'
    const [kind, parts] = event.edits[edit]
    const diff = element('p')
    diff.lang = 'en'
    diff.dir = 'ltr'
    for (const [tag, text] of parts) {
      if (tag === 'ins' || tag === 'del') {
        const cue = element('span', tag === 'ins' ? tr('Added ', 'افزوده ') : tr('Removed ', 'حذف '))
        cue.lang = document.documentElement.lang
        cue.className = 'ph-hidden'
        diff.append(cue, element(tag, text))
      } else diff.append(text)
    }
    section.append(element('h3', [event.day, ...people, ...labels].join(' · ')), summary,
      element('strong', fa ? kinds[kind] : kind[0].toUpperCase() + kind.slice(1)), diff, link)
    return section
  }

  let pending
  for (const [index, paragraph] of document.querySelectorAll('#reading p[id], .ph-reading p[id], p[data-history-key]').entries()) {
    const button = element('button', history)
    button.lang = document.documentElement.lang
    button.className = 'ph-open'
    const label = history + tr(' of paragraph ', ' بند ') + (index + 1)
    button.setAttribute('aria-label', label)
    button.setAttribute('aria-haspopup', 'dialog')
    paragraph.after(button)
    button.onclick = async () => {
      title.textContent = label
      body.textContent = tr('Loading…', 'در حال بارگیری…')
      dialog.showModal()
      dialog.scrollTop = 0
      try {
        pending ??= fetch(url).then(response => {
          if (!response.ok) throw Error()
          return response.json()
        })
        const data = await pending
        const rows = data.paragraphs[paragraph.dataset.historyKey || paragraph.id]
        if (!rows?.length) throw Error()
        body.replaceChildren(...rows.map(([i, j]) => revision(data.events[i], i, j)))
      } catch {
        pending = null
        body.textContent = tr('History unavailable. Close and try again.', 'تاریخچه در دسترس نیست. ببندید و دوباره تلاش کنید.')
      }
    }
  }
})()
