"""Local GET-only runner. Build a fresh snapshot first. No service is installed."""
import brand
import argparse
from functools import lru_cache
from html import escape as esc
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from difflib import get_close_matches
from pathlib import Path
import re
import sqlite3
from urllib.parse import parse_qs, urlencode, urlsplit

import item_browse as ui
import items_index as items
from item_query import fold, Catalog, FIELDS, open_index, compile_index

ASSETS = {'/en/_app/'+name:name for name in ('items.css','items.js','shell.css','item-browse.js')}
ASSETS.update({'/assets/osos-topbar.css':'topbar.css','/assets/osos-topbar.js':'topbar.js'})


@lru_cache(2)
def navigation(lang):
    # The static build gets these from inject_topbar. The local reader never
    # runs the release hooks or reads their output directory.
    views = items.read('site/map/views.yml')
    def local(door):
        if lang=='en':
            return door
        return dict(door,label=door['label_fa'],target=door['target'].replace('/en/','/fa/',1))
    return dict(doors=[local(d) for d in views['doors']],contribute=local(views['contribute']),
                status=local(views['status_link']),add=local(views['add']) if views['show_add'] else None)


def document(lang,*args):
    nav = '<script>window.OSOS_NAV='+items.dump(navigation(lang))+'</script>'
    return items.document(lang,*args).replace(items.BAR,nav+items.BAR,1)


def parameters(tail,query):
    """Continue to accept links copied from static browse directories."""
    params = {}
    if tail:
        segments = tail.rstrip('/').split('/')
        if segments[0]=='browse':
            segments.pop(0)
        while segments:
            key = segments.pop(0)
            if key=='closed':
                params['tab'] = ['closed']
            elif key in (*FIELDS,'sort','tab','page') and segments:
                params[key] = [segments.pop(0)]
            else:
                raise ValueError('Unknown path')
    params.update(parse_qs(query,max_num_fields=40))
    for k,values in params.items():
        if k not in (*FIELDS,'q','suggest','tab','sort','page','cursor','map','topics','after','term','lookup','count','priority'):
            raise ValueError('Unknown filter')
        if k=='term' and len(values[0])>120:
            raise ValueError('Long term')
        if k not in ('q','suggest','term') and any(not re.fullmatch('[a-z0-9._-]{1,140}',v) for v in values):
            raise ValueError('Invalid filter')
    return params


def hidden(params):
    return ''.join(f'<input type="hidden" name="{k}" value="{esc(v)}">' for k,vs in params.items() for v in vs)


def topic_form(lang,base,area,term=''):
    tr = ui.words(lang)
    prompt = tr('Find a topic')
    return (f'<form class="topic-search" action="{base}">{hidden(dict(area=[area],topics=["1"]))}'
            f'<input type="search" dir="auto" name="term" maxlength="120" value="{esc(term)}" '
            f'placeholder="{prompt}" aria-label="{prompt}"><button>{tr("Search")}</button></form>')


