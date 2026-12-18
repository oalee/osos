// The private inbox accepts remarks. Keep questions separate by part.
for (const form of document.querySelectorAll('form[data-question]')) {
  const fa = document.documentElement.lang === 'fa'
  const field = form.querySelector('textarea')
  const button = form.querySelector('button')
  const status = form.querySelector('[role=status]')
  form.addEventListener('submit', async event => {
    event.preventDefault()
    if (button.disabled) return
    button.disabled = true
    try {
      const response = await fetch('/say', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({project: form.dataset.question, part: 'questions',
          kind: 'remark', text: field.value.trim()})
      })
      if (!response.ok || !(await response.json()).ok) throw Error()
      field.value = ''
      status.textContent = fa ? 'پرسشتان دریافت شد.' : 'Question received.'
    } catch {
      status.textContent = fa ? 'ارسال نشد. دوباره تلاش کنید.' : 'Could not send. Please try again.'
    } finally {
      button.disabled = false
    }
  })
  form.hidden = false
}
