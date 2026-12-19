"""Public paragraph trails from fixture commits. Same offline Node + diff as BLAME-01."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import paper_history as history

PAPER = Path('/fixture/paper.md')
URL = '/en/papers/sample/'
OLD = 'The red stone lies here.'
NEW = 'The blue stone lies here.'
MOVE = [
    ('Opening.\n\n' + OLD + '\n\nEnd.\n\nNotes.', 'First'),
    ('Opening.\n\nEnd.\n\nNotes.\n\n' + NEW, 'Move and revise'),
    ('Opening.\n\nEnd.\n\nNotes.\n\nThe blue stone rests here.', 'Revise again'),
]
TIE = [
    (OLD + '\n\n' + NEW + '\n\nEnd.', 'Earlier'),
    ('The green stone lies here.\n\nEnd.', 'Uncertain'),
    ('End.\n\nThe green stone rests here.', 'Later'),
]


class Trail(unittest.TestCase):
    def build(self, commits, enabled=True, parse=history.snapshot):
        files = {}
        log = ''.join(f'{i:040x}\0' + f'2026-01-{i+1:02}\0Private Author\0{message}\0'
                      for i, (_, message) in reversed(list(enumerate(commits))))

        def git(command, **kwargs):
            if command[1] == 'log':
                self.assertEqual('--first-parent' in command, enabled)
                self.assertNotIn('--all', command)
                return log
            self.assertEqual(command[1], 'show')
            return commits[int(command[2].split(':')[0], 16)][0]

        with (patch.dict(os.environ, {'OSOS_PARAGRAPH_TRAIL': '1'} if enabled else {}),
              patch.object(history, 'subprocess') as commands,
              patch.object(history, 'profiles', return_value={'acct-river': 'River'}),
              patch.object(Path, 'read_text', return_value=commits[-1][0]),
              patch.object(Path, 'mkdir'), patch.object(shutil, 'copyfile'),
              patch.object(Path, 'write_text', lambda path, text: files.__setitem__(path, text))):
            if not enabled:
                os.environ.pop('OSOS_PARAGRAPH_TRAIL', None)
            commands.run.return_value.returncode = 0
            commands.check_output.side_effect = git
            assets = history.build(PAPER.parent, Path('/out'), PAPER, dict(title='Sample', title_fa='Sample'),
                                   URL, parse)
        self.assertIn('data-history="' + URL + 'history.json"', assets)
        self.output = ''.join(files.values())
        return json.loads(files[Path('/out/en/papers/sample/history.json')])

    def test_move_with_edit_then_another_edit(self):
        data = self.build(MOVE)
        rows = data['paragraphs']['p-intro-4']
        self.assertEqual([i for i, j in rows], [2, 1, 0])
        edits = [data['events'][i]['edits'][j] for i, j in rows]
        self.assertEqual([kind for kind, _ in edits], ['changed', 'moved', 'added'])
        self.assertEqual(edits[-1][1], [['ins', OLD]])
        self.assertEqual(data['stopped'], [])

    def test_equal_candidates_stop_even_after_a_later_move(self):
        data = self.build(TIE)
        self.assertEqual(data['stopped'], ['p-intro-2'])
        [(event, edit)] = data['paragraphs']['p-intro-2']
        self.assertEqual(event, 2)
        parts = data['events'][event]['edits'][edit][1]
        self.assertIn(['ins', 'rests'], parts)
        self.assertEqual(data['paragraphs']['p-intro-1'][-1], [0, 2])

    def test_duplicates_in_both_directions_and_legacy_default(self):
        one, two = OLD + '\n\nEnd.', OLD + '\n\n' + OLD + '\n\nEnd.'
        for before, after in [(one, two), (two, one), (two, NEW + '\n\n' + OLD + '\n\nEnd.')]:
            commits = [(before, 'First'), (after, 'Second')]
            data = self.build(commits)
            self.assertEqual(len(data['stopped']), after.count('stone'))
            for key in data['stopped']:
                self.assertEqual(data['paragraphs'][key], [])
        legacy = self.build(commits, enabled=False)
        self.assertNotIn('stopped', legacy)
        self.assertTrue(legacy['paragraphs']['p-intro-1'])

    def test_split_merge_and_repeated_section_anchor(self):
        for before, after in [('A. B.', 'A.\n\nB.'), ('A.\n\nB.', 'A. B.')]:
            data = self.build([(before, 'First'), (after, 'Second')])
            self.assertEqual(set(data['stopped']), set(data['paragraphs']))
        repeated = self.build([('## Same\n\nFirst.\n\n## Same\n\nSecond.', 'First')])
        self.assertEqual(repeated['stopped'], ['p-same-1'])
        self.assertEqual(repeated['paragraphs']['p-same-1'], [])

    def test_only_public_edits_credit_and_words(self):
        data = self.build([
            (OLD, 'First'),
            ('Unapproved words', 'Private subject\n\nChange: request'),
            ('Unapproved draft', 'Private copy\n\nOSOS-Change: copy'),
            ('Unapproved change', 'Private work\n\nChange: pending'),
            (NEW + '{++Unapproved++}{>>Private note<<}',
             'Correct color K-123 /home/user/a.md hidden@invalid secret-key\n\n'
             'Change: accept\nSuggested-by: acct-river\nChange-request: secret-key'),
        ])
        self.assertEqual(len(data['events']), 2)
        self.assertEqual(data['events'][1]['people'], ['River'])
        self.assertEqual(data['events'][1]['proposals'], [1])
        for term in ('Private', 'Unapproved', 'secret-key', 'acct-river', 'K-123', '/home', '@', '0'*39):
            self.assertNotIn(term, self.output)

    def test_wlf_refused_before_lookup(self):
        with patch.dict(os.environ, {'OSOS_PARAGRAPH_TRAIL': '1'}), patch.object(history, 'subprocess') as commands:
            self.assertEqual(history.build(PAPER.parent, Path('/out'), PAPER, {}, '/en/papers/wlf-propaganda/'), '')
            self.assertIsNone(history.history(PAPER.parent, PAPER.parent/'wlf-propaganda/paper.md'))
            self.assertFalse(commands.mock_calls)

    def test_reader(self):
        fixtures = [self.build(MOVE), self.build(TIE), self.build(TIE[:2], parse=history.myst_snapshot)]
        subprocess.run([os.environ.get('NODE', 'node'), 'tests/c14.mjs'], cwd=ROOT, check=True,
                       text=True, input=json.dumps(fixtures))


if __name__ == '__main__':
    unittest.main()
