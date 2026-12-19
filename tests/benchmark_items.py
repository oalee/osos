"""Generate and benchmark an isolated SQLite release. Default 1M items in memory."""
import argparse
from datetime import date, timedelta
from math import ceil
from pathlib import Path
import sqlite3
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from item_query import compile_index, items, open_index
from item_service import Reader


def synthetic(size):
    areas = list(items.AREAS)
    days = [str(date.today()-timedelta(days=i)) for i in range(365)]
    for i in range(size):
        kind = ('idea','question','problem')[i%3]
        uid = f'sample-{i}'
        day = days[i*365//size]
        topic = (i*37//7)%61
        project = (i//11)%43
        closed = i%13==0
        yield dict(id=uid, kind=kind, url=f'/en/{kind}s/{uid}/',
                   title=f'Learning from study {i} in region {topic}', title_fa=f'یادگیری از مطالعه {i} در منطقه {topic}',
                   summary=f'Can we share results across schools in district {project}?',
                   summary_fa=f'چگونه می‌توان نتیجه را در مدرسه‌های ناحیه {project} به اشتراک گذاشت؟',
                   people=[f'researcher-{i%997}'], area=areas[i%len(areas)],
                   status='answered' if closed else 'open', state='done' if closed else 'open',
                   created=days[min(364,i*365//size+i%23)], updated=day,
                   projects=[f'School {project}'],project=[f'school-{project}'],
                   topics=[f'Region {topic}'],topic=[f'region-{topic}'],
                   origin='paper' if kind=='question' else '', languages=['en','fa'],
                   review='reviewed' if closed else 'draft', writer='', pinned=False,
                   needs=[('sources','check','proposal','view')[i%4]] if i%7 else [],
                   counts=dict(facts=0,replies=i%15,metoo=i%3,linked=i%61,answers=int(closed),
                               positions=0,contributors=1))


def benchmark(db,size,rounds):
    reader = Reader(db)
    c = reader.catalog
    n = db.execute('SELECT count(*) FROM item').fetchone()[0]
    assert n==size
    areas = list(items.AREAS)
    cursor = {}
    timings = {k:[] for k in ('browse','search','facets','discussed','help')}
    html_times = {k:[] for k in timings}
    for i in range(rounds):
        kind = ('idea','question','problem')[i%3]
        lang = 'fa' if i%2 else 'en'
        number = str(100+i*17)
        if lang=='fa':
            number = items.persian(number)
        search = ('مطالعه ' if lang=='fa' else 'study ')+number
        if i%5==0:
            search = 'يادگيري' if lang=='fa' else 'learning'
            c.search.cache_clear()
        for case,params in [('browse',{'cursor':[cursor.get(kind,'')]}),
                            ('discussed',{'sort':['discussed']}),
                            ('help',{'sort':['help']}),
                            ('search',{'q':[search]}),
                            ('facets',{'area':[areas[i%5]],'tab':['help'],
                                       'needs':[['sources','check','view'][i%3]],'project':[f'school-{i%43}']})]:
            t = time.perf_counter()
            result = c.query(kind,params,lang)
            timings[case].append(1000*(time.perf_counter()-t))
            if case=='search':
                c.search.cache_clear()
            t = time.perf_counter()
            page = reader.page(lang,kind+'s',params)
            html_times[case].append(1000*(time.perf_counter()-t))
            assert page.count('class="item-row"')==len(result['rows'])
            if case=='browse':
                cursor[kind] = result['cursor']
            if case in ('discussed','help'):
                assert result['rows']==items.order(result['rows'],case)
            if size>=1_000_000:
                assert result['rows'],(case,i)
            assert len(result['rows'])<=items.SIZE
            assert all(r['kind']==kind for r in result['rows'])
            if case=='facets':
                assert all(r['area']==areas[i%5] and r['project']==params['project'] and
                           r['needs']==params['needs'] for r in result['rows'])
    for case,times in timings.items():
        p95 = sorted(times)[ceil(.95*rounds)-1]
        rendered = sorted(html_times[case])[ceil(.95*rounds)-1]
        print(f'{case} n={rounds} p95 {p95:.1f} ms, max {max(times):.1f} ms, with HTML p95 {rendered:.1f} ms')
        assert max(p95,rendered) < (750 if case=='search' else 200), case


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--size',type=int,default=1_000_000)
    parser.add_argument('--rounds',type=int,default=36)
    parser.add_argument('--database',type=Path,help='Keep a new scratch database for local runner tests')
    args = parser.parse_args()
    if args.database:
        args.database.touch(exist_ok=False)
    db = sqlite3.connect(args.database or ':memory:')
    start = time.monotonic()
    compile_index(db,synthetic(args.size))
    print(f'{args.size:,} rows in {time.monotonic()-start:.1f}s',flush=True)
    if args.database:
        db.close()
        db = open_index(args.database)
    benchmark(db,args.size,args.rounds)
    db.close()
