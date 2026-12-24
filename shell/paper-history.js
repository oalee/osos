(() => {
  const url = document.currentScript.dataset.history
  const fa = document.documentElement.lang === 'fa'
  const tr = (en, persian) => fa && persian ? persian : en
  const history = tr('History', 'تاریخچه')
  const proposal = tr('Accepted proposal', 'پیشنهاد پذیرفته‌شدهٔ')
  const kinds = {added: 'افزوده', changed: 'ویرایش', removed: 'حذف', split: 'تقسیم', merged: 'ادغام', moved: 'جابه‌جایی'}
  function element(tag, text = '') {
    const node = document.createElement(tag)
    node.textContent = text
    return node
  }
  function trailLabel(tag, en, persian) {
    const node = element(tag, tr(en, persian))
    node.lang = fa && persian ? 'fa' : 'en'
    node.dir = 'auto'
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

  function revision(event, index, edit, trail) {
    const section = element('section')
    const people = event.people.map(name => name.replace(/^TEST /, 'Test account · '))
    if (event.ai) people.push(tr('AI', 'هوش مصنوعی'))
    if (!people.length) people.push(tr('Contributor', 'مشارکت‌کننده'))
    const labels = event.proposals.map(n => proposal + ' ' + n)
    const link = element('a', tr('See what changed', 'مشاهدهٔ تفاوت‌ها'))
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
      element('strong', fa ? kinds[kind] : kind === 'merged' ? 'Combined' : kind[0].toUpperCase() + kind.slice(1)))
    if (trail && kind !== 'added' && parts.some(([tag]) => tag)) {
      const wording = element('p', parts.filter(([tag]) => tag !== 'del').map(([, text]) => text).join(''))
      wording.lang = 'en'
      wording.dir = 'ltr'
      const compare = element('details')
      compare.append(trailLabel('summary', 'Compare with the previous wording'), diff)
      section.append(wording, compare)
    } else section.append(diff)
    section.append(link)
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
    const tools = paragraph.nextElementSibling
    if (tools?.matches('.rp-note[data-feedback]')) tools.querySelector('.rp-choices').prepend(button)
    else if (tools?.matches('.rp-note')) tools.prepend(button)
    else paragraph.after(button)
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
        const key = paragraph.dataset.historyKey || paragraph.id
        const rows = data.paragraphs[key]
        const stopped = data.stopped?.includes(key)
        if (!rows?.length && !stopped) throw Error()
        const entries = rows.map(([i, j]) => revision(data.events[i], i, j, Array.isArray(data.stopped)))
        if (stopped) {
          entries.push(trailLabel('p', 'The trail stops here because more than one match is possible.'))
        }
        body.replaceChildren(...entries)
      } catch {
        pending = null
        body.textContent = tr('History unavailable. Close and try again.', 'تاریخچه در دسترس نیست. ببندید و دوباره تلاش کنید.')
      }
    }
  }
})()
