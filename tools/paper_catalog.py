"""One paper per project. Both standalone and MyST readers use the project's forge."""
from pathlib import Path
import re

import yaml


def records(root):
    papers = {path.parent.name: yaml.safe_load(path.read_text())
              for path in sorted((root / 'site/projects').glob('*/paper.yml'))}
    existing = yaml.safe_load((root / 'site/map/papers.yml').read_text()) or {}
    if existing.keys() & papers.keys():
        raise ValueError('Each project must have one canonical paper view')
    papers.update(existing)
    for slug, paper in papers.items():
        paper.setdefault('url', f'/en/papers/{slug}/')
        if (not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', slug)
                or not re.fullmatch(r'/en/(?:papers/)?[a-z0-9-]+/', paper['url'])):
            raise ValueError(f'{slug}: invalid paper route')
    return papers


def manuscript(paper):
    """MyST compiles the Markdown file named after the reader route."""
    return paper.get('source') or Path(paper['url']).name + '.md'


def bind(slug, paper, repo):
    """Mirrors preserve project paths. Never guess a repository from a slug."""
    folder = f'site/projects/{slug}'
    base = f'/git/{repo}'
    for name in (manuscript(paper), paper.get('code')):
        if name is not None and not re.fullmatch(r'[\w-][\w.-]*', name):
            raise ValueError(f'{slug}: invalid paper filename')
    paper['git'] = f'{base}/src/branch/main/{folder}'
    paper['history'] = f'{base}/commits/branch/main/{folder}/' + manuscript(paper)
    if paper.get('code'):
        paper['code_url'] = paper['url'] + paper['code']
    else:
        paper.setdefault('code_url', base)
