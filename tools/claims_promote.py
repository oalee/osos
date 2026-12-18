"""Preview one claim from a private editor change. Only a person can write it."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
import yaml

from osos_records import core
from paper_results import ROOT, findings, source_url
import privacy_scan

sys.path.insert(0, str(ROOT / 'editor'))
import proposals

PAPER = 'open-science-civic-tech'


def require(ok, message):
    if not ok:
        raise core.RecordError(message)


def accepted(path, doc, number):
    def read(file):
        row = yaml.safe_load(file.read_text())
        require(row['scope'] in (PAPER, 'open-science-paper') and row['extra']['doc'] == doc, 'Wrong paper or document')
        return row['extra']['thread']

    change = read(path)
    require(change['kind'] == 'change' and change['docs'] == [doc], 'Expected a change request')
    require(1 <= number <= len(change['claims']), 'Choose a claim by its position, starting at 1')
    claim = change['claims'][number - 1]
    rows = proposals.records(dict(change, claims=[claim]))
    require(rows, 'No accepted claim at this position')
    row = next(iter(rows[0].values()))
    require(row['refs'], 'No accepted paragraph')
    paragraphs = []
    models = set()
    for sid in row['refs']:
        require(re.fullmatch(r'[\w-]+', sid) and sid in change['suggestions'] and sid in claim['supports'],
                'Paragraph does not belong to this claim')
        suggestion = read(path.with_name(sid + '.yml'))
        require(suggestion['id'] == sid and suggestion['kind'] == 'suggestion' and
                suggestion['change'] == change['id'] and suggestion['status'] == 'accepted' and
                suggestion['landed'] == ' '.join(suggestion['new_plain'].split()),
                'The paragraph was not accepted as sent')
        require(any(sid in s['suggestions'] and claim['statement'] in s['claims'] and s['head']
                    for s in change['submissions']), 'Missing pinned submission')
        if suggestion.get('ai'):
            models.add(suggestion.get('ai_model') or 'model not recorded')
        paragraphs.append(str(int(suggestion['para'])))
    # Positions stay stable when a second paragraph of the same claim is accepted.
    key = hashlib.sha256(f"{PAPER}/{change['id']}/{number}".encode()).hexdigest()[:20]
    anchor = 'Changed paragraph ' + ', '.join(paragraphs)
    if models:
        anchor += '. Written with AI (' + ', '.join(sorted(models)) + ')'
    return 'paper-' + key, claim['evidence'], row, anchor


def prepare(path, number, url=None, settle=None, root=ROOT):
    folder = Path('site/projects') / PAPER
    doc = yaml.safe_load((root / folder / 'paper.yml').read_text())['source']
    key, kind, item, anchor = accepted(path, doc, number)
    c = core.Core(str(root))
    project = 'project/' + PAPER
    c.record(project)
    graph = c.doc('site/map/graph.yml')
    checks = c.doc(str(folder / 'checks.yml'))
    old = yaml.safe_load(checks.text)['checks'] or []
    require('claim/' + key not in c.store().records and all(x['id'] != key for x in old),
            'Already promoted')
    if kind == 'needs':
        reason = (item['settle'] or settle or '').strip()
        require(reason, 'Say what would show it with --settle')
        row = dict(id=key, paper=dict(file=doc, anchor=anchor), margin=item['text'],
                   kind='proof-needed', text=item['text'], appears=anchor, settle=reason,
                   state='open', source='a reviewer, approved by the author', fixed_by='')
        checks.insert_after_block('checks', '  - ' + core.flow(row))
        require(yaml.safe_load(checks.text)['checks'] == old + [row], 'Invalid check')
        rid = project  # checks belong to the project, they are not a new record kind
    else:
        require(kind in ('source', 'result'), 'Unknown evidence')
        text = item['statement'].strip()
        require(text, 'Missing claim statement')
        row = dict(id=key, title=text, statement=text, paper=PAPER, note=anchor,
                   status='accepted', supports=[PAPER], contradicts=[], source=[])
        src = item['source'].strip()
        if kind == 'result':
            matches = [k for k, f in findings(root / folder / 'study').items()
                       if src in (k, f['statement'])]
            require(len(matches) == 1, 'Name one current finding of this paper')
            row.update(finding=matches[0], source_url=f'https://ososcience.duckdns.org/en/papers/{PAPER}/results/')
        elif src and 'work/' + src.lower() in c.store().records:
            row['source'] = [src.lower()]
            if item['source_url']:
                row['source_url'] = source_url(item['source_url'])
        else:
            link = item['source_url'] or (src if src.startswith('https://') else url)
            require(link, 'Supply --url for a source outside the works list')
            row['source_url'] = source_url(link)
            if src and src != link:
                row['citation'] = src
        graph.insert_after_block('claims', '  - ' + core.flow(row))
        rid = 'claim/' + key
    public = json.dumps(row, ensure_ascii=False)
    require(privacy_scan.words() and not privacy_scan.scan(public) and
            not re.search(r'@|\b(?:twitter\.com|x\.com|t\.co)/|[<>]', public, re.I),
            'Missing privacy list or unsafe public text')
    return c.plan(rid, 'create', 'Add a paper check' if kind == 'needs' else 'Add a paper claim')


def write(plan):
    require(core.made_by()['by'] == plan.prov['by'] == 'person', 'Only a person may write')
    return core.apply(plan)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('thread', type=Path)
    parser.add_argument('number', type=int)
    parser.add_argument('--url')
    parser.add_argument('--settle')
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    try:
        plan = prepare(args.thread, args.number, args.url, args.settle)
        print(plan.diff())
        print(write(plan) if args.write else 'Preview only. Nothing written.')
    except (core.RecordError, ValueError) as e:
        parser.error(str(e))
    except (KeyError, TypeError, OSError, yaml.YAMLError):
        parser.error('Cannot read this change and its paragraphs')


if __name__ == '__main__':
    main()
