"""Run directly for isolated tests, or pass DIST to verify the integrated C1 files."""
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'say')]
import claims_promote as promote
import paper_results as results
import paper_workspace
import reader_reports
import idea_map
import review
from osos_records import core, loader, rules

PAPER = promote.PAPER
DOC = PAPER + '-paper.md'


def parity(dist):
    catalog = json.loads((dist / 'api/papers.json').read_text())['papers']
    assert catalog
    assert PAPER in catalog
    for slug in catalog:
        if slug == 'wlf-propaganda':
            assert not (dist / 'api/papers' / slug / 'results.json').exists()
            continue
        if slug != PAPER and not (dist / 'api/papers' / slug / 'activity.json').exists():
            continue
        folder = dist / 'api/papers' / slug
        feed = json.loads((folder / 'results.json').read_text())
        activity = json.loads((folder / 'activity.json').read_text())
        total = len(feed['findings']) + len(feed['claims'])
        assert activity['counts']['results'] == {'total': total, 'open': 0}, slug
        assert activity['life']['evidence'] == total, slug
        assert activity['tab_urls']['results'] == f'/en/papers/{slug}/results/', slug
        assert activity['life']['doubted'] == activity['counts']['questions']['open'] + len(feed['doubts'])
        for lang, explanation in [('en', 'A result is'), ('fa', 'نتیجه می‌تواند')]:
            page = (dist / lang / 'papers' / slug / 'results/index.html').read_text()
            assert page.count('<li>') >= total + len(feed['doubts'])
            assert (explanation in page) == (total == 0)


