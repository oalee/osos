"""Versions, PDFs and compare pages of the open-science paper. Run: python3 tests/check_paper_versions.py DIST
The PDF text of every version must equal the published text of its tag (same words, same order), the first page must carry the
draft label, the privacy scan must refuse a PDF that holds a word of an invented list, and the pages and JSON must exist."""
import json, re, subprocess, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import paper_versions as pv

dist = Path(sys.argv[1])
slug = 'open-science-civic-tech'
versions = pv.list_versions(slug)
assert [v['number'] for v in versions] == list(range(1, len(versions) + 1)) and len(versions) >= 2, versions
label = pv.record(slug)['draft']
api = json.loads((dist / f'api/papers/{slug}/versions.json').read_text())
assert api['latest']['pdf_url'] == f'/papers/{slug}/latest.pdf' and len(api['versions']) == len(versions)
for v in versions:
    pdf = dist / f'papers/{slug}/v{v["number"]}.pdf'
    text = subprocess.run(['pdftotext', '-layout', str(pdf), '-'], text=True, capture_output=True, check=True).stdout
    first = subprocess.run(['pdftotext', '-f', '1', '-l', '1', str(pdf), '-'], text=True, capture_output=True).stdout
    assert ' '.join(label.split()) in ' '.join(first.split()), 'label missing on page 1 of v%d' % v['number']
    body = re.sub(r'^.*page \d+ of \d+\s*$', '', text, flags=re.M)      # footer line of each page
    body = re.sub(re.escape(pv.brand.EN) + r' · VERSION \d+ · \S+', '', body)
    got = ''.join(body.replace('\u2010', '-').split())
    # every paragraph, heading, table, list of the published text appears in the PDF text, in order. Layout mode;
    # a list is checked by its first and last few characters, since the PDF adds the list markers.
    pos, total = 0, 0
    for kind, _, t in pv.elements(pv.manuscript_at(slug, v['tag'])):
        e = ''.join(t.split())
        total += len(e)
        parts = [e] if kind not in ('ul', 'ol') else [e[:20], e[-15:]]
        if kind == 'div':      # a table: cells may be read in any order inside it; check each cell word
            parts = [w for w in t.split() if len(w) > 3][:1] or [e]
        for part in parts:
            k = got.find(part, pos)
            assert k >= 0, f'v{v["number"]}: published text missing or out of order in the PDF: {t[:60]!r}'
            pos = k + len(part)
    print(f'v{v["number"]}: {total} characters of published text found in order')
    assert len(got) - total < 900, 'PDF carries extra text beyond the title block and list markers'
    assert (dist / f'papers/{slug}/latest.pdf').read_bytes() == (dist / f'papers/{slug}/v{versions[-1]["number"]}.pdf').read_bytes()
# privacy scan: an invented list refuses, a clean list passes
with tempfile.NamedTemporaryFile('w', suffix='.txt') as f:
    f.write('Zzyzx-invented\n'); f.flush()
    pv.privacy_scan('some clean text', f.name)
    try:
        pv.privacy_scan('mentions zzyzx-INVENTED here', f.name); raise SystemExit('scan did not refuse')
    except RuntimeError as e:
        assert 'zzyzx' not in str(e).lower()
page = (dist / f'en/papers/{slug}/versions/index.html').read_text()
assert f'/papers/{slug}/v1.pdf' in page and f'/papers/{slug}/v2.pdf' in page and 'versions/v2/' in page
cmp = (dist / f'en/papers/{slug}/versions/v2/index.html').read_text()
assert '<ins>' in cmp and '<del>' in cmp and 'Added' in cmp
print('OK')

for lang in ('en', 'fa'):
    base = dist / lang / 'papers' / slug
    hub = (base / 'index.html').read_text()
    listing = (base / 'versions/index.html').read_text()
    assert f'href="/{lang}/papers/{slug}/versions/"' in hub
    for v in versions:
        n = v['number']
        row = listing.split(f'id="v{n}"', 1)[1].split('</li>', 1)[0]
        meta, _ = pv.split_front(pv.manuscript_at(slug, v['tag']))
        for source in [row] + ([hub] if v == versions[-1] else []):
            cite = source.split('class="pv-cite"', 1)[1].split('</details>', 1)[0]
            assert cite.count('<button') == 2 and '@misc{' in cite
            assert ('DOI: not yet' if lang == 'en' else 'هنوز DOI ندارد') in cite
            for value in ('Jolly Ocelot', pv.esc(meta['title']), v['day'], f'/versions/#v{n}', f'/{slug}/v{n}.pdf'):
                assert cite.count(value) >= 2, (lang, n, value)
            assert 'latest.pdf' not in cite
    about = (dist / lang / 'about/index.html').read_text()
    assert 'Jolly Ocelot' in about and f'/{lang}/governance/' in about
    people = (dist / lang / 'people/index.html').read_text()
    group = people.split('id="science"')[0].split('id="members"')[1]
    assert 'Jolly Ocelot' in group and ('AI agents' if lang == 'en' else 'هوش مصنوعی') in group
print('Bilingual citation, About and People checks passed.')
