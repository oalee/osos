"""Offline Playwright tests. Python, PyYAML and a cached Playwright Chromium are sufficient.

Run python3 -B tests/pw_items.py. Requests stay in the fixture route handler.
"""
import json
from pathlib import Path
import tempfile
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright, expect
from test_items_index import items, generate, ROOT
from item_service import navigation


def fixture(dist):
    rows = []
    for kind,n in [('problem',7),('idea',10000),('question',13)]:
        group = list(generate(n,kind))
        if kind!='problem':
            group[-1].update(state='done',title='A unique closed title',title_fa='یک پاسخ یکتا')
        rows.extend(group)
    items.build(dist,rows,preview=True)
    for path,files in {'/assets/osos-topbar.css':['topbar.css','look.css'],
                       '/assets/osos-topbar.js':['topbar.js','reader-help.js'],
                       '/en/_app/shell.css':['shell.css']}.items():
        items.write(dist,path,'\n'.join((ROOT/'shell'/f).read_text() for f in files))
    for lang in ('en','fa'):
        for r in rows:
            if r['kind']=='idea':
                items.write(dist,items.href(r,lang),items.document(lang,'Detail',
                    f'<nav class="item-back"><a href="/{lang}/ideas/">Back</a></nav>'))


def run(browser,dist,lang,width):
    ctx = browser.new_context(viewport=dict(width=width,height=812),is_mobile=width==375,
                              has_touch=width==375,service_workers='block',color_scheme='light')
    ctx.add_init_script('window.OSOS_NAV='+json.dumps(navigation(lang)))
    ctx.set_default_timeout(5000)
    p = ctx.new_page()
    errors = []
    p.on('pageerror',lambda error: errors.append(str(error)))
    def route(req):
        url = urlsplit(req.request.url)
        assert req.request.method=='GET' and url.netloc=='items.invalid'
        if url.path=='/api/me':
            return req.fulfill(json={'signed_in':False,'signup':'open'})
        path = dist/url.path.lstrip('/')
        if path.is_dir():
            path /= 'index.html'
        if path.is_file() and dist in path.resolve().parents:
            req.fulfill(path=path)
        else:
            req.fulfill(status=404)
    ctx.route('**/*',route)
    base = f'https://items.invalid/{lang}/'
    for name in ('ideas','questions','problems'):
        p.goto(base+name+'/',wait_until='networkidle')
        assert p.evaluate('document.documentElement.scrollWidth <= innerWidth')
        assert p.evaluate("""() => [...document.querySelectorAll('.item-row')].every(row=>{
          const h=row.querySelector('h2')
          const a=h.querySelector('a')
          return (h.clientHeight>44 || row.offsetHeight<=(innerWidth<=375?130:100))
            && a.scrollWidth<=a.clientWidth && getComputedStyle(a).textOverflow!=='ellipsis'
        })""")
        assert p.evaluate("""() => [...document.querySelectorAll('main :is(a,button,summary,select,input)')]
          .filter(a=>a.offsetWidth).every(a=>a.offsetHeight>=44 && a.offsetWidth>=44)""")
        draft = 'پیش‌نویس هوش مصنوعی' if lang=='fa' else 'AI draft'
        assert p.inner_text('main').count(draft)==1 and draft not in p.inner_text('.item-list')
        expect(p.locator('.finder')).to_be_visible()
        expect(p.locator('#options select[name=sort]')).to_be_in_viewport()
        if lang=='en':
            expect(p.locator('.quick-topics a:visible')).to_have_count(2 if width==375 else 4)
            expect(p.locator('.item-row h2').first).to_be_in_viewport(ratio=1)
            if name=='ideas':
                expect(p.locator('.item-jump a')).to_be_in_viewport()
            colors = []
            for theme in ('light','dark'):
                expect(p.locator('html')).to_have_attribute('data-theme',theme)
                palette = p.evaluate("""() => {
                    const css=s=>getComputedStyle(document.querySelector(s))
                    return ['body','#osos-bar','.item-list','.finder input','.finder button']
                      .map(s=>css(s).backgroundColor).concat(css('.quick-topics a').color)
                }""")
                assert palette[0]==palette[1] and palette[2]==palette[3] and palette[4]==palette[5],palette
                colors.append(palette)
                p.click('#ob-theme')
            assert all(a!=b for a,b in zip(*colors))
        assert p.evaluate("getComputedStyle(document.querySelector('h1')).fontSize") == ('28px' if width==375 else '44px')
        if name=='problems':
            expect(p.locator('.item-pages')).to_have_count(0)
            if lang=='en':
                p.select_option('#options select','discussed')
                expect(p.locator('[role=status]')).to_contain_text('No public replies')
                p.select_option('#options select','help')
                expect(p.locator('.item-row').last).to_contain_text('Needs review')
            q = p.locator('.finder input')
            q.fill('يادگيري' if lang=='fa' else 'Learning')
            expect(p.locator('#item-hints')).to_be_visible()
            q.press('ArrowDown')
            expect(q).to_have_attribute('aria-activedescendant','hint-0')
            q.press('Escape')
            expect(p.locator('#item-hints')).to_be_hidden()
            continue
        if width==375:
            p.click('#filter')
            p.click('dialog #options > details:first-of-type > summary')
            p.check('dialog [name=area][value=science]')
            p.click('#apply')
            expect(p.locator('#chips button')).to_have_count(1)
            p.click('#chips button')
        p.fill('[name=q]','يك پاسخ يكتا' if lang=='fa' else 'unique closed')
        p.locator('[name=q]').press('Enter')
        p.locator('.item-total a[href*="tab=closed"]').click()
        expect(p.locator('.item-row')).to_have_count(1)
    url = base+'ideas/?area=science&needs=sources&sort=new&page=4'
    p.goto(url)
    third = p.locator('#row-2 h2 a')
    def restored():
        expect(p.locator('.item-pages [aria-current]')).to_have_text('۴' if lang=='fa' else '4')
        expect(third).to_have_text(title)
    p.wait_for_selector('.item-pages [aria-current][href*="page=4"]')
    title = third.inner_text()
    p.reload()
    restored()
    third.click()
    p.go_back()
    restored()
    expect(third).to_be_in_viewport()
    third.click()
    p.click('.item-back a')
    restored()
    expect(third).to_be_in_viewport()
    p.click('.item-map')
    expect(p.locator('.map')).to_be_visible()
    assert 'needs=sources' in p.url
    if width==375:
        session = ctx.new_cdp_session(p)
        session.send('Emulation.setCPUThrottlingRate',{'rate':4})
        # Test the same module as the browser UI, excluding download, parse and painting.
        p.add_script_tag(content='window.module={exports:{}};'+(ROOT/'shell/items.js').read_text())
        ms = p.evaluate("""async () => {
          const get=url=>fetch(url).then(r=>r.json())
          const {select,prepare}=module.exports
          const rows=prepare(await get('/api/items/idea.json'),await get('/api/items/idea-summaries.json'),await get('labels.json'))
          const q=new URLSearchParams('area=science&needs=sources&sort=linked')
          const times=[]
          for(let i=0;i<9;i++){
            const start=performance.now()
            select(rows,q)
            times.push(performance.now()-start)
          }
          return times.sort((a,b)=>a-b)[4]
        }""")
        print(lang,'4x throttle, 10000 rows, median ms',ms)
        assert ms<100
    p.goto(base+'problems/raise/')
    p.fill('#raise-title','Learning together 5')
    expect(p.locator('#matches a').first).to_have_attribute('href',f'/{lang}/problems/problem-5/')
    assert not errors,errors
    ctx.close()


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        browser = pw.chromium.launch()
        fixture(Path(tmp))
        for lang in ('en','fa'):
            for width in (375,1366):
                run(browser,Path(tmp),lang,width)
        browser.close()
