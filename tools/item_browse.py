"""Small, shared HTML pieces for item snapshots and the optional query reader."""
from collections import Counter
from html import escape as esc

import re

import items_index as items

TOPICS = 4


def natural(text):
    return [int(s) if s.isdecimal() else s.casefold() for s in re.split(r'(\d+)',text)]


def filters(lang,choices,base,map_url,params=None,counts=None,hidden='',chips='',grouped=False,total=0):
    """One form for static enhancement and ordinary GET navigation."""
    tr = words(lang)
    service = params is not None
    params = params or {}
    groups,extra = [],[]
    for key,labels in choices.items():
        menu = ''
        if key in ('topic','project') or len(labels)>8:
            prompt = tr('Find a topic' if key=='topic' else 'Find a project' if key=='project' else key)
            menu += f'<input type="search" data-find="{key}" placeholder="{prompt}" aria-label="{prompt}">'
        for v,text in sorted(labels.items(),key=lambda x:natural(x[1])):
            checked = ' checked' if v in params.get(key,[]) else ''
            n = ' ('+items.number(counts[key][v],lang)+')' if counts else ''
            menu += (f'<label><input type="checkbox" name="{key}" value="{esc(v)}"{checked}>'
                     f'<bdi>{esc(text)}</bdi><span>{n}</span></label>')
        parent = groups if key in ('area','status','needs','origin') else extra
        parent.append(f'<details><summary>{tr(key)}</summary><div class="menu">{menu}</div></details>')
    if extra:
        groups.append(f'<details class="more"><summary>{tr("More filters")}</summary>'
                      f'<div class="menu">{"".join(extra)}</div></details>')
    options = ''
    for key,label in items.SORT_WORDS.items():
        selected = ' selected' if params.get('sort')==[key] else ''
        options += f'<option value="{key}"{selected}>{tr("Sort")} · {tr(label)}</option>'
    attr = f'data-reader="{total}"' if service else 'hidden'
    submit = f'<button type="submit">{tr("Show results")}</button>' if service else ''
    return (f'<form {attr} class="item-filter" aria-label="{tr("Filter results" if lang == "en" else "Filter")}" action="{base}">{hidden}'
            f'<button type="button" class="mobile" id="filter">{tr("Filter")}</button>'
            f'<div id="options"><select aria-label="{tr("Sort")}" name="sort">{options}</select>{"".join(groups)}{submit}</div>'
            f'<a class="item-map" href="{esc(map_url)}" aria-label="{tr("List" if grouped else "Map of this selection")}">'
            f'{tr("List" if grouped else "Map")}</a>'
            f'<dialog aria-label="{tr("Filter")}"><button id="apply" type="button">{tr("Show results")}</button></dialog></form>'
            f'<div id="chips">{chips}</div>')


def words(lang):
    return lambda word: esc(items.label(lang,word))


def tab_label(lang, name, key):
    if lang == 'en' and key == 'answered':
        key = 'Has an answer'
    if lang == 'en' and key == 'open':
        key = {'ideas': 'Proposed or active', 'problems': 'Unresolved'}.get(name, key)
    return items.label(lang, key)


def heading(lang,name,totals,area='',topic=''):
    tr = words(lang)
    links = []
    for key in items.LISTS:
        here = ' aria-current="page"' if key==name else ''
        links.append(f'<a href="/{lang}/{key}/"{here}>{tr(key)} <span>{items.number(totals[key],lang)}</span></a>')
    place = ''
    if area or topic:
        trail = items.anchor(f'/{lang}/{name}/',items.label(lang,name))+' › '
        if area and topic:
            trail += items.anchor(f'/{lang}/{name}/browse/area/{area}/',items.label(lang,area))+' › '
        place = f'<nav class="crumbs" aria-label="{tr("Browse by")}">{trail}</nav>'
    title = esc(topic) if topic else tr(area or name)
    lead = '' if place else f'<p class="ol-lead">{tr(items.LEADS[name])}</p>'
    if lang == 'en' and name == 'questions' and not place:
        lead = f'<p class="list-help">{tr("Choose “Has an answer” to read answers to both open and closed questions.")}</p>'
    if lang == 'en' and name in ('ideas', 'problems'):
        text = ('Unresolved problems still need answers.' if name == 'problems'
                else 'Ideas can lead to projects.')
        lead = (f'<p class="list-help">{tr(text)} '
                + tr('Anyone can read. Editing requires permission. Check each request for who can help.') + '</p>')
    return (f'<div class="item-heading"><nav class="item-nav" aria-label="{tr("Browse")}">{"".join(links)}</nav>'
            f'<header class="place">{place}<h1 class="ol-h1">{title}</h1>{lead}</header></div>')


def topic_links(lang,name,topics):
    """Direct static paths work in both readers, even for closed-only topics."""
    links = []
    for key,text,total,opened in topics:
        url = f'/{lang}/{name}/browse/topic/{key}/'+('' if opened else 'closed/')
        links.append(f'<a href="{esc(url)}"><bdi>{esc(text)}</bdi><span>{items.number(total,lang)}</span></a>')
    if not links:
        return ''
    title = words(lang)('Explore topics' if lang == 'en' else 'Topics')
    return (f'<nav class="quick-topics" aria-label="{title}"><strong class="ol-kicker">{title}</strong>'
            +''.join(links)+'</nav>')


EXAMPLE_IDEA = '/en/ideas/i-020/'


