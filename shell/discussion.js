// Only the public projection is loaded. A refused or unavailable route leaves the closed line intact.
(async () => {
  const box = document.querySelector('[data-item-discussion]')
  if (!box) return
  const item = box.dataset.itemDiscussion
  const lang = document.documentElement.lang === 'fa' ? 'fa' : 'en'
  const t = (en, fa) => lang === 'fa' ? fa : en
  const endpoint = '/say?discussion'
  try {
    const response = await fetch(endpoint + '&' + new URLSearchParams({item, lang}), {credentials: 'omit'})
    if (!response.ok) return
    const {html} = await response.json()
    if (typeof html !== 'string') return
    // Same-origin fragment rendered and escaped by say.discussion.render.
    box.innerHTML = html
  } catch {
    return
  }
  box.addEventListener('submit', async event => {
    event.preventDefault()
    const form = event.target
    const button = form.querySelector('button')
    const status = form.querySelector('[role=status]')
    if (button.disabled) return
    button.disabled = true
    const data = Object.fromEntries(new FormData(form))
    try {
      const result = await fetch(endpoint, {
        method: 'POST', credentials: 'omit',
        headers: {'Content-Type': 'application/json', 'X-OSOS-Discussion': '1'},
        body: JSON.stringify({...data, item})
      })
      if (result.status !== 202) throw new Error()
      form.reset()
      status.textContent = t('Sent for review. It will appear only after approval.',
        'برای بازبینی فرستاده شد. تنها پس از تأیید نمایش داده می‌شود.')
    } catch {
      status.textContent = t('Could not send. Leave out links and private details, then try again.',
        'ارسال نشد. پیوندها و اطلاعات خصوصی را حذف کنید و دوباره تلاش کنید.')
    } finally {
      button.disabled = false
    }
  })
})()
