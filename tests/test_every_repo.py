"""Offline build failures and a third-party paper fixture. Run python3 -B tests/test_every_repo.py."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
import mirror_projects
import paper_history
import paper_repo
import papers
import repo_check


class Repositories(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.dist = self.root/'html'
        for name in ('site/map', 'site/projects', 'projects', 'tools', 'html/api', 'html/en/_app'):
            (self.root/name).mkdir(parents=True)
        self.graph = self.root/'site/map/graph.yml'
        self.graph.write_text('projects:\n  - {slug: river, title: River, repo: osos/river}\nproject_links:\n')
        self.mirrors = self.root/'projects/repos.yml'
        self.mirrors.write_text('river: {paths: [site/projects/river/]}\n')
        self.records = self.root/'site/map/papers.yml'
        self.records.write_text('{}')
        self.index = self.dist/'api/papers.json'
        self.index.write_text('{"papers":{}}')

    def test_build_rejects_missing_or_unknown_repo_even_without_papers(self):
        command = 'python3 -B "$ROOT/tools/repo_check.py" "$DIST"'
        script = (ROOT/'build-sites.sh').read_text()
        self.assertLess(script.index(command), script.index('> "$STAGE/.build-ok"'))
        shutil.copyfile(ROOT/'site/brand.yml', self.root/'site/brand.yml')
        for name in ('repo_check', 'paper_catalog', 'mirror_projects', 'brand'):
            shutil.copyfile(ROOT/f'tools/{name}.py', self.root/f'tools/{name}.py')
        for repo, reason in [('', 'missing project repo'), (', repo: null', 'missing project repo'),
                             (', repo: osos/lost', 'forge mirror'), (', repo: other/river', 'forge mirror')]:
            self.graph.write_text('projects: [{slug: river' + repo + '}]')
            result = subprocess.run([sys.executable, '-B', self.root/'tools/repo_check.py', self.dist],
                                    text=True, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(reason, result.stderr)

    def test_scaffold_registers_mirror_and_short_readme(self):
        shutil.copyfile(ROOT/'tools/new_project.py', self.root/'tools/new_project.py')
        shutil.copytree(ROOT/'tools/project_template', self.root/'tools/project_template')
        (self.root/'site/myst.yml').write_text('        - title: "Proposals"\n')
        subprocess.run([sys.executable, '-B', self.root/'tools/new_project.py', '--title', 'Clear sky',
                        '--summary', 'Compare clouds.'], check=True)
        repos, mirrors = repo_check.repositories(self.root)
        self.assertEqual(repos['clear-sky'], 'osos/clear-sky')
        self.assertEqual(mirrors['clear-sky']['paths'], ['site/projects/clear-sky/'])
        self.assertEqual((self.root/'site/projects/clear-sky/README.md').read_text(),
                         '# Clear sky\n\nCompare clouds.\n')

    def build(self, myst):
        folder = self.root/'site/projects/river'
        folder.mkdir()
        record = dict(title='River', title_fa='رود', summary='Water levels.', summary_fa='آب',
                      type='Study', status='Draft')
        reader = '/en/papers/river/'
        if myst:
            reader = record['url'] = '/en/river-paper/'
            self.records.write_text(yaml.safe_dump({'river': record}))
            for lang in ('en', 'fa'):
                papers.page(self.dist, f'/{lang}/river-paper/', 'River',
                            '<h1>River</h1><article id="reading"><p>Water</p></article>')
        else:
            record['source'] = 'river-paper.md'
            (folder/'paper.yml').write_text(yaml.safe_dump(record))
        source = folder/'river-paper.md'
        source.write_text('# River\n\n## Abstract\n\nWater levels.')
        doors = dict(search=[], index={}, projects=dict(river=dict(doors=[])))
        (self.dist/'api/doors.json').write_text(json.dumps(doors))
        for route in ('/en/projects/', '/en/questions/', '/en/projects/river/'):
            papers.page(self.dist, route, 'River', '<h1>River</h1>')
        for name in ('shell', 'video', 'site/projects/video-explanations'):
            (self.root/name).symlink_to(ROOT/name, target_is_directory=True)
        with patch.object(papers, 'ROOT', self.root), patch.object(papers, 'revision_list', return_value=''), \
                patch.object(paper_history, 'build', return_value=''):
            papers.build(self.dist)
        rec = json.loads(self.index.read_text())['papers']['river']
        activity = dict(counts=dict(changes={}), life={}, tab_urls={})
        paper_repo.build(self.dist, 'river', rec, activity)
        self.assertEqual(activity['tab_urls']['errors'], '/en/papers/river/issues/')
        self.assertIn('Water levels.', papers.path(self.dist, reader).read_text())
        self.enterContext(patch.object(mirror_projects, 'ALL_FILES',
                                       return_value=[source.relative_to(self.root).as_posix()]))
        repo_check.check(self.dist, self.root)
        for lang in ('en', 'fa'):
            content = (self.dist/lang/'papers/river/source/index.html').read_text()
            self.assertIn('/git/osos/river/src/branch/main/site/projects/river/river-paper.md', content)
            self.assertNotIn('/git/osos/osos', content)

    def test_myst_reader_and_missing_page(self):
        self.build(True)
        (self.dist/'fa/papers/river/history/index.html').unlink()
        with self.assertRaisesRegex(ValueError, 'missing repository page'):
            repo_check.check(self.dist, self.root)

    def test_standalone_without_code_and_broken_tabs(self):
        self.build(False)
        file = self.dist/'en/papers/river/index.html'
        file.write_text(file.read_text().replace('river/issues/', 'river/lost/'))
        with self.assertRaisesRegex(ValueError, 'incomplete repository'):
            repo_check.check(self.dist, self.root)

    def test_untracked_source_and_wrong_forge_destination(self):
        self.build(False)
        with patch.object(mirror_projects, 'ALL_FILES', return_value=[]), self.assertRaisesRegex(
                ValueError, 'missing manuscript in Git'):
            repo_check.check(self.dist, self.root)
        file = self.dist/'fa/papers/river/source/index.html'
        file.write_text(file.read_text().replace('/git/osos/river/', '/git/osos/other/'))
        with self.assertRaisesRegex(ValueError, 'missing forge links'):
            repo_check.check(self.dist, self.root)

    def test_omitted_mirror_file_and_stale_index(self):
        self.build(True)
        self.mirrors.write_text('river: {paths: [other/]}')
        with self.assertRaisesRegex(ValueError, 'outside mirror'):
            repo_check.check(self.dist, self.root)
        self.index.write_text('{"papers":{}}')
        with self.assertRaisesRegex(ValueError, 'missing paper'):
            repo_check.check(self.dist, self.root)


if __name__ == '__main__':
    unittest.main()
