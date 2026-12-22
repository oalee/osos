"""Run python3 -B tests/open_step3_browser.py with Playwright, Chromium and editor dependencies.

Run the same cases at both widths. Route every browser request to the in-memory
fixture. The production panels write through the editor API. Form submissions
are captured before navigation and sent to the same synthetic HTTP sessions.
"""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from urllib.parse import urlsplit

import test_open_step3 as rehearsal
from test_open_step3 import COMMENTS, FID, ISSUE, LIST, PAGE, PUBLIC, ROOT

SRC = ROOT / "editor/src"
SCRATCH = ROOT.parent / "osos-scratch-step3-rehearse"
ORIGIN = "https://test.invalid"


def bundle():
    main = (SRC / "main.js").read_text()
    code = """
import {openComments} from './comments.js';
import {forYou} from './inbox.mjs';
import {paperTasks} from './paper-tasks.mjs';
import {errorText, lang, ui} from './i18n.js';
import writerWords from '../writer.yml';
""" + main[main.index("const $ = "):main.index("const S = ")] + main[
        main.index("async function api("):main.index("function toast(")] + """
const words = writerWords.en;
window.mount = async ({mode, id, paper, owner, proposal}) => {
  document.body.replaceChildren();
  window.posted = null;
  const call = async (path, body) => {
    const result = await api(path, body);
    if (body) window.posted = {path, body, result};
    return result;
  };
  if (mode === 'inbox') {
    const box = forYou({api:call, el, name:'Reviewer', count:()=>{}, navigate:r=>window.opened=r});
    await box.load(true);
    return;
  }
  const tasks = paperTasks({api:call, el, words, toast:msg=>{throw Error(msg)}});
  if (mode === 'link') {
    const card = el('article', {'data-change':proposal, class:'chcard'}, el('p', {class:'chsum'}, 'Bird colours'));
    const modal = el('div', {class:'modal changes'}, card);
    document.body.append(modal);
    await tasks.reviewLinks(modal, [{id:proposal, status:'open'}], id, paper, owner);
    return;
  }
  openComments(id, owner, call, el, {list:mode==='list', words, language:lang,
    translate:ui, paper, dirty:()=>false, decorate:tasks.decorate});
};
"""
    modules = Path(os.environ.get("NODE_PATH", ROOT / "editor/node_modules")).resolve()
    return subprocess.check_output([modules / ".bin/esbuild", "--bundle", "--format=iife",
                                    "--loader:.yml=json"], cwd=SRC, input=code, text=True)