def example(lang, row):
    """Use only the public link recorded between the idea and its project."""
    project = 'human-knowledge-tree'
    if lang!='en' or not row or row['url']!=EXAMPLE_IDEA or project not in row['project']:
        return ''
    tr = words(lang)
    title = tr('Project plan')+' · '+row['projects'][row['project'].index(project)]
    return (f'<section class="start idea-example"><h2>{tr("Where to start")}</h2>'
            f'<div>{title_link(row,lang)}'
            f'<p>{tr("Before studying propaganda, start with cognitive biases. The project proposes links like this to show what to learn first.")}</p>'
            +items.anchor(f'/{lang}/projects/{project}/',title)+'</div></section>')


def layout(lang,results,guide,topics='',area=False,example_html=''):
    """Keep the directory beside the results. Only enhanced phones fold it."""
    tr = words(lang)
    side = ''
    if guide:
        caption = tr('Topics' if area else 'Browse by area')
        side = (f'<details class="item-explore" open><summary>{caption}</summary>{guide}</details>')
    saved = f'<details class="saved" hidden><summary>{tr("On this device")}</summary></details>'
    return (topics+f'<div class="item-layout"><aside>{example_html}{side}{saved}</aside>'
            f'<div class="item-results">{results}</div></div>')


def result_bar(lang,shown,previous='',next_url='',copy=True):
    tr = words(lang)
    links = ''
    if previous:
        links += items.anchor(previous,items.label(lang,'Previous'))
    if next_url:
        links += items.anchor(next_url,items.label(lang,'Next'))
    button = f'<button hidden class="copy">{tr("Copy link")}</button>' if copy else ''
    return (f'<div class="item-total"><span role="status" tabindex="-1">{shown}</span>'
            f'<div class="item-jump">{links}</div>{button}</div>')


def order_note(lang,sort,first):
    # First in the entire selection, never just first on a later page.
    if first and sort=='discussed' and not first['counts']['replies']:
        return ' '+words(lang)(items.NO_REPLIES)
    if first and sort=='help' and items.help_rank(first)==2:
        return ' '+words(lang)(items.NO_NEEDS)
    return ''


def finder(lang,name,query=None,hidden=''):
    tr = words(lang)
    label = tr('Search '+name)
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


def highlights(rows,area):
    opened = [r for r in rows if r['state'] in ('open','active')]
    first = {r['url'] for r in items.order(opened,'active',pin=not area)[:3]}
    other = [r for r in opened if r['url'] not in first]
    return [('Pinned by the steward',[r for r in other if r['pinned']]),
            ('Needs help',items.order([r for r in other if r['needs']],'active','help')[:3]),
            ('Recently active',[r for r in other if r['updated']][:3]),
            ('Most linked',items.order([r for r in other if r['counts']['linked']],'linked')[:3])]


def guide(lang,name,entries,picks,area='',curated=None,save_url='',more='',compact=False,search='',topics=False):
    """Entries are display title, count and destination within one parent."""
    tr = words(lang)
    heading_text = tr('Topics' if area or topics else 'Browse by area')
    save = ''
    if area and save_url:
        save = (f'<button hidden data-save-area="{esc(save_url)}" data-label="{tr(area)}">'
                f'{tr("Save area")}</button>')
    links = [f'<a href="{esc(url)}"><bdi>{esc(text)}</bdi><span>{items.number(count,lang)}</span></a>'
             for text,count,url in entries if count]
    if len(links)>5:
        links[4:] = ['<details><summary>'+tr('More topics')+'</summary>'+''.join(links[4:])+'</details>']
    links = ''.join(links)+more
    cards,seen = [],set()
    for caption,group,*all_link in picks:
        if all_link and group:
            opened = '' if cards else ' open'
            cards.append(f'<details{opened}><summary>{tr(caption)}</summary>'
                         +''.join(title_link(r,lang) for r in group)+all_link[0]+'</details>')
        elif not all_link and len(cards)<3:
            row = next((r for r in group if r['url'] not in seen),None)
            if row:
                seen.add(row['url'])
                reason = tr(caption)
                if caption=='Needs help':
                    reason += ' · '+tr(items.NEEDS[row['needs'][0]])
                cards.append(f'<div><h3 class="ol-kicker">{reason}</h3>{title_link(row,lang)}</div>')
    if not links and not cards and not area:
        return ''
    where = (f'<section class="start"><h2>{tr("Where to start")}</h2>{"".join(cards)}</section>' if cards else '')
    sets = ''
    if curated:
        sets = f'<section class="sets"><h2>{tr("Collections")}</h2>'
        for title,group in curated:
            sets += f'<details><summary>{esc(title)}</summary>'+''.join(title_link(r,lang) for r in group)+'</details>'
        sets += '</section>'
    style = ' compact' if compact else ''
    return (f'<div class="guide{style}"><section><h2>{heading_text}</h2>{save}{search}<div class="directory">{links}</div>'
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


def static_guide(lang,name,rows,choices,area='',topic='',*,has_example=False):
    prefix = f'/{lang}/{name}/browse/'
    if area:
        prefix += 'area/'+area+'/'
    key = 'topic' if area or topic else 'area'
    prefix += key+'/'
    buckets = Counter()
    opened = set()
    for r in rows:
        values = r['topic'] if key=='topic' else [r['area']]
        buckets.update(values)
        if r['state'] in ('open','active'):
            opened.update(values)
    entries = [(choices[key][v],n,prefix+v+('/' if v in opened else '/closed/'))
               for v,n in sorted(buckets.items(),key=lambda x:(-x[1],natural(choices[key][x[0]])))]
    by_url = {} if area or topic else {r['url']:r for r in rows}
    compact = len(rows)<25 or bool(topic)
    picks = [] if compact or has_example else highlights(rows,area)
    return guide(lang,name,entries,picks,area,
                 None if area or topic else collections(lang,name,by_url.get),
                 prefix.removesuffix('topic/'),compact=compact,topics=bool(topic))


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
