"""Offline release benchmark. No live files, services or accounts."""
import argparse
from datetime import date, timedelta
import json
from math import ceil
from pathlib import Path
import resource
import sqlite3
import sys
import time
import tracemalloc

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from scale_build import compile_index
from scale_live import KINDS, LIMIT, query


def fixture(size):
    days = [str(date(2026, 12, 1) - timedelta(days=i)) for i in range(365)]
    for i in range(size):
        kind = KINDS[i % 4]
        topic = i % 101
        yield dict(kind=kind, title=f'Learning from study {i} in region {topic}',
                   url=f'/en/{kind}s/study-{i}/',
                   summary=f'Can we share results across schools in district {i%113}?',
                   topics=[f'Region {topic}'], languages=['en'] if i%7 else ['en', 'fa'],
                   state='done' if i%13 == 0 else 'active' if i%3 else 'open',
                   created=days[180+i%185], updated=days[i%179],
                   needs=['check'] if i%5 == 0 else ['sources'] if i%3 else [])


def benchmark(db, size, rounds):
    assert db.execute('SELECT count(*) FROM doc').fetchone()[0] == size
    db.execute('PRAGMA query_only=ON')
    cursors = {}
    timings = {}
    for i in range(rounds):
        kind = KINDS[i%4]
        number = (1000 + i * 193 * 4 + i%4) % size
        for name, changes in [
                ('newest', dict(sort='new')), ('active', dict(sort='active')),
                ('help', dict(sort='help')), ('broad', dict(q='learning study')),
                ('selective', dict(q=f'study {number}', sort='help')),
                ('filters', dict(q='schools', state='active', lang='en', needs='yes',
                                 topic=f'Region {i%101}', sort='active')),
                ('similar', dict(suggest=f'Learning from study {number} in region {number%101}'))]:
            if name == 'similar' and kind == 'project':
                continue
            params = dict(kind=kind, **changes)
            if name in ('newest', 'active', 'help', 'broad'):
                params['cursor'] = cursors.get((name, kind), '')
            start = time.perf_counter()
            result = query(db, params)
            payload = json.dumps(result).encode()
            timings.setdefault(name, []).append(1000*(time.perf_counter()-start))
            assert len(payload) < 65536 and len(result['rows']) <= LIMIT
            if size >= 1000000:
                assert result['rows'], (name, i)
                if name in ('selective', 'similar'):
                    assert result['rows'][0]['url'].endswith(f'/study-{number}/')
            cursors[name, kind] = result.get('next')
    for name, samples in timings.items():
        p95 = sorted(samples)[ceil(len(samples)*.95)-1]
        print(f'{name} n={len(samples)} p95 {p95:.2f} ms max {max(samples):.2f} ms')
        assert p95 < 100
    # Keep allocation instrumentation out of the latency samples.
    tracemalloc.start()
    for i in range(rounds):
        json.dumps(query(db, dict(kind=KINDS[i%4], q='learning study', sort='active')))
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    print('Python read peak bytes', peak)
    assert peak < 2000000
    print('Peak RSS KiB', resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--size', type=int, default=1000000)
    parser.add_argument('--rounds', type=int, default=100)
    args = parser.parse_args()
    db = sqlite3.connect(':memory:')
    db.execute('PRAGMA temp_store=MEMORY')
    start = time.perf_counter()
    compile_index(db, fixture(args.size))
    pages, width = (db.execute('PRAGMA '+key).fetchone()[0] for key in ('page_count','page_size'))
    print(f'{args.size:,} in {time.perf_counter()-start:.1f}s, {pages*width:,} bytes', flush=True)
    print("Build peak RSS KiB", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    benchmark(db, args.size, args.rounds)
    db.close()
