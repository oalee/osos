// Offline browser checks. Run node tests/nav_browser.cjs DIST [before|after OUTPUT].
const { chromium } = require('playwright')
const fs = require('node:fs')
const path = require('node:path')
const assert = require('node:assert/strict')
const [dist, phase, output] = process.argv.slice(2)
const paper = 'papers/open-science-civic-tech'
const routes = ['', 'learn', 'problems', 'problems/browse/all', 'ideas', 'ideas/i-001',
  'projects', 'papers', paper, paper + '/changes', paper + '/results', paper + '/questions',
  paper + '/versions', 'osos-paper', 'questions', 'people', 'people/ada-lovelace',
  'problems/ai-failures', 'what-is-science', 'video', 'versions', 'about', 'roadmap', 'contribute', 'dashboard', 'search']
const projects = ['projects/osos', 'projects/osos/work', 'projects/osos/plan', 'projects/osos/issues',
  'projects/open-science-civic-tech', 'projects/view/kind-all', 'print', 'questions/research/open-science']

async function serve(route) {
  const url = new URL(route.request().url())
  if (url.origin !== 'https://nav.invalid') return route.abort()
  if (url.pathname === '/api/me')
    return route.fulfill({ json: { signed_in: false, signup: 'open' } })
  const file = path.join(dist, decodeURIComponent(url.pathname), url.pathname.endsWith('/') ? 'index.html' : '')
  if (fs.existsSync(file) && fs.statSync(file).isFile()) return route.fulfill({ path: file })
  return route.fulfill({ status: 404, body: '' })
}

function checkLayout() {
  const issues = []
  const bar = document.querySelector('#osos-bar')
  const dock = document.querySelector('#ob-dock')
  const mobile = getComputedStyle(dock).display !== 'none'
  const row = mobile ? dock : bar.querySelector('.ob-doors')
  if (bar.offsetHeight > (mobile ? 56 : 70)) issues.push('bar height ' + bar.offsetHeight)
  if (bar.scrollWidth > innerWidth || row.scrollWidth > row.clientWidth + 1) issues.push('scrolling navigation')
  if (mobile && dock.offsetHeight > 62 && innerWidth >= 360) issues.push('dock height ' + dock.offsetHeight)
  if (document.querySelectorAll('#osos-bar').length !== 1 || document.querySelectorAll('#ob-dock').length !== 1)
    issues.push('duplicate navigation')
  const controls = [...row.querySelectorAll('a')].filter(a => a.offsetWidth)
  if (controls.length !== (mobile ? 6 : 5)) issues.push('missing links')
  const rects = []
  for (const a of controls) {
    const r = a.getBoundingClientRect()
    const label = document.createRange()
    label.selectNodeContents(a)
    const t = label.getBoundingClientRect()
    if (r.x < -0.5 || r.right > innerWidth + 0.5 || r.width < 43.5 || r.height < 43.5 ||
        t.x < r.x - 0.5 || t.right > r.right + 0.5 || t.top < r.top || t.bottom > r.bottom ||
        rects.some(b => b.left < r.right && b.right > r.left && b.top < r.bottom && b.bottom > r.top))
      issues.push(a.innerText + ' clipped or overlapping')
    rects.push(r)
  }
  if (!bar.querySelector('#ob-lang')?.offsetWidth || !bar.querySelector('#ob-lang').getAttribute('href')) issues.push('missing language switch')
  const currentLang = document.documentElement.lang
  const destination = bar.querySelector('#ob-lang')
  const other = currentLang === 'fa' ? 'en' : 'fa'
  if (destination?.hreflang !== other || !(destination.pathname.startsWith('/' + other + '/') ||
      (other === 'en' && destination.pathname.startsWith('/versions/')))) issues.push('wrong language target')
  if (document.querySelector('.rp-page, .projhome, main.items, main.levels')) {
    const body = getComputedStyle(document.body)
    const heading = document.querySelector('main h1')
    if (!body.fontFamily.includes('Vazirmatn') || !body.getPropertyValue('--ds-page')) issues.push('missing design tokens')
    if (heading && !getComputedStyle(heading).fontFamily.includes('DejaVu Sans')) issues.push('heading font')
    if (body.backgroundColor !== getComputedStyle(bar).backgroundColor) issues.push('inconsistent backgrounds')
  }
  return issues
}

async function run(browser) {
  const errors = []
  if (output) fs.mkdirSync(output, { recursive: true })
  for (const lang of ['en', 'fa']) {
    const page = await browser.newPage({ colorScheme: process.env.NAV_THEME || 'light', reducedMotion: 'reduce' })
    await page.route('**/*', serve)
    for (const name of routes.concat(lang === 'en' ? projects : ['projects/view/problem-all', 'projects/osos'])) {
      const url = name === 'versions' && lang === 'en' ? '/versions/' : '/' + lang + '/' + (name ? name + '/' : '')
      await page.goto('https://nav.invalid' + url, { waitUntil: 'load' })
      await page.waitForSelector('#osos-bar', { timeout: 3500 })
      await page.evaluate(() => document.fonts.ready)
      const widths = name === 'papers' ? [320, 600, 760, 761, 900, 1024, 1101, 1280, 1441] : []
      for (const width of [...widths, 360, 390, 1366]) {
        await page.setViewportSize({ width, height: width < 761 ? 844 : 850 })
        await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))))
        if (phase !== 'before') {
          const section = name.split('/')[0]
          const expected = ({ papers: 'research', projects: 'research', questions: 'research', 'osos-paper': 'research',
            'what-is-science': 'learn', video: 'learn', versions: 'about', print: 'research',
            ideas: 'problems', dashboard: 'about', roadmap: 'about' })[section] || section
          if (expected && expected !== 'search') {
            const active = page.locator(width < 761 ? '#ob-dock a[aria-current]' : '#osos-bar > .ob-contribute[aria-current], .ob-door[aria-current]')
            assert.deepEqual(await active.evaluateAll(links => links.map(a => a.dataset.door || 'contribute')), [expected], url)
          }
          const issues = await page.evaluate(checkLayout)
          if (issues.length) errors.push([url, width, ...issues])
        }
        if (output && [390, 1366].includes(width)) {
          const file = [lang, name.replaceAll('/', '-') || 'home', width, phase].join('-')
          await page.screenshot({path: path.join(output, file + '.png'), animations: 'disabled'})
        }
      }
    }
    if (phase !== 'before') {
      await page.setViewportSize({width: 360, height: 844})
      await page.goto('https://nav.invalid/' + lang + '/papers/')
      await page.click('#ob-more')
      await page.keyboard.press('Escape')
      assert.equal(await page.locator('#ob-more:focus').count(), 1)
      await page.click('#ob-lang')
      const other = lang === 'en' ? 'fa' : 'en'
      await page.waitForURL('https://nav.invalid/' + other + '/papers/')
      await page.click('#ob-dock > .ob-contribute')
      await page.waitForURL('https://nav.invalid/' + other + '/contribute/')
    }
    await page.close()
  }
  assert.deepEqual(errors, [])
}
chromium.launch({ executablePath: process.env.CHROME }).then(async browser => {
  try { await run(browser) } finally { await browser.close() }
}).catch(error => { console.error(error); process.exitCode = 1 })
