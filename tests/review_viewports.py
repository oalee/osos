"""Offline Playwright check. Requires the editor's existing esbuild and Chromium."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SCRATCH = ROOT.parent / "osos-scratch-reviewq"


def fixture():
    modules = Path(os.environ.get("NODE_PATH", ROOT / "editor/node_modules"))
    src = ROOT / "editor/src"
    main = (src / "main.js").read_text()
    helper = main[main.index("const el = "):main.index("const S = ")]
    code = """
import { forYou } from './inbox.mjs';
import { reviewSession } from './review-session.mjs';
import { wordParts } from './prose-diff.mjs';
import { ui } from './i18n.js';
""" + helper + """
const order = [{fid:'Open science paper/test.md', tid:'one'}];
const view = {review_order:order, review_available:true, waiting:[], yours:[], errors:[]};
const item = {
  revision:'r1', author:'Rowan', sent:1, summary:'Clarify the survey period',
  previous:0, can_return:true, target:{due:'2026-12-24', days:7, late:false}, claims:[],
  paragraphs:[{state:'open', id:'edit', n:5,
    before:'We opened the survey in May. It ran for three weeks.',
    after:'We opened the survey in June. It ran for four weeks.',
    choices:[{before:'We opened the survey in May.', after:'We opened the survey in June.'},
             {before:'It ran for three weeks.', after:'It ran for four weeks.'}]}]
};
const api = async (path, body) => {
  if (body) throw Error('Read-only fixture');
  return path === 'api/inbox' ? view : item;
};
forYou({api, el, fa:false, name:'Lee', count:()=>{},
  review:(order,host,back)=>reviewSession({order,host,back,el,api,wordParts,ui})}).load(true);
"""
    return subprocess.check_output([modules / ".bin/esbuild", "--bundle", "--format=iife"],
                                   cwd=src, input=code.encode()).decode()


def check(browser, code, width, height):
    page = browser.new_page(viewport=dict(width=width, height=height), locale="en")
    page.route("**/*", lambda route: route.abort())
    page.set_content('<!doctype html><html lang="en" dir="ltr"><body></body></html>')
    for name in ("style.css", "inbox.css"):
        page.add_style_tag(content=(ROOT / "editor/src" / name).read_text())
    page.add_script_tag(content=code)
    page.locator(".fy-start").click()
    assert page.locator(".rq-diff del").first.inner_text() == "May"
    assert page.locator(".rq-diff ins").first.inner_text() == "June"
    first, second = [el.bounding_box() for el in page.locator(".rq-diff .pside").all()]
    assert (first["y"] == second["y"]) == (width > 700)
    for state, key in (("compare", None), ("part", "p"), ("request", "r")):
        if key:
            page.keyboard.press(key)
            page.locator(".rq-form").wait_for()
        assert page.locator("dialog").evaluate("d => d.scrollWidth <= d.clientWidth")
        assert page.locator(".fy-review button:visible").evaluate_all(
            "bs => bs.every(b => b.getBoundingClientRect().height >= 44)")
        page.screenshot(path=SCRATCH / f"{state}-{width}.png")
        if key:
            page.keyboard.press("Escape")
    page.close()


if __name__ == "__main__":
    code = fixture()
    if "--bundle-only" not in sys.argv:
        from playwright.sync_api import sync_playwright
        SCRATCH.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=SCRATCH) as tmp:
            os.environ["TMPDIR"] = tmp
            with sync_playwright() as pw:
                browser = pw.chromium.launch()
                check(browser, code, 375, 812)
                check(browser, code, 1366, 768)
                browser.close()
