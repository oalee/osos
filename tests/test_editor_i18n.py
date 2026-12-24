"""Offline localization checks. Run with python3 -B tests/test_editor_i18n.py."""
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import unittest

EDITOR = Path(__file__).resolve().parents[1] / "editor"
NODE = os.environ.get("NODE") or shutil.which("node")


class Labels(HTMLParser):
    def __init__(self):
        super().__init__()
        self.labels = set()
        self.non_text = False

    def handle_starttag(self, tag, attrs):
        self.non_text = tag in {"script", "style"}
        self.labels.update(v for k, v in attrs if k in {"title", "aria-label", "placeholder"})

    def handle_endtag(self, tag):
        if tag in {"script", "style"}:
            self.non_text = False

    def handle_data(self, text):
        if not self.non_text and re.search("[A-Za-z]", text):
            self.labels.add(text)


class EditorLanguage(unittest.TestCase):
    def test_controls(self):
        words = json.loads((EDITOR / "writer.yml").read_text())
        self.assertEqual(words["en"].keys(), words["fa"].keys())
        labels = Labels()
        labels.feed((EDITOR / "static/index.html").read_text())
        fa = json.loads((EDITOR / "src/fa.json").read_text())
        keys = {s.replace("BrandNameEn", "{brand}") for s in labels.labels}
        self.assertFalse(keys - fa.keys() - {"{brand}"})
        for s in [*fa.values(), *words["fa"].values()]:
            self.assertRegex(s, "[آ-ی]")
        self.assertIn('lang="en" dir="ltr" id="rich"', (EDITOR / "static/index.html").read_text())

    @unittest.skipUnless(NODE, "Node required for JS checks")
    def test_route_and_interpolation(self):
        subprocess.run([NODE, "--input-type=module"], cwd=EDITOR, check=True, text=True, input="""
import assert from 'node:assert/strict';
import fs from 'node:fs';
const code = fs.readFileSync('src/i18n.js', 'utf8').replace("import fa from './fa.json';",
  () => 'const fa = ' + fs.readFileSync('src/fa.json', 'utf8') + ';');
globalThis.document = {documentElement: {dataset: {brandEn: 'Example', brandFa: 'نمونه'}}};
globalThis.location = {hash:'#suggest=river&lang=fa'};
const {ui, lang, language, errorText} = await import('data:text/javascript,' + encodeURIComponent(code));
assert.equal(lang, 'fa');
assert.equal(ui('{brand} Writing'), 'نگارش در نمونه');
assert.equal(ui('{brand} home'), 'صفحهٔ اصلی نمونه');
assert.equal(language({hash:'#paper=study&lang=en'}, 'fa-IR'), 'en');
assert.equal(language({search:'?proposal=one&lang=fa'}, 'en'), 'fa');
assert.equal(language({}, 'fa-IR'), 'fa');
assert.equal(language({}, 'fr'), 'en');
assert.equal(ui('Propose these changes'), 'این تغییرها را پیشنهاد کنید');
assert.equal(ui`Change ${1} · ${'Send {0}'}`, 'تغییر 1 · Send {0}');
assert.match(errorText('The paragraph changed. Refresh and check your quote.', 409), /بند/);
assert.match(errorText('Unexpected server detail', 500), /درخواست/);
""")


if __name__ == "__main__":
    unittest.main()
