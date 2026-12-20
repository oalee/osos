"""Offline cold English page budgets. Pass the built html directory."""
import argparse
from pathlib import Path
from perf_check import audit

SECTIONS = ('vision how-it-works learn wiki video projects papers ideas ideas/page/2 '
            'questions problems people contribute search about governance decisions '
            'finances provenance roadmap dashboard case').split()
TIMELINE = '/en/science-through-time/'


def measure(root, before=False, include_lazy=False):
    routes = ['/en/', '/explore/'] + ['/en/' + section + '/' for section in SECTIONS]
    if (root / 'en/science-through-time/index.html').is_file():
        routes.append(TIMELINE)
    data = {f'/en/{name}/': [f'/en/{name}/labels.json']
            for name in ('ideas', 'questions', 'problems', 'people')}
    data['/en/ideas/page/2/'] = ['/en/ideas/labels.json']
    data['/explore/'] = ['/api/graph-views.json' if before else '/api/graph-people.json']
    if before:
        data['/en/ideas/page/2/'] += ['/api/items/idea.json', '/api/items/idea-summaries.json']
    return audit(root, {}, routes=routes, variants=root.parent / 'variants', extra_data=data,
                 include_lazy=include_lazy)['pages']


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--before', action='store_true', help='include legacy idea paging requests')
    parser.add_argument('--include-lazy', action='store_true')
    args = parser.parse_args()
    print('route html css js fonts images data total requests missing')
    for page in measure(args.root, args.before, args.include_lazy):
        print(page['route'], *page['weights'].values(), page['metrics']['bytes'],
              page['metrics']['requests'], page['issues'].get('missing', []))
