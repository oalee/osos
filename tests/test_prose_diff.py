"""Offline, from the repository with editor dependencies and both paper tags."""
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import paper_versions as pv

SLUG = 'open-science-civic-tech'


def editor(before, after):
    script = """
        import { renderProseDiff } from './editor/src/prose-diff.mjs';
        import { readFileSync } from 'node:fs';
        process.stdout.write(renderProseDiff(...JSON.parse(readFileSync(0, 'utf8'))));
    """
    return subprocess.check_output([os.environ.get('NODE', 'node'), '--input-type=module', '-e', script],
                                   input=json.dumps([before, after]), text=True, cwd=ROOT)


class ProseDiff(unittest.TestCase):
    def test_paper_tags(self):
        docs = [pv.manuscript_at(SLUG, f'paper/{SLUG}/v{n}') for n in (1, 2)]
        blocks = [[[kind, text] for kind, _, text in pv.elements(doc)] for doc in docs]
        self.assertEqual(list(map(len, blocks)), [76, 214])
        rows = pv.compare(*docs)
        self.assertEqual(''.join(html for _, _, html in rows), editor(*blocks))
        kinds = [row[0] for row in rows]
        self.assertTrue({'same', 'added', 'removed', 'changed', 'moved'} <= set(kinds))
        self.assertEqual(len(rows) - kinds.count('added'), 76)
        self.assertEqual(len(rows) - kinds.count('removed'), 214)
        v = dict(number=2, day='2026-12-17', title='Paper', pdf_url='/paper.pdf', author='Author')
        page = pv.compare_page(SLUG, 'Paper', dict(v, number=1), v, rows)
        self.assertIn('Lay summary', page)
        self.assertIn('Moved from block', page)
        self.assertNotIn(str(ROOT), page)
        self.assertNotIn('made_by', page)

    def test_one_paragraph_parity_and_rtl(self):
        before, after = 'او می‌رفت خانه', 'او می‌رود خانه'
        html = editor(before, after)
        self.assertEqual(pv.compare(before, after)[0][2], html)
        for word in ('<del>می‌رفت</del>', '<ins>می‌رود</ins>', 'dir="auto"', 'Removed:', 'Added:'):
            self.assertIn(word, html)
        css = (ROOT / 'editor/src/prose-diff.css').read_text()
        for rule in ('forced-colors: active', 'text-decoration: underline', 'text-decoration: line-through'):
            self.assertIn(rule, css)

    def test_private_marks_stay_out_of_public_comparison(self):
        old = 'The {~~old~>unapproved~~} note.{>>private comment<<}'
        new = 'The revised note.{++pending++}'
        html = pv.compare(old, new)[0][2]
        self.assertEqual(html, editor('The old note.', 'The revised note.'))
        self.assertNotIn('p-intro-1', html)

    def test_structure(self):
        one = 'First sentence. Second sentence. Third sentence.'
        many = 'First sentence.\n\nSecond sentence.\n\nThird sentence.'
        self.assertIn('Split into 3 paragraphs', editor(one, many))
        self.assertIn('Combined 3 paragraphs', editor(many, one))
        edited = editor(one, 'First sentence.\n\nSecond draft. Third sentence.')
        self.assertIn('Split into 2', edited)
        self.assertIn('<ins>draft</ins>', edited)

    def test_reorder_with_edits_and_repetition(self):
        old = 'The old text.\n\nSame\n\nSame\n\nLast'
        new = 'Introduction\n\nSame\n\nSame\n\nThe new text.\n\nLast'
        html = editor(old, new)
        self.assertEqual(html.count('pv-moved'), 1)
        self.assertEqual(html.count('pv-same'), 3)
        self.assertIn('<del>old</del>', html)
        self.assertIn('<ins>new</ins>', html)

    def test_untrusted_text_and_empty_sides(self):
        text = '<img onerror=alert(1)> & {++word++}'
        html = editor('', text)
        self.assertNotIn('<img', html)
        self.assertIn('<ins>&lt;img onerror=alert(1)&gt; &amp; {++word++}</ins>', html)
        self.assertIn('<del>old</del>', editor('old', ''))
        self.assertEqual(editor('', ''), '')


if __name__ == '__main__':
    unittest.main()