class Results(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.tmp = Path(temp.name)
        self.dist = self.tmp / 'public'
        (self.dist / 'api').mkdir(parents=True)
        catalog = {PAPER: dict(url=f'/en/papers/{PAPER}/', title='Example'),
                   'wlf-propaganda': dict(url='/en/wlf-paper/', title='Excluded')}
        (self.dist / 'api/papers.json').write_text(json.dumps(dict(papers=catalog, questions={})))
        self.file = self.tmp / 'change.yml'
        self.root = self.tmp / 'checkout'
        (self.root / 'projects').mkdir(parents=True)
        shutil.copyfile(ROOT / 'projects/repos.yml', self.root / 'projects/repos.yml')
        for name in ('site', 'schema'):
            shutil.copytree(ROOT / name, self.root / name)
        self.project = self.root / 'site/projects' / PAPER
        self.enter = patch.dict(os.environ, OSOS_MADE_BY='ai')
        self.enter.start()
        self.addCleanup(self.enter.stop)

    def thread(self, evidence, status='accepted', source='', *, assessed=True):
        claim = dict(statement='A test claim', evidence=evidence, supports=['s1'],
                     source=source, source_url='', settle='Repeat the observation')
        suggestion = dict(id='s1', kind='suggestion', change='change', status=status,
                          landed='private words', new_plain='private words', para=1)
        change = dict(id='change', kind='change', author='Private proposer', docs=[DOC],
                      claims=[claim], suggestions=['s1'], submissions=[
                          dict(head='a' * 40, suggestions=['s1'], claims=[claim['statement']])])
        threads = dict(change=change, s1=suggestion)
        promote.proposals.refresh(threads, 'change')
        if assessed:
            claim['assessment'] = dict(by='person', reviewer='private-reviewer', at=review.now(),
                                       reason='Private source review', landed=claim['accepted_supports'],
                                       revision=promote.proposals.claim_revision(change, claim),
                                       verdict='needs' if evidence == 'needs' else 'supported')
        else:
            claim['state'] = 'accepted'  # Cached by the old editorial-only workflow.
        for key, t in threads.items():
            (self.tmp / (key + '.yml')).write_text(yaml.safe_dump(review.thread_record(t, 'open-science-paper', DOC)))

    def plan(self):
        with patch.object(promote.privacy_scan, 'words', return_value=['blockedword']):
            return promote.prepare(self.file, 1, root=self.root)

    def build_activity(self):
        results.build(self.dist, self.root)
        activity = paper_workspace.activity(PAPER, {}, self.dist, {})
        (self.dist / 'api/papers' / PAPER / 'activity.json').write_text(json.dumps(activity))
        parity(self.dist)
        return activity

    def test_legacy_editorial_acceptance_cannot_be_promoted(self):
        for kind in ('source', 'needs', 'result'):
            self.thread(kind, source='https://example.org/', assessed=False)
            with self.assertRaises(core.RecordError):
                self.plan()

    def test_claim(self):
        self.thread('source', 'rejected', 'https://example.org/')
        with self.assertRaises(core.RecordError):
            self.plan()
        self.thread('source', source='https://example.org/')
        suggestion = self.tmp / 's1.yml'
        saved = suggestion.read_text()
        suggestion.write_text(saved.replace('landed: private words', 'landed: edited'))
        with self.assertRaises(core.RecordError):
            self.plan()
        suggestion.write_text(saved)
        plan = self.plan()
        self.assertNotIn('private', plan.diff().lower())
        with self.assertRaises(core.RecordError):
            promote.write(plan)
        self.assertEqual(results.activity(PAPER, self.root)['total'], 0)
        # Inspect a candidate in a disposable copy. Never call apply or set person.
        for rel in plan.files:
            (self.root / rel).write_text(plan.docs[rel].text)
        self.assertFalse(rules.validate(loader.load_all(str(self.root)))[0])
        graph = idea_map.load_graph((self.root / 'site/map/graph.yml').read_text())
        self.assertFalse(idea_map.check(graph, idea_map.load_decisions(), idea_map.load_qa()))
        self.assertEqual(results.results(PAPER, self.root)['claims'],
                         [dict(statement='A test claim', source='', source_url='https://example.org/')])
        with self.assertRaises(core.RecordError):
            self.plan()

        self.assertEqual(self.build_activity()['life']['evidence'], 1)
        for lang in ('en', 'fa'):
            page = (self.dist / lang / 'papers' / PAPER / 'results/index.html').read_text()
            self.assertIn('A test claim', page)
            self.assertIn('href="https://example.org/"', page)

    def test_check(self):
        self.thread('needs')
        plan = self.plan()
        self.assertIn('proof-needed', plan.diff())
        self.assertIn('Repeat the observation', plan.diff())
        self.assertEqual(plan.files, [f'site/projects/{PAPER}/checks.yml'])
        with self.assertRaises(core.RecordError):
            promote.write(plan)

        checks = self.project / 'checks.yml'
        checks.write_text(plan.docs[plan.files[0]].text)
        with checks.open('a') as f:
            f.write('\n  - {kind: proof-needed, state: closed}\n  - {kind: other, state: open}\n')
        activity = self.build_activity()
        self.assertEqual(activity['life']['doubted'], 1)
        self.assertEqual(activity['life']['evidence'], 0)
        self.assertNotIn('A test claim', str(activity))
        feed = json.loads((self.dist / 'api/papers' / PAPER / 'results.json').read_text())
        self.assertEqual(feed['doubts'], [dict(statement='A test claim', settle='Repeat the observation')])
        for lang, heading in [('en', 'Doubts'), ('fa', 'تردیدها')]:
            page = (self.dist / lang / 'papers' / PAPER / 'results/index.html').read_text()
            self.assertIn(heading, page)
            self.assertIn('Repeat the observation', page)
            self.assertNotIn(DOC, page)

    def test_finding(self):
        self.thread('result', source='Observation')
        with self.assertRaises(core.RecordError):
            self.plan()
        folder = self.project / 'study'
        (folder / 'runs').mkdir(parents=True)
        (folder / 'runs/test.yml').write_text('id: run-key\ntitle: First run\n')
        (folder / 'findings.yml').write_text('- {id: hidden-key, statement: Observation, run: run-key, method: old}')
        plan = self.plan()
        for rel in plan.files:
            (self.root / rel).write_text(plan.docs[rel].text)
        results.build(self.dist, self.root)
        folder = self.dist / 'api/papers' / PAPER
        data = json.loads((folder / 'results.json').read_text())
        self.assertEqual(data['claims'][0]['finding'], 'Observation')
        self.assertNotIn('hidden-key', str(data))
        self.assertEqual(data['findings'][0]['run'], 'First run')
        self.assertEqual(results.activity(PAPER, self.root), dict(open=0, total=2))
        page = (self.dist / 'fa/papers' / PAPER / 'results/index.html').read_text()
        self.assertIn('dir="rtl"', page)
        self.assertIn('هوش مصنوعی', page)
        self.assertEqual(page.count('<li>'), 2)
        c1 = self.build_activity()
        c1['life']['evidence'] = 1
        (folder / 'activity.json').write_text(json.dumps(c1))
        with self.assertRaises(AssertionError):
            parity(self.dist)

    def test_queue(self):
        directory = self.tmp / 'private'
        args = directory, b'x' * 32, lambda text: 'blockedword' in text
        with self.assertRaises(PermissionError):
            reader_reports.Queue(*args).waiting()
        self.assertFalse(directory.exists())
        config = self.tmp / 'config.json'
        config.write_text('{"enabled":true}')
        queue = reader_reports.Queue(*args, config=config)
        marker = 'reader-only-sentinel'
        def send(i, **options):
            return queue.submit('visitor', slug=PAPER, lang='en', version=1,
                                anchor=f'p-intro-{i}', problem=marker, **options)
        for text in ('blockedword', 'https://example.org', '@someone', 'example.org'):
            with self.assertRaises(ValueError):
                send(1, evidence=text)
        receipt = send(1)
        with self.assertRaises(ValueError):
            send(1)
        for i in range(2, 6):
            send(i)
        with self.assertRaises(ValueError):
            send(6)
        with self.assertRaises(PermissionError):
            queue.decide(receipt, 'approved')
        self.assertEqual(len(queue.waiting()), 5)
        results.build(self.dist, self.root)
        for file in self.dist.rglob('*'):
            if file.is_file():
                self.assertNotIn(marker.encode(), file.read_bytes())
        self.assertEqual(results.activity(PAPER, self.root)['total'], 0)


if __name__ == '__main__':
    if len(sys.argv) == 2 and not sys.argv[1].startswith('-'):
        parity(Path(sys.argv[1]))
    else:
        unittest.main()
