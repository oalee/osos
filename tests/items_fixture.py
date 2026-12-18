"""Invented normalized records for offline list tests."""
from datetime import date, timedelta
import json
import sys


def generate(size=10000,kind='idea'):
    for i in range(size):
        day = date.today()-timedelta(days=i%200)
        uid=f'{kind}-{i}'
        yield dict(id=uid,kind=kind,status='open',state='open',needs=['sources'] if i%5!=4 else ['check'],
                   pinned=False,writer='example',origin='paper' if kind=='question' else '',
                   area='science' if i%3 else 'education',title=f'Learning together {i}',
                   title_fa=f'یادگیری گروهی {i}',summary='How people can share their work and learn from other projects.',
                   summary_fa='چگونه می‌توان از کار دیگران آموخت؟',projects=[f'Study {i%40}'],project=[f'study-{i%40}'],
                   topic=[f'topic-{i%80}'],topics=[f'Topic {i%80}'],languages=['en','fa'],people=[],
                   review='draft',created=str(day),updated=str(day),
                   counts=dict(replies=0,metoo=i%4,answers=i%7,linked=i%29,contributors=i%4,facts=0,positions=0),
                   url=f'/en/{kind}s/{uid}/')


if __name__ == '__main__':
    json.dump(list(generate()),sys.stdout,ensure_ascii=False)
