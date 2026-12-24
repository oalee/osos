"""Offline regression fixtures, or check every public page with test_navigation.py DIST."""
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import dashboard_export
import topbar_nav
import versions_lib

SECTIONS = ['learn', 'problems', 'research', 'people', 'about']
NAV = re.compile(r'<script>window\.OSOS_NAV=(.*?)</script>')
REDIRECT = re.compile(r'<meta\s+http-equiv=["\']?refresh\b', re.I)


def check_pages(root):
    pages = {}
    errors = []
    for path in root.rglob('*.html'):
        source = path.read_text(encoding='utf-8')
        # Reader fragments are inserted into an existing page with its own bar.
        if REDIRECT.search(source) or not re.search(r'<(?:html|body)\b', source, re.I):
            continue
        url = '/' + path.relative_to(root).as_posix().removesuffix('index.html')
        lang = 'fa' if url.startswith('/fa/') else 'en'
        other = 'en' if lang == 'fa' else 'fa'
        if not re.search(r'<html\b[^>]*\blang="' + lang + '"', source, re.I):
            errors.append(f'{url} missing or inconsistent document language')
        matches = NAV.findall(source)
        if (len(matches) != 1 or source.count('/assets/osos-topbar.js') != 1 or
                source.count('/assets/osos-topbar.css') != 1 or topbar_nav.TAG not in source or
                source.index('window.OSOS_NAV=') > source.index('/assets/osos-topbar.js')):
            errors.append(f'{url} needs exactly one shared navigation before the bar loads')
            continue
        data = json.loads(matches[0])
        if [door['id'] for door in data['doors']] != SECTIONS or not data.get('contribute'):
            errors.append(f'{url} missing sections or Contribute')
            continue
        targets = [d['target'] for d in data['doors'] + [data['contribute']]]
        if not all(t.startswith(f'/{lang}/') for t in targets):
            errors.append(f'{url} wrong menu language')
        alternate = re.search(r'<link rel="alternate" hreflang="' + other + r'" href="([^"]+)"', source)
        target = data.get('language', {}).get('href')
        if not target and alternate:
            target = urlsplit(alternate[1]).path
        pages[url] = (other, target, targets)

    for url, (other, target, targets) in pages.items():
        if target not in pages or pages[target][0] == other:
            errors.append(f'{url} invalid language target {target}')
        elif url.startswith(('/en/', '/fa/')):
            twin = f'/{other}/' + url[4:]
            if twin in pages and target != twin:
                errors.append(f'{url} misses its mirror {twin}')
        for link in targets:
            if link not in pages:
                errors.append(f'{url} missing menu destination {link}')
    print(f'Navigation checked on {len(pages)} public pages')
    if not pages:
        errors.append('No public pages checked')
    return errors


class Navigation(unittest.TestCase):
    def test_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for lang in ('en', 'fa'):
                for path in ('', 'learn', 'problems', 'projects', 'papers', 'people', 'about',
                             'contribute', 'projects/sample', 'roadmap', 'dashboard'):
                    file = root / lang / path / 'index.html'
                    file.parent.mkdir(parents=True, exist_ok=True)
                    file.write_text(f'<html lang="{lang}"><head></head><body></body></html>')
            stub = root / 'fa/projects/sample/index.html'
            stub.write_text('<meta http-equiv="refresh" content="0;url=/en/projects/sample/">')
            split = root / 'en/papers/index.html'
            split.write_text('<html lang="en"><head><link rel="stylesheet" href="/assets/osos-topbar.css">'
                             '</head><body><script src="/assets/osos-topbar.js"></script></body></html>')
            # A filtered page may inherit a more general alternate link.
            (root/'en/roadmap/index.html').write_text(
                '<html lang="en"><head><link rel="alternate" hreflang="fa" href="/fa/"></head><body></body></html>')
            for _ in range(2):
                subprocess.run([sys.executable, '-B', ROOT / 'tools/inject_topbar.py', root], check=True)
            data = json.loads(NAV.search((root/'en/projects/sample/index.html').read_text())[1])
            self.assertEqual(data['language'], {'href': '/fa/projects/', 'fallback': True})
            for lang in ('en', 'fa'):
                (root/lang/'dashboard/index.html').write_text(
                    dashboard_export.build(lang, [], versions_lib.words(), {}, root))
            self.assertEqual(check_pages(root), [])
            split.write_text(split.read_text().replace(topbar_nav.TAG, ''))
            self.assertTrue(any('/en/papers/' in e for e in check_pages(root)))


if __name__ == '__main__':
    if len(sys.argv) == 2 and Path(sys.argv[1]).is_dir():
        issues = check_pages(Path(sys.argv[1]))
        if issues:
            sys.exit('\n'.join(issues[:20]) + f'\n{len(issues)} navigation issues')
    else:
        unittest.main()
