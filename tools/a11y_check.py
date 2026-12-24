"""Offline static audit. Requires lxml. Prints Markdown without modifying the build."""
import argparse
from collections import Counter
from pathlib import Path
import re

from lxml import html

ROOT = Path(__file__).resolve().parents[1]
HIGH = {'alt', 'name', 'label', 'hidden-focus', 'lang', 'contrast'}
LOW = {'target', 'dir'}


def hidden(node):
    return ('hidden' in node.attrib or 'inert' in node.attrib or
            node.tag in ('script', 'style', 'template') or
            re.search(r'display:\s*none|visibility:\s*hidden', node.get('style', '')))


def aria_hidden(node):
    return node.get('aria-hidden', '').lower() == 'true'


def content(node):
    if node.tag == 'img':
        return node.get('alt', '').strip()
    parts = [node.text or '']
    for child in node:
        if isinstance(child.tag, str) and not hidden(child) and not aria_hidden(child):
            parts.append(child.get('aria-label') or content(child))
        parts.append(child.tail or '')
    return ' '.join(parts).strip()


def check_html(source):
    doc = html.document_fromstring(source if source.strip() else '<html></html>')
    ids = {}
    labels = set()
    for el in doc.iter('*'):
        key = el.get('id')
        if key:
            if key in ids:
                yield 'duplicate-id', el.sourceline, key
            ids[key] = el
        if el.tag == 'label' and el.get('for') and content(el):
            labels.add(el.get('for'))

    for attr in ('lang', 'dir'):
        if not doc.get(attr, '').strip():
            yield attr, 1, 'html'
    mains = level = 0
    for el in doc.iter('*'):
        tag = el.tag
        role = el.get('role')
        kind = el.get('type', '').lower()
        tab = el.get('tabindex', '').strip()
        button = tag == 'button' or (tag == 'input' and kind in ('button','submit','reset','image'))
        link = tag in ('a', 'area') and 'href' in el.attrib
        field = tag in ('input','select','textarea') and not button
        focus = (button or link or field or tag in ('summary','iframe') or
                 el.get('contenteditable', 'false') != 'false' or tab or
                 (tag in ('audio','video') and 'controls' in el.attrib))
        heading = re.fullmatch('h[1-6]', tag)
        if not (focus or heading or tag in ('img','nav','main') or
                role in ('main','navigation','link','button')):
            continue
        if tag == 'input' and kind == 'hidden':
            continue
        line = el.sourceline
        hint = tag + '.' + el.get('class', '').split(' ')[0] if el.get('class') else tag
        if (tag == 'img' or (tag == 'input' and kind == 'image')) and 'alt' not in el.attrib:
            yield 'alt', line, hint
        chain = [el, *el.iterancestors()]
        if any(map(hidden, chain)):
            continue
        if focus and not (tag in ('input','button','textarea','select') and 'disabled' in el.attrib):
            if re.fullmatch(r'\+?\d+', tab) and int(tab) > 0:
                yield 'tabindex', line, hint
            if any(map(aria_hidden, chain)):
                yield 'hidden-focus', line, hint
        if any(map(aria_hidden, chain)):
            continue
        if tag == 'main' or role == 'main':
            mains += 1
        if heading:
            current = int(tag[1])
            if current > level + 1:
                yield 'heading', line, f'h{level} → {hint}' if level else f'first heading {hint}'
            level = current
        nav = tag == 'nav' or role == 'navigation'
        if not (button or link or field or nav or role in ('button','link')):
            continue
        if (el.get('aria-label','').strip() or el.get('title','').strip() or
                any(content(ids[k]) for k in el.get('aria-labelledby','').split() if k in ids)):
            continue
        if nav:
            yield 'nav', line, hint
        elif (field or button) and (el.get('id') in labels or any(
                p.tag == 'label' and 'for' not in p.attrib and content(p) for p in chain)):
            continue
        elif field:
            yield 'label', line, hint
        elif tag == 'input' and (kind in ('submit','reset') or el.get('value','').strip()):
            continue
        elif not (content(el) or el.get('alt','').strip()):
            yield 'name', line, hint
    if mains != 1:
        yield 'main', 1, f'{mains} main'


def rules(css):
    """Walk shell's flat rules and nested media blocks, keeping source lines."""
    css = re.sub(r'/\*.*?\*/', lambda m: '\n' * m[0].count('\n'), css, flags=re.S)
    stack = []
    pos = 0
    for brace in re.finditer('[{}]', css):
        part = css[pos:brace.start()].strip()
        if brace[0] == '{':
            stack.append((part, css.count('\n', 0, brace.start()) + 1))
        elif stack:
            selector, line = stack.pop()
            context = ' '.join(x for x, _ in stack)
            if part and not re.search(r'@media\s+print|min-width:\s*(?:[5-9]\d\d|\d{4})px', context):
                props = {}
                for decl in part.split(';'):
                    k, sep, v = decl.partition(':')
                    if sep:
                        props[k.strip()] = v.replace('!important','').strip()
                yield line, selector, context, props
        pos = brace.end()


def resolve(value, env):
    for _ in range(12):
        if 'var(' not in value:
            return value
        value = re.sub(r'var\(\s*(--[\w-]+)\s*(?:,\s*([^()]*))?\)',
                       lambda m: env.get(m[1], m[2] or ''), value)
    return ''


