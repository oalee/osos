"""Offline opening rehearsals. Run python3 -B tests/e2e_rehearse.py all [--shots DIR]."""
import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import unittest
from unittest.mock import patch

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
SCRATCH = ROOT.parent / "osos-scratch-rehearse"
if os.environ.get("TMPDIR") == str(ROOT.parent / "osos-scratch-wordstidy"):
    SCRATCH = ROOT.parent / "osos-scratch-wordstidy"


@contextmanager
def fixture(cls):
    case = cls()
    try:
        case.setUp()
        yield case
    finally:
        case.doCleanups()


def guards(*classes):
    suite = unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromTestCase(c) for c in classes)
    result = unittest.TextTestRunner(verbosity=0).run(suite)
    if not result.wasSuccessful() or result.skipped:
        raise AssertionError("Incomplete safeguard checks")


def editor_panel(name, data, capture):
    src = ROOT / "editor/src"
    if name == "git_sync":
        js = (src / "git-sync.mjs").read_text().replace("export function", "function")
    else:
        main = (src / "main.js").read_text()
        js = main[main.index("async function requestAIReview"):main.index("function openMore()")]
    capture(name, '<div id="app"></div>', "editor/src/style.css", (js, data))


def ai_review(capture):
    import test_ai_review as t
    guards(t.Review)
    with fixture(t.Review) as x:
        assert x.store.cfg["ai_review"]["provider"] == "local-fake"
        result = x.ask()
        editor_panel("ai_review", result, capture)
        with x.assertRaises(t.server.Api):
            x.decide(t.person("author", ai=True), "accepted")
        x.store.save.assert_not_called()
        assert x.decide(t.person("author"), "accepted")["text"] == "We sampled to compare cohorts."


def git_sync(capture):
    import test_git_sync as t
    guards(t.Copy)
    with fixture(t.Copy) as x:
        with patch.object(t.sync.forge, "parent", return_value=t.TIP) as parent, x.assertRaises(ValueError):
            t.sync.forge.series(None, t.BASE, t.TIP, t.AUTHOR)
        assert parent.call_count == 32
        plan = x.run_sync()
        assert plan["both"][0]["paper"] == "Lake"
        link = t.sync.binding(x.store, t.USER, x.copy)[2]
        editor_panel("git_sync", dict(plan=plan, link=link), capture)
        with x.assertRaises(t.server.Api):
            t.sync.sync(x.store, dict(t.USER, id="other"), dict(label="Sky copy", version="last",
                        source="copy", preview=plan["preview"]), t.server.SAVE_LOCK, t.server.Api)
        with patch.dict(x.store.cfg["git_copies"], {}, clear=True), x.assertRaises(t.server.Api):
            x.run_sync(preview=plan["preview"])
        x.store.save.assert_not_called()
        assert x.run_sync(preview=plan["preview"])["text"] == t.LAST
        x.store.send_change.assert_not_called()


def latex_import(capture):
    import test_latex_import as t
    guards(t.Conversion, t.Account)
    with fixture(t.Account) as x:
        capture("upload", x.page()[1], "editor/account.css")
        # Follow the multipart request and redirect with the converted manuscript.
        saved = x.import_project()
        papers = t.papers.papers
        with patch.object(papers, "revision", return_value="abc"), \
                patch.object(papers, "read", side_effect=lambda *_: saved["paper.md"].decode()):
            html = x.page()[1]
            assert b"## Intro" in html and b"Import report" in html
            capture("import", html, "editor/account.css")
            project, = x.registry.values()
            assert project["kind"] == "independent" and project["visibility"] == "private"
            edit = dict(draft=project["branch"], revision="abc",
                        text=saved["paper.md"].decode() + "\nChecked wording.\n")
            with patch.object(papers.contributions, "copy_budget"), patch.object(papers, "commit"), \
                    patch.object(papers.marks, "atomic", side_effect=lambda p, b: saved.update({p.name: b})):
                url = t.papers.screen(x.store, x.user, "", edit, str, None, t.Api)
            x.req.path = url + "&download=1"
            with patch.object(Path, "is_file", return_value=True), \
                    patch.object(Path, "stat", return_value=t.SimpleNamespace(st_nlink=1)), \
                    patch.object(Path, "read_bytes", lambda p: saved[p.name]):
                status, body, mime, _ = x.page()
                assert status == 200 and mime == "application/zip"
                exported = t.latex.unpack(body)
                assert b"Checked wording." in exported["main.tex"]
                assert exported["figures/f1.png"] == t.PNG
            x.user["id"] = "other"
            with x.assertRaises(t.Api) as error:
                x.page()
            assert error.exception.args[0] == 404


