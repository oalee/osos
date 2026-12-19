"""Local GET-only runner. Build a fresh snapshot first. No service is installed."""
import argparse
from functools import lru_cache
from html import escape as esc
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import re
import sqlite3
from urllib.parse import parse_qs, urlencode, urlsplit

import item_browse as ui
import items_index as items
from item_query import Catalog, FIELDS, open_index, compile_index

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
        if k not in (*FIELDS,'q','suggest','tab','sort','page','cursor','map','topics','after'):
            raise ValueError('Unknown filter')
        if k not in ('q','suggest') and any(not re.fullmatch('[a-z0-9._-]{1,140}',v) for v in values):
            raise ValueError('Invalid filter')
    return params


def hidden(params):
    return ''.join(f'<input type="hidden" name="{k}" value="{esc(v)}">' for k,vs in params.items() for v in vs)


def controls(lang,base,params,facets):
    tr = ui.words(lang)
    keep = {k:v for k,v in params.items() if k not in (*facets,'sort')}
    groups = []
    for key,choices in facets.items():
        checks = ''
        for value,(title,count) in choices.items():
            selected = ' checked' if value in params.get(key,[]) else ''
            checks += (f'<label><input type="checkbox" name="{key}" value="{esc(value)}"{selected}>'
                       f'<bdi>{esc(title)}</bdi> ({items.number(count,lang)})</label>')
        groups.append(f'<details><summary>{tr(key)}</summary>{checks}</details>')
    options = ''
    for key,title in items.SORT_WORDS.items():
        selected = ' selected' if params.get('sort')==[key] else ''
        options += f'<option value="{key}"{selected}>{tr(title)}</option>'
    return (f'<details class="query-tools"><summary>{tr("Filter")} · {tr("Sort")}</summary>'
            f'<form class="query-facets" action="{base}">{hidden(keep)}{"".join(groups)}'
            f'<label>{tr("Sort")}<select name="sort">{options}</select></label>'
            f'<button class="apply-query">{tr("Show results")}</button></form></details>')


class Reader:
    def __init__(self,db):
        self.catalog = Catalog(db)
        self.totals = {name:sum(self.catalog.mask(kind,'tab',t).bit_count() for t in ('open','closed'))
                       for name,kind in items.LISTS.items()}
        self.get = lru_cache(128)(self._get)
        self.guide = lru_cache(32)(self._guide)

    def topics(self,lang,name,area,after='',limit=40):
        kind = items.LISTS[name]
        base = f'/{lang}/{name}/'
        rows,extra = self.catalog.directory(kind,area,lang,after,limit)
        entries = [(label,n,base+'?'+urlencode(dict(area=area,topic=v))+('' if opened else '&tab=closed'))
                   for v,label,n,opened in rows]
        next_url = base+'?'+urlencode(dict(area=area,topics=1,after=rows[-1][0])) if extra else ''
        return entries,next_url

    def _guide(self,lang,name,area):
        kind = items.LISTS[name]
        base = f'/{lang}/{name}/'
        c = self.catalog
        scope = (c.mask(kind,'tab','open') | c.mask(kind,'tab','closed'))
        if area:
            scope &= c.mask(kind,'area',area)
        entries,more = [],''
        if area:
            entries,next_url = self.topics(lang,name,area,limit=8)
            if next_url:
                more = items.anchor(next_url,items.label(lang,'Next'))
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
        def top(mask,sort='active'):
            return [c.data(i) for i in c.ordered(mask,sort,0,3)]
        picks = [('Pinned by the steward',top(opened & c.mask(kind,'priority','pinned'))),
                 ('Needs help',top(opened & c.mask(kind,'tab','help'))),
                 ('Recently active',[r for r in top(opened) if r['updated']]),
                 ('Most linked',[r for r in top(opened,'linked') if r['counts']['linked']])]
        return ui.guide(lang,name,entries,picks,area,None if area else ui.collections(lang,name,c.by_url),
                        base+'browse/area/'+area+'/',more)

    def page(self,lang,name,params):
        kind = items.LISTS[name]
        base = f'/{lang}/{name}/'
        tr = ui.words(lang)
        area = params.get('area',[''])[0]
        if 'topics' in params:
            if area not in self.catalog.labels(kind,'area',lang):
                raise ValueError('Missing area')
            entries,next_url = self.topics(lang,name,area,params.get('after',[''])[0])
            body = items.anchor(base+'?area='+area,tr(area))+f'<h1 class="ol-h1">{tr("Topics")}</h1>'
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
        nav = ui.heading(lang,name,self.totals)
        form = ui.finder(lang,name,keep.get('q',[''])[0],hidden({k:v for k,v in keep.items() if k!='q'}))
        top = nav+form+f'<section class="saved" hidden><h2>{tr("On this device")}</h2></section>'
        if not start and (not keep or (set(keep)<={'area','tab'} and len(keep.get('area',[]))==1
                                      and area in data['facets'].get('area',{}) and (tab=='open' or not counts['open']))):
            top += self.guide(lang,name,area)
        tabs = ''
        for t,n in counts.items():
            current = ' aria-current="page"' if tab==t else ''
            tabs += f'<a href="{esc(url(tab=t))}"{current}>{tr(t)} <span>{items.number(n,lang)}</span></a>'
        top += f'<p class="ol-ai">{tr(items.DRAFT)}</p><nav class="item-tabs">{tabs}</nav>'
        if keep:
            summary = [data['facets'][k][v][0] for k,vs in keep.items() if k in data['facets']
                       for v in vs if v in data['facets'][k]]
            top += '<div class="selection">'+esc(' · '.join(summary))+' '+items.anchor(base,tr('Clear filters'))+'</div>'
        top += controls(lang,base,keep,data['facets'])
        total = counts[tab]
        shown = tr('{a} to {b} of {n}').format(a=items.number(start+1,lang),
            b=items.number(start+len(data['rows']),lang),n=items.number(total,lang)) if total else tr('Nothing matches these filters.')
        if not total:
            for t in ('open','closed'):
                if counts[t]:
                    shown += ' '+items.anchor(url(tab=t),tr('{n} matches in {tab}').format(n=items.number(counts[t],lang),tab=tr(t)))
        grouped = 'map' in keep
        toggle = dict(keep)
        if grouped:
            toggle.pop('map')
        else:
            toggle['map'] = ['1']
        top += items.anchor(base+'?'+urlencode(toggle,doseq=True),tr('List' if grouped else 'Map of this selection'))
        parts = {}
        for r in data['rows']:
            parts.setdefault(r['area'] if grouped else '',[]).append(
                items.render_row(r,lang,data['pin'] and r['pinned'],bool(area)))
        if grouped:
            rows = ''.join(f'<li class="branch"><h3>{tr(key)}</h3><ol>{"".join(group)}</ol></li>'
                           for key,group in parts.items())
        else:
            rows = ''.join(parts.get('',[]))
        pager = ''
        if data['previous']:
            pager += items.anchor(url(),tr('First page'))+' '+items.anchor(url(cursor=data['previous']),tr('Previous'))
        if data['cursor']:
            pager += items.anchor(url(cursor=data['cursor']),tr('Next'))
        layout = 'item-list map' if grouped else 'item-list'
        body = (top+f'<div class="item-total" role="status">{shown}</div><ol class="{layout}" start="{start+1}">'
                f'{rows}</ol><nav class="item-pages">{pager}</nav>')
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
        body = (f'<nav class="item-back">{items.anchor(url,items.label(lang,area))}</nav>'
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
            if asset=='topbar.css':
                text += (items.ROOT/'shell/look.css').read_text()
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