def luminance(value):
    value = {'white':'#fff', 'black':'#000'}.get(value, value)
    if re.fullmatch('#(?:[a-fA-F0-9]{3}){1,2}', value):
        digits = value[1:]
        if len(digits) == 3:
            digits = ''.join(c*2 for c in digits)
        rgb = bytes.fromhex(digits)
    elif re.fullmatch(r'rgb\([\d, ]+\)', value):
        rgb = list(map(int, re.findall(r'\d+', value)))
        if len(rgb) != 3:
            return
    else:
        return
    def linear(x):
        return x / 12.92 if x <= .04045 else ((x + .055)/1.055)**2.4
    return sum(w * linear(c/255) for w,c in zip((.2126,.7152,.0722),rgb))


def pixels(value):
    match = re.fullmatch(r'([\d.]+)(px|rem|em)', value)
    return float(match[1]) * (1 if match[2]=='px' else 16) if match else 0


def applies(selector, context, theme):
    for other in ('light','dark'):
        if other != theme and (re.search(r'prefers-color-scheme:\s*'+other, context)
                               or re.search(r'(?:theme=["\x27]?|\.)'+other+r'\b',
                                            re.sub(r':not\([^)]*\)', '', selector))):
            return False
    return True


def variables(rows, theme):
    return {k:v for _,s,c,d in rows if applies(s,c,theme)
            for k,v in d.items() if k.startswith('--')}


def check_css(rows, shared):
    for line, selector, context, props in rows:
        # Match the target itself, never a small child icon or a pseudo-element.
        targets = [part.strip().split()[-1] for part in selector.split(',') if part.strip()]
        interactive = r'^(?:button|a|input|label|select|textarea|summary)\b|btn|button|^\.(?:pchip2|chipa|stepchip|fbtoggle|ob-all|ob-vclose|cback|more|saytext|goalmore|pr-t|vp-suggest)\b'
        if any('::' not in t and (props.get('cursor') == 'pointer' or
                                  re.search(interactive, t)) for t in targets):
            for key in ('height','width','min-height','min-width','inline-size','block-size','min-inline-size','min-block-size'):
                size = pixels(props.get(key,''))
                minimum = pixels(props.get('min-'+key,''))
                if 0 < size < 44 and minimum < 44:
                    yield 'target', line, f'{selector} {key} {size:g}px'
        fg = props.get('color','')
        if 'var(' not in fg:
            continue
        prefix = re.match(r'var\(--(pc-|ob-)', fg)
        default = '--' + (prefix[1] if prefix else '') + 'bg'
        bg = props.get('background-color', props.get('background', ''))
        if bg in ('','none','transparent'):
            bg = 'var('+default+',var(--background))'
        for theme, env in shared.items():
            if not applies(selector, context, theme):
                continue
            # Vision reuses --k for several categories. Check every possible ink.
            variants = {env.get('--k', '')}
            if 'var(--k)' in fg + bg:
                variants.update(d['--k'] for _,s,c,d in rows
                                if '--k' in d and applies(s,c,theme))
            for variant in sorted(variants):
                palette = dict(env, **{'--k': variant})
                colors = [resolve(x, palette) for x in (fg,bg)]
                values = list(map(luminance, colors))
                if None in values:
                    continue
                ratio = (max(values)+.05)/(min(values)+.05)
                size = pixels(resolve(props.get('font-size',''),env))
                bold = resolve(props.get('font-weight',''),env) in ('bold','700','800','900')
                required = 3 if size >= 24 or (size >= 56/3 and bold) else 4.5
                if ratio < required:
                    yield 'contrast', line, f'{selector} {theme} {fg} on {bg} ({" / ".join(colors)}) {ratio:.2f} < {required}'


def audit(root, shell):
    pages = sorted(p for p in root.rglob('*.html') if not p.is_symlink())
    sheets = {p.name:list(rules(p.read_text())) for p in sorted(shell.glob('*.css')) if not p.is_symlink()}
    if not pages or not sheets:
        raise ValueError('Expected HTML and CSS files')
    findings = []
    for path in pages:
        for kind,line,hint in check_html(path.read_text()):
            findings.append((kind,str(path.relative_to(root)),line,hint))
    for name,rows in sheets.items():
        shared = {}
        for theme in ('light','dark'):
            env = {}
            for base in ('shell.css','ds.css','topbar.css','look.css','pcards.css',name):
                env.update(variables(sheets.get(base,[]),theme))
            if name == 'vision-draft.css':
                env = {**variables(sheets.get('vision.css', []), theme), **env}
            shared[theme] = env
        for kind,line,hint in check_css(rows,shared):
            findings.append((kind,'shell/'+name,line,hint))
    print('# A11Y-01 offline audit\n')
    print(f'{len(pages)} HTML files, {len(sheets)} stylesheets, {len(findings)} findings.\n')
    print('Static HTML including redirects and fragments. CSS checks use variable text colours on same-rule or theme backgrounds, 16px rem/em and same-rule font sizes. Target declarations below 44px are review flags. No layout, JS, full cascade, gradients or compositing.\n')
    def rank(k):
        return 1 if k in HIGH else 3 if k in LOW else 2
    for k,n in sorted(Counter(f[0] for f in findings).items(),key=lambda x:(rank(x[0]),-x[1],x[0])):
        print(f'- P{rank(k)} {k} × {n}')
    for k,path,line,hint in sorted(findings,key=lambda f:(rank(f[0]), *f)):
        print(f'\n- P{rank(k)} {k} `{path}:{line}` — `{hint}`')
    return bool(findings)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('html', nargs='?', type=Path, default=ROOT/'site/_build/staging/html')
    parser.add_argument('--shell',type=Path,default=ROOT/'shell')
    args = parser.parse_args()
    try:
        raise SystemExit(int(audit(args.html,args.shell)))
    except (ValueError,OSError) as exc:
        parser.error(str(exc))
