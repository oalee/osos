"""Offline compiler and read-only search of an approved public item projection.

Input is in the release's update order. Positions within that immutable sequence
are the keyset for recent-first pages. Store facets as compressed bitmaps so a
broad result never requires grouping thousands of JSON records per request.
"""
from array import array
from collections import defaultdict
from datetime import date, timedelta
from functools import lru_cache
import json
from pathlib import Path
import re
import sqlite3
import unicodedata
import zlib

import items_index as items
from item_browse import natural

FOLD = str.maketrans('آيكى۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩', 'ایکی01234567890123456789', 'ـ')
FIELDS = {**items.FACETS, 'person': 'people'}
# Title-only suggestions and full search share the same index.
SCHEMA = """
CREATE TABLE item(pos INTEGER PRIMARY KEY, url TEXT UNIQUE, body TEXT);
CREATE TABLE alias(url TEXT PRIMARY KEY, target TEXT);
CREATE VIRTUAL TABLE words USING fts5(family, title, summary, content='', prefix='2 3');
CREATE TABLE facet(kind TEXT, field TEXT, value TEXT, en TEXT, fa TEXT,
                   total INTEGER, bits BLOB, PRIMARY KEY(kind,field,value)) WITHOUT ROWID;
CREATE INDEX top_topics ON facet(kind,total DESC,value) WHERE field='topic';
CREATE VIRTUAL TABLE names USING fts5(family,field,value UNINDEXED,en,fa);
CREATE TABLE directory(kind TEXT, area TEXT, topic TEXT, total INTEGER, opened INTEGER,
                       PRIMARY KEY(kind,area,topic)) WITHOUT ROWID;
CREATE TABLE ordering(pos INTEGER PRIMARY KEY, newest INTEGER, oldest INTEGER, linked INTEGER,
                      discussed INTEGER, help_rank INTEGER);
CREATE TABLE snapshot(version TEXT);
"""
SORTS = {'new':'newest', 'old':'oldest', 'linked':'linked',
         'discussed':'discussed', 'help':'help_rank'}
NONZERO = re.compile(b'[^\0]')


def fold(value):
    text = unicodedata.normalize('NFKC', value).lower().translate(FOLD)
    return ' '.join(re.findall(r'[^\W_]+', re.sub('[\u064b-\u065f\u0670]', '', text)))


def terms(row,labels):
    titles = [row['title'], row.get('title_fa')]
    for alias in row.get('aliases', ()):
        titles.extend(alias)
    return fold(' '.join(filter(None,titles))), fold(row['summary']+' '+(row.get('summary_fa') or ''))+' '+' '.join(labels)


def bitmap(positions):
    bits = bytearray()
    for pos in positions:
        i = pos >> 3
        if i >= len(bits):
            bits.extend(bytes(i+1-len(bits)))
        bits[i] |= 1 << (pos & 7)
    return bytes(bits)


