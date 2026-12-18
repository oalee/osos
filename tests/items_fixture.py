"""Generate deterministic normalized rows without network, users or editor data."""
from datetime import date, timedelta
import json
import sys


def generate(size=5000):
    for i in range(size):
        day = date(2026,1,1) + timedelta(days=i % 200)
        yield dict(kind='idea', status=('open','proposed')[i%2], title=f'Learning together {i}',
                   title_fa=f'یادگیری گروهی {i}', summary='How people can share their work and learn from other projects.',
                   summary_fa='چگونه می‌توان از کار دیگران آموخت؟', projects=[f'Study {i%40}'],
                   topics=[f'Topic {i%80}',f'Field {i%10}'], languages=['en','fa'],
                   review='reviewed' if i%7 else 'draft', created=str(day), updated=str(day+timedelta(days=i%10)),
                   counts=dict(answers=i%7, linked=i%29, contributors=i%4, facts=0, positions=0),
                   url=f'/en/ideas/entry/learning-together-{i}/')


if __name__ == '__main__':
    json.dump(list(generate()), sys.stdout, ensure_ascii=False)