class BrowserStep3(rehearsal.Step3):
    def setUp(self):
        self.page = p = self.browser.new_page(viewport=dict(width=self.width, height=812),
                                              has_touch=self.width == 375, locale="en")
        self.addCleanup(p.close)
        super().setUp()
        self.errors = []
        p.on("pageerror", lambda exc: self.errors.append(str(exc)))
        p.set_default_timeout(5000)
        p.route("**/*", self.route)
        self.shell()

    def tearDown(self):
        self.assertFalse(self.errors)

    def route(self, route):
        req = route.request
        url = urlsplit(req.url)
        if url.netloc != "test.invalid":
            return route.abort()
        if url.path == "/edit/":
            return route.fulfill(content_type="text/html", body='<!doctype html><html lang="en">'
                                 '<meta name="viewport" content="width=device-width"><body></body></html>')
        if url.path.startswith("/edit/api/"):
            path = req.url[len(ORIGIN + "/edit"):]
            data = req.post_data_json if req.method == "POST" else None
            if data is not None:
                self.assertEqual(req.headers.get("x-osos-editor"), "1")
            status, headers, text = self.client.send(path, data, prefix="/edit", editor=True)
            return route.fulfill(status=status, body=text, content_type=headers["Content-Type"],
                                 headers={"Cache-Control": headers["Cache-Control"]})
        return route.abort()

    def shell(self):
        self.page.goto(ORIGIN + "/edit/")
        self.page.add_style_tag(content=self.css)
        self.page.add_script_tag(content=self.code)

    def fits(self):
        self.assertTrue(self.page.evaluate("""() => [document.documentElement,
            ...document.querySelectorAll('dialog[open], .modal')].every(e=>e.scrollWidth<=e.clientWidth+1)"""))

    def click(self, locator):
        if self.width == 375:
            locator.tap()
        else:
            locator.click()

    def mount(self, who, mode, **kwargs):
        self.client = who
        self.page.evaluate("args => window.mount(args)", dict(mode=mode, id=FID, paper="first",
                                                             owner=who is self.owner, **kwargs))
        if mode in ("list", "discussion"):
            self.page.wait_for_selector(".paper-panel .paper-filters" if mode == "list"
                                        else '.paper-panel select[aria-label="Paragraph"]')
        self.fits()

    def card(self, text):
        card = self.page.locator("details").filter(has_text=text).first
        self.click(card.locator("summary"))
        self.fits()
        return card

    def posted(self, path, body):
        self.page.wait_for_function("!!window.posted")
        post = self.page.evaluate("window.posted")
        self.assertEqual((post["path"], post["body"]), (path, body))
        self.page.wait_for_function("!document.querySelector('[inert]')")
        self.fits()
        return post["result"]

    def api(self, who, path, body=None, code=200):
        # Exercise refused requests and the write limit from this viewport too.
        self.client = who
        status, cache, raw = self.page.evaluate("""async ([path, data]) => {
          const r = await fetch('/edit'+path, data===null ? {} : {method:'POST',
            headers:{'Content-Type':'application/json','X-OSOS-Editor':'1'}, body:JSON.stringify(data)});
          return [r.status,r.headers.get('Cache-Control'),await r.text()];
        }""", [path, body])
        self.assertEqual(status, code, (path, raw[:200]))
        self.assertIn("no-store", cache)
        result = json.loads(raw)
        if code == 200 and path == PUBLIC and self.flags["issue_lists"]:
            self.public_errors(result)
        if code == 200 and path == COMMENTS and any(t.get("match") == "lost" for t in result["threads"]):
            self.mount(who, "discussion")
            card = self.card("Check this colour")
            self.assertIn("Lost its place", card.inner_text())
            self.assertIn("A blue bird.", card.inner_text())
        return result

    def public_errors(self, feed):
        p = self.page
        p.set_content('<!doctype html><html lang="en"><div id="paper-bar" data-paper="open-science-civic-tech"></div>'
                      '<div id="paper-lists"><section id="paper-errors"><ul></ul></section></div></html>')
        p.add_style_tag(content=(ROOT / "shell/paper-bar.css").read_text())
        p.evaluate("""feed => { window.fetch = async path => {
          if(path.endsWith('activity.json')) return Response.json({version:{number:2},
            propose_url:'/edit/#paper=open-science-civic-tech'});
          if(path.endsWith('reader-reports')) return Response.json(feed);
          return new Response('', {status:404});
        }}""", feed)
        p.add_script_tag(content=(ROOT / "shell/paper-bar.js").read_text().replace(
            "/*WRITER_WORDS*/null", (ROOT / "editor/writer.yml").read_text()))
        p.wait_for_selector("#paper-errors li small")
        self.assertEqual(p.locator("#paper-errors small").all_text_contents(), ["Open", "Resolved"])
        self.assertNotIn(ISSUE, p.inner_text("body"))
        self.fits()
        self.shell()

    def issue(self, who):
        row = super().issue(who)
        self.mount(who, "list")
        if row["state"] == "resolved":
            self.click(self.page.get_by_role("button", name="Resolved", exact=True))
        card = self.card(ISSUE)
        if row.get("changes"):
            self.assertEqual(card.get_by_text("Proposal 1", exact=True).get_attribute("href"), "/edit" + PAGE)
            self.assertEqual(card.get_by_text("Confirm this fixes the item and close it").count(),
                             int(row["changes"][0]["can_close"]))
        if row.get("assigned_to_me"):
            self.click(self.page.get_by_role("button", name="Mine", exact=True))
            self.page.get_by_text(ISSUE, exact=False).first.wait_for()
        return row

    def assign(self, person, item, code=200):
        if code != 200:
            return super().assign(person, item, code)
        self.mount(self.owner, "list")
        card = self.card(ISSUE)
        card.get_by_label("Update assignment").select_option(person)
        self.click(card.get_by_role("button", name="Update assignment"))
        self.posted("api/assignment", dict(id=FID, item=item, person=person))

    def link(self, data, code=200):
        if code != 200:
            return super().link(data, code)
        if data["action"] == "close":
            self.mount(self.owner, "list")
            card = self.card(ISSUE)
            self.click(card.get_by_role("button", name="Confirm this fixes the item and close it"))
            self.posted("api/proposal-link", data)
            return
        self.mount(self.owner, "link", proposal=data["proposal"])
        self.page.get_by_label("What this fixes").select_option(data["item"])
        self.click(self.page.get_by_role("button", name="Link to this item"))
        self.posted("api/proposal-link", data)

    def thread(self, who, action="new", text=ISSUE, fid=FID, tid="c12345", code=200):
        if action != "reply" or not text.startswith("@[Ash]"):
            return super().thread(who, action, text, fid, tid, code)
        self.mount(who, "list")
        card = self.card(ISSUE)
        picker = card.get_by_label("Mention someone")
        field = card.get_by_label("Reply", exact=True)
        if "@Unknown" in text:
            picker.select_option(label="Ash")
            self.assertEqual(field.input_value(), "@[Ash] ")
            field.press_sequentially(text[len("@[Ash] "):])
        else:
            self.assertEqual(picker.count(), 0)
            field.fill(text)
        self.click(card.get_by_role("button", name="Reply", exact=True))
        return self.posted("api/thread", dict(id=fid, action=action, tid=tid, text=text))

    def inbox(self, who):
        view = super().inbox(who)
        self.mount(who, "inbox")
        rows = self.page.locator(".for-you-row")
        self.assertEqual(rows.count(), len(view["waiting"]))
        for i, row in enumerate(view["waiting"]):
            self.assertIn(row["paper"], rows.nth(i).inner_text())
            if row["state"] in ("asked", "mention"):
                self.assertIn("Mentioned you" if row["state"] == "mention" else "Give a second opinion",
                              rows.nth(i).inner_text())
                self.page.evaluate("window.opened=null")
                self.click(rows.nth(i))
                self.page.wait_for_function("!!window.opened")
                self.assertEqual(self.page.evaluate("window.opened.tid"), row["tid"])
                break
        return view

    def form_page(self, who, path):
        self.page.set_content(who.send(path)[2])
        self.page.evaluate("""() => {
          window.fields=null;
          document.addEventListener('submit', e=>{
            e.preventDefault();
            window.fields=Object.fromEntries(new FormData(e.target,e.submitter));
          }, {once:true});
        }""")
        self.fits()

    def fields(self, button):
        self.click(button)
        self.page.wait_for_function("!!window.fields")
        fields = self.page.evaluate("window.fields")
        self.shell()
        return fields

    def form(self, who, action, **data):
        self.form_page(who, PAGE)
        if action == "ask":
            self.page.locator('[name="pen"]').select_option(label=data["pen"])
            button = self.page.locator('button[value="ask"]')
        elif action == "return":
            form = self.page.locator('form:has(button[value="return"])')
            form.locator("textarea").fill(data["reason"])
            button = form.locator('button[value="return"]')
        else:
            form = self.page.locator('form:has([name="summary"])')
            form.locator("select").select_option(action)
            form.locator("textarea").fill(data["summary"])
            button = form.locator("button")
        fields = self.fields(button)
        self.assertEqual(fields, super().form(who, action, **data))
        return fields

    def moderate_comment(self, op, handle, ticket=None):
        self.form_page(self.owner, "/account/inbox/")
        if ticket:
            form = self.page.locator(f'form:has(input[value="{ticket}"])')
        else:
            form = self.page.locator('form:has(select[name="project"]):has([name="operation"])')
            form.locator('[name="handle"]').fill(handle)
            form.locator('[name="project"]').select_option("First")
            form.locator('[name="reason"]').fill("Repeated abuse")
        form.locator(f'[value="{op}"]').check()
        fields = self.fields(form.locator("button"))
        self.assertEqual(fields["handle"], handle)
        self.assertEqual(self.owner.send("/account/inbox/", fields)[0], 303)

    def comment(self, who, data, code=200):
        if code != 200:
            return super().comment(who, data, code)
        self.mount(who, "discussion")
        if data["action"] == "create":
            self.page.get_by_label("Paragraph", exact=True).select_option(data["paragraph"])
            self.page.get_by_label("Comment type").select_option("question")
            self.page.get_by_label("Start a thread").fill(data["text"])
            self.click(self.page.get_by_role("button", name="Send comment"))
            data = dict(data, quote="A blue bird.")
        else:
            if self.page.locator('option', has_text="A blue bird.").count():
                self.page.get_by_label("Paragraph", exact=True).select_option(index=1)
            card = self.card("Check this colour")
            card.get_by_label("Reply", exact=True).fill(data["text"])
            self.click(card.get_by_role("button", name="Reply", exact=True))
        result = self.posted("api/comments", dict(id=FID, **data))
        if result.get("held"):
            self.assertIn("Waiting for a first look", self.page.inner_text('[role="alert"]'))
        return result


if __name__ == "__main__":
    from playwright.sync_api import sync_playwright
    BrowserStep3.code = bundle()
    BrowserStep3.css = "\n".join((SRC / name).read_text() for name in ("style.css", "inbox.css"))
    created = not SCRATCH.exists()
    SCRATCH.mkdir(exist_ok=True)
    try:
        with tempfile.TemporaryDirectory(dir=SCRATCH) as tmp:
            os.environ["TMPDIR"] = tmp
            with sync_playwright() as pw:
                BrowserStep3.browser = pw.chromium.launch()
                try:
                    for width in (375, 1366):
                        BrowserStep3.width = width
                        suite = unittest.defaultTestLoader.loadTestsFromTestCase(BrowserStep3)
                        if not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful():
                            raise SystemExit(1)
                        print(f"PASS Step 3 at {width}px")
                finally:
                    BrowserStep3.browser.close()
    finally:
        if created:
            SCRATCH.rmdir()