def compile_index(db, rows, today=None):
    """Stream normalized public rows into a fresh private build database."""
    today = today or date.today()
    cutoff = str(today-timedelta(days=items.CONFIG['recent_days']-1))
    db.execute('PRAGMA temp_store=MEMORY')
    db.executescript(SCHEMA)
    searchable = {}
    choices, postings = {}, defaultdict(lambda:array('I'))
    directory = defaultdict(lambda:[0,0])
    checksum = zlib.crc32(str(today).encode())
    last = '9999'
    for pos, r in enumerate(rows,1):
        kind = r['kind']
        if kind not in items.LISTS.values() or r['status']=='duplicate':
            continue
        if (r['updated'] or '') > last:
            raise ValueError('Expected public items in descending update order')
        last = r['updated'] or ''
        if not re.fullmatch('/en/'+kind+r's/(?:[a-z0-9][a-z0-9-]*/)+', r['url']):
            raise ValueError('Invalid public item URL')
        for alias in r.get('alias_urls',()):
            db.execute('INSERT INTO alias VALUES(?,?)',(alias,r['url']))
        body = items.dump(r)
        checksum = zlib.crc32(body.encode(),checksum)
        db.execute('INSERT INTO item VALUES(?,?,?)',(pos,r['url'],body))
        labels = []
        created = int((r['created'] or '0000-00-00').replace('-',''))
        db.execute('INSERT INTO ordering VALUES(?,?,?,?,?,?)',
                   (pos,-created,created or 99999999,-r['counts']['linked'],
                    -r['counts']['replies'],items.help_rank(r)))
        for tab in items.tabs_for(r,cutoff,str(today)):
            postings[kind,'tab',tab].append(pos)
        if r['counts']['linked']:
            postings[kind,'priority','linked'].append(pos)
        if r['pinned']:
            postings[kind,'priority','pinned'].append(pos)
        if r['needs']==['check']:
            postings[kind,'priority','check'].append(pos)
        for topic in r['topic']:
            count = directory[kind,r['area'],topic]
            count[0] += 1
            count[1] += r['state'] in ('open','active')
        for key,field in FIELDS.items():
            raw = r[field]
            for i,v in enumerate(raw if isinstance(raw,list) else [raw]):
                if not v:
                    continue
                pair = kind,key,v
                if pair not in choices:
                    if key=='person':
                        name = v.replace('-',' ').title()
                        choices[pair] = (name,items.label('fa',name))
                    else:
                        choices[pair] = tuple(items.options([r],lang)[key][v] for lang in ('en','fa'))
                    if key in ('area','topic','project','person'):
                        searchable[pair] = fold(' '.join(choices[pair]))
                if pair in searchable:
                    labels.append(searchable[pair])
                postings[pair].append(pos)
        db.execute('INSERT INTO words(rowid,family,title,summary) VALUES(?,?,?,?)',(pos,kind,*terms(r,labels)))
    for pair,positions in postings.items():
        # A rare pen name should cost a few bytes even at the end of a release.
        packed = (b's'+positions.tobytes() if len(positions)<32 else b'd'+zlib.compress(bitmap(positions),1))
        if pair[1] in ('person','topic','area','project'):
            db.execute('INSERT INTO names VALUES(?,?,?,?,?)',(*pair,*map(fold,choices[pair])))
        db.execute('INSERT INTO facet VALUES(?,?,?,?,?,?,?)',
                   (*pair,*choices.get(pair,('','')),len(positions),packed))
    db.executemany('INSERT INTO directory VALUES(?,?,?,?,?)',((*key,*counts) for key,counts in directory.items()))
    for column in SORTS.values():
        db.execute(f'CREATE INDEX order_{column} ON ordering({column},pos)')
    db.execute('INSERT INTO snapshot VALUES(?)',(f'{checksum:x}',))
    db.commit()


def open_index(path):
    return sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro', uri=True)