def mcp_agent(capture):
    import test_mcp_agent as t
    guards(t.Agent)
    with fixture(t.Agent) as x:
        key = x.issue(model="Local fixture", suggest="yes")
        assert "error" in x.call(key, "accept")[1]
        assert "result" in x.call(key, "suggest", quote="old", text="New wording")[1]
        ref, = x.db.execute("SELECT ref FROM mcp_queue").fetchone()
        other = t.auth.PersonSession(dict(x.user, id="other", account="pine"))
        def form(_, fields, button):
            return f"<form>{fields}<button>{button}</button></form>"

        pending = t.agent.panel(x.store, x.user, str, form, "fixture.invalid")
        assert "New wording" in pending and key not in pending
        capture("pending", "<main>" + pending + "</main>", "editor/account.css")
        for user in (other, x.user):
            t.agent.manage(x.db, x.store, user, dict(op="accept", ref=ref))
            state, = x.db.execute("SELECT state FROM mcp_queue").fetchone()
            assert state == ("pending" if user is other else "accepted")
            panel = t.agent.panel(x.store, user, str, form, "fixture.invalid")
            assert ("New wording" in panel) == (user is x.user)
            assert key not in panel
            if user is x.user:
                capture("draft", "<main>" + panel + "</main>", "editor/account.css")
        ref, = x.db.execute("SELECT ref FROM mcp_keys").fetchone()
        t.agent.manage(x.db, x.store, x.user, dict(op="revoke", ref=ref))
        assert x.call(key, "read_paper")[0] == 401


def note(kind, capture):
    import test_contrib_kinds as t
    guards(t.Kinds)
    with fixture(t.Kinds) as x:
        x.live[:] = [kind]
        url = "/say?note&lang=en&do=" + kind
        status, form = t.request(url)
        assert status == 200

        fields = dict(data=dict(claim="Rain fell", source="https://example.org/study", license="CC BY"),
                      resources=dict(project="civic", resource="compute", contact="pine@example.org"),
                      mediated=dict(project="platform", helper="Willow", consent="yes"))[kind]
        data = dict(do=kind, credit="anonymous", text="Check rainfall", **fields)
        inputs = BeautifulSoup(form, "html.parser", from_encoding="utf-8")
        assert inputs.form["method"] == "post" and inputs.form["action"] == "/say?note"
        payload = {}
        for element in inputs.form.select("[name]"):
            field = element["name"]
            value = data.get(field, element.get("value", ""))
            if element.name == "select":
                choice = element.find("option", value=value)
                assert choice
                choice["selected"] = ""
            elif element.name == "textarea":
                element.string = value
            elif element.get("type") == "checkbox":
                assert value == element["value"]
                element["checked"] = ""
            elif element.get("type") == "hidden":
                assert value == element["value"]
            else:
                element["value"] = value
            payload[field] = value
        assert data.items() <= payload.items()
        capture("form", str(inputs), fields=data)
        assert x.post(**dict(data, text="x"*1501))[0] == 400
        status, page = x.post(**payload)
        assert status == 201
        code = re.search(rb'<strong dir="ltr">([A-Z2-9-]+)</strong>', page)[1].decode()
        assert "Check rainfall" in str(t.base.review.present(
            x.box.store, t.base.AUTHOR, x.flow.waiting()[0]["group"]))
        with x.assertRaises(PermissionError):
            t.base.review.submit(x.box.store, dict(t.base.AUTHOR, ai=True), {}, "fixture")
        x.box.send("verified_accept" if kind == "mediated" else "accept", note="We can use this")
        x.box.flush()
        status, reply = x.flow.post("/say?status", code=code)
        assert status == 200 and "We can use this" in reply and "pine@example.org" not in reply
        assert "prefers-color-scheme:dark" in reply and "article,[role=status]" in reply
        capture("reply", reply.replace(code, "REDACTED"))
        x.box.at(7)
        status, page = x.post(**payload)
        assert status == 201
        second = re.search(rb'<strong dir="ltr">([A-Z2-9-]+)</strong>', page)[1].decode()
        assert second != code
        assert x.flow.post("/say?status", code=second, action="withdraw")[0] == 200
        assert not x.flow.waiting()


