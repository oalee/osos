"""Offline design comparison. Run with an output directory and FIREFOX set."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
from unittest.mock import patch

from test_items_index import items, paper_fixture, ROOT
import ideas
from item_service import navigation

# Alternative A gives each area its own card and pushes examples below them.
DIRECTORY = """
.items .guide{display:block}
.items .directory{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,290px),1fr));gap:12px}
.items .directory a{background:var(--panel);border:1px solid var(--line);border-radius:12px;
  min-height:110px;padding:16px;align-items:start}
.items .directory small{display:block;font-weight:400;color:var(--muted);margin-top:8px}
.items .start{margin-top:24px}
"""


def snapshots():
    """Only public fixture objects, no files needed to generate the previews."""
    dist = Path('items-fixture')
    files = {}
    def write(root,url,body):
        files[url] = body
    errors = []
    data = ideas.Graph(errors,dist=dist).build()
    assert not errors,errors
    files['/api/graph-views.json'] = items.dump(data)
    original = Path.read_text
    def read(path,*args,**kwargs):
        if path.is_relative_to(dist):
            return files['/'+str(path.relative_to(dist))]
        return original(path,*args,**kwargs)
    with patch.object(items,'write',write),patch.object(Path,'read_text',read):
        paper_fixture(dist)
        rows,_ = items.collect(dist)
        items.build(dist,rows)
    return files


def preview(files,lang,name,variant='split',dark=False):
    base = f'/{lang}/{name}/'
    body = files[base]
    kind = items.LISTS[name]
    if variant=='directory':
        areas = {items.local(a,'title',lang):items.local(a,'sentence',lang) for a in items.AREAS.values()}
        for title,lead in areas.items():
            body = body.replace(f'<bdi>{title}</bdi>',f'<bdi>{title}<small>{lead}</small></bdi>')
    style = '\n'.join((ROOT/'shell'/f).read_text() for f in ('shell.css','topbar.css','look.css','items.css'))
    if variant=='directory':
        style += DIRECTORY
    body = re.sub(r'<link [^>]+>|<script.*?</script>','',body,flags=re.S)
    if dark:
        body = body.replace('<html ', '<html data-theme="dark" ')
    body = body.replace('</head>','<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; '
                        'script-src \'unsafe-inline\'; style-src \'unsafe-inline\'; form-action \'none\'">'
                        f'<style>{style}</style></head>')
    payload = {key:json.loads(files[key]) for key in
               (base+'labels.json',f'/api/items/{kind}.json',f'/api/items/{kind}-summaries.json')}
    mock = ('const payload='+items.dump(payload)+';window.fetch=async url=>new Response('
            'JSON.stringify(payload[url]||{}),{status:payload[url]?200:404});'
            'window.OSOS_NAV='+items.dump(navigation(lang))+';')
    # A file: page has no routing or origin. Prevent navigation and History API writes.
    topbar = (ROOT/'shell/topbar.js').read_text().replace('location.pathname',json.dumps(base))
    mock += """document.addEventListener('click',e=>{if(e.target.closest('a'))e.preventDefault()});
history.pushState=history.replaceState=()=>{};"""
    scripts = [mock,topbar]+[(ROOT/'shell'/f).read_text() for f in ('items.js','item-browse.js')]
    return body.replace('</body>',''.join('<script>'+s+'</script>' for s in scripts)+'</body>')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    parser.add_argument('--html-only',action='store_true')
    args = parser.parse_args()
    args.output.mkdir(exist_ok=True,parents=True)
    files = snapshots()
    for lang,name,width,variant,dark in [('en','ideas',1366,'directory',False),
                                         ('en','ideas',1366,'split',False),
                                         ('fa','ideas',375,'split',True),
                                         ('en','problems',375,'split',False),
                                         ('fa','problems',1366,'split',False),
                                         ('fa','questions',375,'split',False)]:
        path = (args.output/f'{variant}-{lang}-{name}-{width}.html').resolve()
        path.write_text(preview(files,lang,name,variant,dark))
        if args.html_only:
            continue
        with tempfile.TemporaryDirectory(dir=os.environ['TMPDIR']) as home:
            profile = Path(home)/'profile'
            profile.mkdir()
            image = path.with_suffix('.png')
            subprocess.run([os.environ['FIREFOX'],'--no-remote','--headless','--profile',profile,
                            '--window-size',str(width)+',960','--screenshot',image,path.as_uri()],
                           env=dict(os.environ,HOME=home,XDG_RUNTIME_DIR=home,MOZ_CRASHREPORTER_DISABLE='1'),
                           check=True,timeout=40)
            assert image.read_bytes().endswith(b'IEND\xaeB\x60\x82')


if __name__=='__main__':
    main()
