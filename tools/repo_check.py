"""Offline release gate for the graph, forge catalog and rendered repository pages."""
from html.parser import HTMLParser
import json
from pathlib import Path
import sys

import yaml

if __package__:
    from . import mirror_projects, paper_catalog
else:
    import mirror_projects
    import paper_catalog

ROOT = Path(__file__).resolve().parents[1]
TABS = ('read', 'issues', 'proposals', 'history', 'source', 'people')


def repositories(root):
    projects = yaml.safe_load((root/'site/map/graph.yml').read_text())['projects']
    mirrors = yaml.safe_load((root/'projects/repos.yml').read_text()) or {}
    repos = {}
    for project in projects:
        slug = project['slug']
        repo = project.get('repo')
        if not repo:
            raise ValueError(f'{slug}: missing project repo')
        if not mirror_projects.on_forge(slug, repo, mirrors):
            raise ValueError(f'{slug}: repo is not on the forge mirror list')
        repos[slug] = repo
    return repos, mirrors


class Navigation(HTMLParser):
    def __init__(self, path, slug):
        super().__init__()
        self.slug = slug
        self.inside = False
        self.links = set()
        self.tabs = []
        self.current = []
        self.feed(path.read_text())
        self.close()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'nav':
            self.inside = ('pw-tabs' in attrs.get('class', '').split()
                           and attrs.get('data-repo') == self.slug)
        if tag == 'a' and attrs.get('href'):
            self.links.add(attrs['href'])
            if self.inside:
                self.tabs.append((attrs.get('data-tab'), attrs['href']))
                if attrs.get('aria-current') == 'page':
                    self.current.append(attrs.get('data-tab'))

    def handle_endtag(self, tag):
        if tag == 'nav':
            self.inside = False


def check(dist, root=ROOT):
    repos, mirrors = repositories(root)
    published = json.loads((dist/'api/papers.json').read_text())['papers']
    for slug, paper in paper_catalog.records(root).items():
        repo = repos.get(slug)
        if not repo or published.get(slug, {}).get('url') != paper['url']:
            raise ValueError(f'{slug}: missing paper or project in build')
        # The separate manuscript repository has its own source audit.
        # Check its rendered pages and links exactly like every other paper.
        separate = slug == 'wlf-propaganda'
        if not separate:
            paper_catalog.bind(slug, paper, repo)
            rel = f'site/projects/{slug}/' + paper_catalog.manuscript(paper)
            if not (root/rel).is_file() or rel not in mirror_projects.ALL_FILES():
                raise ValueError(f'{slug}: missing manuscript in Git')
            if repo != 'osos/osos' and rel not in mirror_projects.collect_all(repo.split('/')[1], mirrors):
                raise ValueError(f'{slug}: manuscript outside mirror paths')
        for lang in ('en', 'fa'):
            reader = paper['url'].replace('/en/', f'/{lang}/')
            base = reader if separate else f'/{lang}/papers/{slug}/'
            routes = {key: reader if key == 'read' else base + key + '/' for key in TABS}
            for active, route in routes.items():
                path = dist/route.strip('/')/'index.html'
                if not path.is_file():
                    raise ValueError(f'{slug}: missing repository page {route}')
                nav = Navigation(path, slug)
                expected = routes.copy()
                if active == 'read':
                    target = dict(nav.tabs).get('read')
                    if target in ('#reading', '#s-abstract', '#paper-summary'):
                        expected['read'] = target
                if nav.tabs != list(expected.items()) or nav.current != [active]:
                    raise ValueError(f'{slug}: incomplete repository navigation at {route}')
                if active == 'source':
                    links = {paper['git'], paper['history'],
                             paper['git'] + '/' + paper_catalog.manuscript(paper)}
                    if not links <= nav.links:
                        raise ValueError(f'{slug}: missing forge links at {route}')
    print(f'Forge coverage checked for {len(repos)} projects and {len(published)} paper records')


if __name__ == '__main__':
    try:
        check(Path(sys.argv[1]))
    except (OSError, ValueError, KeyError) as error:
        sys.exit(f'Repository check failed: {error}')