def logic_map(capture):
    import test_logic_map as t
    with patch.dict(os.environ, OSOS_LOGIC_MAP="1"):
        x = t.Map()
        x.test_sparse_and_private()
        x.test_results()
        x.test_pages()
        catalog, dist = x.build()
        paper = catalog["papers"]["open-science-civic-tech"]
        page = dist.html(paper["url"])
        section = page.select_one("#logic-map")
        for link in section.select('a[href^="#"]'):
            assert page.find(id=link["href"][1:])
        capture("map", f'<body class="rp-page"><main class="rp">{section}</main></body>',
                "shell/topbar.css shell/look.css shell/papers.css shell/logic-map.css")


def discuss(capture):
    import test_discuss as t
    guards(t.Discussion)
    with fixture(t.Discussion) as x:
        x.seed()
        capture("list", x.page(), "editor/account.css")
        capture("thread", x.page(thread=1, browser=x.mod), "editor/account.css")
        capture("paragraph", x.page(t.PAPER, at="p-intro-1"), "editor/account.css")
        x.flags["proposal_comments"] = False
        x.page(status=404)


def scale_live(capture):
    import test_scale_live as t
    if not t.NODE:
        raise RuntimeError("scale_live requires Node, set NODE to a Node 22 binary")
    guards(t.Browse)
    with fixture(t.Browse) as x:
        for kind in t.live.KINDS:
            params = dict(kind=kind, sort="help", q="study")
            result = t.live.query(x.db, params)
            following = t.live.query(x.db, dict(params, cursor=result["next"]))
            assert t.live.query(x.db, dict(params, cursor=following["previous"])) == result
            section = t.build.panel(x.db, kind).replace("<section hidden", "<section")
            doc = BeautifulSoup(f'<main class="items">{section}</main>', "html.parser")
            doc.select_one("[name=q]")["value"] = "study"
            doc.select_one('option[value=help]')["selected"] = ""
            # Replay the actual query response through the shipped list and pager renderer.
            payload = dict(kind=kind, params=dict(sort=params["sort"], q=params["q"]),
                           words=t.build.messages(), result=result)
            rendered = json.loads(subprocess.check_output(
                [t.NODE, "tests/scale_live.cjs", "--rehearse"], input=json.dumps(payload),
                cwd=ROOT, text=True))

            def append(parent, nodes):
                for node in nodes:
                    if isinstance(node, str):
                        parent.append(node)
                        continue
                    child = doc.new_tag(node["tag"], attrs={k: node[k] for k in ("href", "dir") if k in node})
                    if "textContent" in node:
                        child.string = node["textContent"]
                    append(child, node["children"])
                    parent.append(child)

            doc.select_one("[role=status]").string = rendered["status"]
            append(doc.ol, rendered["list"])
            append(doc.select_one("ol + nav"), rendered["pager"])
            assert len(doc.select("ol li h2 a")) == len(result["rows"]) == 25
            assert doc.ol.li.p.text == result["rows"][0]["summary"]
            assert doc.ol.li.small and doc.select_one("ol li > a") and doc.select_one("ol + nav a")
            capture(kind, str(doc), "shell/scale-live.css shell/shell.css shell/topbar.css shell/items.css")


def record_edit(capture):
    import test_record_edit as records
    guards(records.Review)
    with fixture(records.Review) as x:
        x.journey(capture)


def record_maintain(capture):
    import test_record_maintain as t
    assert json.loads((ROOT / "editor/config.json").read_text())["features"]["record_adopt"] is False
    guards(t.Maintenance)
    with fixture(t.Maintenance) as x:
        x.journey(capture)


def project_join(capture):
    import test_project_join as t
    guards(t.Participation)
    with fixture(t.Participation) as x:
        x.add()
        x.add(False, "Check the notes")
        def screen(name, who):
            capture(name, str(x.get(who)), "editor/account.css")
        screen("open", x.reader)
        x.post(x.reader, x.fields(x.reader, "take"))
        screen("taken", x.reader)
        x.post(x.reader, x.fields(x.reader, "finish"))
        screen("helper", x.reader)
        x.post(x.reader, dict(x.fields(x.reader, "ask"), plan="", task="1"))
        x.db.execute("UPDATE project_requests SET sent=sent-?", (t.joins.WAIT,))
        assert "No answer yet" in x.get(x.reader).text
        screen("pending", x.reader)
        screen("lead", x.lead)
        x.post(x.lead, x.decision())
        assert t.project.member_ids(x.db, x.store, "first") == {x.lid, x.uid}
        screen("member", x.reader)


