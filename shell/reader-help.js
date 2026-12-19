// Shared reader help. AI draft, not reviewed by a person.
;(function () {
  const fa = document.documentElement.lang === 'fa'

  function draftNotice() {
    const labels = document.querySelectorAll('[data-ai-draft], .hw-ai, .ab-note.ai-line, .rp-row > .rp-meta, .rp-hub > small, .notice.aidraft a')
    let seen = false // Only abbreviate subsequent notices on this page.
    for (const label of labels) {
      const full = label.textContent.trim()
      if (label.children.length || !/^(AI draft|پیش‌نویس|ترجمه)/.test(full)) continue
      if (!seen && label.matches('.aidraft a') && document.querySelector('[data-ai-draft]')) continue
      if (!seen) {
        seen = true
        continue
      }
      if (label.matches('.aidraft a')) {
        const share = full.match(/\([۰-۹0-9]+٪\)/)
        label.textContent = 'ترجمهٔ هوش مصنوعی' + (share ? ' ' + share[0] : '')
        continue
      }
      const short = fa ? 'پیش‌نویس هوش مصنوعی' : 'AI draft'
      const button = document.createElement('button')
      button.type = 'button'
      button.className = 'osos-draft'
      button.textContent = short
      button.setAttribute('aria-expanded', 'false')
      button.addEventListener('click', () => {
        const expand = button.getAttribute('aria-expanded') === 'false'
        button.textContent = expand ? full : short
        button.setAttribute('aria-expanded', String(expand))
      })
      label.replaceChildren(button)
    }
  }

  // Authors can opt in a prose container with data-glossary. Never split a link or diagram.
  function explain(root, pattern, definition) {
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT)
    let node
    while ((node = walker.nextNode())) {
      const match = pattern.exec(node.data)
      if (!match || node.parentElement.closest('a,button,abbr,nav,summary,svg,script,style,code,[hidden],[aria-hidden=true]')) continue
      const word = node.splitText(match.index)
      word.splitText(match[0].length)
      const button = document.createElement('button')
      button.type = 'button'
      button.className = 'osos-term'
      button.textContent = word.data
      button.setAttribute('aria-expanded', 'false')
      const meaning = document.createElement('span')
      meaning.hidden = true
      meaning.textContent = ' (' + definition + ')'
      button.addEventListener('click', () => {
        meaning.hidden = !meaning.hidden
        button.setAttribute('aria-expanded', String(!meaning.hidden))
      })
      word.replaceWith(button, meaning)
      return
    }
  }

  // Hook of the pages' own markup: <span class="gl" data-term="git|open-source"> wraps a first use. Turn it into the same button.
  const defs = {
    'open-source': fa ? 'همه می‌توانند کد را ببینند، تغییر دهند و با دیگران به اشتراک بگذارند' : 'anyone can read, change and share the code',
    git: fa ? 'ابزاری که تغییرات فایل‌ها را ثبت می‌کند تا بتوانید نسخه‌های قبلی را ببینید' : 'a tool that records file changes so you can see earlier versions'
  }
  function marked() {
    let found = false
    for (const span of document.querySelectorAll('span.gl[data-term]')) {
      const definition = defs[span.dataset.term]
      if (!definition) continue
      found = true
      const button = document.createElement('button')
      button.type = 'button'
      button.className = 'osos-term'
      button.textContent = span.textContent
      button.setAttribute('aria-expanded', 'false')
      const meaning = document.createElement('span')
      meaning.hidden = true
      meaning.textContent = ' (' + definition + ')'
      button.addEventListener('click', () => {
        meaning.hidden = !meaning.hidden
        button.setAttribute('aria-expanded', String(!meaning.hidden))
      })
      span.replaceWith(button, meaning)
    }
    return found
  }

  document.addEventListener('DOMContentLoaded', () => {
    draftNotice()
    if (marked()) return // The page marks its own terms; do not guess a second time.
    const root = document.querySelector('[data-glossary]') ||
      (/^\/(en|fa)\/((how-it-works|contribute)\/)?$/.test(location.pathname) && (document.querySelector('main article#reading') || document.querySelector('main')))
    if (!root) return
    explain(root, fa ? /متن[‌ ]باز/ : /\bopen[- ]source\b/i, fa
      ? 'همه می‌توانند کد را ببینند، تغییر دهند و با دیگران به اشتراک بگذارند'
      : 'anyone can read, change and share the code')
    // This file ships in the same script as the theme switch. A lookbehind
    // literal prevents older browsers from parsing the entire bar, even in English.
    let git = /\bGit\b/
    if (fa) {
      try {
        git = new RegExp(String.raw`(?<![\p{L}‌])گیت(?![\p{L}‌])|\bGit\b`, 'u')
      } catch (error) { /* Keep matching the Latin name on older engines. */ }
    }
    explain(root, git, fa
      ? 'ابزاری که تغییرات فایل‌ها را ثبت می‌کند تا بتوانید نسخه‌های قبلی را ببینید'
      : 'a tool that records file changes so you can see earlier versions')
  }, { once: true })
})()