class Reader:
    def __init__(self,db):
        self.catalog = Catalog(db)
        self.totals = {name:sum(self.catalog.mask(kind,'tab',t).bit_count() for t in ('open','closed'))
                       for name,kind in items.LISTS.items()}
        self.get = lru_cache(128)(self._get)
        self.guide = lru_cache(32)(self._guide)

    def topics(self,lang,name,area,after='',limit=40,term=''):
        kind = items.LISTS[name]
        base = f'/{lang}/{name}/'
        rows,extra = self.catalog.directory(kind,area,lang,after,limit,term)
        entries = [(label,n,base+'?'+urlencode(dict(area=area,topic=v))+('' if opened else '&tab=closed'))
                   for v,label,n,opened in rows]
        next_url = base+'?'+urlencode(dict(area=area,topics=1,after=rows[-1][0],term=term)) if extra else ''
        return entries,next_url

    def _guide(self,lang,name,area,topic='',has_example=False):
        kind = items.LISTS[name]
        base = f'/{lang}/{name}/'
        c = self.catalog
        scope = (c.mask(kind,'tab','open') | c.mask(kind,'tab','closed'))
        if area:
            scope &= c.mask(kind,'area',area)
        compact = scope.bit_count()<25 or bool(topic)
        entries,more,search = [],'',''
        if area:
            entries,next_url = self.topics(lang,name,area,limit=8)
            if next_url:
                search = topic_form(lang,base,area)
                more = items.anchor(base+'?area='+area+'&topics=1',items.label(lang,'All topics'))
        else:
            for value,label in c.labels(kind,'area',lang).items():
                mask = scope & c.mask(kind,'area',value)
                target = base+'?area='+value
                if not (mask & c.mask(kind,'tab','open')):
                    target += '&tab=closed'
                if mask:
                    entries.append((label,mask.bit_count(),target))
            entries.sort(key=lambda x:-x[1])
        opened = scope & c.mask(kind,'tab','open')
        picks = []
        if not compact and not has_example:
            pinned = opened & c.mask(kind,'priority','pinned')
            first = 0
            for mask in ([opened] if area else [pinned,opened & ~pinned]):
                for i in c.ordered(mask,'active',0,3-first.bit_count()):
                    first |= 1<<i
                if first.bit_count()==3:
                    break
            for caption,key,value,params in [
                    ('Pinned by the steward','priority','pinned',dict(priority='pinned')),
                    ('Needs help','tab','help',dict(tab='help')),
                    ('Recently active','tab','active',dict(tab='active')),
                    ('Most linked','priority','linked',dict(priority='linked',sort='linked'))]:
                mask = opened & c.mask(kind,key,value)
                rows = [c.data(i) for i in c.ordered(mask & ~first,params.get('sort','active'),0,5)]
                if area:
                    params['area'] = area
                phrase = 'See all {n} that need help' if key=='tab' and value=='help' else 'See all {n}'
                text = items.label(lang,phrase).format(n=items.number(mask.bit_count(),lang))
                picks.append((caption,rows,items.anchor(base+'?'+urlencode(params),text)))
        return ui.guide(lang,name,entries,picks,area,None if area else ui.collections(lang,name,c.by_url),
                        base+'browse/area/'+area+'/',more,compact,search)

    def page(self,lang,name,params):
        kind = items.LISTS[name]
        base = f'/{lang}/{name}/'
        tr = ui.words(lang)
        area = params['area'][0] if len(params.get('area',[]))==1 else ''
        topic = params['topic'][0] if len(params.get('topic',[]))==1 else ''
        if 'topics' in params:
            if area not in self.catalog.labels(kind,'area',lang):
                raise ValueError('Missing area')
            term = params.get('term',[''])[0]
            entries,next_url = self.topics(lang,name,area,params.get('after',[''])[0],term=term)
            body = items.anchor(base+'?area='+area,tr(area))+f'<h1 class="ol-h1">{tr("Topics")}</h1>'
            body += topic_form(lang,base,area,term)
            if not entries:
                body += tr('Nothing matches these filters.')
            body += '<div class="directory">'+''.join(items.anchor(url,f'{label} ({items.number(n,lang)})')
                                                       for label,n,url in entries)+'</div>'
            if next_url:
                body += items.anchor(next_url,tr('Next'))
            return document(lang,tr('Topics'),body)
        data = self.catalog.query(kind,params,lang)
        start,tab,counts = data['start'],data['tab'],data['counts']
        keep = {k:v for k,v in params.items() if k not in ('page','cursor')}
        def url(**changes):
            return base+'?'+urlencode(dict(keep,**changes),doseq=True)
        facets = data['facets']
        if area not in facets.get('area',{}):
            area = ''
        place = facets.get('topic',{}).get(topic,('',0))[0]
        nav = ui.heading(lang,name,self.totals,area,place)
        form = ui.finder(lang,name,keep.get('q',[''])[0],hidden({k:v for k,v in keep.items() if k!='q'}))
        guide = shortcuts = ''
        home = not keep and not start
        example = ui.example(lang,self.catalog.by_url(ui.EXAMPLE_IDEA)) if home and name=='ideas' else ''
        filters = ui.show_filters(lang,name,self.totals[name])
        if home and filters:
            shortcuts = ui.topic_links(lang,name,self.catalog.top_topics(kind,lang,ui.TOPICS))
        if (home and filters) or area and (place or not start and set(keep)<={'area','tab'}):
            guide = self.guide(lang,name,area,topic,has_example=bool(example))
        elif place:
            siblings = [(t,n,base+'?'+urlencode(dict(topic=v))) for v,(t,n) in facets['topic'].items()]
            guide = ui.guide(lang,name,sorted(siblings,key=lambda x:(-x[1],ui.natural(x[0]))),
                             [],compact=True,topics=True)
        tabs = ''
        for t,n in counts.items():
            if not items.show_tab(t,counts):
                continue
            current = ' aria-current="page"' if tab==t else ''
            tabs += f'<a href="{esc(url(tab=t))}"{current}>{esc(ui.tab_label(lang,name,t))} <span>{items.number(n,lang)}</span></a>'
        top = f'<nav class="item-tabs" aria-label="{tr(name)}">{tabs}</nav>'
        total = counts[tab]
        shown = tr('{a} to {b} of {n}').format(a=items.number(start+1,lang),
            b=items.number(start+len(data['rows']),lang),n=items.number(total,lang)) if total else tr('Nothing matches these filters.')
        position = shown
        if not start and data['rows']:
            shown += ui.order_note(lang,keep.get('sort',[''])[0],data['rows'][0])
        q = keep.get('q',[''])[0]
        if q:
            hits = self.catalog.matches(kind,q,lang)
            for hit in hits:
                text = f'{hit["category"]} · {hit["title"]} ({items.number(hit["count"],lang)} {items.label(lang,name).lower()})'
                shown += ' '+items.anchor(hit['url'],text)
            if not total:
                if not hits:
                    labels = {fold(t):t for k in ('area','topic','project','person') for language in ('en','fa')
                              for t in self.catalog.labels(kind,k,language).values()}
                    for word in get_close_matches(fold(q),labels,n=1,cutoff=0):
                        shown += ' '+items.anchor(base+'?'+urlencode(dict(q=labels[word])),labels[word])
                shown += ' '+items.anchor(f'/{lang}/search/#'+urlencode(dict(q=q)),items.label(lang,'Search the site'))
        if not total:
            if tab=='help' and set(keep)=={'tab'}:
                shown = tr(items.EMPTY[tab])
            for t in ('open','closed'):
                if counts[t]:
                    shown += ' '+items.anchor(url(tab=t),tr('{n} matches in {tab}').format(n=items.number(counts[t],lang),tab=ui.tab_label(lang,name,t)))
        grouped = 'map' in keep
        toggle = dict(keep)
        if grouped:
            toggle.pop('map')
        else:
            toggle['map'] = ['1']
        chips = ''
        for k,values in keep.items():
            if k not in (*FIELDS,'q','priority'):
                continue
            for v in values:
                title = facets.get(k,{}).get(v,('',0))[0]
                if k=='q':
                    title = v
                if k=='person':
                    title = self.catalog.labels(kind,k,lang).get(v,v.replace('-',' ').title())
                if k=='priority':
                    title = items.label(lang,'Most linked' if v=='linked' else 'Pinned by the steward')
                if title:
                    chips += items.anchor(url(**{k:[x for x in values if x!=v]}),title+' ×')
        if chips:
            chips += items.anchor(base,items.label(lang,'Clear filters'))
        choices = {k:{v:t for v,(t,n) in pairs.items()} for k,pairs in facets.items()}
        amounts = {k:{v:n for v,(t,n) in pairs.items()} for k,pairs in facets.items()}
        extras = hidden({k:v for k,v in keep.items() if k not in (*facets,'sort')})
        if filters:
            top += ui.filters(lang,choices,base,base+'?'+urlencode(toggle,doseq=True),keep,amounts,extras,chips,grouped,total)
        elif chips:
            top += f'<div id="chips">{chips}</div>'
        if total>items.SIZE:
            top += '<p class="narrow">'+items.number(total,lang)+' '+tr(name).lower()+'. '+tr('Narrow by topic, need or search.')+'</p>'
        if topic and total>500:
            for key in ('needs','project','status','checked','origin'):
                if key in keep:
                    continue
                groups = [(v,t,n) for v,(t,n) in facets.get(key,{}).items() if 0<n<total]
                if groups:
                    top += '<nav class="subgroups">'+tr(key)+' '+''.join(
                        items.anchor(url(**{key:v}),t+' ('+items.number(n,lang)+')')
                        for v,t,n in sorted(groups,key=lambda g:-g[2])[:8])+'</nav>'
                    break
        parts = {}
        for r in data['rows']:
            parts.setdefault(r['area'] if grouped else '',[]).append(
                items.render_row(r,lang,data['pin'] and r['pinned']))
        if grouped:
            rows = ''.join(f'<li class="branch"><h3>{tr(key)}</h3><ol>{"".join(group)}</ol></li>'
                           for key,group in parts.items())
        else:
            rows = ''.join(parts.get('',[]))
        pager = ''
        previous = next_url = ''
        if data['previous']:
            previous = url(cursor=data['previous'])
            pager += items.anchor(url(),tr('First page'))+' '+items.anchor(previous,tr('Previous'))
        if data['cursor']:
            next_url = url(cursor=data['cursor'])
            pager += items.anchor(next_url,tr('Next'))
        layout = 'item-list map' if grouped else 'item-list'
        bottom = f'<nav class="item-pages">{position if start else ""} {pager}</nav>' if pager else ''
        results = (top+ui.result_bar(lang,shown,previous,next_url)+f'<p class="ol-ai draft">{tr(items.DRAFT)}</p>'
                   f'<ol class="{layout}" start="{start+1}">{rows}</ol>{bottom}')
        body = nav+form+ui.layout(lang,results,guide,shortcuts,bool(area or place),example)
        mirror = base.replace('/'+lang+'/', '/fa/' if lang=='en' else '/en/')
        return document(lang,items.label(lang,name),body,mirror)

    def detail(self,lang,name,row):
        # Released long-form files take precedence at the edge. For index-only
        # records provide a public abstract without fabricating a full history.
        kind = items.LISTS[name]
        area = row['area']
        base = f'/{lang}/{name}/'
        url = base+'browse/area/'+area+'/'
        related = self.catalog.query(kind,{'area':[area]},lang)['rows'][:4]
        title = items.local(row,'title',lang)
        back = items.anchor(url,items.label(lang,area))
        if lang == 'en':
            back = f'<a href="{base}" data-return="{items.label(lang,"Back to results")}">{items.label(lang,name)}</a> · '+back
        body = (f'<nav class="item-back">{back}</nav>'
                f'<h1 class="ol-h1" dir="auto">{esc(title)}</h1>'
                f'<p class="ol-lead" dir="auto">{esc(items.local(row,"summary",lang))}</p>'
                f'<p>{esc(items.standing(row,lang))} · {esc(items.label(lang,row["review"]))}</p>'
                f'<button hidden data-save-item="{items.href(row,lang)}" data-label="{esc(title)}"></button>')
        return document(lang,title,body+ui.sideways(lang,row,related,url))

    def _get(self,target):
        parsed = urlsplit(target)
        path = parsed.path
        if path in ASSETS:
            asset = ASSETS[path]
            mime = 'text/css' if asset.endswith('.css') else 'text/javascript'
            text = (items.ROOT/'shell'/asset).read_text()
            if asset == 'topbar.js':
                text = brand.script(text)
            if asset=='topbar.css':
                text = (items.ROOT/'shell/ds.css').read_text() + text + (items.ROOT/'shell/look.css').read_text()
            return 200,mime,text
        match = re.fullmatch(r'/(en|fa)/(ideas|problems|questions)/((?:[a-z0-9_-]+/)*)',path)
        if not match:
            return 404,'text/plain','404'
        lang,name,tail = match.groups()
        if tail and not tail.startswith(('browse/','page/')):
            row = self.catalog.by_url('/en/'+name+'/'+tail)
            if not row:
                alias = self.catalog.db.execute('SELECT target FROM alias WHERE url=?',('/en/'+name+'/'+tail,)).fetchone()
                if alias:
                    target = self.catalog.by_url(alias[0])
                    return 301,'text/plain',items.href(target,lang)
            if not row or lang not in row['languages']:
                return 404,'text/plain','404'
            return 200,'text/html',self.detail(lang,name,row)
        try:
            params = parameters(tail,parsed.query)
            if 'lookup' in params or 'count' in params:
                data = self.catalog.query(items.LISTS[name],params,lang)
                result = (data['facets'].get(params['lookup'][0],{}) if 'lookup' in params
                          else data['counts'][data['tab']])
                return 200,'application/json',items.dump(result)
            if 'suggest' in params:
                options = self.catalog.suggestions(items.LISTS[name],params['suggest'][0],lang)
                return 200,'application/json',items.dump(options)
            return 200,'text/html',self.page(lang,name,params)
        except ValueError:
            message = items.label(lang,'This view has changed. Start again.')
            return 400,'text/html',document(lang,message,items.anchor(f'/{lang}/{name}/',message))