def record_links(capture):
    import test_record_links as t
    guards(t.Links)
    with fixture(t.Links) as x:
        x.journey(capture)


def record_merge(capture):
    import test_record_merge as t
    guards(t.Structure)
    with fixture(t.Structure) as x:
        x.journey(capture)


def record_watch(capture):
    import test_record_watch as t
    guards(t.Watch)
    with fixture(t.Watch) as x:
        x.advance()
        capture("updates", x.page(), "editor/account.css")
        html = (x.dist / t.URL.strip("/") / "index.html").read_text()
        result = x.status()["watch"]
        assert (result["previous"], result["version"], result["days"]) == (4, 7, 16)
        capture("strip", html, "shell/topbar.css", (watch_control(), result))
        x.seen(7)
        assert x.status()["watch"] == {"version": 7}


def watch_control():
    js = (ROOT / "shell/topbar.js").read_text()
    return (js[js.index("  function el("):js.index("  var root =")] +
            (ROOT / "shell/record-watch.js").read_text().removeprefix("export ") +
            "function accountWord(word) { return word; }")


STEPS = dict(record_watch=record_watch, record_merge=record_merge, record_links=record_links, project_join=project_join,
             record_maintain=record_maintain, record_edit=record_edit, scale_live=scale_live, discuss=discuss, ai_review=ai_review, git_sync=git_sync, latex_import=latex_import,
             mcp_agent=mcp_agent, logic_map=logic_map)
for kind in ("data", "resources", "mediated"):
    STEPS[kind] = lambda capture, kind=kind: note(kind, capture)


def markup(html, styles, theme):
    doc = BeautifulSoup(html, "html.parser", from_encoding="utf-8" if isinstance(html, bytes) else None)
    for tag in doc.select("script,link,img,input[name=csrf]"):
        tag.decompose()
    css = "".join((ROOT / path).read_text() for path in styles.split())
    if doc.head:
        css += "".join(tag.get_text() for tag in doc.head.select("style"))
    return (f'<!doctype html><html lang="en" dir="ltr" data-theme="{theme}"><head>'
            f'<style>{css}</style></head>{doc.body or doc}</html>')


def run(steps, renderer=None):
    if not __debug__:
        raise RuntimeError("Assertions required")
    features = json.loads((ROOT / "editor/config.json").read_text())["features"]
    failures = []
    for step in steps:
        try:
            if step == "record_edit":
                assert features["record_proposals"] is False
            if step in ("record_watch", "record_merge", "record_links", "project_join", "ai_review", "git_sync", "latex_import", "mcp_agent"):
                assert features[step] is False
            screens = []

            def capture(name, html, styles="", js=None, fields=None):
                screens.append((name, html, styles, js, fields))

            STEPS[step](capture)
            assert screens
            print(step, "fixture PASS", flush=True)
            if renderer:
                for width in (375, 1366):
                    for theme in ("light", "dark"):
                        for name, html, styles, js, fields in screens:
                            renderer(f"{step}-{name}-{width}-{theme}", width, theme, markup(html, styles, theme), js, fields)
                        print(step, width, theme, "PASS", flush=True)
        except Exception:
            import traceback
            traceback.print_exc()
            failures.append(step)
            print(step, "FAIL", flush=True)
    if failures:
        raise SystemExit(1)


def control(js):
    template = (ROOT / "tests/rehearse_panel.mjs").read_text()
    return template.replace("// INSERT CONTROL", js[0])


