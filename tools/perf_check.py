"""Offline cold-load estimate. Requires lxml, Pillow and PyYAML.

One document, empty cache, gzip text, 360 CSS px at 2x. No JS execution.
Includes static imports, eager images, preloads and OSOS project strip data.
CSS backgrounds and first font sources are conservative (skip unused KaTeX).
Unused candidates are static DOM hints, never proof that code can be removed.
"""
import argparse
from collections import Counter, defaultdict
from functools import lru_cache
import gzip
import json
from pathlib import Path
import posixpath
import re
from urllib.parse import unquote, urljoin, urlsplit

from lxml import html
from PIL import Image
import yaml

ROOT = Path(__file__).resolve().parents[1]
BUDGET = Path(__file__).with_name('perf_budgets.yml')
ORIGIN = 'https://ososcience.duckdns.org'
URL = re.compile(r'''url\(\s*["']?([^"')]+)''', re.I)
RULE = re.compile(r'([^{}]+)\{([^{}]*)\}')
HOOK = re.compile(r'''\b(getElementById|querySelector(?:All)?)\(\s*["']([.#]?[\w-]+)["']\s*\)''')
IMPORT = re.compile(r'''(?:\bimport\s*|\bfrom\s*)["']((?:\.{0,2}/)[^"']+)["']''')


def kind(path):
    path = re.sub(r'^/(en|fa)/', '/', path)
    section = path.strip('/').split('/')[0] or 'home'
    return 'paper-chapter' if re.match(r'wlf-paper-\d', section) else section


def pixels(value):
    match = re.fullmatch(r'(\d+)(?:px)?', value.strip())
    return int(match[1]) if match else 0


@lru_cache(maxsize=256)
def rules(css):
    return RULE.findall(re.sub(r'/\*.*?\*/', '', css, flags=re.S))


def absent(selector, dom):
    return ':' not in selector and all(set(re.findall(r'[.#][\w-]+', alt)) - dom
                                       for alt in selector.split(','))


def math_faces(css, dom):
    """Match KaTeX family/style rules to classes present in this document."""
    if '.katex' not in dom:
        return set()
    used = {'KaTeX_Main-Regular'}
    for selector, body in rules(css):
        family = re.search(r'font-family:\s*(KaTeX_\w+)', body)
        if family and '@font-face' not in selector and not absent(selector, dom):
            style = 'Bold' if 'font-weight:700' in body else ''
            if 'font-style:italic' in body:
                style += 'Italic'
            used.add(family[1] + '-' + (style or 'Regular'))
    return used


def mobile_source(img, display):
    candidates = []
    for item in img.get('srcset', '').split(','):
        parts = item.split()
        if len(parts) == 2 and re.fullmatch(r'\d+(?:\.\d+)?[wx]', parts[1]):
            value = float(parts[1][:-1])
            candidates.append((value if parts[1].endswith('x') else value / display, parts[0]))
    if not candidates:
        return img.get('src', '')
    return next((url for scale, url in sorted(candidates) if scale >= 2), max(candidates)[1])


