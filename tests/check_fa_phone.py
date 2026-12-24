"""Offline checks. Pass a scratch HTML directory to also check generated papers and Learn."""
import ast
import json
from pathlib import Path
import re
import sys
import yaml

root = Path(__file__).resolve().parents[1]
locale = root / 'locales/fa/LC_MESSAGES'


def entries(name):
    for entry in (locale / name).read_text().split('\n\n'):
        if '\nmsgid ' not in entry:
            continue
        source, translated = entry.split('\nmsgid ', 1)[1].split('\nmsgstr ')
        source = ast.literal_eval('(' + source + ')')
        if source:
            yield entry, source, ast.literal_eval('(' + translated + ')')


rows = list(entries('projects/wlf-propaganda/wlf-explainer.po'))
assert len(rows) >= 40
for entry, source, translated in rows:
    assert 'fuzzy' not in entry and 'AI draft' in entry, source
    assert re.search('[آ-ی]', translated) and '@' not in translated
    assert re.findall(r'\]\((.*?)\)', source) == re.findall(r'\]\((.*?)\)', translated)
    assert source.endswith('\n') == translated.endswith('\n')
assert any('دو گام' in text for _, _, text in rows)
assert any('علت' in text and 'هم‌زمانی' in text for _, _, text in rows)
rules = list(entries('contribute.po'))
assert rules[0][1] in (root / 'site/contribute.md').read_text()
assert any('MIT' in en and 'MIT' in fa for _, en, fa in rules)
guide = yaml.safe_load((root / 'site/contribute.yml').read_text())
assert 'دعوت' in guide['fa']['form']['off']
assert {r['href'] for r in guide['fa']['plain']['where']} >= {'questions', 'learn', 'faq'}
print('Farsi draft coverage, links, method and contribution guidance passed.')

if len(sys.argv) > 1:
    dist = Path(sys.argv[1])
    def page(route):
        return (dist / route / 'index.html').read_text()

    cards = page('fa/papers')
    assert cards.count('خلاصهٔ ساده به فارسی') == 1
    assert 'href="/fa/wlf-explainer/">خلاصهٔ ساده به فارسی</a>' in cards
    doors = json.loads((dist / 'api/doors.json').read_text())['projects']
    for slug, paper in json.loads((dist / 'api/papers.json').read_text())['papers'].items():
        assert doors[slug]['title_fa'] == paper['title_fa']
        reader = page('fa/' + paper['url'][4:])
        hub = reader.split('class="rp-hub"', 1)[1].split('</section>', 1)[0]
        if slug == 'wlf-propaganda':
            assert 'data-repo=' not in reader
        else:
            tabs = reader.split('class="pw-tabs" data-repo=', 1)[1].split('</nav>', 1)[0]
            assert '(به انگلیسی)' not in tabs
            assert 'href="#paper-summary"' in tabs
        assert '(به انگلیسی)' not in hub.replace('متن مقاله (به انگلیسی)', '').replace('پی‌دی‌اف (به انگلیسی)', '')
    for lang in ('en', 'fa'):
        learn = page(lang + '/learn')
        assert 'class="lmeta ltoday"' not in learn and f'href="/{lang}/learn/progress/"' in learn
        assert 'class="lmeta ltoday"' in page(lang + '/learn/progress')
    assert 'Persian Twitter? (به انگلیسی)' in page('fa/learn')
    print('Generated paper cards, titles, reading links and Learn checks passed.')