def positions(bits, after, limit, reverse=False):
    """Seek straight to a byte in the selection. Skip runs of zeroes in C."""
    data = bits.to_bytes((bits.bit_length()+7)//8,'little')
    if reverse:
        data = data[::-1]
    offset = max(0,len(data)-1-((after-1)>>3)) if reverse else (after+1)>>3
    for match in NONZERO.finditer(data,offset):
        i = len(data)-1-match.start() if reverse else match.start()
        value = data[match.start()]
        while value:
            low = 1 << (value.bit_length()-1) if reverse else value & -value
            pos = i*8 + low.bit_length()-1
            if (pos<after if reverse else pos>after):
                yield pos
                limit -= 1
                if not limit:
                    return
            value -= low


class Catalog:
    def __init__(self, db):
        self.db = db
        def compare(a,b):
            a,b = natural(a),natural(b)
            return (a>b)-(a<b)
        db.create_collation('human',compare)
        db.execute('PRAGMA query_only=ON')
        self.version = db.execute('SELECT version FROM snapshot').fetchone()[0]
        self.mask = lru_cache(256)(self._mask)
        self.search = lru_cache(96)(self._search)
        self.labels = lru_cache(64)(self._labels)

    def _mask(self,kind,key,value):
        row = self.db.execute('SELECT bits FROM facet WHERE kind=? AND field=? AND value=?',
                              (kind,key,value)).fetchone()
        if not row:
            return 0
        data = row[0]
        raw = bitmap(array('I',data[1:])) if data.startswith(b's') else zlib.decompress(data[1:])
        return int.from_bytes(raw,'little')

    def _labels(self,kind,key,lang):
        # Large vocabularies use the prefix finder, never a million-option select.
        return {v:fa if lang=='fa' else en for v,en,fa in self.db.execute(
                'SELECT value,en,fa FROM facet WHERE kind=? AND field=? LIMIT 81',(kind,key))}

    def directory(self,kind,area,lang,after='',limit=40,term=''):
        label = 'fa' if lang=='fa' else 'en'
        args = [kind,area]
        where = "d.kind=? AND d.area=?"
        if after:
            row = self.db.execute(
                f"SELECT d.total,f.{label} FROM directory d JOIN facet f ON f.kind=d.kind "
                "AND f.field='topic' AND f.value=d.topic WHERE d.kind=? AND d.area=? AND d.topic=?",
                (*args,after)).fetchone()
            if not row:
                raise ValueError('Unknown topic')
            where += f" AND (-d.total,f.{label} COLLATE human,d.topic)>(?,?,?)"
            args.extend([-row[0],row[1],after])
        if fold(term):
            where += " AND d.topic IN (SELECT value FROM names WHERE names MATCH ?)"
            args.append(f'family:"{kind}" AND field:"topic" AND {{en fa}}:"{fold(term)}"*')
        rows = list(self.db.execute(
            f"SELECT d.topic,f.{label},d.total,d.opened FROM directory d JOIN facet f "
            "ON f.kind=d.kind AND f.field='topic' AND f.value=d.topic "
            f"WHERE {where} ORDER BY d.total DESC,f.{label} COLLATE human,d.topic LIMIT ?",
            (*args,limit+1)))
        return rows[:limit],len(rows)>limit

    def top_topics(self,kind,lang,limit):
        opened = self.mask(kind,'tab','open')
        for value,en,fa,total in self.db.execute(
                "SELECT value,en,fa,total FROM facet WHERE kind=? AND field='topic' "
                "ORDER BY total DESC,value LIMIT ?",(kind,limit)):
            yield value,fa if lang=='fa' else en,total,bool(opened & self.mask(kind,'topic',value))

    def lookup(self,kind,field,lang,term,limit=20):
        q = fold(term)
        if field not in ('topic','project','area','person') or not q:
            return {}
        expr = f'family:"{kind}" AND field:"{field}" AND {{en fa}}:"{q}"*'
        label = 'fa' if lang=='fa' else 'en'
        return dict(self.db.execute(
            f"SELECT value,{label} FROM facet WHERE kind=? AND field=? AND value IN "
            f"(SELECT value FROM names WHERE names MATCH ?) ORDER BY {label} COLLATE human LIMIT ?",
            (kind,field,expr,limit)))

    def matches(self,kind,q,lang):
        results = []
        for field in ('area','topic','person','project'):
            for value,title in self.lookup(kind,field,lang,q,1).items():
                mask = self.mask(kind,field,value)
                url = f'/{lang}/{kind}s/?{field}={value}'
                if not mask & self.mask(kind,'tab','open'):
                    url += '&tab=closed'
                results.append(dict(title=title,url=url,count=mask.bit_count(),
                                    category=items.label(lang,'People' if field=='person' else field)))
        return results

    def _search(self,kind,q):
        if not q:
            return 0
        # Quoted normalized words only. The last word can be incomplete.
        field = '{title summary}'
        expression = f'family:"{kind}" AND {field}:('+' AND '.join('"'+s+'"' for s in q.split())+'*)'
        hits = self.db.execute('SELECT rowid FROM words WHERE words MATCH ? ORDER BY rowid',(expression,))
        return int.from_bytes(bitmap(i for i, in hits),'little')

    def data(self,pos):
        return json.loads(self.db.execute('SELECT body FROM item WHERE pos=?',(pos,)).fetchone()[0])

    def by_url(self,url):
        result = self.db.execute('SELECT body FROM item WHERE url=?',(url,)).fetchone()
        return json.loads(result[0]) if result else None

    def suggestions(self,kind,q,lang):
        q = fold(q)
        if len(q)<2 or len(q)>120:
            return []
        base = f'/{lang}/{kind}s/'
        results = self.matches(kind,q,lang)
        # Bound prefix completion independently of how many items contain the word.
        expr = f'family:"{kind}" AND title:('+' AND '.join('"'+s+'"' for s in q.split())+'*)'
        titles = [self.data(i) for i, in self.db.execute('SELECT rowid FROM words WHERE words MATCH ? LIMIT 12',(expr,))]
        titles.sort(key=lambda r: q not in [fold(r['title']),fold(r.get('title_fa') or '')])
        for r in titles[:5]:
            title = items.local(r,'title',lang)
            if lang=='fa' and 'fa' not in r['languages']:
                title += ' '+items.label(lang,'(in English)')
            results.append(dict(title=title,url=items.href(r,lang),category=items.label(lang,r['area'])))
        return results

    def ordered(self,mask,sort,after,limit,reverse=False):
        if not mask:
            return
        if sort not in SORTS:
            yield from positions(mask,after or (mask.bit_length() if reverse else 0),limit,reverse)
            return
        column = SORTS[sort]
        marker = self.db.execute(f'SELECT {column} FROM ordering WHERE pos=?',(after,)).fetchone()
        boundary = (marker[0] if marker else (2**63-1 if reverse else -2**63),after)
        if mask.bit_count()<4096:
            # For a rare phrase, seek its positions instead of walking the entire sort index.
            ids = list(positions(mask,0,4096))
            values = [(self.db.execute(f'SELECT {column} FROM ordering WHERE pos=?',(i,)).fetchone()[0],i)
                      for i in ids]
            yield from [i for value,i in sorted(values,reverse=reverse)
                        if ((value,i)<boundary if reverse else (value,i)>boundary)][:limit]
        else:
            data = mask.to_bytes((mask.bit_length()+7)//8,'little')
            self.db.create_function('selected',1,lambda i: i>>3<len(data) and bool(data[i>>3] & (1<<(i&7))))
            op,direction = ('<','DESC') if reverse else ('>','ASC')
            sql = (f'SELECT pos FROM ordering WHERE ({column},pos){op}(?,?) AND selected(pos) '
                   f'ORDER BY {column} {direction},pos {direction} LIMIT ?')
            yield from (i for i, in self.db.execute(sql,(*boundary,limit)))

    def query(self,kind,params,lang='en'):
        """params is parse_qs output. Counts exclude their own facet."""
        def one(key, default=''):
            return params.get(key,[default])[0]
        tab, sort = one('tab','open'), one('sort','active')
        if kind not in items.LISTS.values() or tab not in items.list_tabs(kind) or sort not in items.SORTS:
            raise ValueError('Invalid view')
        if len(one('q'))>120:
            raise ValueError('Query too long')
        tabs = {t:self.mask(kind,'tab',t) for t in items.list_tabs(kind)}
        base = tabs['open'] | tabs['closed']
        if one('q').strip():
            base &= self.search(kind,fold(one('q')))
        filters = {}
        if one('priority'):
            if one('priority') not in ('pinned','linked'):
                raise ValueError('Unknown priority')
            filters['priority'] = self.mask(kind,'priority',one('priority'))
        for key in FIELDS:
            if key in params:
                values = 0
                for v in params[key]:
                    values |= self.mask(kind,key,v)
                filters[key] = values

        def filtered(except_key=None):
            bits = base
            for key,mask in filters.items():
                if key!=except_key:
                    bits &= mask
            return bits
        matches = filtered()
        counts = {t:(matches & mask).bit_count() for t,mask in tabs.items()}
        selected = matches & tabs[tab]
        facets = {}
        for key in items.FACETS:
            if one('lookup'):
                if key!=one('lookup'):
                    continue
                values = self.lookup(kind,key,lang,one('term'))
            else:
                values = dict(list(self.labels(kind,key,lang).items())[:80])
            for v in params.get(key,[]):
                if v not in values:
                    record = self.db.execute('SELECT en,fa FROM facet WHERE kind=? AND field=? AND value=?',
                                             (kind,key,v)).fetchone()
                    if record:
                        values[v] = record[lang=='fa']
            scope = (filtered(key) & tabs[tab]) if key in filters else selected
            if values:
                facets[key] = {v:(label,(scope & self.mask(kind,key,v)).bit_count())
                               for v,label in values.items()}
        pin = tab=='open' and not (filters or one('q') or 'sort' in params)
        front = self.mask(kind,'priority','pinned') if pin else 0
        if tab=='help' and sort=='active':
            front = ~self.mask(kind,'priority','check')
        groups = [selected & front,selected & ~front]
        view = (kind,tab,sort,pin,one('q'),sorted((k,params[k]) for k in filters))
        tag = self.version+'-'+format(zlib.crc32(items.dump(view).encode()),'x')
        start = 0
        after = 0
        group = 0
        reverse = False
        if one('cursor'):
            parts = one('cursor').split('.')
            if len(parts)!=5 or parts[0]!=tag or parts[1] not in ('next','prev'):
                raise ValueError('Expired cursor')
            reverse = parts[1]=='prev'
            group,after,start = map(int,parts[2:])
            if (group not in (0,1) or after<1 or after>selected.bit_length()
                    or not (groups[group]>>after)&1 or start%items.SIZE or not 0<start<counts[tab]):
                raise ValueError('Invalid cursor')
        elif one('page'):
            start = min(max(0,int(one('page'))-1)*items.SIZE,max(0,(counts[tab]-1)//items.SIZE)*items.SIZE)
        skip = 0 if after else start
        found = []
        for g in (range(group,-1,-1) if reverse else range(group,2)):
            take = items.SIZE+1-len(found)
            if not take:
                break
            for pos in self.ordered(groups[g],sort,after if g==group else 0,skip+take,reverse):
                if skip:
                    skip -= 1
                else:
                    found.append((g,pos))
        found = found[:items.SIZE]
        if reverse:
            found.reverse()
            start -= items.SIZE
        cursor = previous = ''
        if found and start+items.SIZE<counts[tab]:
            g,pos = found[-1]
            cursor = f'{tag}.next.{g}.{pos}.{start+items.SIZE}'
        if found and start:
            g,pos = found[0]
            previous = f'{tag}.prev.{g}.{pos}.{start}'
        return dict(rows=[self.data(i) for _,i in found],start=start,cursor=cursor,previous=previous,facets=facets,
                    counts=counts,tab=tab,pin=pin)