class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass  # Search terms and request headers do not belong in logs.

    def do_GET(self):
        if len(self.path)>4096 or not self.path.startswith('/'):
            self.send_error(400)
            return
        try:
            status,mime,text = self.server.reader.get(self.path)
        except (ValueError,sqlite3.Error):
            self.send_error(400)
            return
        data = text.encode()
        self.send_response(status)
        if status==301:
            self.send_header('Location',text)
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('Content-Length',str(len(data)))
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Cache-Control','no-store' if '?' in self.path else 'public, max-age=60')
        self.end_headers()
        self.wfile.write(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('database',type=Path)
    parser.add_argument('--build',type=Path,help='Public api/items.json or a sorted JSON Lines export')
    parser.add_argument('--serve',action='store_true',help='Opt into loopback only')
    parser.add_argument('--port',type=int,default=8099)
    args = parser.parse_args()
    if args.build:
        with args.build.open() as f:
            args.database.touch(exist_ok=False)
            db = sqlite3.connect(args.database)
            try:
                compile_index(db,map(json.loads,f) if args.build.suffix=='.jsonl' else json.load(f))
            finally:
                db.close()
    if args.serve:
        with HTTPServer(('127.0.0.1',args.port),Handler) as server:
            server.reader = Reader(open_index(args.database))
            server.serve_forever()
    elif not args.build:
        parser.error('Choose --build or --serve')


if __name__=='__main__':
    main()
