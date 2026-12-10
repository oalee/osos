#!/usr/bin/env python3
"""Remove CriticMarkup (comments and suggestions of the OSOS editor) from Markdown before the site build.

mystmd prints CriticMarkup literally, so the build must run on stripped copies.

  strip_critic.py FILE_OR_DIR... [--accept] [--check]

  default   pending suggestions are REJECTED (the published text is the text without them), comments are removed,
            highlighted text is kept:  {++a++} -> ''   {--a--} -> a   {~~a~>b~~} -> a   {==a==}{>>c<<} -> a   {>>c<<} -> ''
  --accept  pending suggestions are ACCEPTED:  {++a++} -> a   {--a--} -> ''   {~~a~>b~~} -> b
  --check   only list the files that contain markup (exit 1 if any), change nothing
  --out DIR copy the (single) input directory to DIR with stripped files instead of editing in place

Directories are searched for *.md (skipping _build, node_modules and dot folders). Front matter, fenced code
and inline code are left alone. Run it on a build work tree or a copy, never on the editor's source files.
"""
import re, shutil, sys
from pathlib import Path

NB = r'(?:(?!\n[ \t]*\n)[\s\S])*?'
CAP = '(' + NB + ')'
RE = re.compile(
    r'\{\+\+' + CAP + r'\+\+\}|\{--' + CAP + r'--\}|\{~~' + CAP + '~>' + CAP + r'~~\}|\{==' + CAP + r'==\}(?:\{>>' + NB + r'<<\})*|\{>>' + NB + r'<<\}')


def protected(text):
    zones, pos = [], 0
    lines = text.split('\n')
    i = 0
    if lines[0] == '---':
        j = 1
        while j < len(lines) and not re.match(r'---\s*$', lines[j]):
            j += 1
        if j < len(lines):
            end = sum(len(l) + 1 for l in lines[:j]) + len(lines[j])
            zones.append((0, end)); i = j + 1; pos = end + 1
    fence = None; fstart = 0
    for l in lines[i:]:
        if fence:
            m = re.match(r'\s{0,3}(`{3,}|~{3,})\s*$', l)
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence):
                zones.append((fstart, pos + len(l))); fence = None
        else:
            m = re.match(r'\s{0,3}(`{3,}|~{3,})', l)
            if m:
                fence, fstart = m.group(1), pos
            else:
                for c in re.finditer(r'(`+)[^`\n]*?\1(?!`)', l):
                    zones.append((pos + c.start(), pos + c.end()))
        pos += len(l) + 1
    if fence:
        zones.append((fstart, len(text)))
    return zones


def strip(text, accept=False):
    zones = protected(text)
    def sub(m):
        if any(a <= m.start() < b for a, b in zones):
            return m.group(0)
        add, dele, old, new, hl = m.group(1), m.group(2), m.group(3), m.group(4), m.group(5)
        if add is not None: return add if accept else ''
        if dele is not None: return '' if accept else dele
        if old is not None: return new if accept else old
        if hl is not None: return hl
        return ''
    return RE.sub(sub, text)


def files(paths):
    for p in map(Path, paths):
        if p.is_dir():
            for f in sorted(p.rglob('*.md')):
                rel = f.relative_to(p).parts
                if not any(x in ('_build', 'node_modules') or x.startswith('.') for x in rel):
                    yield f
        elif p.is_file():
            yield p


def main(argv):
    accept = '--accept' in argv
    check = '--check' in argv
    out = None
    if '--out' in argv:
        k = argv.index('--out'); out = Path(argv[k + 1]); argv = argv[:k] + argv[k + 2:]
    paths = [a for a in argv if not a.startswith('--')]
    if not paths:
        print(__doc__); return 2
    if out:
        src = Path(paths[0])
        if out.exists(): shutil.rmtree(out)
        shutil.copytree(src, out, ignore=shutil.ignore_patterns('_build', 'node_modules', '.git'))
        paths = [str(out)]
    found = 0
    for f in files(paths):
        t = f.read_text(encoding='utf-8')
        s = strip(t, accept)
        if s != t:
            found += 1
            if check: print(f)
            else: f.write_text(s, encoding='utf-8')
    if not check: print(f'strip_critic: {found} file(s) changed', file=sys.stderr)
    return 1 if (check and found) else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