def browser_run(steps, directory):
    from playwright.sync_api import sync_playwright
    if not directory.is_relative_to(SCRATCH) or SCRATCH.is_symlink() or directory == SCRATCH:
        raise ValueError(f"Choose a fresh directory below {SCRATCH}")
    directory.mkdir(parents=True, mode=0o700)
    os.environ["TMPDIR"] = str(SCRATCH)
    with sync_playwright() as runtime:
        browser = runtime.chromium.launch()

        def render(name, width, theme, html, js, fields):
            page = browser.new_page(viewport=dict(width=width, height=900), offline=True, color_scheme=theme)
            page.route("**/*", lambda route: route.abort())
            try:
                page.set_content(html)
                if fields:
                    for key, value in fields.items():
                        item = page.locator(f'[name="{key}"]')
                        if key == "do":
                            assert item.input_value() == value
                        elif key == "consent":
                            item.check()
                        elif key in ("credit", "project", "resource"):
                            item.select_option(value)
                        else:
                            item.fill(value)
                    assert page.locator("form").evaluate("f => f.checkValidity()")
                    submitted = page.locator("form").evaluate("f => Object.fromEntries(new FormData(f))")
                    assert fields.items() <= submitted.items()
                if name.startswith("latex_import-upload"):
                    import test_latex_import as latex
                    page.locator('[name=zip]').set_input_files(
                        dict(name="paper.zip", mimeType="application/zip", buffer=latex.PROJECT))
                if name.startswith("record_watch-strip"):
                    page.evaluate("data => {" + js[0] + """
                        window.saved = [];
                        showRecordWatch(document.querySelector('[data-record-version]'), data,
                            async version => { window.saved.push(version); return true; }, el, accountWord);
                    }""", js[1])
                    assert page.evaluate("window.saved") == [7]
                    page.get_by_role("region", name="Since you last looked").wait_for()
                    page.keyboard.press("Tab")
                    assert page.locator('[href="#record-history"]:focus-visible').count()
                    page.keyboard.press("Tab")
                    assert page.locator('[data-record-version] button:focus-visible').count()
                elif name.startswith("record_watch-updates"):
                    page.keyboard.press("Tab")
                    assert page.locator("a:focus-visible").count()
                elif js:
                    page.evaluate("""async data => {
                        const root = document.querySelector('#app');
                        const el = (tag, attrs, ...kids) => {
                            const node = document.createElement(tag);
                            for (const [k,v] of Object.entries(attrs)) {
                                if (k === 'onclick') node.onclick = v;
                                else node.setAttribute(k,v);
                            }
                            node.append(...kids.filter(k => k != null));
                            return node;
                        };
                        """ + control(js) + """
                        const panel = await mount(data, el, node => root.append(node));
                        if (panel) root.append(panel);
                    }""", js[1])
                    if "plan" in js[1]:
                        page.get_by_text("Check my Git copy").click()
                        page.get_by_text("Brook", exact=True).wait_for()
                    else:
                        page.get_by_role("dialog").get_by_text("See proposed changes").wait_for()
                if name.startswith("discuss-"):
                    assert page.get_by_role("heading", level=1, name="Discussion").count() == 1
                    for _ in range(20):
                        page.keyboard.press("Tab")
                        if page.locator("summary:focus-visible").count():
                            break
                    assert page.locator("summary:focus-visible").count()
                    if name.startswith("discuss-paragraph"):
                        assert page.get_by_role("textbox", name="Your message").is_visible()
                        page.keyboard.press("Space")
                        assert not page.locator("details[open]").count()
                    page.keyboard.press("Enter")
                    assert page.locator("details[open]").count()
                    if name.startswith("discuss-thread"):
                        assert page.get_by_role("textbox", name="Your reply").count() == 1
                if name.startswith("scale_live-"):
                    search = page.get_by_role("button", name="Search", exact=True)
                    assert search.evaluate("""button => {
                        const style = getComputedStyle(button);
                        const sample = document.createElement('span');
                        sample.style.cssText = 'background:var(--accent);color:var(--bg)';
                        button.append(sample);
                        const expected = getComputedStyle(sample);
                        const matches = style.backgroundColor === expected.backgroundColor &&
                            style.color === expected.color && style.color !== style.backgroundColor;
                        sample.remove();
                        return matches;
                    }""")
                    page.get_by_role("searchbox", name="Search").focus()
                    page.keyboard.press("Tab")
                    assert page.locator("[name=sort]:focus-visible").count()
                    page.keyboard.press("Tab")
                    toggle = page.locator("form summary")
                    assert toggle.evaluate("s => s.matches(':focus-visible')")
                    assert toggle.inner_text() == "Filter (0)"
                    assert not page.locator("[name=topic]").is_visible()
                    page.keyboard.press("Enter")
                    page.keyboard.press("Tab")
                    assert page.locator("[name=topic]:focus-visible").count()
                    page.keyboard.press("Shift+Tab")
                    page.keyboard.press("Space")
                    assert not page.locator("[name=topic]").is_visible()
                    page.keyboard.press("Tab")
                    assert search.evaluate("button => button.matches(':focus-visible')")
                    assert page.locator("ol li h2").first.bounding_box()["y"] < 600
                    assert page.get_by_role("status").inner_text() == "25 shown"
                if name.startswith("record_links-"):
                    for _ in range(20):
                        page.keyboard.press("Tab")
                        if page.locator(".record-links :focus-visible").count():
                            break
                    assert page.locator(".record-links :focus-visible").count()
                    if name.startswith("record_links-compose-"):
                        page.locator("input[type=radio]").first.focus()
                        page.keyboard.press("ArrowDown")
                        assert page.locator("input[value=partly-addresses]").is_checked()
                        page.keyboard.press("Tab")
                        assert page.locator("fieldset + p a:focus-visible").count()
                        page.keyboard.press("Tab")
                        assert page.locator("textarea:focus-visible").count()
                        page.keyboard.type("These observations identify the missing dates.")
                        page.keyboard.press("Tab")
                        page.keyboard.type("Result two")
                        page.keyboard.press("Tab")
                        page.evaluate("document.addEventListener('submit',e=>{e.preventDefault();window.sent=true})")
                        page.keyboard.press("Enter")
                        assert page.evaluate("window.sent")
                if name.startswith("record_merge-"):
                    for el in page.locator("a, input:not([type=hidden]), textarea, select, button, summary").all():
                        if el.is_visible():
                            page.keyboard.press("Tab")
                            assert el.evaluate("el => el.matches(':focus-visible')")
                    if name.startswith("record_merge-parts"):
                        assert page.locator("fieldset:visible").count() == 2
                        page.locator("summary").first.focus()
                        page.keyboard.press("Enter")
                        page.keyboard.press("Tab")
                        assert page.locator("[name=title3]:focus-visible").count()
                    if name.startswith("record_merge-assign"):
                        choice = page.locator("[name=link0]")
                        choice.focus()
                        page.keyboard.press("ArrowDown")
                        assert choice.input_value() == "weekly-totals"
                if name.startswith("record_edit-"):
                    controls = page.locator("a, input:not([type=hidden]), textarea, select, button, summary")
                    for control in controls.all():
                        if control.is_visible():
                            page.keyboard.press("Tab")
                            assert control.evaluate("el => el.matches(':focus-visible')")
                    if name.startswith("record_edit-review"):
                        choice = page.locator("select").first
                        choice.focus()
                        page.keyboard.press("ArrowDown")
                        assert choice.input_value() == "accept"
                if name.startswith("record_maintain-"):
                    for _ in range(12):
                        page.keyboard.press("Tab")
                        if page.locator(".record-care p a:focus-visible").count():
                            break
                    assert page.locator(".record-care a:focus-visible").count()
                    if page.locator(".record-care form").count():
                        page.keyboard.press("Tab")
                        if name.startswith("record_maintain-decision"):
                            assert page.locator(".record-care select:focus-visible").count()
                            page.keyboard.press("ArrowDown")
                            assert page.locator(".record-care select").input_value() == "grant"
                            page.keyboard.press("Tab")
                        assert page.locator(".record-care :is(input,textarea):focus-visible").count()
                        page.keyboard.type("Checking the record.")
                if name.startswith("project_join-pending"):
                    assert "waiting for the project lead" in page.get_by_role("status").inner_text()
                if name.startswith("project_join-"):
                    assert page.locator('.record-nav a[href="/account/for-you/"]').inner_text() == "For you"
                    controls = page.locator("a, input:not([type=hidden]), button, select, textarea")
                    for i in range(controls.count()):
                        page.keyboard.press("Tab")
                        assert controls.nth(i).evaluate("e => e === document.activeElement && e.matches(':focus-visible')")
                    if name.startswith("project_join-open-"):
                        page.evaluate("document.addEventListener('submit',e=>{e.preventDefault();window.taken=true})")
                        page.get_by_role("button", name="Take task").focus()
                        page.keyboard.press("Enter")
                        assert page.evaluate("window.taken")
                if name.startswith("logic_map"):
                    page.keyboard.press("Tab")
                    assert page.locator("#logic-map a:focus-visible").count()
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                page.screenshot(path=directory / (name + ".png"), full_page=True)
                if name.startswith("record_watch-strip"):
                    page.keyboard.press("Enter")
                    page.get_by_text("Marked as seen").wait_for()
                    assert page.evaluate("window.saved") == [7]
                if js and "plan" in js[1]:
                    page.get_by_text("Bring into my copy and review").click()
                    page.get_by_text("Saved in your copy").wait_for()
            finally:
                page.close()
        try:
            run(steps, render)
        finally:
            browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=["all", *STEPS])
    parser.add_argument("--shots", type=Path)
    args = parser.parse_args()
    steps = STEPS if args.step == "all" else [args.step]
    if args.shots:
        browser_run(steps, (SCRATCH / args.shots).resolve())
    else:
        run(steps)
