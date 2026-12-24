"""Offline checks for Farsi redirects, reader labels and the shared project strip."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import postbuild
from tools import fa_check, project_pages
sys.path.insert(0, str(ROOT / "tools"))
import landing_next

READER = ROOT / "reader/src"
NODE = os.environ.get("NODE") or shutil.which("node")


class FarsiPages(unittest.TestCase):
    def assert_redirect(self, html, target):
        result = fa_check.check(html)
        self.assertTrue(result["redirect"])
        self.assertEqual(result["counts"], {})
        self.assertIn(f'href="{target}"', html)

    def test_redirects(self):
        for target in [*postbuild.FA_PROJECT_REDIRECTS.values(),
                       *(f"/fa/{slug}/" for slug in postbuild.OLD_SLUGS["fa"].values())]:
            self.assert_redirect(postbuild.redirect_page(target), target)
        self.assertIn('lang="en" dir="ltr"', postbuild.redirect_page("/en/"))
        with tempfile.TemporaryDirectory() as dist:
            landing_next.redirect(dist, "fa")
            self.assert_redirect((Path(dist) / "fa/landing-draft/index.html").read_text(), "/fa/")

    def test_astro_record_redirect(self):
        source = (READER / "pages/[lang]/item/[...id].astro").read_text()
        self.assertIn("""<html lang={lang} dir={lang === 'fa' ? 'rtl' : 'ltr'}>""", source)
        self.assertIn('href={recHref(id, lang)}>{redirectLabel}', source)
        self.assertIn("lang === 'fa' ? 'رفتن به صفحهٔ سابقه' : it.title", source)

    def test_reader_labels(self):
        words = json.loads((READER / "i18n/fa.json").read_text())
        for key in ("untranslated", "bibliographyReference"):
            self.assertRegex(words[key], "[آ-ی]")
        for name in ("Article", "RecordPage", "QuestionPage"):
            source = (READER / f"components/{name}.astro").read_text()
            self.assertIn('{T.untranslated}', source)
            self.assertNotIn("This part is not translated yet", source)

    def test_project_labels_follow_current_journey(self):
        rows = [dict(lead=True, s="wlf-propaganda", t="Study", st="Active", u="/", by="", src="")]
        steps = [dict(title="Initial study finished", state="done"),
                 dict(title="Method being revised", state="now"),
                 dict(title="Changed wording", state="next")]
        with patch.object(project_pages.study, "load", return_value={"journey": {"steps": steps}}):
            fa = project_pages.lead_card(rows, "fa")
            en = project_pages.lead_card(rows)
        self.assertEqual(fa["steps"][1]["t"], "روش پژوهش در حال بازنگری است")
        self.assertEqual(fa["steps"][2]["t"], "Changed wording")
        self.assertEqual(en["steps"][1]["t"], "Method being revised")
        self.assertEqual(fa["watch"]["url"], en["watch"]["url"])
        self.assertNotEqual(fa["watch"]["label"], en["watch"]["label"])

    @unittest.skipUnless(NODE, "Set NODE to a local Node executable to run the strip fixture")
    def test_explainer_without_paper_bar(self):
        subprocess.run([NODE, "-e", """
const vm = require('node:vm'), assert = require('node:assert/strict');
const script = require('node:fs').readFileSync('assets/osos-doors.js','utf8');
for (const lang of ['en','fa']) {
  const elements = [];
  function createElement(tag) {
    const node = {tag, classList:{add(){},remove(){}}, appendChild(){}, setAttribute(){}};
    elements.push(node);
    return node;
  }
  const document = {createElement, getElementById:()=>null, querySelector:()=>null,
    createTextNode:s=>s, body:{...createElement('body'),hasAttribute:()=>false,insertBefore(){}}};
  const project = {title:'Study', title_fa:'پژوهش', home:'/en/projects/study/', doors:[]};
  const data = {index:{'/en/wlf-explainer/':'study'}, projects:{study:project}, door_of:{}};
  vm.runInNewContext(script, {document, location:{pathname:'/'+lang+'/wlf-explainer/'},
    window:{addEventListener(){}}, fetch:async()=>({json:()=>data})});
  setImmediate(()=>{
    for (const e of [elements.find(e=>e.className==='os-name'),elements.find(e=>e.tag==='b')])
      assert.equal(e.textContent, lang==='fa' ? project.title_fa : project.title);
  });
}
"""], cwd=ROOT, check=True)


if __name__ == "__main__":
    unittest.main()
