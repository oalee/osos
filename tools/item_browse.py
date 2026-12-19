"""Small, shared HTML pieces for item snapshots and the optional query reader."""
from collections import Counter
from html import escape as esc

import items_index as items


def words(lang):
    return lambda word: esc(items.label(lang,word))


def heading(lang,name,totals):
    tr = words(lang)
    links = []
    for key in items.LISTS:
        here = ' aria-current="page"' if key==name else ''
        links.append(f'<a href="/{lang}/{key}/"{here}>{tr(key)} <span>{items.number(totals[key],lang)}</span></a>')
    return (f'<nav class="item-nav" aria-label="{tr("Browse")}">{"".join(links)}</nav>'
            f'<h1 class="ol-h1">{tr(name)}</h1><p class="ol-lead">{tr(items.LEADS[name])}</p>')


def finder(lang,name,query=None,hidden=''):
    tr = words(lang)
    label = tr('Search these '+name)
    # A static host cannot process a GET form. Reveal on successful enhancement only.
    server = query is not None
    return (f'<form class="finder" action="/{lang}/{name}/" role="search" aria-label="{label}"'
            +(' data-service' if server else ' hidden')+f'>{hidden}'
            f'<input name="q" dir="auto" type="search" maxlength="120" autocomplete="off"'
            f' value="{esc(query or "")}" placeholder="{label}" aria-label="{label}" aria-controls="item-hints"'
            f' aria-expanded="false" role="combobox" aria-autocomplete="list">'
            f'<button type="submit">{tr("Search")}</button>'
            f'<div role="listbox" aria-label="{tr("Suggestions")}" id="item-hints" hidden></div></form>')


def title_link(row,lang):
    text = items.local(row,'title',lang)
    if lang=='fa' and 'fa' not in row['languages']:
        text += ' '+items.label(lang,'(in English)')
    return f'<a dir="auto" href="{esc(items.href(row,lang))}">{esc(text)}</a>'


def highlights(rows):
    opened = [r for r in rows if r['state'] in ('open','active')]
    return [('Pinned by the steward',[r for r in opened if r['pinned']]),
            ('Needs help',items.order([r for r in opened if r['needs']],'active','help')[:3]),
            ('Recently active',[r for r in opened if r['updated']][:3]),
            ('Most linked',items.order([r for r in opened if r['counts']['linked']],'linked')[:3])]


def guide(lang,name,entries,picks,area='',curated=None,save_url='',more=''):
    """Entries are (display title, count, destination) within one parent."""
    tr = words(lang)
    base = f'/{lang}/{name}/'
    heading_text = tr('Browse by area')
    save = ''
    if area:
        heading_text = items.anchor(base,items.label(lang,name))+' / '+tr(area)
        if save_url:
            save = (f'<button hidden data-save-area="{esc(save_url)}" data-label="{tr(area)}">'
                    f'{tr("Save area")}</button>')
    links = [f'<a href="{esc(url)}"><bdi>{esc(text)}</bdi><span>{items.number(count,lang)}</span></a>'
             for text,count,url in entries if count]
    if len(links)>5:
        links[4:] = ['<details><summary>'+tr('More topics')+'</summary>'+''.join(links[4:])+'</details>']
    links = ''.join(links)+more
    if area and links:
        links = f'<h3 class="ol-kicker">{tr("Topics")}</h3>'+links
    cards,seen = [],set()
    for caption,group in picks:
        row = next((r for r in group if r['url'] not in seen),None)
        if row:
            seen.add(row['url'])
            reason = tr(caption)
            if caption=='Needs help':
                reason += ' · '+tr(items.NEEDS[row['needs'][0]])
            cards.append(f'<div><h3 class="ol-kicker">{reason}</h3>{title_link(row,lang)}</div>')
        if len(cards)==3:
            break
    if not links and not cards and not area:
        return ''
    where = (f'<section class="start"><h2>{tr("Where to start")}</h2>{"".join(cards)}</section>' if cards else '')
    sets = ''
    if curated:
        sets = f'<section class="sets"><h2>{tr("Collections")}</h2>'
        for title,group in curated:
            sets += f'<details><summary>{esc(title)}</summary>'+''.join(title_link(r,lang) for r in group)+'</details>'
        sets += '</section>'
    return (f'<div class="guide"><section><h2>{heading_text}</h2>{save}<div class="directory">{links}</div>'
            f'</section>{where}{sets}</div>')


def collections(lang,name,lookup):
    result = []
    for collection in items.CONFIG.get('collections',[]):
        if collection.get('enabled') is not True or collection['kind']!=items.LISTS[name]:
            continue
        group = [lookup(url) for url in collection['items']]
        if not group or any(not r or r['kind']!=collection['kind'] for r in group):
            raise ValueError('Collection member is not in this public list')
        result.append((collection[lang],group))
    return result


def static_guide(lang,name,rows,choices,area=''):
    prefix = f'/{lang}/{name}/browse/area/'
    if area:
        prefix += area+'/topic/'
    key = 'topic' if area else 'area'
    buckets = Counter()
    opened = set()
    for r in rows:
        values = r['topic'] if area else [r['area']]
        buckets.update(values)
        if r['state'] in ('open','active'):
            opened.update(values)
    entries = [(choices[key][v],n,prefix+v+('/' if v in opened else '/closed/'))
               for v,n in buckets.most_common()]
    by_url = {} if area else {r['url']:r for r in rows}
    return guide(lang,name,entries,highlights(rows),area,
                 None if area else collections(lang,name,by_url.get),prefix.removesuffix('topic/'))


def sideways(lang,r,related,area_url):
    tr = words(lang)
    out = ''
    if r.get('aliases'):
        aliases = ''.join('<li dir="auto">'+esc(fa if lang=='fa' and fa else en)+'</li>'
                          for en,fa in r['aliases'])
        out += f'<section><h2>{tr("Also asked as")}</h2><ul>{aliases}</ul></section>'
    if r['kind'] in items.LISTS.values():
        siblings = [o for o in related if o['url']!=r['url']][:3]
        links = ''.join('<li>'+title_link(o,lang)+'</li>' for o in siblings)
        topics = ''.join('<li>'+items.anchor(area_url+'topic/'+v+'/',items.label(lang,title))+'</li>'
                         for v,title in list(zip(r['topic'],r['topics']))[:3])
        out += (f'<section class="siblings"><h2>{tr("More in this area")}</h2>'
                + (f'<ul>{links}</ul>' if links else '')+items.anchor(area_url,items.label(lang,r['area']))
                + (f'<h3 class="ol-kicker">{tr("Topics")}</h3><ul>{topics}</ul>' if topics else '')+'</section>')
    return out