def audit(root, limits, *, routes=None, variants=None, extra_data=None, include_lazy=False):
    root = root.resolve()

    @lru_cache(None)
    def asset(path):
        if variants and path.startswith('/variants/video/') and path.endswith(('.jpg', '.webp')):
            folder = variants.resolve() / 'video'
            file = (folder / path.removeprefix('/variants/video/')).resolve()
            return file if file.is_relative_to(folder) and file.is_file() else None
        file = (root / path.lstrip('/')).resolve()
        if not file.is_relative_to(root) or not file.is_file():
            return None
        if file.name in ('invites.local.txt', '.privacy-words.txt') or 'token' in str(file.relative_to(root)).lower():
            return None
        return file

    @lru_cache(maxsize=512)
    def payload(file, compress):
        raw = file.read_bytes()
        if compress:
            return len(gzip.compress(raw, 6, mtime=0)), raw.decode('utf8', 'replace')
        return len(raw), ''

    @lru_cache(None)
    def dimensions(file):
        try:
            with Image.open(file) as im:
                return im.size
        except (OSError, Image.DecompressionBombError):
            return 0, 0

    def page(path):
        route = path.removesuffix('index.html') if path.endswith('/index.html') else path
        size, source = payload(asset(path), True)
        doc = html.document_fromstring(source or '<html/>')
        dom = set()
        for node in doc.iter('*'):
            dom.add(node.tag)
            dom.update('.' + c for c in node.get('class', '').split())
            if node.get('id'):
                dom.add('#' + node.get('id'))
        weights = dict(html=size, css=0, js=0, fonts=0, images=0, data=0)
        seen = set()
        issues = defaultdict(list)
        scripts = []
        styles = []
        base = urljoin(route, next(iter(doc.xpath('//base/@href')), ''))

        def resolve(parent, ref):
            u = urlsplit(urljoin(urljoin(ORIGIN, parent), ref))
            if u.scheme not in ('http', 'https'):
                return None
            if u.netloc != urlsplit(ORIGIN).netloc:
                return u.scheme + '://' + u.netloc + u.path
            return posixpath.normpath(unquote(u.path)) + ('?' + u.query if u.query else '')

        def add(parent, ref, group):
            if not ref or ref.startswith('#'):
                return
            url = resolve(parent, ref)
            if not url or url in seen:
                return
            seen.add(url)
            if not url.startswith('/'):
                issues['external'].append(url)
                return
            file = asset(url.partition('?')[0])
            if not file:
                issues['missing'].append(url)
                return
            n, code = payload(file, group in ('css', 'js', 'data') or file.suffix == '.svg')
            weights[group] += n
            if group == 'css':
                styles.append((url, code))
            if group == 'js':
                scripts.append((url, code))
                if url == '/en/_app/case.js' and re.fullmatch(r'/(en|fa)/case/[^/]+/', route):
                    panel = 'case-panel.json' if 'case-panel.json' in code else 'content.json'
                    for ref in (panel, 'paper-blocks.json', '/api/doors.json'):
                        add(url, ref, 'data')
                if url.partition('?')[0] == '/assets/osos-doors.js':
                    add(url, '/api/doors.json', 'data')

        for ref in (extra_data or {}).get(route, ()):
            add(base, ref, 'data')
        for link in doc.xpath('//link[@href]'):
            rel = link.get('rel', '').lower().split()
            if 'stylesheet' in rel:
                add(base, link.get('href'), 'css')
            elif 'preload' in rel or 'modulepreload' in rel:
                group = {'font': 'fonts', 'image': 'images', 'style': 'css',
                         'script': 'js'}.get(link.get('as', 'script'))
                if group:
                    add(base, link.get('href'), group)
        for tag in doc.iter('script'):
            typ = tag.get('type', '').lower()
            if typ not in ('', 'text/javascript', 'application/javascript', 'module') or 'nomodule' in tag.attrib:
                continue
            if tag.get('src'):
                add(base, tag.get('src'), 'js')
                if typ != 'module' and not {'defer', 'async'} & set(tag.attrib):
                    issues['blocking'].append(tag.get('src'))
            else:
                scripts.append((base, tag.text or ''))
        # Include literal IDs/classes created by the shell before judging DOM hooks.
        for url, js in scripts:  # static imports append more work, deduplicated by URL
            for ref in IMPORT.findall(js):
                add(url, ref, 'js')
            for key, value in re.findall(r"""\b(id|class|className)["']?\s*[:=]\s*["']([\w -]+)["']""", js):
                dom.update(('#' if key == 'id' else '.') + word for word in value.split())
        for url, js in scripts:
            for method, selector in HOOK.findall(js):
                hook = '#' + selector if method == 'getElementById' else selector
                if hook not in dom:
                    issues['unused_js'].append(url + ' ' + hook)
        for img in doc.iter('img'):
            w, h = (pixels(img.get(k, '')) for k in ('width', 'height'))
            display = min(w or 360, 360)
            for amount, unit in re.findall(r'(?:max-)?width:\s*(\d+)(px|%)', img.get('style', '')):
                display = max(1, min(display, int(amount) * (3.6 if unit == '%' else 1)))
            src = mobile_source(img, display)
            if not w or not h:
                issues['missing_dimensions'].append(src)
            url = resolve(base, src) or ''
            file = asset(url.partition('?')[0]) if url.startswith('/') else None
            if file:
                iw, ih = dimensions(file)
                if iw > 2 * display or (h and ih > 2 * h):
                    issues['oversized'].append(src)
            if include_lazy or img.get('loading', '').lower() != 'lazy':
                add(base, src, 'images')
        for poster in doc.xpath('//video/@poster'):
            add(base, poster, 'images')
        styles.extend((base, s.text or '') for s in doc.iter('style'))
        styles.extend((base, '*{' + s + '}') for s in doc.xpath('//@style') if 'url(' in s)
        for url, css in styles:
            for ref in re.findall(r'''@import\s+(?:url\()?["']?([^"')\s;]+)''', css):
                add(url, ref, 'css')
            faces = math_faces(css, dom)
            for selector, body in rules(css):
                selector = selector.split(';')[-1].strip()
                refs = URL.findall(body)
                if selector.lower() == '@font-face' and refs:
                    font = refs[0]
                    if not re.search(r'font-display\s*:', body, re.I):
                        issues['font_display_missing'].append(font)
                    if not re.search(r'unicode-range\s*:|subset', body, re.I):
                        issues['subset_unconfirmed'].append(font)
                    if 'KaTeX_' not in body or any(face in font for face in faces):
                        add(url, font, 'fonts')
                else:
                    for ref in refs:
                        add(url, ref, 'images')
                    # Only flag lists where every alternative needs an absent class or id.
                    if absent(selector, dom):
                        issues['unused_css'].append(url + ' ' + selector)
        metrics = dict(bytes=sum(weights.values()), requests=1 + len(seen))
        metrics.update({key: len(values) for key, values in issues.items()})
        over = [key for key, limit in limits.items() if metrics.get(key, 0) > limit]
        return dict(route=route, type=kind(route), weights=weights, metrics=metrics,
                    over=over, issues=dict(issues))

    paths = ('/' + f.relative_to(root).as_posix() for f in sorted(root.rglob('*.html')))
    if routes is not None:
        paths = [route + 'index.html' for route in routes]
        for path in paths:
            if not asset(path):
                raise ValueError('Missing page: ' + path)
    pages = [page(path) for path in paths if asset(path)]
    if not pages:
        raise ValueError('No HTML found')
    pages.sort(key=lambda p: -p['metrics']['bytes'])
    hints = defaultdict(lambda: {'unused_css': Counter(), 'unused_js': Counter()})
    for p in pages:
        for key, counts in hints[p['type']].items():
            counts.update(set(p['issues'].get(key, [])))
    return dict(pages=pages, by_type=hints, failures=sum(bool(p['over']) for p in pages))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path, nargs='?', default=ROOT / 'site/_build/staging/html')
    parser.add_argument('--budgets', type=Path, default=BUDGET)
    parser.add_argument('--json', action='store_true', help='all pages, descending by estimated bytes')
    parser.add_argument('--check', action='store_true', help='fail on budget violations or unresolved assets')
    args = parser.parse_args()
    report = audit(args.root, yaml.safe_load(args.budgets.read_text()))
    unresolved = sum(bool({'missing', 'external'} & p['issues'].keys()) for p in report['pages'])
    if args.json:
        print(json.dumps(report, ensure_ascii=False, sort_keys=True))
    else:
        print(len(report['pages']), 'pages,', report['failures'], 'over budget,', unresolved, 'incomplete')
        for p in report['pages'][:10]:
            print(p['metrics']['bytes'], 'bytes', p['metrics']['requests'], 'requests', p['route'], *p['over'])
        print('Use --json for per-page details and unused candidates by type.')
    if args.check and (report['failures'] or unresolved):
        raise SystemExit(1)
